import { spawnSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { gh, pageId, proposals } from "./review-board.mjs";
import { local, source } from "./transport.mjs";

const repo = source.repository;
const base = "repos/" + repo;
function post(route, data) {
  const proc = spawnSync("gh", ["api", "--hostname", "github.com", "--method", "POST", route, "--input", "-"],
    { input: JSON.stringify(data), encoding: "utf8", timeout: 90000, maxBuffer: 16 * 1024 * 1024 });
  if (proc.error) throw proc.error;
  if (proc.status !== 0) throw Error(proc.stderr.trim());
  return JSON.parse(proc.stdout);
}

export async function propose(bundle, kind = "bundle") {
  const board = (source.reviewPageId || process.env.RECURRENCE_REVIEW_PAGE) ? pageId() : null;
  if (!/^[a-f0-9]{64}$/.test(bundle)) throw Error("올바른 제안 ID가 필요합니다.");
  const isDraft = kind === "draft";
  const branch = "review/recurrence-" + (isDraft ? "draft-" : "") + bundle;
  const prior = await proposals();
  for (const pr of prior) {
    let same = pr.head.ref === branch;
    if (!same && !isDraft && pr.head.ref.startsWith("review/lease-lessons-")) {
      const encoded = await gh(["api", "--hostname", "github.com", base + "/contents/recurrence/selected.json?ref=" + pr.head.sha,
        "--jq", ".content"]);
      same = JSON.parse(Buffer.from(encoded, "base64")).bundle === bundle;
    }
    if (same) return pr.html_url;
  }
  const dir = "recurrence/" + (isDraft ? "drafts/" : "proposals/") + bundle + "/";
  let files, title;
  if (isDraft) {
    const text = await readFile(local("../"+dir+"draft.json"),"utf8");
    const draft = JSON.parse(text);
    title = "새 사고 교훈 초안 검토 · " + draft.id;
    files = { [dir+"draft.json"]:text, [dir+"SKILL.md"]:await readFile(local("../"+dir+"SKILL.md"),"utf8") };
  } else {
    const rulesText = await readFile(local("../" + dir + "rules.json"), "utf8");
    const rules = JSON.parse(rulesText);
    title = "재발 방지 Hook 규칙과 대안 Skill " + rules.length + "쌍 검토";
    files = { [dir + "rules.json"]: rulesText, "recurrence/selected.json": JSON.stringify({ bundle }, null, 2) + "\n" };
    for (const name of ["recurrence/lessons.json", "recurrence/probes.py", "recurrence/reviewed-functions.json"]) {
      files[name] = await readFile(local("../" + name), "utf8");
    }
    const signatures = JSON.parse(files["recurrence/reviewed-functions.json"]);
    for (const rule of rules) {
      if (!/^LC-\d+$/.test(rule.id) ||
          !new RegExp("^    def test_" + rule.id.slice(3) + "\\(self\\):", "m").test(files["recurrence/probes.py"])) {
        throw Error("실행 후보의 회귀 시험을 추가하세요. " + rule.id);
      }
      if (!signatures[rule.id] && !rule.commandArgv) throw Error("실행 전 차단 조건을 검토하세요. " + rule.id);
      if (!/^skills\/resolve-lc-\d+\/SKILL\.md$/.test(rule.skill)) throw Error("대안 Skill 경로를 확인하세요.");
      files[dir + rule.skill] = await readFile(local("../" + dir + rule.skill), "utf8");
    }
  }
  const parent = JSON.parse(await gh(["api", "--hostname", "github.com", base + "/commits/" + encodeURIComponent(source.baseBranch || "main")]));
  const tree = post(base + "/git/trees", { base_tree: parent.commit.tree.sha,
    tree: Object.entries(files).map(([path, content]) => ({ path, mode: "100644", type: "blob", content })) });
  if (tree.sha === parent.commit.tree.sha) throw Error("이 제안은 이미 main에 반영되어 있습니다.");
  const commit = post(base + "/git/commits", { message: title, tree: tree.sha, parents: [parent.sha] });
  try { post(base + "/git/refs", { ref: "refs/heads/" + branch, sha: commit.sha }); }
  catch (err) {
    const existing = JSON.parse(await gh(["api", "--hostname", "github.com", base + "/commits/" + branch]));
    if (existing.commit.tree.sha !== tree.sha) throw err;
  }
  const body = "Hook의 차단·허용 조건과 대안 절차를 검토한 뒤 Approve 또는 Request changes를 선택해 주세요.\n\n" +
    "[생성물 보기](https://github.com/" + repo + "/tree/" + branch + "/" + dir + ") · " +
    (board ? "[Notion 팀 검토함](https://app.notion.com/p/" + board + ")" : "");
  let pr;
  try { pr = post(base + "/pulls", { base: source.baseBranch || "main", head: branch, title, body, draft:isDraft }); }
  catch (err) {
    pr = (await proposals()).find(p => p.head.ref === branch);
    if (!pr) throw err;
  }
  return pr.html_url;
}

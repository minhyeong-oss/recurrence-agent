import { createHash } from "node:crypto";
import { mkdir, mkdtemp, readFile, rename, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../recurrence/", import.meta.url));
const sha = text => createHash("sha256").update(text).digest("hex");
const canonical = text => text.replace(/<\/?code>|\x60/g, "").replace(/\\([_~*\[\]<>])/g, "$1")
  .replaceAll("&lt;", "<").replaceAll("&gt;", ">").replaceAll("&amp;", "&").replace(/\s+/g, " ").trim();

export async function generate(page, comments, matched, pageId) {
  const definitions = JSON.parse(await readFile(path.join(root, "lessons.json"), "utf8"));
  const sections = page.split(/^#{1,3}[ \t]+/m);
  const ids = sections.map(s => s.match(/^(LC-\d+)\b/)?.[1]).filter(Boolean);
  const reviewIds = comments.flatMap(c => [...c.body.matchAll(/^\*\*(LC-\d+)\b/gm)].map(m => m[1]));
  const wanted = matched.map(m => m.id).sort().join(",");
  for (const list of [ids, reviewIds, definitions.map(d => d.id)]) {
    if (list.sort().join(",") !== wanted) throw Error("두 원본과 추출 정의의 교훈 목록을 검토하세요.");
  }
  const files = new Map();
  const rules = [];
  for (const { id, url } of matched) {
    const lesson = definitions.find(d => d.id === id);
    const review = comments.find(c => c.html_url === url);
    const [heading, ...paragraphs] = review.body.trim().split(/\n+/);
    const original = canonical(paragraphs.join(" ").replace(/^정적 검토입니다\.\s*/, ""));
    const section = sections.find(s => s.startsWith(id + " "));
    if (!original || !canonical(section).includes(original) || review.path !== lesson.path ||
        sha(review.body.trim()) !== lesson.reviewSha256) {
      throw Error(id + " 원문 또는 대상 파일이 달라졌습니다. 교훈과 시험을 다시 검토하세요.");
    }
    const title = heading.replace(/^\*\*LC-\d+ · |\*\*$/g, "");
    const name = "resolve-" + id.toLowerCase();
    const skill = "skills/" + name + "/SKILL.md";
    const notion = "https://app.notion.com/p/" + pageId.replaceAll("-", "");
    rules.push({ id, event: "pre-commit", path: lesson.path, probe: id, block: lesson.block,
      allow: lesson.allow, skill, evidence: { notion, review: url, reviewSha256: lesson.reviewSha256 } });
    files.set(skill, [
      "---", "name: " + name, "description: " + JSON.stringify(id + " · " + title + "에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."), "---",
      "", "# " + title, "", "1. " + lesson.steps[0], "2. " + lesson.steps[1],
      "3. 저장소 루트에서 `python3 recurrence/probes.py " + id + "`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.",
      "", "**완료 기준**  " + lesson.allow, "", "[Notion 포스트모템](" + notion + ") · [PR 줄 리뷰](" + url + ")", "",
    ].join("\n"));
  }
  files.set("rules.json", JSON.stringify(rules, null, 2) + "\n");
  const bundle = sha(JSON.stringify([...files]));
  const parent = path.join(root, "proposals");
  await mkdir(parent, { recursive: true });
  const staging = await mkdtemp(path.join(parent, ".writing-"));
  try {
    for (const [name, value] of files) {
      const dest = path.join(staging, name);
      await mkdir(path.dirname(dest), { recursive: true });
      await writeFile(dest, value);
    }
    const target = path.join(parent, bundle);
    try { await rename(staging, target); }
    catch (err) {
      if (!["ENOTEMPTY", "EEXIST", "EPERM"].includes(err.code)) throw err;
      for (const [name, value] of files) {
        if (await readFile(path.join(target, name), "utf8") !== value) throw Error("기존 제안이 수정되었습니다. " + name);
      }
    }
  } finally { await rm(staging, { recursive: true, force: true }); }
  return bundle;
}

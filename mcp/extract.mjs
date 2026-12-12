import { classifySources } from "./drafts.mjs";
import { createHash } from "node:crypto";
import { mkdir, mkdtemp, readFile, rename, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../recurrence/", import.meta.url));
const sha = text => createHash("sha256").update(text).digest("hex");
export async function generate(page, comments, matched, pageId) {
  const definitions = JSON.parse(await readFile(path.join(root, "lessons.json"), "utf8"));
  const {verified, fresh, unmatched} = classifySources(page, comments, definitions);
  const ids = verified.map(row => row.id);
  if (fresh.length || unmatched.length || definitions.length !== ids.length || new Set(ids).size !== ids.length ||
      matched.length !== ids.length || matched.some(m => !verified.some(v => v.id === m.id && v.url === m.url))) {
    throw Error("두 원본과 추출 정의의 교훈 목록을 검토하세요.");
  }
  const files = new Map();
  const rules = [];
  for (const { id, url } of matched) {
    const lesson = definitions.find(d => d.id === id);
    const review = comments.find(c => c.html_url === url);
    const [heading] = review.body.trim().split(/\n+/);
    if (!/^LC-\d+$/.test(id)) throw Error("실행 규칙에 LC 식별자가 필요합니다.");
    const title = heading.replace(/^\*\*LC-\d+ · |\*\*$/g, "");
    const name = "resolve-" + id.toLowerCase();
    const skill = "skills/" + name + "/SKILL.md";
    const notion = "https://app.notion.com/p/" + pageId.replaceAll("-", "");
    if (lesson.commandArgv !== undefined && !(Array.isArray(lesson.commandArgv) && lesson.commandArgv.length &&
        lesson.commandArgv.every(arg => typeof arg === "string" && arg.length > 0))) {
      throw Error(id + " 명령 규칙은 프로그램과 인자의 문자열 배열이어야 합니다.");
    }
    rules.push({ ...(lesson.commandArgv ? {commandArgv:lesson.commandArgv} : {}), id, event: "pre-commit", path: lesson.path, probe: id, block: lesson.block,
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

import { local, source, readTool, notionTool } from "./transport.mjs";
import { readFile } from "node:fs/promises";
import { classifySources, draft } from "./drafts.mjs";
import { generate } from "./extract.mjs";


try {
  const reviews = JSON.parse(await readTool([local("./github-reviews.mjs")], ["read_pr_review_comments"], {},
    ["GH_CONFIG_DIR", "GH_TOKEN", "GITHUB_TOKEN", "RECURRENCE_SOURCE_PR"]));
  console.log(`GitHub MCP · PR #${reviews.pullNumber} 줄 리뷰 ${reviews.comments.length}건`);
  console.log("Notion MCP · 첫 실행 시 브라우저에서 포스트모템이 있는 워크스페이스에 로그인하세요.");
  const raw = await notionTool(["notion-fetch", "fetch"], { id: source.notionPageId });
  let page = raw;
  try { page = JSON.parse(raw).text ?? raw; } catch { /* The server can also return Markdown directly. */ }
  const definitions = JSON.parse(await readFile(local("../recurrence/lessons.json")));
  const {verified, fresh, unmatched} = classifySources(page, reviews.comments, definitions, {requireSection: source.teamManaged});
  for (const { id, url } of verified) console.log(`${id}  ${url}`);
  console.log(`기존 교훈 확인 ${verified.length}건 · 새로 검토할 원문 ${fresh.length}건`);
  const extracting = process.argv.includes("--extract");
  const submitting = process.argv.includes("--propose");
  async function submit(key, kind) {
    const url = await readTool([local("./github-reviews.mjs")], ["propose_lesson_pr"], {key, kind},
      ["GH_CONFIG_DIR","GH_TOKEN","GITHUB_TOKEN","RECURRENCE_REVIEW_PAGE"]);
    const { proposals, sync } = await import("./review-board.mjs");
    const found = (await proposals()).find(p => p.html_url === url);
    if (!found) throw Error("생성한 PR을 확인하지 못했습니다. " + url);
    console.log(url);
    if (source.reviewPageId || process.env.RECURRENCE_REVIEW_PAGE) await sync([found]);
  }
  if (extracting) {
    for (const incident of fresh) {
      const key = await draft(incident, source.notionPageId);
      console.log(incident.id + " 검토 초안 · recurrence/drafts/" + key);
      if (submitting) await submit(key,"draft");
    }
  }
  if (unmatched.length) throw Error("연결할 포스트모템 근거를 확인하세요. " + unmatched.join(", "));
  if (!source.teamManaged && !fresh.length && verified.length !== definitions.length) throw Error("기존 원문 일부가 누락됐습니다.");
  if (!source.teamManaged && extracting && !fresh.length) {
    const bundle = await generate(page, reviews.comments, verified, source.notionPageId);
    console.log(`Hook 규칙과 대안 Skill ${verified.length}쌍 · recurrence/proposals/${bundle}`);
    if (submitting) await submit(bundle,"bundle");
  }

} catch (err) {
  console.error(err.message);
  process.exitCode = 1;
}

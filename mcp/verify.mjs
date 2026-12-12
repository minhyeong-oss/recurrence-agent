import { local, source, readTool, notionTool } from "./transport.mjs";
import { matchReviews } from "./match-reviews.mjs";
import { generate } from "./extract.mjs";


try {
  const reviews = JSON.parse(await readTool([local("./github-reviews.mjs")], ["read_pr_review_comments"], {},
    ["GH_CONFIG_DIR", "GH_TOKEN", "GITHUB_TOKEN"]));
  console.log(`GitHub MCP · PR #${reviews.pullNumber} 줄 리뷰 ${reviews.comments.length}건`);
  console.log("Notion MCP · 첫 실행 시 브라우저에서 포스트모템이 있는 워크스페이스에 로그인하세요.");
  const raw = await notionTool(["notion-fetch", "fetch"], { id: source.notionPageId });
  let page = raw;
  try { page = JSON.parse(raw).text ?? raw; } catch { /* The server can also return Markdown directly. */ }
  const matched = matchReviews(page, reviews.comments);
  for (const { id, url } of matched) console.log(`${id}  ${url}`);
  console.log(`Notion 포스트모템과 GitHub 줄 리뷰 ${matched.length}/${matched.length} 일치`);
  if (process.argv.includes("--extract")) {
    const bundle = await generate(page, reviews.comments, matched, source.notionPageId);
    console.log(`Hook 규칙과 대안 Skill ${matched.length}쌍 · recurrence/proposals/${bundle}`);
    if (process.argv.includes("--propose")) {
      const { propose } = await import("./propose.mjs");
      await propose(bundle);
    }
  }
} catch (err) {
  console.error(err.message);
  process.exitCode = 1;
}

import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { classifySources } from "./drafts.mjs";
import { local, notionTool, readTool, source } from "./transport.mjs";

async function json(file) {
  return JSON.parse(await readFile(local(file), "utf8"));
}

async function evaluate() {
  const { comments } = JSON.parse(await readTool([local("./github-reviews.mjs"), "--public-read"],
    ["read_pr_review_comments"], {}, []));
  const lessons = await json("../recurrence/lessons.json");
  const draft = await json("../docs/evidence/lc-12-bedrock/draft.json");
  for (const lesson of [...lessons, { id: draft.id, path: draft.path, reviewSha256: draft.evidence.reviewSha256 }]) {
    const match = comments.find(c => c.path === lesson.path &&
      createHash("sha256").update(c.body.trim()).digest("hex") === lesson.reviewSha256);
    assert.ok(match, lesson.id + " GitHub 리뷰 원문이 배포 근거와 다릅니다.");
    if (lesson.id === draft.id) assert.equal(match.html_url, draft.evidence.review);
  }
  console.log("GitHub MCP · 공개 PR #1에서 실시간 조회 · 기존 11건과 LC-12의 리뷰 본문 일치");
  if (process.argv.includes("--live")) {
    const raw = await notionTool(["notion-fetch", "fetch"], { id: source.notionPageId });
    let page = raw;
    try { page = JSON.parse(raw).text ?? raw; } catch { /* Plain Markdown response */ }
    const {verified, fresh} = classifySources(page, comments, lessons);
    assert.equal(new Set(verified.map(v => v.id)).size, lessons.length, "Notion 원문 대조 실패");
    const lc12 = fresh.find(v => v.url === draft.evidence.review);
    assert.ok(lc12 && createHash("sha256").update(lc12.section).digest("hex") === draft.evidence.notionSha256,
      "LC-12 포스트모템 원문 대조 실패");
    console.log("Notion MCP · 로그인한 계정으로 포스트모템 원문 조회 · LC-01~12 대조 완료");
  } else {
    const config = await json("../.kiro/settings/mcp.json");
    const response = await fetch(config.mcpServers.notion.url, {
      method: "POST", signal: AbortSignal.timeout(15000),
      headers: { "Content-Type":"application/json", Accept:"application/json, text/event-stream" },
      body: JSON.stringify({jsonrpc:"2.0",id:1,method:"initialize",params:{
        protocolVersion:"2025-03-26",capabilities:{},clientInfo:{name:"recurrence-evaluator",version:"1"}}})
    });
    assert.ok(response.status === 401 && /^Bearer\b/i.test(response.headers.get("www-authenticate") || ""),
      "Notion MCP의 OAuth 응답을 확인하지 못했습니다. HTTP " + response.status);
    console.log("Notion MCP · 서버 응답 HTTP 401 (OAuth 필요) · 비공개 원문 열람 미실행");
  }
  const skill = await readFile(local("../docs/evidence/lc-12-bedrock/SKILL.md"), "utf8");
  assert.ok(draft.status === "candidate" && draft.invocation?.provider === "bedrock" &&
    draft.steps.length && draft.steps.every(step => skill.includes(step)) && skill.includes(draft.test),
    "LC-12 초안과 대안 Skill 불일치");
  console.log("Bedrock · 저장된 LC-12 생성 결과 확인 · " + draft.invocation.modelId + " · 이번 실행의 AWS 호출 0회");
  console.log("팀원 검토 및 승인: https://github.com/minhyeong-oss/recurrence-agent/pull/4/files");
}
evaluate().catch(err => { console.error("검증 중단 ·", err.message); process.exitCode = 1; });

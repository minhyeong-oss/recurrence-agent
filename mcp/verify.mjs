import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { matchReviews } from "./match-reviews.mjs";
import { generate } from "./extract.mjs";

const local = name => fileURLToPath(new URL(name, import.meta.url));
const source = JSON.parse(await readFile(local("./sources.json")));
const settings = JSON.parse(await readFile(local("../.kiro/settings/mcp.json")));
const proxy = JSON.parse(await readFile(local("./node_modules/mcp-remote/package.json"))).bin["mcp-remote"];

async function readTool(args, candidates, input, extraEnv) {
  const client = new Client({ name: "lease-source-check", version: "1.0.0" });
  const transport = new StdioClientTransport({ command: process.execPath, args, stderr: "inherit",
    env: Object.fromEntries(Object.entries(process.env).filter(([key]) =>
      ["PATH", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "SystemRoot", "SYSTEMROOT",
        "TMP", "TEMP", "TMPDIR", "XDG_CONFIG_HOME", "LANG", ...extraEnv].includes(key))) });
  try {
    await client.connect(transport, { timeout: 300000 });
    let cursor, name;
    do {
      const page = await client.listTools({ cursor });
      name = candidates.find(candidate => page.tools.some(tool => tool.name === candidate));
      cursor = page.nextCursor;
    } while (!name && cursor);
    if (!name) throw Error("MCP 도구를 찾을 수 없습니다. " + candidates.join(", "));
    const result = await client.callTool({ name, arguments: input });
    const text = result.content.filter(block => block.type === "text").map(block => block.text).join("\n");
    if (result.isError || !text) throw Error(text || "비어 있는 MCP 응답");
    return text;
  } finally {
    await client.close();
  }
}

try {
  const reviews = JSON.parse(await readTool([local("./github-reviews.mjs")], ["read_pr_review_comments"], {},
    ["GH_CONFIG_DIR", "GH_TOKEN", "GITHUB_TOKEN"]));
  console.log(`GitHub MCP · PR #${reviews.pullNumber} 줄 리뷰 ${reviews.comments.length}건`);
  console.log("Notion MCP · 첫 실행 시 브라우저에서 포스트모템이 있는 워크스페이스에 로그인하세요.");
  const raw = await readTool([local("./node_modules/mcp-remote/" + proxy), settings.mcpServers.notion.url,
    "--auth-timeout", "240"], ["notion-fetch", "fetch"], { id: source.notionPageId }, ["MCP_REMOTE_CONFIG_DIR"]);
  let page = raw;
  try { page = JSON.parse(raw).text ?? raw; } catch { /* The server can also return Markdown directly. */ }
  const matched = matchReviews(page, reviews.comments);
  for (const { id, url } of matched) console.log(`${id}  ${url}`);
  console.log(`Notion 포스트모템과 GitHub 줄 리뷰 ${matched.length}/${matched.length} 일치`);
  if (process.argv.includes("--extract")) {
    const bundle = await generate(page, reviews.comments, matched, source.notionPageId);
    console.log(`Hook 규칙과 대안 Skill ${matched.length}쌍 · recurrence/proposals/${bundle}`);
  }
} catch (err) {
  console.error(err.message);
  process.exitCode = 1;
}

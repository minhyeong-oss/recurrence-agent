import { z } from "zod";
import { propose } from "./propose.mjs";
import { execFile } from "node:child_process";
import { readFile } from "node:fs/promises";
import { promisify } from "node:util";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";

const exec = promisify(execFile);
const source = JSON.parse(await readFile(new URL("./sources.json", import.meta.url)));
const repository = source.repository;
const pullNumber = Number(process.env.RECURRENCE_SOURCE_PR ?? source.pullNumber);
if (!/^[\w.-]+\/[\w.-]+$/.test(repository) || !Number.isSafeInteger(pullNumber) || pullNumber < 1) {
  throw Error("sources.json의 저장소 또는 PR 번호를 확인하세요.");
}

async function publicComments() {
  const comments = [];
  for (let page = 1; ; page++) {
    const url = new URL(`https://api.github.com/repos/${repository}/pulls/${pullNumber}/comments`);
    url.search = new URLSearchParams({ per_page: "100", page: String(page) }).toString();
    const response = await fetch(url, { signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw Error("공개 GitHub API HTTP " + response.status);
    const rows = await response.json();
    comments.push(...rows.map(({id,body,path,line,original_line,html_url}) => ({id,body,path,line,original_line,html_url})));
    if (rows.length < 100) return comments;
  }
}

const server = new McpServer({ name: "lease-reviews", version: "1.0.0" });
server.registerTool("read_pr_review_comments", {
  description: `${repository} PR #${pullNumber}의 코드 줄별 리뷰 본문, 파일, 줄, 링크를 GitHub에서 읽습니다.`,
  annotations: { readOnlyHint: true, openWorldHint: true },
}, async () => {
  try {
    if (process.argv.includes("--public-read")) {
      const comments = await publicComments();
      return { content: [{ type: "text", text: JSON.stringify({ repository, pullNumber, comments }) }] };
    }
    const endpoint = `repos/${repository}/pulls/${pullNumber}/comments?per_page=100`;
    const { stdout } = await exec("gh", ["api", "--hostname", "github.com", "--method", "GET",
      "--paginate", endpoint, "--jq",
      ".[] | {id,body,path,line,original_line,html_url} | @json"], {
      maxBuffer: 32 * 1024 * 1024, timeout: 60000, windowsHide: true,
    });
    const comments = stdout.trim() ? stdout.trim().split(/\r?\n/).map(line => JSON.parse(line)) : [];
    return { content: [{ type: "text", text: JSON.stringify({ repository, pullNumber, comments }) }] };
  } catch (err) {
    if (process.argv.includes("--public-read")) return {isError:true, content:[{type:"text",text:err.message}]};
    const detail = err.code === "ENOENT" ? "GitHub CLI(gh)를 설치하세요." :
      `gh auth status와 ${repository} 읽기 권한을 확인하세요. ${err.stderr?.trim() || err.code || ""}`;
    return { isError: true, content: [{ type: "text", text: "GitHub 조회 실패. " + detail }] };
  }
});

server.registerTool("propose_lesson_pr", {
  description:"검토 요청 시 생성된 교훈을 GitHub PR로 제출하거나 같은 제안 PR을 재사용합니다.",
  inputSchema: {key:z.string().regex(/^[0-9a-f]{64}$/), kind:z.enum(["draft","bundle"])},
}, async ({key,kind}) => ({content:[{type:"text",text:await propose(key,kind)}]}));

await server.connect(new StdioServerTransport());

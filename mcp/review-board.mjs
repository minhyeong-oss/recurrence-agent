import { syncHistory } from "./history.mjs";
import { execFile } from "node:child_process";
import { pathToFileURL } from "node:url";
import { promisify } from "node:util";
import { setTimeout as delay } from "node:timers/promises";
import { notionTool, source } from "./transport.mjs";

const exec = promisify(execFile);
export async function gh(args) {
  const { stdout } = await exec("gh", args, { maxBuffer: 32 * 1024 * 1024, timeout: 90000 });
  return stdout.trim();
}
const endpoint = "repos/" + source.repository;

export async function proposals() {
  const pages = JSON.parse(await gh(["api", "--hostname", "github.com", "--paginate", "--slurp",
    endpoint + "/pulls?state=all&per_page=100&base=" + encodeURIComponent(source.baseBranch || "main")]));
  return pages.flat().filter(p => p.head.repo?.full_name === source.repository &&
    /^review\/(lease-lessons-|recurrence-)/.test(p.head.ref));
}

export function decision(pr, reviews) {
  if (pr.merged_at) return "병합됨";
  if (pr.state === "closed") return "종료 · 미병합";
  const last = new Map();
  for (const review of reviews) {
    if (!review.user || review.user.type === "Bot" || review.user.login === pr.user.login) continue;
    if (!["OWNER", "MEMBER", "COLLABORATOR"].includes(review.author_association)) continue;
    if (["DISMISSED", "APPROVED", "CHANGES_REQUESTED"].includes(review.state)) {
      last.set(review.user.login, review);
    }
  }
  if ([...last.values()].some(r => r.state === "CHANGES_REQUESTED")) return "수정 요청";
  if ([...last.values()].some(r => r.state === "APPROVED" && r.commit_id === pr.head.sha)) return "승인됨";
  return pr.draft ? "초안" : "검토 대기";
}

export function pageId() {
  const value = process.env.RECURRENCE_REVIEW_PAGE || source.reviewPageId;
  const id = value?.replaceAll("-", "");
  if (!/^[a-f\d]{32}$/i.test(id ?? "")) throw Error("팀 검토함의 Notion 페이지 ID를 RECURRENCE_REVIEW_PAGE에 지정하세요.");
  return id;
}

async function fetchBoard(id) {
  const raw = await notionTool(["notion-fetch", "fetch"], { id });
  let text = raw;
  try { text = JSON.parse(raw).text ?? raw; } catch { /* Some hosts return Markdown. */ }
  if (!text.includes("## GitHub 제안 현황")) throw Error("검토함에 'GitHub 제안 현황' 제목 2 블록이 필요합니다.");
  return text;
}

export async function sync(prs = null) {
  const id = pageId();
  const list = prs ?? await proposals();
  let board = await fetchBoard(id);
  for (const pr of list) {
    const pages = pr.state === "closed" ? [] : JSON.parse(await gh(["api", "--hostname", "github.com", "--paginate", "--slurp",
      endpoint + "/pulls/" + pr.number + "/reviews?per_page=100"]));
    const status = decision(pr, pages.flat());
    const label = "[" + source.repository + " PR " + pr.number + "](" + pr.html_url + ")";
    const line = label + " · " + status;
    const matches = board.split("\n").filter(l => l.startsWith(label + " · "));
    if (matches.length > 1) throw Error("같은 PR 행이 여러 개 있습니다. " + pr.html_url);
    if (matches[0] !== line) {
      const change = matches.length
        ? { command: "update_content", content_updates: [{ old_str: matches[0], new_str: line }] }
        : { command: "insert_content", position: { type: "after_content", anchor: "## GitHub 제안 현황" }, content: line };
      await notionTool(["notion-update-page"], { page_id: id, ...change });
      board = await fetchBoard(id);
      if (!board.split("\n").includes(line)) throw Error("Notion에서 갱신한 행을 확인할 수 없습니다. " + pr.html_url);
    }
    console.log("PR " + pr.number + " · " + status);
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const watch = process.argv.includes("--watch");
  do {
    try { await sync(); await syncHistory(); }
    catch (err) {
      console.error(err.message);
      if (!watch) { process.exitCode = 1; break; }
    }
    if (watch) await delay(60000);
  } while (watch);
}

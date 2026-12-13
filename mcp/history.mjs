import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { pathToFileURL } from "node:url";
import { local, notionTool, source } from "./transport.mjs";

const exec = promisify(execFile);
async function queue(operation, ids = []) {
  return (await exec(process.env.RECURRENCE_PYTHON || "python3",
    [local("../recurrence/history.py"), operation, ...ids])).stdout;
}

export async function syncHistory() {
  if (!source.historyPageId && !process.env.RECURRENCE_HISTORY_PAGE) return;
  const rows = JSON.parse(await queue("claim"));
  if (!rows.length) return;
  const ids = rows.map(row => row.id);
  try {
    const id = process.env.RECURRENCE_HISTORY_PAGE || source.historyPageId;
    const fetch = () => notionTool(["notion-fetch", "fetch"], { id });
    const before = await fetch();
    const missing = rows.filter(row => !before.includes(row.id + " ·"));
    const labels = {"block-write":"파일 쓰기 차단","block-shell":"명령 차단","block-commit":"커밋 차단","probe-passed":"대안 시험 통과",
      "probe-failed":"대안 시험 실패","probe-unknown":"대안 결과 확인 필요"};
    if (missing.length) {
      const content = missing.map(r => r.id + " · " + r.at + " · 세션 " + r.session + " · " + r.rule + " · " +
        labels[r.kind] + (r.cause ? " · 차단 번호 " + r.cause : "")).join("\n\n");
      await notionTool(["notion-update-page"], {page_id:id, command:"insert_content",
        position:{type:"after_content",anchor:"## 세션 기록"}, content});
      const after = await fetch();
      if (!ids.every(key => after.includes(key + " ·"))) throw Error("팀 이력 게시 확인 실패");
    }
    await queue("ack", ids);
    console.log("Notion 세션 기록 " + rows.length + "건 동기화");
  } catch (err) {
    await queue("release", ids);
    throw err;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await syncHistory();
}

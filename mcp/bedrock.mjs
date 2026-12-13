import { spawnSync } from "node:child_process";

import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";

export function bedrockSettings(env = process.env) {
  const provider = env.RECURRENCE_EXTRACT_PROVIDER || "claude";
  if (provider === "claude") return null;
  if (provider !== "bedrock") throw Error("알 수 없는 교훈 추출 제공자: " + provider);
  const modelId = env.RECURRENCE_BEDROCK_MODEL;
  const region = env.AWS_REGION || env.AWS_DEFAULT_REGION;
  if (!modelId || !region) throw Error("RECURRENCE_BEDROCK_MODEL과 AWS_REGION을 지정하세요.");
  return { modelId, region };
}

export function converse(source, systemPrompt, schema, settings, run = spawnSync) {
  const tool = "extract_lesson";
  const request = {
    modelId: settings.modelId,
    system: [{ text: systemPrompt }],
    messages: [{ role: "user", content: [{ text: JSON.stringify({
      postmortem: source.section, review: source.review
    }) }] }],
    toolConfig: {
      tools: [{ toolSpec: { name: tool, description: "근거를 인용한 재발 방지 규칙 초안", inputSchema: { json: schema } } }],
      toolChoice: { tool: { name: tool } }
    },
    inferenceConfig: { maxTokens: 1600, temperature: 0 }
  };
  const dir = mkdtempSync(path.join(os.tmpdir(), "recurrence-bedrock-"));
  let response;
  try {
    const payload = path.join(dir, "request.json");
    writeFileSync(payload, JSON.stringify(request), { mode: 0o600 });
    response = run("aws", ["bedrock-runtime", "converse", "--region", settings.region,
      "--cli-input-json", "file://" + payload, "--output", "json", "--no-cli-pager"], {
      encoding: "utf8", timeout: 150000, maxBuffer: 2 * 1024 * 1024
    });
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
  if (response.error) throw response.error;
  if (response.status !== 0) throw Error("Bedrock Converse 실패: " + (response.stderr || "").trim().slice(0, 650));
  const result = JSON.parse(response.stdout);
  const calls = result.output?.message?.content?.filter(block => block.toolUse) || [];
  if (result.stopReason !== "tool_use" || calls.length !== 1 || calls[0].toolUse.name !== tool || !calls[0].toolUse.input) {
    throw Error("Bedrock이 완전한 교훈 초안을 반환하지 않았습니다: " + result.stopReason);
  }
  return {
    data: calls[0].toolUse.input,
    invocation: { provider: "bedrock", ...settings, at: new Date().toISOString(),
      stopReason: result.stopReason, inputTokens: result.usage?.inputTokens, outputTokens: result.usage?.outputTokens }
  };
}

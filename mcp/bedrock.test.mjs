import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { bedrockSettings, converse } from "./bedrock.mjs";

const settings = {modelId:"model-for-test", region:"ap-northeast-2"};
const source = {section:"사고 기록", review:"새 줄 리뷰", url:"미전송 메타데이터"};
const schema = {type:"object"};

test("Bedrock 설정은 명시적으로 선택하고 리전과 모델이 필요하다", () => {
  assert.equal(bedrockSettings({}), null);
  assert.throws(() => bedrockSettings({RECURRENCE_EXTRACT_PROVIDER:"bedrock"}), /AWS_REGION/);
  assert.throws(() => bedrockSettings({RECURRENCE_EXTRACT_PROVIDER:"typo"}), /제공자/);
});
test("Converse는 두 원문으로 구조화된 단일 초안을 요청하고 호출 정보를 보존한다", () => {
  let file;
  const result = converse(source, "system", schema, settings, (command,args) => {
    assert.equal(command,"aws");
    assert.deepEqual(args.slice(0,4),["bedrock-runtime","converse","--region",settings.region]);
    file = args[args.indexOf("--cli-input-json")+1].slice("file://".length);
    const req = JSON.parse(readFileSync(file,"utf8"));
    assert.deepEqual(JSON.parse(req.messages[0].content[0].text), {postmortem:source.section,review:source.review});
    assert.equal(req.modelId,settings.modelId);
    assert.equal(req.toolConfig.toolChoice.tool.name,"extract_lesson");
    return {status:0,stdout:JSON.stringify({stopReason:"tool_use",usage:{inputTokens:40,outputTokens:22},
      output:{message:{content:[{toolUse:{name:"extract_lesson",input:{status:"candidate"}}}]}}})};
  });
  assert.equal(existsSync(file),false);
  assert.equal(result.invocation.outputTokens,22);
  assert.equal(result.data.status,"candidate");
});
test("인증 오류나 잘린 응답에서 성공 결과를 만들지 않는다", () => {
  assert.throws(()=>converse(source,"system",schema,settings,()=>({status:1,stderr:"AccessDeniedException"})),/AccessDeniedException/);
  assert.throws(()=>converse(source,"system",schema,settings,()=>({status:0,stdout:'{"stopReason":"max_tokens"}'})),/max_tokens/);
});

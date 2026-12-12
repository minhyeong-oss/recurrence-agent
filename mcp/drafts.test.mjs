import assert from "node:assert/strict";
import {mkdtemp,readFile,rm} from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {classifySources,draft} from "./drafts.mjs";

test("번호가 없는 두 원문에서 초안을 만들고 동일 입력을 재사용한다", async () => {
  const review={id:55,path:"app/example.py",html_url:"https://github.com/example/team/pull/2#discussion_r55",body:"빈 행을 집계하니 한 건이 더 표시됐다."};
  const {fresh,verified}=classifySources("빈 행까지 합산해 집계 오류가 발생했다.",[review],[]);
  assert.equal(verified.length,0);
  assert.equal(fresh[0].id,"PR-55");
  const root=await mkdtemp(path.join(os.tmpdir(),"lesson-test-"));
  let calls=0;
  const model=async()=>{calls++;return {status:"candidate",block:"빈 행을 합산",allow:"유효한 행 집계",steps:["빈 행을 제외한다."],
    test:"빈 행과 값 0을 구분한다.",notionQuote:"빈 행까지 합산",reviewQuote:"빈 행을 집계"};};
  try {
    const key=await draft(fresh[0],"page",{root,model});
    assert.equal(await draft(fresh[0],"page",{root,model}),key);
    assert.equal(calls,1);
    assert.match(await readFile(path.join(root,key,"SKILL.md"),"utf8"),/빈 행을 제외/);
    await assert.rejects(draft({...fresh[0],review:"근거가 완전히 달라짐"},"page",{root,model}),/인용/);
  } finally {await rm(root,{recursive:true,force:true});}
});

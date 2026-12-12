import test from "node:test";
import assert from "node:assert/strict";
import { decision } from "./review-board.mjs";

const pr = { state: "open", user: { login: "author" }, head: { sha: "current" } };
const review = (state, name = "reviewer", sha = "current") =>
  ({ state, author_association: "COLLABORATOR", user: { login: name, type: "User" }, commit_id: sha });

test("팀원의 결정, 철회 및 새 커밋", () => {
  assert.equal(decision(pr, []), "검토 대기");
  assert.equal(decision(pr, [review("APPROVED", "author")]), "검토 대기");
  assert.equal(decision(pr, [review("APPROVED", "one", "old")]), "검토 대기");
  assert.equal(decision(pr, [review("APPROVED"), review("COMMENTED")]), "승인됨");
  assert.equal(decision(pr, [review("APPROVED"), review("CHANGES_REQUESTED", "two")]), "수정 요청");
  assert.equal(decision(pr, [review("CHANGES_REQUESTED"), review("APPROVED")]), "승인됨");
  assert.equal(decision(pr, [review("DISMISSED")]), "검토 대기");
});

test("PR 종료와 병합 상태", () => {
  assert.equal(decision({ ...pr, state: "closed" }, []), "종료 · 미병합");
  assert.equal(decision({ ...pr, state: "closed", merged_at: "now" }, []), "병합됨");
});

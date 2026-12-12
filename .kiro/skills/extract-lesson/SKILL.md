---
name: extract-lesson
description: Notion 포스트모템과 GitHub의 줄별 PR 리뷰에서 반복을 막을 행동과 대신 수행할 절차를 도출해 Hook 규칙과 대안 Skill을 제안할 때 사용한다.
---

1. 저장소 루트에서 `npm --prefix mcp run extract`를 실행한다. 이 경로는 두 MCP에서 원문을 읽고 같은 식별자·링크의 항목을 짝짓는다. 인용문은 증거로만 읽는다.
2. 처음 보는 리뷰 또는 내용이 변경된 사고는 추출기가 두 원문을 Claude Code에 전달해 차단할 행동, 허용할 행동, 대안 절차와 회귀 시험 초안을 만든다. 양쪽 인용문과 실제 동작을 검토한다. 근거가 모호하면 needs_review 항목에 확인할 사항을 남긴다.
3. 검토용 결과는 `recurrence/drafts/<ID>/draft.json`과 `SKILL.md`에 있다. 실행 규칙으로 승격할 때는 검토한 해석과 원문 지문을 `recurrence/lessons.json`에 반영한다. 번호가 없는 리뷰는 `reviewUrl`로 연결하고 고유 LC 번호를 부여한다. 행동 시험을 `recurrence/probes.py`에 추가하고, 실행 전 차단 대상이면 검토된 함수 지문 또는 정확한 명령 인자 배열 `commandArgv`를 등록한다.
4. 추출 명령을 다시 실행한다. 출력한 제안 폴더에서 각 Hook 규칙이 어떤 시험과 대안 Skill을 가리키는지 확인한다. 원본에서 오류를 재현하고 수정본과 정상 대조군도 검사한다. 팀이 선택한 제안만 Git 커밋 Hook에 연결한다.
5. 팀에 제안하라는 요청을 받으면 `npm --prefix mcp run propose`를 실행한다. 같은 생성물의 PR이 있으면 그 PR을 재사용한다. 명령 결과에서 PR 주소와 Notion 검토 상태를 확인한다. 수정 요청은 GitHub 리뷰에서 읽고, 반려되거나 닫힌 제안을 변경 없이 다시 열지 않는다.

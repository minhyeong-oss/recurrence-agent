---
name: resolve-lc-10
description: "LC-10 · 동시 처리 시 뒤의 저장이 앞선 이력을 덮을 수 있음에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 동시 처리 시 뒤의 저장이 앞선 이력을 덮을 수 있음

1. 저장 시 버전을 비교하거나 상태 읽기와 전이를 하나의 트랜잭션으로 묶는다.
2. 두 담당자가 동시에 승인과 이관을 요청할 때 하나만 반영되는지, 성공한 처리 이력이 남는지 확인한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-10`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  직렬로 허용된 전이를 수행하면 각 담당자의 이력이 보존된다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245066)

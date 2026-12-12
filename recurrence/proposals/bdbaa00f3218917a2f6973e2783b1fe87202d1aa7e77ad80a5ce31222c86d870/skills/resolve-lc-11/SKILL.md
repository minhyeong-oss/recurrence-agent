---
name: resolve-lc-11
description: "LC-11 · 양쪽 금액이 비었는데 광고에서만 누락된 것으로 표시에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 양쪽 금액이 비었는데 광고에서만 누락된 것으로 표시

1. 금액이 None인 서류의 이름을 각각 수집해 누락 내역을 만든다.
2. 양쪽 누락, 광고만 누락, 계약서만 누락, 0원 일치 사례를 각각 확인한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-11`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  한쪽 누락은 해당 서류만 표시하고 양쪽의 0원은 동일한 금액으로 비교한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898394909)

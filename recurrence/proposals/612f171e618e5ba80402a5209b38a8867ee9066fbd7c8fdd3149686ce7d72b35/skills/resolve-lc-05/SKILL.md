---
name: resolve-lc-05
description: "LC-05 · 계약 기간 계산에서 일자가 사라짐에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 계약 기간 계산에서 일자가 사라짐

1. 서비스의 최소 기간과 윤년 기념일 처리 기준을 먼저 확인한다.
2. 종료일을 기준일과 비교하고 기준일 한 달 전·하루 전·당일 및 윤년 사례를 점검한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-05`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  일자까지 계산해 기준 기간에 도달한 계약은 기간 검사를 통과한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245060)

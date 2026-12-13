---
name: resolve-lc-03
description: "LC-03 · 영업정지를 영업 중으로 분류에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 영업정지를 영업 중으로 분류

1. 조회처의 전체 상태값이나 상태 코드를 명시적으로 구분한다.
2. 영업중·영업정지·알 수 없는 상태 각각의 판정을 확인한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-03`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  등록 상호가 일치하고 조회 상태가 영업중이면 정상 판정한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245057)

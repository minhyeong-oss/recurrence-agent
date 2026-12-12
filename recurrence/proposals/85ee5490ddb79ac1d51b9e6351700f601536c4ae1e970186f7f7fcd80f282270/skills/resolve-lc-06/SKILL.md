---
name: resolve-lc-06
description: "LC-06 · 판정에 쓴 비율과 화면 표시가 다름에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 판정에 쓴 비율과 화면 표시가 다름

1. 비율 원값으로 판정하고 임계값 양쪽이 구별되는 표시 정밀도를 정한다.
2. 양쪽 입력의 판정과 요약의 수치를 함께 대조한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-06`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  79.6%와 80.0%가 화면에서 구별되고 각각 참고와 확인 필요로 판정된다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245061)

---
name: resolve-lc-12
description: "LC-12 · 공백뿐인 건축물대장 주용도를 비주거용으로 단정에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 공백뿐인 건축물대장 주용도를 비주거용으로 단정

1. 주용도에서 앞뒤 공백을 제거한 뒤 내용이 없으면 확인 불가와 누락 항목을 반환한다.
2. 누락, 빈 문자열, 공백과 탭, 아파트, 근린생활시설의 상태와 누락 안내를 대조한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-12`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  공백뿐인 주용도는 확인 불가로 안내하고 아파트와 근린생활시설의 기존 판정은 유지한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4902510843)

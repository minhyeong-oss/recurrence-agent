---
name: resolve-lc-04
description: "LC-04 · 조회 상호가 비었는데 상호 일치로 표시에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 조회 상호가 비었는데 상호 일치로 표시

1. 등록번호 조회 성공과 상호 비교 성공을 각각 기록한다.
2. 어느 한쪽 상호가 없으면 누락 필드를 표시하고 상호 일치 문구를 보류한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-04`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  양쪽에 실제 상호가 있고 정규화한 이름이 같을 때 일치로 표시한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245058)

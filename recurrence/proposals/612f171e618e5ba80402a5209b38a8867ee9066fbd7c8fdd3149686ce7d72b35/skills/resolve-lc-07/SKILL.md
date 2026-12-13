---
name: resolve-lc-07
description: "LC-07 · 공백 이름을 유효한 임대인·소유자로 비교에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 공백 이름을 유효한 임대인·소유자로 비교

1. 이름에서 공백을 제거한 뒤 양쪽 목록의 이름이 유효한지 검사한다.
2. 한쪽 또는 양쪽에 이름이 없으면 누락 자료를 표시한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-07`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  양쪽의 실명이 같으면 공백 정규화 후 비교한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245062)

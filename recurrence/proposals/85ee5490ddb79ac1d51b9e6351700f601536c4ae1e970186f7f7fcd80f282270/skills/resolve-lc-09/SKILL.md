---
name: resolve-lc-09
description: "LC-09 · 임베딩 행 수와 문서 수의 불일치에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 임베딩 행 수와 문서 수의 불일치

1. 문서 ID 목록, 행 수, 임베딩 차원을 함께 비교한다.
2. 행이 하나 더 있거나 부족하면 벡터 색인을 제외하고 키워드 검색용 색인을 유지한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-09`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  문서 ID 순서 및 행·열 크기가 모두 일치하면 벡터 색인을 사용한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245065)

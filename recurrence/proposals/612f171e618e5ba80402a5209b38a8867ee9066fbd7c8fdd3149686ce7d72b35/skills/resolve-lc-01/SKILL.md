---
name: resolve-lc-01
description: "LC-01 · 서로 다른 도로명의 접미사 일치에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 서로 다른 도로명의 접미사 일치

1. 시·도 이름의 정식·축약 표기만 정규화한다.
2. 도로명과 건물번호를 각각 비교하고 `가상새빛로 12`와 `새빛로 12`를 불일치로 확인한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-01`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  같은 도로명·건물번호에서 시·도 표기만 생략한 경우 일치를 허용한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245051)

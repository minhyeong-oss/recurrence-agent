---
name: resolve-lc-02
description: "LC-02 · 비교하지 못한 주소까지 일치로 표시에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 비교하지 못한 주소까지 일치로 표시

1. 각 서류 쌍의 기본 주소 비교 결과와 호수 비교 결과를 별도로 기록한다.
2. 도로명과 지번을 대조할 수 없는 쌍이 있으면 전체 일치 요약을 보류하고 어떤 자료가 필요한지 표시한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-02`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  동일 종류의 기본 주소와 호수가 모두 같으면 일치로 표시한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245055)

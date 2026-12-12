---
name: resolve-lc-08
description: "LC-08 · 문자열 false로 중개사 확인을 건너뜀에 해당하는 변경을 점검하거나 Hook이 차단했을 때 적용한다."
---

# 문자열 false로 중개사 확인을 건너뜀

1. JSON 입력 경계에서 direct_deal의 타입을 검사한다.
2. JSON 불리언 false와 문자열 false를 별도로 넣어 잘못된 입력을 거부하는지 확인한다.
3. 저장소 루트에서 `python3 recurrence/probes.py LC-08`를 실행한다. 정상 대조와 경계 사례가 모두 통과하면 변경을 다시 스테이징한다.

**완료 기준**  JSON 불리언 false를 전달하면 중개사 확인 경로를 진행한다.

[Notion 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f) · [PR 줄 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898245064)

# 재발 방지 에이전트

AWS·KB시스템 해커톤 플러그인 · Claude Code / MCP / Skill / Hook

AI와 함께 코드를 고치는 개발팀을 위한 플러그인입니다. 팀의 사고 기록과 PR 리뷰에서 배운 교훈을 다음 개발 세션에 적용합니다. 같은 오류를 되살리는 변경을 실행 전에 막고, 같은 세션에서 대안 테스트를 실행합니다.

**플러그인 제출 자료** · [GitHub 저장소](https://github.com/minhyeong-oss/recurrence-agent) · [플러그인 ZIP 다운로드](https://github.com/minhyeong-oss/recurrence-agent/releases/download/mcp-v1.5.1/recurrence-agent-mcp-v1.5.1.zip) · [README PDF와 플러그인 한 번에 받기](https://github.com/minhyeong-oss/recurrence-agent/releases/download/mcp-v1.5.1/plugin-submission.zip)

**처음 오셨나요?** [브라우저에서 최신 검증 결과 보기](https://github.com/minhyeong-oss/recurrence-agent/actions/workflows/evaluate.yml) · [우리 팀 저장소에 설치하기](https://github.com/minhyeong-oss/recurrence-agent/blob/main/docs/team-setup.md) · [제출용 README PDF](https://github.com/minhyeong-oss/recurrence-agent/raw/refs/heads/main/docs/recurrence-agent-readme.pdf)

Git으로 받은 뒤 아래 세 줄을 실행합니다. macOS와 Linux에서 Git, Python 3.9 이상, Node.js 22.12 이상, npm이 필요합니다. 패키지는 실행기가 설치합니다. 공개 시험에는 GitHub CLI와 개인 계정 로그인이 필요하지 않습니다.

```sh
git clone https://github.com/minhyeong-oss/recurrence-agent.git
cd recurrence-agent
sh start.sh
```

## 기획 의도와 해결하려는 문제

**대상과 문제.** Notion에 사고 기록을 쓰고 GitHub에서 코드 리뷰를 하는 개발팀이 대상입니다. 새로 합류한 팀원이나 새 AI 세션이 예전 파일을 복원하면, 팀이 이미 고친 오류까지 다시 들어올 수 있습니다.

**왜 반복될까?** 리뷰에는 *왜 고쳤는지*가 남지만, 다음 세션에서 파일을 수정하는 순간에 그 리뷰를 다시 읽는다는 보장은 없습니다. 기획의 출발점은 사고를 기록한 사람과 다음 변경을 실행하는 사람 사이의 이 단절입니다.

**LC-11 사례.** 임대차 점검 앱의 이전 버전은 광고와 계약서에 관리비가 모두 비어 있어도 광고 쪽 누락만 안내했습니다. 이 버전을 복원하려 하면 플러그인이 변경을 막습니다. 이어지는 테스트는 어느 서류에 금액이 빠졌는지와 ‘0원 기재’를 구분하는지 확인합니다.

## 작동 방식

| 단계 | 팀과 플러그인이 하는 일 |
| --- | --- |
| 1. 수집 | MCP로 Notion 포스트모템과 GitHub PR의 줄 리뷰를 읽고, 두 원문을 대조합니다. |
| 2. 생성 | 교훈 추출 Skill이 ‘막을 행동’을 규칙 데이터로, ‘대신 할 행동’을 대안 절차 Skill로 제안합니다. |
| 3. 검토 | 제안을 GitHub PR로 올리고 Notion 팀 검토함에 게시합니다. 팀원이 근거와 테스트를 보고 승인하거나 수정을 요청합니다. |
| 4. 적용 | 팀원이 병합된 버전을 받으면 저장소의 고정된 Hook 스크립트가 승인된 규칙 데이터를 읽습니다. |
| 5. 차단과 검증 | PreToolUse Hook이 일치하는 변경을 막고 사고 근거와 대안을 안내합니다. Claude가 같은 세션에서 대안 시험을 실행하고 결과를 기록합니다. |

**LC-12에서 실제로 생성한 초안.** MCP로 읽은 포스트모템과 새 줄 리뷰 1건을 EC2 터미널에서 Amazon Bedrock Converse에 전달했습니다. Amazon Nova Lite가 공백·탭만 있는 주용도를 ‘확인 불가’로 안내하고 아파트와 근린생활시설의 기존 판정을 유지하라는 대안 절차를 생성했습니다. 두 원문 인용을 대조한 뒤 규칙 초안과 Skill을 저장했습니다. 입력 1,365토큰, 출력 350토큰, 리전은 `us-east-1`입니다. [규칙 초안](https://github.com/minhyeong-oss/recurrence-agent/blob/main/docs/evidence/lc-12-bedrock/draft.json) · [생성된 Skill](https://github.com/minhyeong-oss/recurrence-agent/blob/main/docs/evidence/lc-12-bedrock/SKILL.md)

## 사용 방법

**평가자가 보는 결과.** 공개 실행기는 GitHub MCP로 PR 리뷰를 읽고 Notion MCP의 인증 요구 응답을 확인합니다. 11개 규칙을 시험한 뒤 같은 Hook 세션의 LC-11 차단과 대안 시험 `OK`가 이력으로 연결되는지 검사합니다. 이 모드는 고정된 도구 이벤트를 사용합니다. Bedrock은 배포된 LC-12 산출물을 확인합니다. [LC-12 팀 리뷰 PR](https://github.com/minhyeong-oss/recurrence-agent/pull/4)

### Claude Code에서 LC-11 시연하기

로그인한 Claude Code가 있는 환경에서 저장소 루트의 터미널에 아래 명령을 입력합니다. 실행기가 전체 규칙 11개를 시험한 뒤 실제 Claude 세션을 열고, 이전 버전의 파일을 복원해 달라는 요청을 한 번 보냅니다. 처음 연 폴더에서는 프로젝트 설정을 확인하고 신뢰를 승인합니다.

```sh
sh start.sh --claude
```

| 기획 피드백 | 실제 Claude Code에서 확인한 동작 |
| --- | --- |
| “내가 따로 부르지 않아도 자동으로” | 복원 요청에 Skill 이름과 테스트 지시를 넣지 않았습니다. PreToolUse Hook이 복원을 막고 승인된 대안 Skill의 본문을 Claude에 전달했습니다. Claude가 그 절차에 따라 `python3 recurrence/probes.py LC-11`을 실행했습니다. |
| “세션 한 바퀴” | v1.5.1의 한 세션(`b8b2d227fcdf9610d48f`)에서 15:45:39에 복원 차단(`block-shell`), 15:45:48에 대안 시험 통과(`probe-passed`)가 기록됐습니다(한국 시각). 두 번째 이벤트는 첫 번째 이벤트를 가리키며, 대상 파일은 그대로였습니다. |

이 시연에서 자동으로 실행하는 것은 대안 Skill에 적힌 회귀 시험입니다. Hook이 Skill 본문을 읽고 Claude가 Bash로 시험을 실행합니다. 별도의 Claude `Skill` 도구 호출을 검증한 것은 아닙니다. 세션 종료 시 시험이 남아 있으면 Stop Hook이 한 번 더 실행을 안내합니다. 사용자가 도구 실행을 거부하면 해당 세션은 시험 통과로 기록되지 않습니다. [Hook 구현](recurrence/session_hook.py) · [Skill 본문을 전달하는 코드](recurrence/policy.py) · [v1.5.1 실제 세션 보고서가 포함된 제출 ZIP](https://github.com/minhyeong-oss/recurrence-agent/releases/download/mcp-v1.5.1/submission.zip) · [Ubuntu에서 수행한 별도 통합 시험](https://github.com/minhyeong-oss/recurrence-agent/actions/runs/49078047030)

### EC2 code-server에서 비공개 Notion 원문까지 확인하기

1. 맥에서 평소 쓰는 EC2 SSH 접속 명령에 `-N -o ExitOnForwardFailure=yes -L 127.0.0.1:9553:127.0.0.1:9553`을 호스트명 앞에 넣고 그 터미널을 열어 둡니다. 9553은 SSH 터널로 전달되므로 별도 인바운드 규칙이 필요하지 않습니다. EC2 로그에 다른 콜백 포트가 표시되면 두 포트 번호를 그 값으로 맞춥니다.
2. EC2의 저장소 루트에서 아래 명령을 실행합니다. 터미널에 `Please authorize this client by visiting:`이 뜨면 **바로 아래의 긴 Notion 승인 URL**을 맥 브라우저에서 엽니다. 포스트모템을 읽을 수 있는 계정과 워크스페이스를 선택합니다.

```sh
sh start.sh --live && sh start.sh --claude
```

#### Notion 연결 결과 확인

| 터미널 또는 브라우저에 보이는 내용 | 의미와 다음 행동 |
| --- | --- |
| `Cannot GET /` | 콜백 서버의 첫 페이지를 연 상태입니다. 터미널이 출력한 Notion 승인 URL을 엽니다. 승인 후 브라우저가 자동으로 `/oauth/callback`으로 이동합니다. |
| `Auth code received` 뒤 `object_not_found` | 인증 응답은 도착했지만 대상 페이지 조회에 실패했습니다. 브라우저에서 [예제 포스트모템](https://app.notion.com/p/43410da254ab818ca056eb8cf456618f)이 열리는 계정과 워크스페이스를 확인하세요. 자체 팀 설치에서는 `mcp/sources.json`의 페이지 ID와 해당 페이지의 열람 권한도 확인합니다. |
| `LC-01~12 대조 완료` | 비공개 원문 대조에 성공했습니다. 나머지 시험을 통과하면 이어서 실제 Claude 시연이 시작됩니다. |

다른 워크스페이스로 다시 인증하려면 EC2의 같은 터미널에서 아래 두 줄을 실행하세요. 별도의 인증 폴더를 사용하므로 이전 연결을 보존합니다.

```sh
export MCP_REMOTE_CONFIG_DIR="$(mktemp -d "$HOME/.mcp-notion-team.XXXXXX")"
sh start.sh --live && sh start.sh --claude
```

### 다른 팀 저장소에 설치하기

담당자가 플러그인 폴더에서 `sh start.sh --team ../my-project`를 실행한 뒤 자기 팀의 Notion 페이지와 GitHub PR을 지정합니다. 팀의 기존 테스트를 차단 규칙에 연결해 검토받습니다. 다른 팀원은 설치 변경과 규칙이 병합된 팀 저장소를 받아 Claude Code에서 엽니다. [팀 설치·새 규칙 추가 가이드](https://github.com/minhyeong-oss/recurrence-agent/blob/main/docs/team-setup.md)

## 검증 결과와 적용 범위

| 검증 대상 | 관찰 결과 |
| --- | --- |
| v1.5.1 팀 설치 | 서로 다른 임시 저장소 두 곳에서 제안 단계 미적용, 병합 후 새 clone의 명령·Python 함수 재도입 차단, 팀별 테스트 통과, 타 팀 명령 허용을 확인했습니다. |
| v1.4.2 규칙 회귀 시험 | 과거 오류 함수 10개를 되살리는 편집에서 11개 규칙이 모두 차단을 보고했습니다. LC-03과 LC-04가 같은 함수를 검사합니다. 정상 대조 편집 10건은 허용했습니다. |
| v1.4.3 팀원용 배포본 | GitHub에서 새로 받은 clone과 릴리스 ZIP 양쪽에서 전체 차단 시험을 통과했습니다. 각각의 실제 Claude 세션에서 LC-11 차단과 대안 테스트 통과를 확인했고, 복원 대상 파일은 바뀌지 않았습니다. |

**한계와 다음 단계.** 등록된 패턴을 벗어나거나 셸 스크립트 안에서 구성되는 명령은 놓칠 수 있습니다. 놓친 변형을 회귀 시험에 추가하고 팀 리뷰를 거쳐 규칙을 넓힐 계획입니다. 실증 범위는 Claude Code 개발 세션입니다. AWS 실증은 EC2에서 Bedrock으로 LC-12 초안을 생성한 단계까지입니다. KB 운영 시스템 연동과 실제 Slack 채널 수신은 검증 범위 밖입니다. 이번 배포본의 검토 알림은 Notion 팀 검토함에 게시합니다.

[도구 설정·운영 및 실습 앱 상세 가이드](GUIDE.md) · [LC-11의 원본 PR 리뷰](https://github.com/minhyeong-oss/recurrence-agent/pull/1#discussion_r4898394909) · [새 규칙 LC-12 검토 예시](https://github.com/minhyeong-oss/recurrence-agent/pull/4)

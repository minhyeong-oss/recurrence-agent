# 팀 저장소에 재발 방지 규칙 적용하기

팀마다 GitHub 저장소, Notion 포스트모템, 기본 브랜치와 회귀 시험을 따로 관리합니다. 처음 한 명이 엔진을 설치하고 PR로 병합하면, 팀원은 그 저장소를 clone하거나 pull해 같은 규칙을 받습니다. 설치 대상에는 해커톤 예제와 기존 11개 규칙이 들어가지 않습니다.

## 1. 저장소 담당자가 한 번 설치

팀 저장소와 플러그인 저장소를 이웃 폴더에 clone합니다. 다음 명령은 플러그인 폴더에서 실행합니다. 마지막 인자는 이미 받은 팀 저장소의 경로입니다.

```sh
sh start.sh --team ../my-project
```

터미널에 팀의 Notion 포스트모템 주소와 GitHub PR 주소를 붙여넣습니다. 설치기는 팀 저장소의 origin과 기본 브랜치를 읽어 `mcp/sources.json`에 기록합니다. 원격 기본 브랜치를 확인할 수 없다면 `--base 브랜치명`을 덧붙입니다. 기존 Claude 설정과 Hook 항목을 보존합니다. `mcp/` 또는 `recurrence/`를 이미 다른 용도로 쓰는 저장소에서는 충돌 경로를 알려주고 멈춥니다.

팀 저장소에서 설치 파일을 검토하고 팀의 일반적인 PR 절차로 병합합니다. 팀원은 **팀 저장소**를 받고 루트에서 Claude Code를 열어 프로젝트를 신뢰합니다. 병합된 규칙을 읽어 차단하는 데 Notion·AWS 로그인은 필요하지 않습니다. 설정에는 페이지·저장소 식별자만 저장하며, 팀원의 토큰은 각자의 인증 도구가 보관합니다.

## 2. 새 사고에서 근거가 있는 초안 만들기

Notion 포스트모템의 해당 제목 아래에 GitHub 줄 리뷰의 고유 링크를 넣습니다. 팀 저장소에서 다음을 실행합니다. 실시간 수집에는 Node.js 22.12 이상, 팀 PR을 읽을 수 있는 GitHub CLI 로그인과 Notion 페이지 접근 권한이 필요합니다.

```sh
npm --prefix mcp ci
npm --prefix mcp run verify
npm --prefix mcp run extract
```

추출 기본 제공자는 Claude Code입니다. 모델을 바꾸려면 `RECURRENCE_EXTRACT_MODEL`을 지정합니다. Bedrock 사용 시 `AWS_REGION`, `RECURRENCE_EXTRACT_PROVIDER=bedrock`, `RECURRENCE_BEDROCK_MODEL`과 팀 AWS 인증을 설정합니다. 이후 다른 PR을 읽을 때는 예를 들어 `RECURRENCE_SOURCE_PR=27 npm --prefix mcp run extract`로 지정합니다. 원문 링크나 공통 교훈 ID로 해당 단락을 대응시킬 수 있어야 합니다. 후보는 `recurrence/drafts/<키>/`의 JSON과 Skill로 저장합니다. 쓰기 권한이 있는 담당자는 `npm --prefix mcp run propose`로 초안 검토 PR을 열 수 있습니다.

## 3. 팀 시험을 연결하고 승인받기

아래는 예시입니다. 팀 저장소에 실제로 있는 초안 경로, 차단 명령과 테스트로 바꾸세요. 새 작업 브랜치에서 실행합니다.

```sh
python3 recurrence/team.py prepare --draft recurrence/drafts/<키>/draft.json \
  --id LC-01 --block-command 'npm run publish-old-schema' --test 'npm run test:schema'
```

Python 함수의 과거 구현을 다시 쓰는 변경을 차단하려면 `--block-command` 대신 `--symbol 함수명 --bad-revision 과거커밋해시`를 씁니다. 고정된 Hook이 함수 구문 트리를 비교합니다. 대안 시험은 팀원이 지정한 프로그램과 인자 배열로 실행합니다. 모델이 만든 셸 코드를 실행하지 않습니다.

생성된 `recurrence/` 변경을 팀 PR에 올립니다. 팀원이 근거·조건·시험을 검토하고 기본 브랜치에 병합합니다. 팀원이 최신 기본 브랜치를 받으면 같은 실수 시도에 PreToolUse가 차단 근거와 Skill을 제공하고, Stop Hook이 같은 요청 안에서 대안 시험을 안내합니다. 권한 요청·거부와 모델의 실행 환경은 각 사용자 세션에 따릅니다.

## 검토함과 이력

설치할 때 `--board 페이지ID --history 페이지ID`를 선택할 수 있습니다. 검토함에는 'GitHub 제안 현황', 이력 페이지에는 '세션 기록' 제목 2 블록을 준비합니다. 쓰기 권한이 있는 계정만 팀 Notion에 게시합니다. 두 페이지를 생략하면 GitHub PR과 로컬 실행 이력을 사용합니다.

## 검증 범위

`python3 scripts/test_team_install.py`는 플러그인 원본에서 두 임시 Git 저장소에 엔진을 설치합니다. 기본 브랜치는 trunk이며 팀별 자료는 테스트용입니다. 제안 브랜치에서의 미적용, 병합 후 새 팀원 clone의 실행 전 차단, 대안 시험과 타 팀 명령 허용을 확인합니다. 실제 서비스 인증은 각 팀의 `npm --prefix mcp run verify`로 확인하세요.

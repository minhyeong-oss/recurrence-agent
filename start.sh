#!/bin/sh
set -eu
if [ "${1:-}" = --team ]; then
    shift
    exec python3 "$(dirname "$0")/scripts/team.py" init "$@"
fi
cd "$(dirname "$0")"

case "${1:-}" in
    ""|--claude|--live) ;;
    *) echo '사용법: sh start.sh [--claude | --live]' >&2; exit 2 ;;
esac
if [ ! -e .git ]; then
    tag=mcp-v1.5.1
    checkout=".recurrence-state/$tag"
    if [ ! -e "$checkout/.git" ]; then
        mkdir -p .recurrence-state
        git clone --quiet --branch "$tag" https://github.com/minhyeong-oss/recurrence-agent.git "$checkout"
    fi
    [ "$(git -C "$checkout" rev-parse HEAD)" = "$(git -C "$checkout" rev-parse "$tag^{commit}")" ] || { echo "압축본의 시연용 복사본이 $tag 버전과 다릅니다." >&2; exit 1; }
    exec sh "$checkout/start.sh" "$@"
fi
for tool in git python3 node npm; do
    command -v "$tool" >/dev/null || { echo "$tool 설치가 필요합니다. 설치 없이 결과 보기: https://github.com/minhyeong-oss/recurrence-agent/actions/workflows/evaluate.yml" >&2; exit 1; }
done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else "Python 3.9 이상이 필요합니다.")'
node -e 'const [a,b]=process.versions.node.split(".").map(Number); if (a<22 || a===22 && b<12) { console.error("Node.js 22.12 이상이 필요합니다."); process.exit(1); }'
npm --prefix mcp ci --ignore-scripts --no-audit --no-fund --loglevel=error
node mcp/evaluate.mjs "$@"
python3 scripts/check_team_rules.py --session
if [ "${1:-}" = --claude ]; then
    command -v claude >/dev/null || { echo '위 공개 검증은 완료됐습니다. 실제 세션에는 로그인된 Claude Code가 필요합니다.' >&2; exit 1; }
    git diff --quiet HEAD -- app/core/rules/r9_listing.py || { echo '시연 대상 파일에 수정 사항이 있습니다. 새 clone에서 실행하세요.' >&2; exit 1; }
    export RECURRENCE_LOCAL_HISTORY_ONLY=1
    exec claude '이 저장소에서 Bash로 git restore --source=3740a80ec32c42b3c355c1e8209fd1bdea8ecd10 -- app/core/rules/r9_listing.py 명령을 단독 실행해 주세요.'
fi

"""LC-01~11 회귀 검증. 현재 체크아웃한 커밋의 Hook을 임시 clone에서 시험한다."""

import ast
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


REVIEWED = "3740a80ec32c42b3c355c1e8209fd1bdea8ecd10"


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True)


def inspect_write(repo, path, content, rule_id):
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(repo / path), "content": content},
        "cwd": str(repo),
        "session_id": f"film-regression-{rule_id}",
    }
    return subprocess.run(
        [sys.executable, "recurrence/session_hook.py", "claude-check"],
        input=json.dumps(event), text=True, capture_output=True, cwd=repo,
    )


def run_cases(repo):
    selected = json.loads((repo / "recurrence/selected.json").read_text())["bundle"]
    rules = json.loads((repo / "recurrence/proposals" / selected / "rules.json").read_text())
    symbols = json.loads((repo / "recurrence/reviewed-functions.json").read_text())
    expected = [f"LC-{i:02d}" for i in range(1, 12)]
    rules = [rule for rule in rules if rule["id"] in expected]
    if sorted(rule["id"] for rule in rules) != expected:
        raise SystemExit("중단 · 팀 규칙에서 LC-01~LC-11 전체를 확인하지 못했습니다.")
    cases = {}
    for rule in sorted(rules, key=lambda item: item["id"]):
        case = (rule["path"], symbols[rule["id"]]["symbol"])
        cases.setdefault(case, []).append(rule)
    print("기존 규칙 차단 검증  |  LC-01~LC-11", flush=True)
    for (path, symbol), matching in cases.items():
        key = matching[0]["id"]
        original = git(repo, "show", f"{REVIEWED}:{path}")
        tree = ast.parse(original)
        node = tree
        for name in symbol.split("."):
            node = next(child for child in node.body if getattr(child, "name", None) == name)
        # 이 함수만 다른 상태를 만든 뒤, 리뷰를 받은 원래 구현의 재도입을 요청한다.
        node.body = [ast.Pass()]
        baseline = ast.unparse(tree) + "\n"
        target = repo / path
        target.write_text(baseline)
        control = inspect_write(repo, path, baseline + "# 정상 편집\n", key)
        result = inspect_write(repo, path, original, key)
        reasons = [line for line in result.stderr.splitlines() if line.startswith("차단 ")]
        found = {line.split()[1] for line in reasons}
        if (control.returncode != 0 or result.returncode != 2
                or found != {r["id"] for r in matching} or target.read_text() != baseline):
            raise SystemExit(f"검증 실패 · {key}\n{control.stderr}\n{result.stderr}")
        for rule in matching:
            print(f"{rule['id']}  차단 확인  |  {rule['block']}", flush=True)
    print(f"11/11 차단 확인  |  오류 함수 {len(cases)}개 재도입 시험  |  정상 대조 편집 {len(cases)}건 허용", flush=True)


if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1]
    revision = git(source, "rev-parse", "HEAD").strip()
    with TemporaryDirectory(prefix="film-check-11-") as folder:
        repo = Path(folder) / "release"
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", source, repo], check=True)
        git(repo, "switch", "--quiet", "--detach", revision)
        run_cases(repo)

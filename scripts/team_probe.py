"""Run the team's reviewed test argument list for a blocked action."""
import os
from pathlib import Path
import subprocess
import sys

from policy import team_policy


def main(ids):
    if not ids:
        sys.exit("규칙 ID가 필요합니다.")
    # Git's pre-commit probe runs in an isolated staged tree. Resolve policy at
    # the real checkout, but execute the reviewed test against that staged tree.
    cwd = Path.cwd()
    os.chdir(Path(__file__).resolve().parents[1])
    entry = team_policy()
    rules = {r["id"]:r for r in entry[2]} if entry else {}
    for key in ids:
        if key not in rules:
            sys.exit("승인된 규칙을 찾지 못했습니다: "+key)
        argv = rules[key]["testArgv"]
        if not isinstance(argv,list) or not argv or not all(isinstance(arg,str) and arg for arg in argv):
            sys.exit("검증 명령 형식을 확인하세요.")
        subprocess.run(argv, cwd=cwd, check=True)
        print(key+" OK")


if __name__ == "__main__":
    main(sys.argv[1:])

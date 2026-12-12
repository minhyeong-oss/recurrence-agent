"""Run lesson probes against the Git index for reviewed files about to be committed."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip())
    os.chdir(root)
    selected = subprocess.run(["git", "config", "--get", "recurrence.bundle"], capture_output=True, text=True)
    if selected.returncode == 0:
        bundle = selected.stdout.strip()
    elif selected.returncode == 1 and (root / "recurrence/selected.json").exists():
        bundle = json.loads((root / "recurrence/selected.json").read_text())["bundle"]
    else:
        sys.exit("활성화할 제안을 선택하세요. README의 Git Hook 설정을 확인하세요.")
    if not re.fullmatch(r"[a-f0-9]{64}", bundle):
        sys.exit("선택한 제안 식별자가 잘못되었습니다.")
    proposal = root / "recurrence/proposals" / bundle
    rules = json.loads((proposal / "rules.json").read_text(encoding="utf-8"))
    paths = set(os.fsdecode(git("diff", "--cached", "--no-renames", "--name-only", "-z")).split("\0"))
    pending = [rule for rule in rules if rule["path"] in paths]
    if not pending:
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        git("checkout-index", "--all", "--prefix=" + Path(tmp).as_posix() + "/")
        failed = False
        for rule in pending:
            cmd = [sys.executable, str(root / "recurrence/probes.py"), rule["probe"]]
            if subprocess.run(cmd, cwd=tmp).returncode:
                failed = True
                print(f'커밋 차단 {rule["id"]} · {rule["block"]}', file=sys.stderr)
                skill = proposal / rule["skill"]
                print(skill.relative_to(root), file=sys.stderr)
                print(skill.read_text(encoding="utf-8"), file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

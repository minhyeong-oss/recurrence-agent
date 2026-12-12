"""Run lesson probes against the Git index for reviewed files about to be committed."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import uuid4

from history import record


from policy import git, team_policy, guidance


def main():
    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip())
    os.chdir(root)
    team = team_policy()
    if team:
        ref, folder, rules = team
    else:
        pinned = subprocess.run(["git", "config", "--get", "recurrence.bundle"], capture_output=True, text=True)
        bundle = pinned.stdout.strip()
        if not re.fullmatch(r"[a-f0-9]{64}", bundle):
            return 0
        folder = "recurrence/proposals/" + bundle
        ref = "HEAD"
        rules = json.loads(git("show", ref + ":" + folder + "/rules.json"))
    paths = set(os.fsdecode(git("diff", "--cached", "--no-renames", "--name-only", "-z")).split("\0"))
    pending = [rule for rule in rules if rule["path"] in paths]
    if not pending:
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        git("checkout-index", "--all", "--prefix=" + Path(tmp).as_posix() + "/")
        failed = False
        session = (os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("KIRO_SESSION_ID")
                   or os.environ.get("COPILOT_SESSION_ID") or uuid4().hex)
        for rule in pending:
            cmd = [sys.executable, str(root / "recurrence/probes.py"), rule["probe"]]
            if subprocess.run(cmd, cwd=tmp).returncode:
                failed = True
                print(guidance(ref, folder, rule), file=sys.stderr)
                record(session, rule["id"], "block-commit")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

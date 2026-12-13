"""Resolve the policy from the team's locally fetched main commit."""
from functools import lru_cache
from pathlib import Path
import json
import re
import subprocess


PROJECT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args])


def policy_file(ref, path):
    return git("show", ref + ":" + path) if ref else (PROJECT / path).read_bytes()


@lru_cache(maxsize=1)
def team_policy():
    selected = "recurrence/selected.json"
    ref = None
    if (PROJECT / ".git").exists():
        source = PROJECT / "mcp/sources.json"
        config = json.loads(source.read_text()) if source.is_file() else {}
        base = config.get("baseBranch", "main")
        refs = [f"refs/remotes/origin/{base}", f"refs/heads/{base}"]
        if not config.get("teamManaged"):
            refs.append("HEAD")
        for branch in refs:
            if subprocess.run(["git", "rev-parse", "--verify", "--quiet", branch],
                              stdout=subprocess.DEVNULL).returncode == 0:
                break
        else:
            return None
        ref = git("merge-base", "HEAD", branch).decode().strip()
        if not git("ls-tree", ref, "--", selected):
            return None
    elif not (PROJECT / selected).is_file():
        return None
    bundle = json.loads(policy_file(ref, selected))["bundle"]
    if not re.fullmatch(r"[a-f0-9]{64}", bundle):
        raise ValueError("팀 기본 제안 식별자가 잘못되었습니다.")
    folder = "recurrence/proposals/" + bundle
    rules = json.loads(policy_file(ref, folder + "/rules.json"))
    return ref, folder, rules


def guidance(ref, folder, rule):
    skill = folder + "/" + rule["skill"]
    body = policy_file(ref, skill).decode()
    return f'차단 {rule["id"]} · {rule["block"]}\n근거: {rule["evidence"]["notion"]}\n리뷰: {rule["evidence"]["review"]}\n대안 Skill: {skill}\n{body}'

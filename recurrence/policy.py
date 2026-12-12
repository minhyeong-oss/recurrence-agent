"""Resolve the policy from the team's locally fetched main commit."""
from functools import lru_cache
import json
import re
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args])


@lru_cache(maxsize=1)
def team_policy():
    for ref in ("refs/remotes/origin/main", "refs/heads/main", "HEAD"):
        if subprocess.run(["git", "rev-parse", "--verify", "--quiet", ref],
                          stdout=subprocess.DEVNULL).returncode == 0:
            break
    ref = git("merge-base", "HEAD", ref).decode().strip()
    if not git("ls-tree", ref, "--", "recurrence/selected.json"):
        return None
    bundle = json.loads(git("show", ref + ":recurrence/selected.json"))["bundle"]
    if not re.fullmatch(r"[a-f0-9]{64}", bundle):
        raise ValueError("팀 기본 제안 식별자가 잘못되었습니다.")
    folder = "recurrence/proposals/" + bundle
    rules = json.loads(git("show", ref + ":" + folder + "/rules.json"))
    return ref, folder, rules


def guidance(ref, folder, rule):
    skill = folder + "/" + rule["skill"]
    body = git("show", ref + ":" + skill).decode()
    return f'차단 {rule["id"]} · {rule["block"]}\n근거: {rule["evidence"]["notion"]}\n리뷰: {rule["evidence"]["review"]}\n대안 Skill: {skill}\n{body}'

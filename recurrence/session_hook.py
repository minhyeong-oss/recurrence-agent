"""Session entry and pre-write guard for trusted Kiro and Claude Code projects."""
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from policy import git, guidance, team_policy


def syntax_tree(value):
    if isinstance(value, list):
        return [syntax_tree(item) for item in value]
    if isinstance(value, ast.AST):
        return [type(value).__name__, {key: syntax_tree(item) for key, item in ast.iter_fields(value)
                                      if item is not None and item != []}]
    return value


def fingerprint(content, symbol):
    try:
        node = ast.parse(content)
    except (SyntaxError, ValueError):
        return None
    for part in symbol.split("."):
        node = next((child for child in node.body if getattr(child, "name", None) == part), None)
        if node is None:
            return None
    return hashlib.sha256(json.dumps(syntax_tree(node), sort_keys=True).encode()).hexdigest()


def start():
    configured = subprocess.run(["git", "config", "--get", "core.hooksPath"], capture_output=True, text=True)
    if configured.stdout.strip() == "recurrence/hooks":
        return
    default = Path(os.fsdecode(git("rev-parse", "--git-path", "hooks/pre-commit")).strip())
    # Keep existing hooks. Their owner can chain the bundled pre-commit entry point.
    if configured.returncode == 0 or os.access(default, os.X_OK):
        print("기존 Git Hook을 사용 중입니다. 커밋 시험은 recurrence/hooks/pre-commit을 기존 Hook에서 호출하세요.", file=sys.stderr)
        return
    git("config", "--local", "core.hooksPath", "recurrence/hooks")


def edited_text(original, args):
    for key in ("content", "file_text"):
        if isinstance(args.get(key), str):
            return original + args[key] if args.get("command") == "append" or args.get("__append") else args[key]
    edits = args.get("edits", [args])
    value = original
    for edit in edits:
        old = edit.get("old_string", edit.get("old_str", edit.get("oldStr")))
        new = edit.get("new_string", edit.get("new_str", edit.get("newStr")))
        if not isinstance(old, str) or not old or not isinstance(new, str):
            return None
        if old not in value:
            return None
        value = value.replace(old, new, -1 if edit.get("replace_all") else 1)
    return value


def main():
    event = json.load(sys.stdin)
    cwd = Path(event.get("cwd") or os.getcwd()).resolve()
    os.chdir(cwd)
    root = Path(os.fsdecode(git("rev-parse", "--show-toplevel")).strip())
    os.chdir(root)
    entry = team_policy()
    if not entry:
        return 0
    if sys.argv[1] == "start":
        start()
        return 0
    args = event.get("tool_input", event.get("toolArgs", {}))
    if isinstance(args, str):
        args = json.loads(args)
    if not isinstance(args, dict):
        return 0
    if event.get("tool_name", event.get("toolName")) in ("fs_append", "fsAppend"):
        args["__append"] = True
    file = args.get("file_path") or args.get("path") or args.get("filePath")
    if not isinstance(file, str):
        return 0
    target = (cwd / file).resolve()
    if not target.is_relative_to(root):
        return 0
    ref, folder, rules = entry
    applicable = [rule for rule in rules if rule["path"] == target.relative_to(root).as_posix()]
    if not applicable:
        return 0
    before = target.read_text(encoding="utf-8") if target.exists() else ""
    after = edited_text(before, args)
    if after is None or after == before:
        return 0
    signatures = json.loads(git("show", ref + ":recurrence/reviewed-functions.json"))
    reasons = []
    for rule in applicable:
        item = signatures.get(rule["id"])
        if item and fingerprint(after, item["symbol"]) == item["sha256"] and fingerprint(before, item["symbol"]) != item["sha256"]:
            reasons.append(guidance(ref, folder, rule))
    if reasons:
        message = "\n".join(reasons)
        if sys.argv[1] == "copilot":
            print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": message}))
            return 0
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

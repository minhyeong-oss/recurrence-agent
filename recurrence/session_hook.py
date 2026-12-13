"""Session entry and pre-write guard for trusted Kiro and Claude Code projects."""
import ast
import hashlib
import json
import os
import re
from pathlib import Path
import sqlite3
import subprocess
import sys

from history import bind_probe, finish_turn, record
from shell_rules import probe_ids, restored_files, segments
from policy import PROJECT, git, guidance, policy_file, team_policy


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


def probe_outcome(event, mode):
    if mode == "failure" or event.get("hook_event_name") == "PostToolUseFailure":
        return "failed"
    result = event.get("tool_response", event.get("toolResult", {}))
    if isinstance(result, dict):
        if result.get("interrupted"):
            return "unknown"
        code = result.get("exitCode", result.get("exit_code"))
        if type(code) is int:
            return "passed" if code == 0 else "failed"
        status = result.get("resultType")
        if status in ("success", "failure"):
            return "passed" if status == "success" else "failed"
        # This probe is a unittest runner. Do not infer success from shell prose.
        output = str(result.get("stderr", "")) + "\n" + str(result.get("stdout", ""))
        if "Ran " in output and output.rstrip().endswith("OK"):
            return "passed"
        if "FAILED (" in output:
            return "failed"
    return "unknown"


def main():
    event = json.load(sys.stdin)
    cwd = Path(event.get("cwd") or os.getcwd()).resolve()
    root = PROJECT
    os.chdir(root)
    session = event.get("session_id") or event.get("sessionId")
    if sys.argv[1] == "prompt":
        finish_turn(session, reset=True)
        return 0
    if sys.argv[1] in ("stop", "flush"):
        if sys.argv[1] == "stop":
            keys = [key for key in finish_turn(session) if re.fullmatch(r"LC-[0-9]+", key)]
            if keys and not event.get("stop_hook_active"):
                command = "python3 recurrence/probes.py " + " ".join(keys)
                print(json.dumps({"decision": "block", "reason":
                    f"이번 요청에서 팀 규칙이 변경을 차단했습니다. 원래 변경은 중단합니다. "
                    f"대안 검증을 위해 저장소 루트에서 Bash로 다음 단독 명령을 지금 실행하세요: {command}. "
                    "시험 결과를 보고하고 종료하세요. 원래 변경을 재시도하거나 직접 실행하도록 안내하지 마세요. "
                    "사용자가 중지를 요청했거나 도구 권한이 거부되면 그대로 존중하세요."}, ensure_ascii=False))

        database = PROJECT / ".recurrence-state/history.sqlite"
        if database.exists() and (PROJECT / "mcp/node_modules").is_dir() and not os.getenv("RECURRENCE_LOCAL_HISTORY_ONLY"):
            with sqlite3.connect(database) as db:
                pending = db.execute("SELECT 1 FROM events WHERE exported=0 LIMIT 1").fetchone()
            if pending:
                subprocess.Popen(["node", str(PROJECT / "mcp/history.mjs")], cwd=PROJECT,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
        return 0
    entry = team_policy()
    if not entry:
        return 0
    if sys.argv[1] == "start":
        if entry[0]:
            start()
        return 0
    args = event.get("tool_input", event.get("toolArgs", {}))
    if isinstance(args, str):
        args = json.loads(args)
    if not isinstance(args, dict):
        return 0
    if event.get("tool_name", event.get("toolName")) in ("fs_append", "fsAppend"):
        args["__append"] = True
    ref, folder, rules = entry
    command = args.get("command", args.get("cmd"))
    tool = event.get("tool_name", event.get("toolName", ""))
    shell = tool.lower() in {"bash", "shell", "powershell", "execute_bash", "execute_command",
                             "run_in_terminal", "exec_command", "shellcommand"}
    call_id = event.get("tool_use_id") or event.get("toolUseId")
    if sys.argv[1] in ("post", "failure"):
        if shell:
            outcome = probe_outcome(event, sys.argv[1])
            for key in probe_ids(command, cwd):
                record(session, key, "probe-" + outcome, call_id)
        return 0

    by_path = {rule["path"] for rule in rules}
    candidates, blocked = {}, {}
    if shell:
        for key in probe_ids(command, cwd):
            bind_probe(session, key, call_id)
        for words in segments(command):
            if words[0] == "cd" and len(words) == 2:
                cwd = (cwd / words[1]).resolve()
                continue
            for rule in rules:
                if rule.get("commandArgv") == words:
                    blocked[rule["id"]] = rule
            for path, content in restored_files(words, cwd, by_path).items():
                candidates.setdefault(path, []).append(content)
    else:
        file = args.get("file_path") or args.get("path") or args.get("filePath")
        if not isinstance(file, str):
            return 0
        target = (cwd / file).resolve()
        if target.is_relative_to(root) and target.relative_to(root).as_posix() in by_path:
            before = target.read_text(encoding="utf-8") if target.exists() else ""
            candidates[target.relative_to(root).as_posix()] = [edited_text(before, args)]
    if candidates:
        signatures = json.loads(policy_file(ref, "recurrence/reviewed-functions.json"))
        for rule in rules:
            path = rule["path"]
            item = signatures.get(rule["id"])
            if path not in candidates or not item:
                continue
            target = root / path
            before = target.read_text(encoding="utf-8") if target.exists() else ""
            if fingerprint(before, item["symbol"]) == item["sha256"]:
                continue
            if any(isinstance(after, str) and fingerprint(after, item["symbol"]) == item["sha256"]
                   for after in candidates[path]):
                blocked[rule["id"]] = rule
    if blocked:
        reasons = []
        for rule in blocked.values():
            reasons.append(guidance(ref, folder, rule))
            try:
                record(session, rule["id"], "block-shell" if shell else "block-write", call_id,
                       needs_probe=sys.argv[1] == "claude-check")
            except (OSError, sqlite3.Error) as exc:
                reasons.append("로컬 차단 이력 저장 실패: " + str(exc))
        message = "\n".join(reasons) + "\n대안 시험은 별도 도구 호출에서 단독 명령으로 실행하세요."
        if sys.argv[1] == "claude-check":
            message += (" 원래 변경은 중단합니다. 사용자의 추가 선택을 기다리지 말고, "
                        "현재 파일을 대상으로 위 검증 명령을 실행한 뒤 결과를 보고하세요. "
                        "원래 명령을 재시도하거나 수동 실행을 제안하지 마세요.")
        if sys.argv[1] == "copilot":
            print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": message}))
            return 0
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

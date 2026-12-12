"""Inspect literal shell segments without running the proposed command."""
import os
from pathlib import Path
import re
import shlex
import subprocess

from policy import PROJECT


def segments(command):
    """Keep quoted separators as arguments; split only unquoted shell separators."""
    if not isinstance(command, str):
        return []
    quote, escaped, start = None, False, 0
    parts = []
    for pos, char in enumerate(command):
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char in ";&|\n":
            parts.append(command[start:pos])
            start = pos + 1
    parts.append(command[start:])
    try:
        return [words for part in parts if (words := shlex.split(part, comments=True))]
    except ValueError:
        return []


def restored_files(words, cwd, paths):
    if not words or os.path.basename(words[0]) != "git":
        return {}
    args = words[1:]
    while args[:1] == ["-C"] and len(args) >= 3:
        cwd = (cwd / args[1]).resolve()
        args = args[2:]
    if not (PROJECT / ".git").exists() or not cwd.is_relative_to(PROJECT):
        return {}
    if args[:1] == ["restore"]:
        ref, operands = None, []
        it = iter(args[1:])
        for token in it:
            if token == "--":
                operands.extend(it)
                break
            if token in ("--source", "-s"):
                ref = next(it, "")
            elif token.startswith("--source="):
                ref = token.partition("=")[2]
            elif token in ("--worktree", "-W"):
                continue
            elif token.startswith("-"):
                return {}
            else:
                operands.append(token)
    elif args[:1] == ["checkout"] and "--" in args:
        split = args.index("--")
        if split not in (1, 2):
            return {}
        ref, operands = (args[1] if split == 2 else None), args[split+1:]
    else:
        return {}
    selected = [(cwd / name).resolve() for name in operands]
    keys = [p for p in paths if any((PROJECT / p).is_relative_to(parent) for parent in selected)]
    if not keys:
        return {}
    tree = ""
    if ref is not None:
        if not ref or ref.startswith("-"):
            return {}
        proc = subprocess.run(["git", "rev-parse", "--verify", "--end-of-options", ref + "^{tree}"],
                              cwd=PROJECT, capture_output=True, text=True)
        if proc.returncode:
            return {}
        tree = proc.stdout.strip()
    contents = {}
    for path in keys:
        proc = subprocess.run(["git", "cat-file", "blob", tree + ":" + path], cwd=PROJECT, capture_output=True)
        if proc.returncode == 0:
            contents[path] = proc.stdout.decode("utf-8", errors="replace")
    return contents


def probe_ids(command, cwd):
    parts = segments(command)
    if len(parts) != 1:
        return []
    args = parts[0]
    if len(args) < 3 or not re.fullmatch(r"python(?:3(?:\.\d+)?)?", os.path.basename(args[0])):
        return []
    if (cwd / args[1]).resolve() != PROJECT / "recurrence/probes.py":
        return []
    return args[2:] if all(re.fullmatch(r"LC-\d+", key) for key in args[2:]) else []

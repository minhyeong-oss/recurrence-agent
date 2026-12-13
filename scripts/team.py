"""Install the shared runtime into a team's Git checkout, or prepare a reviewed rule."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import UUID
from urllib.parse import urlsplit


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def encoded(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        tmp.write(value)
    os.replace(tmp.name, path)


def safe(root, name):
    path = root / name
    if path.resolve() != path or not path.is_relative_to(root):
        raise ValueError("저장소 내부의 일반 경로가 필요합니다: " + str(path))
    return path


def init(args):
    src = Path(__file__).resolve().parents[1]
    root = Path(git(args.target, "rev-parse", "--show-toplevel")).resolve()
    remote = git(root, "remote", "get-url", "origin")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?/?", remote)
    if not match:
        raise ValueError("대상 저장소의 origin을 팀의 GitHub 저장소로 설정하세요.")
    branch = args.base
    if not branch:
        head = subprocess.run(["git","-C",str(root),"symbolic-ref","--short","refs/remotes/origin/HEAD"],
                              text=True,capture_output=True)
        if head.returncode:
            raise ValueError("기본 브랜치를 확인하지 못했습니다. --base 브랜치명을 지정하세요.")
        branch = head.stdout.strip().removeprefix("origin/")
    git(root, "check-ref-format", "--branch", branch)
    notion = args.notion or input("팀 Notion 포스트모템 페이지 주소 또는 ID: ").strip()
    if notion.startswith("https://"):
        url = urlsplit(notion)
        if not (url.hostname in {"notion.so","notion.com"} or (url.hostname or "").endswith((".notion.so",".notion.com",".notion.site"))):
            raise ValueError("Notion 페이지 링크를 입력하세요.")
        page_match = re.search(r"([a-fA-F0-9]{32}|[a-fA-F0-9-]{36})/?$",url.path)
        if not page_match:
            raise ValueError("페이지 ID를 찾을 수 없습니다.")
        notion = page_match[1]
    pr = str(args.pr or input("사고 리뷰가 있는 GitHub PR 번호 또는 주소: ").strip())
    if pr.startswith("https://"):
        pr_match = re.fullmatch("https://github.com/"+re.escape(match[1])+r"/pull/(\d+)(?:[/#?].*)?",pr)
        if not pr_match:
            raise ValueError("대상 팀 저장소의 PR을 입력하세요.")
        pr = pr_match[1]
    config = {"teamManaged":True, "repository":match[1], "baseBranch":branch,
              "pullNumber":int(pr), "notionPageId":str(UUID(notion))}
    if config["pullNumber"] < 1:
        raise ValueError("PR 번호는 양수여야 합니다.")
    for field, value in [("reviewPageId",args.board),("historyPageId",args.history)]:
        if value:
            config[field] = str(UUID(value))
    existing = safe(root, "mcp/sources.json")
    if existing.exists() and read(existing) == config and (root/"recurrence/team.py").is_file():
        print("이 저장소에 동일한 팀 설정이 설치되어 있습니다.")
        return
    for name in ("recurrence","mcp"):
        if safe(root,name).exists():
            raise ValueError(f"{name}/ 폴더가 이미 있습니다. 기존 파일을 보호하기 위해 설치를 중단합니다.")
    settings_path = safe(root, ".claude/settings.json")
    settings = read(settings_path) if settings_path.exists() else {}
    hooks = settings.setdefault("hooks", {})
    for event, items in read(src/".claude/settings.json")["hooks"].items():
        hooks.setdefault(event, []).extend(items)
    conf_path = safe(root, ".kiro/settings/mcp.json")
    conf = read(conf_path) if conf_path.exists() else {}
    servers = conf.setdefault("mcpServers", {})
    for key, server in read(src/".kiro/settings/mcp.json")["mcpServers"].items():
        if key in servers and servers[key] != server:
            raise ValueError("기존 MCP 설정과 이름이 겹칩니다: " + key)
        servers[key] = server
    ignore_path = safe(root, ".gitignore")
    ignore = ignore_path.read_text() if ignore_path.exists() else ""
    extra = [s for s in ["/mcp/node_modules/","/.recurrence-state/","/recurrence/__pycache__/"] if s not in ignore.splitlines()]
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp)
        for name in ("policy.py","session_hook.py","shell_rules.py","history.py","pre_commit.py","hooks/pre-commit"):
            dest = stage/"recurrence"/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src/"recurrence"/name,dest)
        shutil.copy2(src/"scripts/team.py",stage/"recurrence/team.py")
        shutil.copy2(src/"scripts/team_probe.py",stage/"recurrence/probes.py")
        write(stage/"recurrence/lessons.json","[]\n")
        write(stage/"recurrence/reviewed-functions.json","{}\n")
        for file in (src/"mcp").iterdir():
            if file.is_file() and (file.suffix==".mjs" or file.name in ("package.json","package-lock.json")) and file.name!="evaluate.mjs" and not file.name.endswith(".test.mjs"):
                (stage/"mcp").mkdir(exist_ok=True)
                shutil.copy2(file,stage/"mcp"/file.name)
        write(stage/"mcp/sources.json",encoded(config))
        for name in ("recurrence","mcp"):
            (stage/name).rename(root/name)
    write(settings_path,encoded(settings))
    write(conf_path,encoded(conf))
    if extra:
        write(ignore_path,ignore.rstrip()+"\n"+"\n".join(extra)+"\n")
    print(f"설치 완료 · {config['repository']} · 기본 브랜치 {branch} · 실습 규칙 0건")
    print("팀 브랜치에 설치 변경을 커밋하고 PR로 검토하세요. 원문 확인: npm --prefix mcp ci && npm --prefix mcp run verify")


def prepare(args):
    root = Path(git(".", "rev-parse","--show-toplevel")).resolve()
    config = read(root/"mcp/sources.json")
    if not config.get("teamManaged"):
        raise ValueError("팀 설치 저장소에서 실행하세요.")
    tracked = root/"recurrence"
    if not re.fullmatch(r"LC-\d{2,}",args.id):
        raise ValueError("규칙 ID 형식은 LC-01입니다.")
    draft = read(Path(args.draft))
    ev = draft["evidence"]
    if draft["status"] != "candidate" or not re.fullmatch(
        r"https://github\.com/"+re.escape(config["repository"])+r"/pull/\d+#discussion_r\d+", ev["review"]
    ) or ev["notion"] != "https://app.notion.com/p/"+config["notionPageId"].replace("-",""):
        raise ValueError("이 팀의 두 원문이 확인된 candidate 초안이 필요합니다.")
    for key in ("reviewSha256","notionSha256"):
        if not re.fullmatch("[a-f0-9]{64}",ev[key]):
            raise ValueError("원문 해시를 확인하세요.")
    from shlex import split
    command = split(args.block_command) if args.block_command else None
    test = split(args.test)
    if (args.block_command is not None and not command) or not test or not draft["steps"]:
        raise ValueError("차단 명령, 검증 명령과 대안 절차가 필요합니다.")
    safe(root,draft["path"])
    git(root,"ls-files","--error-unmatch","--",draft["path"])
    selected = tracked/"selected.json"
    rules, files = [], {}
    if selected.exists():
        bundle = read(selected)["bundle"]
        if not re.fullmatch("[a-f0-9]{64}",bundle):
            raise ValueError("기존 묶음 번호가 잘못됐습니다.")
        prev = tracked/"proposals"/bundle
        rules = read(prev/"rules.json")
        files = {v["skill"]:(prev/v["skill"]).read_text() for v in rules}
    definitions = read(tracked/"lessons.json")
    if any(v["id"]==args.id or (command and v.get("commandArgv")==command) for v in rules):
        raise ValueError("이미 사용 중인 규칙 ID 또는 차단 명령입니다.")
    skill = f"skills/resolve-{args.id.lower()}/SKILL.md"
    signatures = read(tracked/"reviewed-functions.json")
    if args.symbol:
        if not args.bad_revision or not re.fullmatch(r"[0-9a-fA-F]{7,64}",args.bad_revision):
            raise ValueError("--symbol과 함께 과거 오류 커밋 해시를 --bad-revision에 지정하세요.")
        sys.path.insert(0,str(tracked))
        from session_hook import fingerprint
        old = git(root,"show",args.bad_revision+":"+draft["path"])
        digest = fingerprint(old,args.symbol)
        if not digest or fingerprint((root/draft["path"]).read_text(),args.symbol)==digest:
            raise ValueError("과거 오류 함수와 현재 수정본이 구분되어야 합니다.")
        signatures[args.id] = {"symbol":args.symbol,"sha256":digest}
    elif args.bad_revision:
        raise ValueError("--bad-revision은 --symbol과 함께 사용합니다.")
    rules.append(dict(id=args.id,path=draft["path"],probe=args.id,block=draft["block"],allow=draft["allow"],
                      testArgv=test,skill=skill,evidence=ev))
    if command:
        rules[-1]["commandArgv"] = command
    files[skill] = "\n".join(["# "+args.id+" 대안 절차","",*draft["steps"],"",
                              "검증: python3 recurrence/probes.py "+args.id,"",ev["notion"],ev["review"],""])
    files["rules.json"] = encoded(rules)
    key = hashlib.sha256(encoded(sorted(files.items())).encode()).hexdigest()
    for name, value in files.items():
        write(tracked/"proposals"/key/name,value)
    definitions.append({"id":args.id,"path":draft["path"],"reviewUrl":ev["review"],
                        "reviewSha256":ev["reviewSha256"],"notionSha256":ev["notionSha256"]})
    write(tracked/"lessons.json",encoded(definitions))
    write(tracked/"reviewed-functions.json",encoded(signatures))
    write(selected,encoded({"bundle":key}))
    print(f"{args.id} 제안 준비 완료. 이 브랜치의 recurrence/ 변경을 PR로 올리고 팀 검토 후 병합하세요.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    install = sub.add_parser("init",help="기존 GitHub 저장소에 팀 엔진 설치")
    install.add_argument("target",type=Path)
    install.add_argument("--notion",help="포스트모템 페이지 ID")
    install.add_argument("--pr")
    install.add_argument("--base")
    install.add_argument("--board")
    install.add_argument("--history")
    install.set_defaults(run=init)
    rule = sub.add_parser("prepare",help="추출된 초안을 팀의 차단 명령·회귀 시험에 연결")
    for name in ("draft","id","test"):
        rule.add_argument("--"+name,required=True)
    pattern = rule.add_mutually_exclusive_group(required=True)
    pattern.add_argument("--block-command")
    pattern.add_argument("--symbol")
    rule.add_argument("--bad-revision")
    rule.set_defaults(run=prepare)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error)+"\n")

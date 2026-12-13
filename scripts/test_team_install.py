"""Exercise onboarding, merge gating and isolation in two disposable repositories."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

INSTALLER = Path(__file__).with_name("team.py").resolve()


def run(root, *argv, check=True, event=None):
    return subprocess.run(argv, cwd=root, check=check, capture_output=True, text=True,
                          input=json.dumps(event) if event else None)


def check_shell(root, command):
    return run(root, sys.executable, "recurrence/session_hook.py", "claude-check", check=False,
               event={"tool_name":"Bash","cwd":str(root),"session_id":"team-test","tool_input":{"command":command}})


class TeamInstall(unittest.TestCase):
    def test_independent_repositories_and_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i, name in enumerate(("alpha","beta"),1):
                root = Path(tmp)/name
                root.mkdir()
                run(root,"git","init","-b","trunk")
                run(root,"git","config","user.email","fixture@example.invalid")
                run(root,"git","config","user.name","Team Fixture")
                run(root,"git","remote","add","origin",f"https://github.com/fixture/{name}.git")
                (root/"app.py").write_text("def label():\n    return 'old'\n")
                run(root,"git","add",".")
                run(root,"git","commit","-m","old")
                bad = run(root,"git","rev-parse","HEAD").stdout.strip()
                (root/"app.py").write_text("def label():\n    return 'fixed'\n")
                (root/"check.py").write_text("from app import label\nassert label() == 'fixed'\n")
                (root/".claude").mkdir()
                (root/".claude/settings.json").write_text('{"permissions":{"deny":["Bash(example)"]}}')
                page = str(i)*32
                run(root,sys.executable,str(INSTALLER),"init",".","--pr",str(i),"--notion",page,"--base","trunk")
                self.assertEqual(json.loads((root/"mcp/sources.json").read_text())["repository"],"fixture/"+name)
                self.assertIn("Bash(example)",(root/".claude/settings.json").read_text())
                self.assertFalse((root/"recurrence/selected.json").exists())
                run(root,"git","add",".")
                run(root,"git","commit","-m","onboard")
                run(root,"git","switch","-c","review/rule")
                draft = {"status":"candidate","path":"app.py","block":"오류 복원","allow":"정상 동작",
                         "steps":["테스트 실행"],"evidence":{"notion":"https://app.notion.com/p/"+page,
                         "review":f"https://github.com/fixture/{name}/pull/{i}#discussion_r123",
                         "notionSha256":"1"*64,"reviewSha256":"2"*64}}
                (root/"draft.json").write_text(json.dumps(draft))
                cli = [sys.executable,"recurrence/team.py","prepare","--draft","draft.json","--id","LC-01",
                       "--test",sys.executable+" check.py"]
                rule = "check-"+name
                run(root,*cli,"--block-command",rule)
                run(root,*[v if v!="LC-01" else "LC-02" for v in cli],"--symbol","label","--bad-revision",bad)
                run(root,"git","add","recurrence")
                run(root,"git","commit","-m","propose")
                self.assertEqual(check_shell(root,rule).returncode,0)
                run(root,"git","switch","trunk")
                run(root,"git","merge","--ff-only","review/rule")
                member = Path(tmp)/(name+"-member")
                run(root,"git","clone","--quiet",str(root),str(member))
                self.assertEqual(check_shell(member,rule).returncode,2)
                self.assertEqual(check_shell(member,"check-"+("beta" if name=="alpha" else "alpha")).returncode,0)
                self.assertEqual(check_shell(member,"git restore --source="+bad+" -- app.py").returncode,2)
                out = run(member,sys.executable,"recurrence/session_hook.py","stop",
                          event={"session_id":"team-test","hook_event_name":"Stop"})
                self.assertIn("recurrence/probes.py LC-01 LC-02",json.loads(out.stdout)["reason"])
                self.assertIn("LC-02 OK",run(member,sys.executable,"recurrence/probes.py","LC-01","LC-02").stdout)

if __name__ == "__main__":
    unittest.main(verbosity=2)

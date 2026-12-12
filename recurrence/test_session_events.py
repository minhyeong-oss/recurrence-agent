import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import history
from session_hook import probe_outcome
from shell_rules import PROJECT, probe_ids, segments


class EventTests(unittest.TestCase):
    def test_parallel_attempts_remain_linked_to_the_original_denial(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(history, "PROJECT", Path(tmp)):
            history.record("a", "LC-11", "block-shell", "first")
            history.bind_probe("a", "LC-11", "test1")
            history.record("a", "LC-11", "block-write", "second")
            history.bind_probe("a", "LC-11", "test2")
            history.record("a", "LC-11", "probe-passed", "test1")
            history.record("a", "LC-11", "probe-failed", "test2")
            history.record("a", "LC-11", "probe-passed", "test1")
            history.record("other", "LC-11", "probe-passed", "test1")
            with history.connect() as db:
                rows = list(db.execute("SELECT id,kind,cause FROM events ORDER BY at"))
            self.assertEqual(len(rows), 4)
            self.assertEqual([row["cause"] for row in rows[2:]], [rows[0]["id"], rows[1]["id"]])

    def test_stop_reminds_once_for_the_current_turn_and_session(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(history, "PROJECT", Path(tmp)):
            history.record("a", "LC-11", "block-shell", "first", needs_probe=True)
            history.record("a", "LC-01", "block-write", "second", needs_probe=True)
            history.bind_probe("a", "LC-01", "test1")
            self.assertEqual(history.finish_turn("b"), [])
            self.assertEqual(history.finish_turn("a"), ["LC-11"])
            history.record("a", "LC-11", "block-shell", "retry", needs_probe=True)
            self.assertEqual(history.finish_turn("a"), [])
            history.finish_turn("a", reset=True)
            history.record("a", "LC-11", "block-shell", "next", needs_probe=True)
            history.finish_turn("a", reset=True)
            self.assertEqual(history.finish_turn("a"), [])

    def test_shell_boundaries_and_outcomes(self):
        self.assertEqual(segments('echo "a && b"; git status'), [["echo","a && b"],["git","status"]])
        self.assertEqual(probe_ids("echo ok; python3 recurrence/probes.py LC-11", PROJECT), [])
        self.assertEqual(probe_ids("python3 recurrence/probes.py LC-11", PROJECT), ["LC-11"])
        self.assertEqual(probe_outcome({"tool_response":{"exitCode":1}}, "post"), "failed")
        self.assertEqual(probe_outcome({}, "post"), "unknown")
        self.assertEqual(probe_outcome({}, "failure"), "failed")


if __name__ == "__main__":
    unittest.main()

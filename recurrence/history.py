"""Local, transactional evidence. Only summary fields are eligible for team sync."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import time
import sqlite3
import sys
from uuid import uuid4

from policy import PROJECT


def connect():
    folder = PROJECT / ".recurrence-state"
    folder.mkdir(mode=0o700, exist_ok=True)
    conn = sqlite3.connect(folder / "history.sqlite", timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS events
      (id TEXT PRIMARY KEY, session TEXT NOT NULL, rule TEXT NOT NULL, kind TEXT NOT NULL,
       at TEXT NOT NULL, cause TEXT, exported INTEGER NOT NULL DEFAULT 0, lease REAL NOT NULL DEFAULT 0)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS probe_calls
      (session TEXT, rule TEXT, call_id TEXT, cause TEXT, PRIMARY KEY(session,rule,call_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS turn_probes
      (session TEXT, rule TEXT, handled INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(session,rule))""")
    return conn


def bind_probe(session, rule, call_id):
    if not session or not call_id:
        return
    session = sha256(session.encode()).hexdigest()[:20]
    with connect() as db:
        db.execute("""INSERT OR IGNORE INTO probe_calls SELECT session,rule,?,id FROM events
                      WHERE session=? AND rule=? AND kind LIKE 'block-%' ORDER BY at DESC LIMIT 1""",
                   (call_id, session, rule))


        db.execute("UPDATE turn_probes SET handled=1 WHERE session=? AND rule=?", (session, rule))


def finish_turn(session, *, reset=False):
    if not session or not (PROJECT / ".recurrence-state/history.sqlite").is_file():
        return []
    key = sha256(session.encode()).hexdigest()[:20]
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        if reset:
            db.execute("DELETE FROM turn_probes WHERE session=?", (key,))
            return []
        rows = db.execute("SELECT rule FROM turn_probes WHERE session=? AND handled=0 ORDER BY rule", (key,))
        rules = [row["rule"] for row in rows]
        db.execute("UPDATE turn_probes SET handled=1 WHERE session=? AND handled=0", (key,))
        return rules


def record(session, rule, kind, call_id=None, *, needs_probe=False):
    if not session:
        return
    session = sha256(session.encode()).hexdigest()[:20]
    at = datetime.now(timezone.utc).isoformat(timespec="microseconds")
    identity = sha256(json.dumps([session, rule, kind, call_id or uuid4().hex]).encode()).hexdigest()[:24]
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        cause = None
        if kind.startswith("probe-"):
            if call_id:
                row = db.execute("SELECT cause AS id FROM probe_calls WHERE session=? AND rule=? AND call_id=?",
                                 (session, rule, call_id)).fetchone()
            else:
                row = db.execute("""SELECT id FROM events WHERE session=? AND rule=? AND kind LIKE 'block-%'
                                    ORDER BY at DESC LIMIT 1""", (session, rule)).fetchone()
            if not row:
                return
            cause = row["id"]
        if needs_probe:
            db.execute("INSERT OR IGNORE INTO turn_probes(session,rule) VALUES(?,?)", (session, rule))
        db.execute("INSERT OR IGNORE INTO events(id,session,rule,kind,at,cause) VALUES(?,?,?,?,?,?)",
                   (identity, session, rule, kind, at, cause))


if __name__ == "__main__":
    with connect() as db:
        if sys.argv[1] == "claim":
            db.execute("BEGIN IMMEDIATE")
            now = time.time()
            rows = list(db.execute("""SELECT id,session,rule,kind,at,cause FROM events
                                    WHERE exported=0 AND lease < ? ORDER BY at LIMIT 50""", (now,)))
            db.executemany("UPDATE events SET lease=? WHERE id=?", [(now+600, r["id"]) for r in rows])
            print(json.dumps([dict(row) for row in rows]))
        elif sys.argv[1] == "release":
            db.executemany("UPDATE events SET lease=0 WHERE id=?", [(key,) for key in sys.argv[2:]])
        elif sys.argv[1] == "pending":
            print(json.dumps([dict(row) for row in db.execute(
                "SELECT id,session,rule,kind,at,cause FROM events WHERE exported=0 ORDER BY at LIMIT 50")]))
        elif sys.argv[1] == "ack":
            db.executemany("UPDATE events SET exported=1 WHERE id=?", [(key,) for key in sys.argv[2:]])

"""Persist runs in SQLite so history, replay and baseline comparison work across restarts."""
from __future__ import annotations
import json
import sqlite3
import time

from .. import analytics


def _conn():
    c = sqlite3.connect(analytics.DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS runs(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, agent TEXT, agent_label TEXT, profile TEXT, label TEXT,
        summary TEXT, gate TEXT, payload TEXT)""")
    return c


def save(run: dict, label: str = "") -> int:
    with _conn() as c:
        cur = c.execute("INSERT INTO runs(ts,agent,agent_label,profile,label,summary,gate,payload) VALUES(?,?,?,?,?,?,?,?)",
                        (time.time(), run["agent"], run["agent_label"], run["profile"], label,
                         json.dumps(run["summary"]), json.dumps(run["gate"]), json.dumps(run)))
        return cur.lastrowid


def list_runs() -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT id,ts,agent,agent_label,profile,label,summary,gate FROM runs ORDER BY id DESC").fetchall()
    return [{"id": r["id"], "ts": r["ts"], "agent": r["agent"], "agent_label": r["agent_label"], "profile": r["profile"],
             "label": r["label"], "summary": json.loads(r["summary"]), "verdict": json.loads(r["gate"])["verdict"]} for r in rows]


def get(run_id: int) -> dict | None:
    with _conn() as c:
        r = c.execute("SELECT payload,id,label,ts FROM runs WHERE id=?", (run_id,)).fetchone()
    if not r:
        return None
    run = json.loads(r["payload"]); run["id"] = r["id"]; run["label"] = r["label"]; run["ts"] = r["ts"]
    return run


def clear():
    with _conn() as c:
        c.execute("DELETE FROM runs")

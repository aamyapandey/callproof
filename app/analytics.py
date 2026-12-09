"""Turn logging (SQLite) and the metrics a PM would watch for a voice agent."""
from __future__ import annotations
import os
import sqlite3
import statistics
import time

DB_PATH = os.getenv("VOICEDESK_DB", os.path.join(os.path.dirname(__file__), "..", "data", "voicedesk.db"))
SUCCESS = {"booked", "cancelled", "info"}


def _conn(path: str | None = None):
    c = sqlite3.connect(path or DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS turns(
        id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, ts REAL, user_text TEXT, reply TEXT,
        intent TEXT, latency_ms REAL, fallback INTEGER, tools TEXT, outcome TEXT, done INTEGER)""")
    return c


def log_turn(session_id, user_text, reply, intent, latency_ms, fallback, tools, outcome, done, path=None):
    with _conn(path) as c:
        c.execute("INSERT INTO turns(session_id,ts,user_text,reply,intent,latency_ms,fallback,tools,outcome,done) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (session_id, time.time(), user_text, reply, intent, latency_ms, int(fallback), ",".join(tools), outcome, int(done)))


def reset(path=None):
    with _conn(path) as c:
        c.execute("DELETE FROM turns")


def _pct(vals, p):
    if not vals:
        return 0.0
    vals = sorted(vals)
    return vals[min(len(vals) - 1, int(round(p * (len(vals) - 1))))]


def compute(rows: list[dict]) -> dict:
    """rows: turn dicts. Pure function so eval and API share the same definitions."""
    sessions: dict[str, list[dict]] = {}
    for r in rows:
        sessions.setdefault(r["session_id"], []).append(r)
    n_sessions = len(sessions)
    outcomes = {}
    turns_to_success = []
    for sid, ts in sessions.items():
        # the session outcome is the last outcome recorded (a later handoff overrides an earlier success)
        out = next((t["outcome"] for t in reversed(ts) if t["outcome"]), None)
        outcomes[sid] = out or "abandoned"
        if out in SUCCESS:
            idx = next(i for i, t in enumerate(ts, 1) if t["outcome"] == out)
            turns_to_success.append(idx)
    lat = [r["latency_ms"] for r in rows]
    counts = {k: sum(1 for v in outcomes.values() if v == k) for k in ["booked", "cancelled", "info", "escalated", "abandoned"]}
    div = lambda a, b: round(a / b, 3) if b else 0.0
    return {
        "sessions": n_sessions,
        "turns": len(rows),
        "outcomes": counts,
        "task_success_rate": div(sum(counts[k] for k in SUCCESS), n_sessions),
        "containment_rate": div(n_sessions - counts["escalated"], n_sessions),
        "escalation_rate": div(counts["escalated"], n_sessions),
        "abandon_rate": div(counts["abandoned"], n_sessions),
        "fallback_rate": div(sum(r["fallback"] for r in rows), len(rows)),
        "avg_turns_per_session": round(len(rows) / n_sessions, 2) if n_sessions else 0.0,
        "avg_turns_to_success": round(statistics.mean(turns_to_success), 2) if turns_to_success else 0.0,
        "latency_p50_ms": round(_pct(lat, 0.5), 1),
        "latency_p95_ms": round(_pct(lat, 0.95), 1),
    }


def metrics(path=None) -> dict:
    with _conn(path) as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM turns ORDER BY id")]
    m = compute(rows)
    m["recent"] = [{k: r[k] for k in ("session_id", "user_text", "reply", "intent", "latency_ms", "outcome")} for r in rows[-15:]][::-1]
    return m

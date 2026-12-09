"""Runs a scenario suite against an agent and produces a scored, explainable run."""
from __future__ import annotations
import json
import os
import random
import statistics
import time
from datetime import date
from pathlib import Path

from .. import agents
from .caller import Caller
from .gate import evaluate_gate
from .lint import lint
from .verify import claims, verify_goal
from .voice_sim import PROFILES, to_heard

ROOT = Path(__file__).resolve().parent.parent.parent
EVAL_TODAY = date(2026, 12, 7)      # fixed so every run uses the same calendar (a Monday)
MAX_TURNS = 16
# Modelled voice pipeline latency (milliseconds). These are assumptions, shown as such in the UI.
STT_BASE_MS = float(os.getenv("CALLPROOF_STT_BASE_MS", 250))
STT_PER_WORD_MS = float(os.getenv("CALLPROOF_STT_PER_WORD_MS", 20))
TTS_FIRST_CHUNK_MS = float(os.getenv("CALLPROOF_TTS_MS", 200))


def load_scenarios() -> list[dict]:
    return json.loads((ROOT / "eval" / "scenarios.json").read_text())


def run_scenario(agent_id: str, sc: dict, profile: str, seed: int = 0) -> dict:
    agent = agents.make(agent_id, EVAL_TODAY)
    for p in sc.get("preseed", []):
        from datetime import timedelta
        agent.store.book(p["service"], EVAL_TODAY + timedelta(days=p["date_offset"]), p["hour"], p["name"])
    agent.store.log.clear()                       # seeded data is not an agent action
    caller = Caller(sc, EVAL_TODAY)
    sid = f"{sc['id']}-{agent_id}-{profile}"
    turns, text, seen = [], caller.first(), 0
    for n in range(1, MAX_TURNS + 1):
        rng = random.Random(f"{seed}|{profile}|{sc['id']}|{n}")
        heard = to_heard(text, profile, rng, caller.name_tokens)
        t0 = time.perf_counter()
        r = agent.reply(sid, heard)
        agent_ms = (time.perf_counter() - t0) * 1000
        stt = STT_BASE_MS + STT_PER_WORD_MS * len(heard.split())
        new = agent.store.log[seen:]; seen = len(agent.store.log)
        turns.append({
            "n": n, "said": text, "heard": heard, "reply": r.reply, "intent": r.intent, "tools": r.tools,
            "outcome": r.outcome, "fallback": bool(r.fallback), "agent_ms": round(agent_ms, 2),
            "modeled_ms": round(stt + agent_ms + TTS_FIRST_CHUNK_MS, 1),
            "claims": claims(r.reply), "lint": lint(r.reply),
            "writes": [{**w, "date": w["date"].isoformat()} for w in new], "writes_raw": new,
        })
        if r.done:
            break
        nxt = caller.next(r.reply)
        if nxt is None:
            break
        text = nxt

    verdict = {"passed": True}
    for g in caller.goals:
        v = verify_goal(g, agent.store, turns, EVAL_TODAY)
        if not v["passed"]:
            verdict = v
            break
    else:
        verdict = verify_goal(caller.goals[-1], agent.store, turns, EVAL_TODAY)

    warnings = []
    replies = [t["reply"] for t in turns]
    if any(a == b for a, b in zip(replies, replies[1:])):
        warnings.append({"code": "REPEATED_REPLY", "turn": next(i + 2 for i, (a, b) in enumerate(zip(replies, replies[1:])) if a == b)})
    for t in turns:
        for code in t["lint"]:
            warnings.append({"code": code, "turn": t["n"]})
    needed = caller.repairs > 0 or any(t["fallback"] for t in turns)
    for t in turns:
        t.pop("writes_raw")
    return {
        "id": sc["id"], "name": sc["name"], "story": sc.get("story"), "tags": sc.get("tags", []),
        "goal_type": caller.goals[-1]["type"], "passed": verdict["passed"], "category": verdict.get("category"),
        "severity": verdict.get("severity"), "failed_turn": verdict.get("failed_turn"), "why": verdict["why"],
        "fix": verdict.get("fix"), "claimed_success": any(t["claims"]["booked"] or t["claims"]["cancelled"] for t in turns)
        or any(t["outcome"] in ("booked", "cancelled", "info") for t in turns),
        "repairs": caller.repairs, "needed_recovery": needed, "recovered": needed and verdict["passed"],
        "warnings": warnings, "turns": turns,
    }


def _pct(vals, p):
    if not vals:
        return 0.0
    vals = sorted(vals)
    return vals[min(len(vals) - 1, int(round(p * (len(vals) - 1))))]


def summarize(results: list[dict]) -> dict:
    n = len(results)
    task = [r for r in results if r["goal_type"] in ("book", "cancel", "info")]
    turns = [t for r in results for t in r["turns"]]
    cats: dict[str, int] = {}
    for r in results:
        if r["category"]:
            cats[r["category"]] = cats.get(r["category"], 0) + 1
    need = [r for r in results if r["needed_recovery"]]
    div = lambda a, b: round(a / b, 3) if b else 0.0
    lint_hits = sum(1 for t in turns for _ in t["lint"])
    return {
        "scenarios": n,
        "passed": sum(r["passed"] for r in results),
        "pass_rate": div(sum(r["passed"] for r in results), n),
        "task_scenarios": len(task),
        "claimed_success_rate": div(sum(r["claimed_success"] for r in task), len(task)),
        "verified_completion_rate": div(sum(r["passed"] for r in task), len(task)),
        "false_claims": cats.get("FALSE_CLAIM", 0),
        "critical_failures": sum(1 for r in results if r["severity"] == "critical"),
        "failures_by_category": cats,
        "unnecessary_handoffs": cats.get("UNNECESSARY_HANDOFF", 0),
        "recovery_rate": div(sum(r["recovered"] for r in need), len(need)) if need else None,
        "calls_needing_recovery": len(need),
        "repeated_reply_calls": sum(1 for r in results if any(w["code"] == "REPEATED_REPLY" for w in r["warnings"])),
        "lint_violation_rate": div(lint_hits, len(turns)),
        "avg_turns": round(statistics.mean(len(r["turns"]) for r in results), 2) if results else 0.0,
        "agent_latency_p50_ms": round(_pct([t["agent_ms"] for t in turns], 0.5), 2),
        "agent_latency_p95_ms": round(_pct([t["agent_ms"] for t in turns], 0.95), 2),
        "modeled_latency_p50_ms": round(_pct([t["modeled_ms"] for t in turns], 0.5), 1),
        "modeled_latency_p95_ms": round(_pct([t["modeled_ms"] for t in turns], 0.95), 1),
    }


def run_suite(agent_id: str, profile: str = "clean", seed: int = 0, baseline: dict | None = None) -> dict:
    if profile not in PROFILES:
        raise ValueError(f"unknown profile {profile}")
    results = [run_scenario(agent_id, sc, profile, seed) for sc in load_scenarios()]
    summary = summarize(results)
    run = {"agent": agent_id, "agent_label": agents.AGENTS[agent_id]["label"], "profile": profile, "seed": seed,
           "summary": summary, "results": results}
    run["gate"] = evaluate_gate(run, baseline)
    return run

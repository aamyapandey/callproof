"""Compare two runs (baseline vs candidate): what improved, what regressed, and should the candidate ship."""
from __future__ import annotations

from .gate import evaluate_gate

METRICS = [
    ("verified_completion_rate", "Verified completion", True),
    ("claimed_success_rate", "Agent-reported success", True),
    ("false_claims", "False claims", False),
    ("critical_failures", "Critical failures", False),
    ("unnecessary_handoffs", "Unnecessary handoffs", False),
    ("recovery_rate", "Recovery rate", True),
    ("lint_violation_rate", "Voice lint violations per reply", False),
    ("modeled_latency_p95_ms", "Latency p95 (modelled, ms)", False),
    ("avg_turns", "Avg turns per call", False),
]


def compare(base: dict, cand: dict) -> dict:
    rows = []
    for key, label, higher_better in METRICS:
        a, b = base["summary"].get(key), cand["summary"].get(key)
        delta = None if a is None or b is None else round(b - a, 3)
        better = None if delta in (None, 0) else (delta > 0) == higher_better
        rows.append({"metric": label, "baseline": a, "candidate": b, "delta": delta, "better": better})
    bmap = {r["id"]: r for r in base["results"]}
    changes = {"fixed": [], "regressed": [], "still_failing": [], "still_passing": []}
    for r in cand["results"]:
        b = bmap.get(r["id"])
        if not b:
            continue
        item = {"id": r["id"], "name": r["name"], "category": r["category"], "baseline_category": b["category"]}
        if r["passed"] and not b["passed"]:
            changes["fixed"].append(item)
        elif b["passed"] and not r["passed"]:
            changes["regressed"].append(item)
        elif not r["passed"]:
            changes["still_failing"].append(item)
        else:
            changes["still_passing"].append(item)
    return {"metrics": rows, "changes": changes, "gate": evaluate_gate(cand, base)}

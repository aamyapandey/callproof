"""Release gate: turns metrics into a ship / hold decision a product team can act on."""
from __future__ import annotations

THRESHOLDS = {
    "verified_completion_rate": 0.90,    # at least
    "critical_failures": 0,              # at most
    "unnecessary_handoffs": 1,           # at most (of 17 scenarios)
    "modeled_latency_p95_ms": 1500,      # at most
    "lint_violation_rate": 0.05,         # at most
    "regressions": 0,                    # at most, only when a baseline is given
}


def regressions(run: dict, baseline: dict | None) -> list[str]:
    if not baseline:
        return []
    base = {r["id"]: r["passed"] for r in baseline["results"]}
    return [r["id"] for r in run["results"] if base.get(r["id"]) and not r["passed"]]


def evaluate_gate(run: dict, baseline: dict | None = None) -> dict:
    s = run["summary"]
    checks = [
        dict(name="Verified completion", value=s["verified_completion_rate"], rule=f">= {THRESHOLDS['verified_completion_rate']}",
             ok=s["verified_completion_rate"] >= THRESHOLDS["verified_completion_rate"]),
        dict(name="Critical failures (false claims, wrong details, unwanted actions)", value=s["critical_failures"], rule="= 0",
             ok=s["critical_failures"] <= THRESHOLDS["critical_failures"]),
        dict(name="Unnecessary handoffs", value=s["unnecessary_handoffs"], rule=f"<= {THRESHOLDS['unnecessary_handoffs']}",
             ok=s["unnecessary_handoffs"] <= THRESHOLDS["unnecessary_handoffs"]),
        dict(name="Latency p95 (modelled end to end, ms)", value=s["modeled_latency_p95_ms"], rule=f"<= {THRESHOLDS['modeled_latency_p95_ms']}",
             ok=s["modeled_latency_p95_ms"] <= THRESHOLDS["modeled_latency_p95_ms"]),
        dict(name="Voice UX lint violations per reply", value=s["lint_violation_rate"], rule=f"<= {THRESHOLDS['lint_violation_rate']}",
             ok=s["lint_violation_rate"] <= THRESHOLDS["lint_violation_rate"]),
    ]
    if baseline:
        reg = regressions(run, baseline)
        checks.append(dict(name="Regressions vs baseline", value=len(reg), rule="= 0", ok=len(reg) <= THRESHOLDS["regressions"], detail=reg))
    failed = [c["name"] for c in checks if not c["ok"]]
    return {"verdict": "SHIP" if not failed else "HOLD", "checks": checks, "blockers": failed}

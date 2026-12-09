"""Run the CallProof suite from the command line (no server needed).

    python eval/run_eval.py                    # V0, V1, V2 on clean, mild and heavy noise; writes eval/report.md
    python eval/run_eval.py --agents v1_rules --profiles clean
    python eval/run_eval.py --fail-on-hold     # exit 1 if any selected run is blocked (use in CI)
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.evaluation.runner import run_suite   # noqa: E402
from app.evaluation.compare import compare     # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agents", default="v0_flawed,v1_rules,v2_rules")
    ap.add_argument("--profiles", default="clean,mild,heavy")
    ap.add_argument("--fail-on-hold", action="store_true")
    a = ap.parse_args()
    agents, profiles = a.agents.split(","), a.profiles.split(",")
    runs = {(ag, p): run_suite(ag, p) for ag in agents for p in profiles}

    L = ["# CallProof evaluation report", "",
         "Scenarios are run by a goal-driven simulated caller. Speech recognition noise is simulated. "
         "Verified completion is judged from the backend log, not from what the agent says.", "",
         "| Agent | Noise | Verified completion | Agent-reported success | False claims | Critical | Recovery rate | Latency p95 (modelled ms) | Gate |",
         "|---|---|---|---|---|---|---|---|---|"]
    for (ag, p), r in runs.items():
        s = r["summary"]
        rec = "n/a" if s["recovery_rate"] is None else f"{s['recovery_rate']:.0%}"
        L.append(f"| {r['agent_label']} | {p} | {s['verified_completion_rate']:.0%} | {s['claimed_success_rate']:.0%} | {s['false_claims']} | "
                 f"{s['critical_failures']} | {rec} | {s['modeled_latency_p95_ms']} | **{r['gate']['verdict']}** |")
    for ag in agents:
        for p in profiles:
            fails = [x for x in runs[(ag, p)]["results"] if not x["passed"]]
            if fails:
                L += ["", f"### Failures: {runs[(ag, p)]['agent_label']} / {p} noise", ""]
                L += [f"- **{x['id']} {x['name']}**: {x['category']} at turn {x['failed_turn']}. {x['why']}" for x in fails]
    if len(agents) > 1:
        L += ["", "## Version comparison (each agent against the previous one)", ""]
        for p in profiles:
            for prev, cur in zip(agents, agents[1:]):
                c = compare(runs[(prev, p)], runs[(cur, p)])
                L.append(f"- **{runs[(cur, p)]['agent_label']} vs {runs[(prev, p)]['agent_label']} ({p} noise):** "
                         f"fixed {len(c['changes']['fixed'])}, regressed {len(c['changes']['regressed'])}, gate **{c['gate']['verdict']}**")
    text = "\n".join(L) + "\n"
    (ROOT / "eval" / "report.md").write_text(text)
    print(text)
    if a.fail_on_hold and any(r["gate"]["verdict"] == "HOLD" for r in runs.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()

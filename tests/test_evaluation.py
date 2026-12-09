import random
from datetime import date

from app.evaluation import store
from app.evaluation.caller import Caller, day_phrase, hour_phrase
from app.evaluation.compare import compare
from app.evaluation.gate import evaluate_gate
from app.evaluation.lint import lint
from app.evaluation.runner import EVAL_TODAY, load_scenarios, run_scenario, run_suite
from app.evaluation.taxonomy import TAXONOMY
from app.evaluation.verify import claims
from app.evaluation.voice_sim import to_heard


def scenario(sid):
    return next(s for s in load_scenarios() if s["id"] == sid)


def test_claim_detection():
    assert claims("Done. Your checkup is booked for tomorrow at 2 PM.")["booked"]
    assert claims("Your appointment is cancelled.")["cancelled"]
    assert not claims("Shall I cancel it?")["cancelled"]
    assert not claims("I couldn't find a booking under that name.")["booked"]


def test_false_claim_is_caught_by_backend_verification():
    """The whole point of CallProof: the agent says 'cancelled', the backend disagrees."""
    r = run_scenario("v0_flawed", scenario("S11"), "clean")
    assert not r["passed"] and r["category"] == "FALSE_CLAIM" and r["severity"] == "critical"
    assert r["claimed_success"] is True
    assert "still in the backend" in r["why"]
    assert r["fix"] == TAXONOMY["FALSE_CLAIM"]["fix"]


def test_v0_books_over_a_taken_slot_and_claims_success():
    r = run_scenario("v0_flawed", scenario("S03"), "clean")
    assert r["category"] == "FALSE_CLAIM" and "no booking" in r["why"]


def test_v0_never_escalates():
    r = run_scenario("v0_flawed", scenario("S16"), "clean")
    assert r["category"] == "MISSED_ESCALATION"


def test_v1_passes_every_scenario_with_clean_audio():
    run = run_suite("v1_rules", "clean")
    assert run["summary"]["passed"] == run["summary"]["scenarios"]
    assert run["gate"]["verdict"] == "SHIP"


def test_noise_is_deterministic_and_changes_names():
    a = to_heard("my name is Priya Sharma", "heavy", random.Random("x"), {"Priya", "Sharma"})
    b = to_heard("my name is Priya Sharma", "heavy", random.Random("x"), {"Priya", "Sharma"})
    assert a == b
    assert to_heard("my name is Priya", "clean", random.Random("x"), {"Priya"}) == "my name is Priya"


def test_spelled_letters_are_not_corrupted():
    out = to_heard("P R I Y A, S H A R M A", "heavy", random.Random("z"), {"Priya"})
    assert out == "P R I Y A, S H A R M A"


def test_noise_hurts_v1_and_spell_back_helps_v2():
    v1 = run_suite("v1_rules", "mild")["summary"]["verified_completion_rate"]
    v2 = run_suite("v2_rules", "mild")["summary"]["verified_completion_rate"]
    assert v1 < 1.0 and v2 > v1


def test_lint_rules():
    assert lint("Sure.") == []
    assert "VL01_TOO_LONG" in lint(" ".join(["word"] * 40))
    assert "VL02_MULTI_QUESTION" in lint("What day? What time?")
    assert "VL03_NOT_SPEAKABLE" in lint("**Booked** see https://x.com")


def test_gate_blocks_v0_and_reports_blockers():
    run = run_suite("v0_flawed", "clean")
    assert run["gate"]["verdict"] == "HOLD"
    assert any("Critical failures" in b for b in run["gate"]["blockers"])


def test_compare_lists_fixed_scenarios_and_flags_regressions():
    v0, v1 = run_suite("v0_flawed", "clean"), run_suite("v1_rules", "clean")
    fixed = {x["id"] for x in compare(v0, v1)["changes"]["fixed"]}
    assert {"S03", "S10", "S11", "S16"} <= fixed
    back = compare(v1, v0)                       # going backwards: regressions must block the release
    assert {x["id"] for x in back["changes"]["regressed"]} >= {"S11"}
    assert back["gate"]["verdict"] == "HOLD" and "Regressions vs baseline" in back["gate"]["blockers"]


def test_caller_adapts_to_what_the_agent_asks():
    sc = {"openings": ["I want to book"], "goals": [{"type": "book", "service": "cleaning", "date_offset": 2, "hour": 13, "name": "Rahul Verma"}]}
    c = Caller(sc, EVAL_TODAY)
    assert c.first() == "I want to book"
    assert c.next("Which day would you like to come in?") == "Wednesday"
    assert c.next("What time works for you?") == "1 pm"
    assert c.next("Can I have your name for the booking?") == "Rahul Verma"
    assert c.next("Just to confirm: a cleaning Wednesday, December 9 at 1 PM for Rahul Verma. Shall I book it?") == "yes"


def test_caller_repairs_a_wrong_readback():
    sc = {"openings": ["x"], "goals": [{"type": "book", "service": "checkup", "date_offset": 1, "hour": 14, "name": "Priya Sharma"}]}
    c = Caller(sc, EVAL_TODAY); c.first()
    out = c.next("Just to confirm: a checkup tomorrow at 2 PM for Pria Sharma. Shall I book it?")
    assert out.startswith("No, that's wrong") and "Priya Sharma" in out


def test_phrase_helpers():
    assert day_phrase(date(2026, 12, 8), EVAL_TODAY) == "tomorrow"
    assert hour_phrase(12) == "noon" and hour_phrase(16) == "4 pm"


def test_run_persistence_roundtrip():
    run = run_suite("v1_rules", "clean")
    rid = store.save(run, "label")
    got = store.get(rid)
    assert got["summary"]["passed"] == run["summary"]["passed"] and got["label"] == "label"
    assert any(r["id"] == rid for r in store.list_runs())

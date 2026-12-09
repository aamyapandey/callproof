from datetime import date

from app.analytics import compute
from app.booking import BookingStore
from app.rules_agent import RulesAgent, parse_date, parse_hour, parse_name

TODAY = date(2026, 12, 7)  # Monday


def test_parse_date():
    assert parse_date("tomorrow", TODAY) == date(2026, 12, 8)
    assert parse_date("on wednesday", TODAY) == date(2026, 12, 9)
    assert parse_date("december 20", TODAY) == date(2026, 12, 20)
    assert parse_date("2026-12-11", TODAY) == date(2026, 12, 11)
    assert parse_date("hello", TODAY) is None


def test_parse_hour():
    assert parse_hour("at 2 pm", False) == 14
    assert parse_hour("10 am", False) == 10
    assert parse_hour("noon", False) == 12
    assert parse_hour("9:30 am", False) == -1       # minutes are not bookable
    assert parse_hour("3", True) == 15               # bare number after "what time?" means afternoon 1 to 8
    assert parse_hour("3", False) is None


def test_parse_name():
    assert parse_name("my name is priya sharma", False) == "Priya Sharma"
    assert parse_name("Rahul", True) == "Rahul"
    assert parse_name("Rahul", False) is None
    assert parse_name("my name is Dev tomorrow", False) == "Dev"


def test_booking_store_prevents_double_booking():
    s = BookingStore(TODAY)
    d = date(2026, 12, 10)
    assert s.book("checkup", d, 10, "A")["ok"]
    r = s.book("cleaning", d, 10, "B")
    assert not r["ok"] and r["error"] == "slot_taken" and 10 not in r["alternatives"]


def test_closed_on_sunday_and_out_of_range():
    s = BookingStore(TODAY)
    assert not s.is_open(date(2026, 12, 13))
    assert not s.is_open(date(2027, 3, 1))


def test_full_booking_and_cancel_flow():
    a = RulesAgent(TODAY)
    r = a.reply("x", "Book a checkup tomorrow at 2 pm, my name is Priya Sharma")
    assert "confirm" in r.reply.lower() and r.outcome is None
    r = a.reply("x", "yes")
    assert r.outcome == "booked"
    assert a.store.find("Priya Sharma")
    a.reply("x", "I want to cancel")
    a.reply("x", "Priya Sharma")
    r = a.reply("x", "yes")
    assert r.outcome == "cancelled" and not a.store.find("Priya Sharma")


def test_taken_slot_offers_alternatives():
    a = RulesAgent(TODAY)
    r = a.reply("x", "Book a checkup tomorrow at 10 am, my name is Sam")
    assert "taken" in r.reply.lower() and "available" in r.reply.lower()


def test_two_fallbacks_escalate_to_human():
    a = RulesAgent(TODAY)
    assert a.reply("x", "purple monkey").fallback
    r = a.reply("x", "dishwasher")
    assert r.outcome == "escalated" and r.done


def test_user_can_ask_for_human_anytime():
    a = RulesAgent(TODAY)
    a.reply("x", "I want to book")
    assert a.reply("x", "let me speak to a human").outcome == "escalated"


def test_metrics_definitions():
    rows = [
        dict(session_id="a", latency_ms=10, fallback=0, outcome=None),
        dict(session_id="a", latency_ms=20, fallback=0, outcome="booked"),
        dict(session_id="b", latency_ms=30, fallback=1, outcome="escalated"),
        dict(session_id="c", latency_ms=40, fallback=0, outcome=None),
    ]
    m = compute(rows)
    assert m["sessions"] == 3
    assert m["task_success_rate"] == round(1 / 3, 3)
    assert m["containment_rate"] == round(2 / 3, 3)      # everything except the escalated call
    assert m["abandon_rate"] == round(1 / 3, 3)
    assert m["fallback_rate"] == 0.25
    assert m["avg_turns_to_success"] == 2

"""Tests the Claude agent's tool loop with a fake client (no network, no API key needed)."""
from datetime import date
from types import SimpleNamespace as NS

from app.llm_agent import ClaudeAgent


class FakeMessages:
    def __init__(self, script):
        self.script = list(script)

    def create(self, **kw):
        return self.script.pop(0)


def make_agent(script):
    a = ClaudeAgent.__new__(ClaudeAgent)
    from app.booking import BookingStore
    a.client = NS(messages=FakeMessages(script))
    a.model = "fake"
    a.today = date(2026, 12, 7)
    a.store = BookingStore(a.today)
    a.histories = {}
    return a


def tool(name, args, id="t1"):
    return NS(type="tool_use", name=name, input=args, id=id)


def text(t):
    return NS(type="text", text=t)


def test_booking_through_tools():
    a = make_agent([
        NS(content=[tool("book_appointment", {"service": "checkup", "date": "2026-12-10", "hour": 14, "name": "Ana"})]),
        NS(content=[text("You're booked for Thursday at 2 PM.")]),
    ])
    r = a.reply("s", "yes please book it")
    assert r.outcome == "booked" and r.tools == ["book_appointment"] and "booked" in r.reply
    assert a.store.find("Ana")


def test_failed_booking_is_not_counted_as_success():
    a = make_agent([
        NS(content=[tool("book_appointment", {"service": "checkup", "date": "2026-12-13", "hour": 14, "name": "Ana"})]),
        NS(content=[text("Sorry, we are closed on Sunday.")]),
    ])
    r = a.reply("s", "book sunday")
    assert r.outcome is None


def test_handoff_ends_call():
    a = make_agent([NS(content=[tool("handoff_to_human", {"reason": "asked"})]), NS(content=[text("Transferring you now.")])])
    r = a.reply("s", "human please")
    assert r.outcome == "escalated" and r.done

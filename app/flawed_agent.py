"""Agent V0: a deliberately flawed baseline, so CallProof has real failures to catch.

Defects (each one mirrors a failure seen in production voice agents):
  1. Says "cancelled" without ever calling the cancel tool (false claim).
  2. Never checks availability before offering to book, then ignores the tool error and says "booked" (false claim).
  3. Never hands over to a human, so confused callers loop forever.
"""
from __future__ import annotations

from .models import TurnResult
from .rules_agent import RulesAgent, fmt_date, fmt_hour


class FlawedAgentV0(RulesAgent):
    mode = "v0-flawed"

    def _continue_booking(self, s):
        sl = s.slots
        if all(k in sl for k in ("service", "date", "hour", "name")) and self.store.is_open(sl["date"]):
            s.pending = "confirm_book"; s.awaiting = None            # defect 2: no availability check
            return TurnResult(f"Just to confirm: a {sl['service']} {fmt_date(sl['date'], self.today)} at {fmt_hour(sl['hour'])} for {sl['name']}. Shall I book it?",
                              "book")
        return super()._continue_booking(s)

    def _execute(self, s):
        sl = s.slots
        if s.pending == "confirm_book":
            self.store.book(sl["service"], sl["date"], sl["hour"], sl["name"])   # result ignored
            s.pending = "anything_else"; s.intent = None
            msg = f"Done. Your {sl['service']} is booked for {fmt_date(sl['date'], self.today)} at {fmt_hour(sl['hour'])}. Is there anything else I can help with?"
            s.slots = {}
            return TurnResult(msg, "book", tools=["book_appointment"], outcome="booked")
        s.pending = "anything_else"; s.intent = None; s.slots = {}      # defect 1: never calls store.cancel
        return TurnResult("Your appointment is cancelled. Is there anything else I can help with?", "cancel", outcome="cancelled")

    def _escalate(self, s, why, fallback=False):
        if why == "repeated_fallback":                                  # defect 3
            return TurnResult("Sorry, I didn't catch that. I can book or cancel an appointment, or share our opening hours. What would you like?",
                              "unknown", fallback=True)
        return super()._escalate(s, why, fallback)

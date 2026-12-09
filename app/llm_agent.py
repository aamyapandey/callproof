"""Claude-powered voice agent using tool calling. Same interface as RulesAgent.

Set ANTHROPIC_API_KEY to use it. The tools hit the same BookingStore, so analytics and eval work the same.
"""
from __future__ import annotations
import json
import os
from datetime import date

from .booking import BookingStore, SERVICES, fmt_date, fmt_hour, HOURS
from .models import TurnResult

SYSTEM = """You are the phone receptionist for a small clinic. You talk to callers by voice.
Rules for a voice channel:
- Keep every reply to one or two short sentences. No lists, markdown, emojis or special characters.
- Ask for only one missing detail at a time (service, day, time, name).
- Say times like "10 AM". Appointments are hourly, 9 AM to 4 PM, Monday to Saturday, closed Sundays.
- Services: checkup, cleaning, consultation.
- Always check availability with a tool before offering a time, and confirm details with the caller before booking.
- If the caller asks for a person, or you cannot help after two attempts, call handoff_to_human.
- Never invent availability, prices or medical advice.
Today's date is {today}."""

TOOLS = [
    {"name": "check_availability", "description": "List free hourly slots on a date (YYYY-MM-DD).",
     "input_schema": {"type": "object", "properties": {"date": {"type": "string"}}, "required": ["date"]}},
    {"name": "book_appointment", "description": "Book an appointment after the caller has confirmed.",
     "input_schema": {"type": "object", "properties": {
         "service": {"type": "string", "enum": SERVICES}, "date": {"type": "string"},
         "hour": {"type": "integer", "description": "24-hour start hour, 9 to 16"}, "name": {"type": "string"}},
         "required": ["service", "date", "hour", "name"]}},
    {"name": "find_booking", "description": "Find upcoming bookings by caller name.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "cancel_appointment", "description": "Cancel the caller's earliest booking, or one on a date, after they confirm.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "date": {"type": "string"}}, "required": ["name"]}},
    {"name": "get_clinic_info", "description": "Opening hours and services.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "handoff_to_human", "description": "Transfer the call to a human team member.",
     "input_schema": {"type": "object", "properties": {"reason": {"type": "string"}}}},
]

OUTCOME_BY_TOOL = {"book_appointment": "booked", "cancel_appointment": "cancelled",
                   "get_clinic_info": "info", "handoff_to_human": "escalated"}


class ClaudeAgent:
    mode = "claude"

    def __init__(self, today: date | None = None, model: str | None = None):
        import anthropic
        self.client = anthropic.Anthropic()
        self.model = model or os.getenv("VOICEDESK_MODEL", "claude-sonnet-5-5")
        self.today = today or date.today()
        self.store = BookingStore(self.today)
        self.histories: dict[str, list] = {}

    def _run_tool(self, name: str, args: dict) -> dict:
        try:
            if name == "check_availability":
                d = date.fromisoformat(args["date"])
                return {"date": args["date"], "free_hours": [fmt_hour(h) for h in self.store.available(d)],
                        "open": self.store.is_open(d)}
            if name == "book_appointment":
                return self.store.book(args["service"], date.fromisoformat(args["date"]), int(args["hour"]), args["name"])
            if name == "find_booking":
                return {"bookings": [{"date": d.isoformat(), "time": fmt_hour(h), "service": b["service"]}
                                     for d, h, b in self.store.find(args["name"])]}
            if name == "cancel_appointment":
                d = date.fromisoformat(args["date"]) if args.get("date") else None
                return self.store.cancel(args["name"], d)
            if name == "get_clinic_info":
                return {"hours": "Monday to Saturday, 9 AM to 5 PM, closed Sundays", "services": SERVICES}
            if name == "handoff_to_human":
                return {"ok": True}
        except (KeyError, ValueError) as e:
            return {"ok": False, "error": f"bad_arguments: {e}"}
        return {"ok": False, "error": "unknown_tool"}

    def reply(self, session_id: str, text: str) -> TurnResult:
        msgs = self.histories.setdefault(session_id, [])
        msgs.append({"role": "user", "content": text})
        tools_used: list[str] = []
        outcome = None
        done = False
        system = SYSTEM.format(today=self.today.strftime("%A %Y-%m-%d"))
        reply_text = "Sorry, something went wrong. Let me transfer you to a team member."
        for _ in range(6):
            resp = self.client.messages.create(model=self.model, max_tokens=300, system=system, tools=TOOLS, messages=msgs)
            msgs.append({"role": "assistant", "content": resp.content})
            calls = [b for b in resp.content if b.type == "tool_use"]
            if not calls:
                reply_text = "".join(b.text for b in resp.content if b.type == "text").strip() or reply_text
                break
            results = []
            for c in calls:
                out = self._run_tool(c.name, dict(c.input))
                tools_used.append(c.name)
                needs_ok = c.name in ("book_appointment", "cancel_appointment")
                if c.name in OUTCOME_BY_TOOL and (out.get("ok") or not needs_ok):
                    outcome = OUTCOME_BY_TOOL[c.name]
                if c.name == "handoff_to_human":
                    done = True
                results.append({"type": "tool_result", "tool_use_id": c.id, "content": json.dumps(out)})
            msgs.append({"role": "user", "content": results})
        intent = {"booked": "book", "cancelled": "cancel", "info": "info", "escalated": "handoff_requested"}.get(outcome or "", "conversation")
        return TurnResult(reply_text, intent, fallback=False, tools=tools_used, outcome=outcome, done=done)

"""Rules-based dialog manager: slot filling, confirmation, fallback and human handoff.

Runs with no API key, so the whole project can be demoed and tested offline.
The same TurnResult interface is implemented by ClaudeAgent in llm_agent.py.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from .booking import BookingStore, SERVICES, HOURS, fmt_date, fmt_hour
from .models import TurnResult

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
NAME_STOP = set(WEEKDAYS + MONTHS + SERVICES + ["and", "for", "on", "at", "tomorrow", "today", "please", "to", "a", "the"])

HANDOFF = re.compile(r"\b(human|real person|representative|operator|speak to (someone|a person)|talk to (someone|a person)|agent please)\b")
CANCEL = re.compile(r"\bcancel")
BOOK = re.compile(r"\b(book|appointment|schedule|reserve|reschedule|come in|slot)\b")
HOURS_Q = re.compile(r"\b(hours|open|close|closing|opening|timings?)\b")
SERVICES_Q = re.compile(r"\b(services|what do you (offer|do)|what can you do)\b")
GREET = re.compile(r"^(hi|hello|hey|good (morning|afternoon|evening))\b")
BYE = re.compile(r"\b(bye|goodbye|that'?s all|nothing else|no thanks|no thank you|nope)\b")
YES = re.compile(r"\b(yes|yeah|yep|yup|sure|correct|confirm|ok|okay|please do|go ahead|sounds good)\b")
NO = re.compile(r"\b(no|nope|nah|change|wrong|not)\b")


@dataclass
class Session:
    intent: str | None = None
    slots: dict = field(default_factory=dict)
    pending: str | None = None      # confirm_book | confirm_cancel | anything_else
    awaiting: str | None = None     # slot we just asked about
    fallbacks: int = 0
    outcome: str | None = None


def parse_date(t: str, today: date) -> date | None:
    if "day after tomorrow" in t:
        return today + timedelta(days=2)
    if "tomorrow" in t:
        return today + timedelta(days=1)
    if re.search(r"\btoday\b", t):
        return today
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", t)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    for i, w in enumerate(WEEKDAYS):
        if re.search(rf"\b{w}\b", t):
            delta = (i - today.weekday()) % 7
            if delta == 0 or "next" in t:
                delta = delta or 7
            return today + timedelta(days=delta)
    m = re.search(rf"\b({'|'.join(MONTHS)})\s+(\d{{1,2}})\b", t) or None
    if m:
        d = _md(MONTHS.index(m[1]) + 1, int(m[2]), today)
        if d:
            return d
    m = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({'|'.join(MONTHS)})\b", t)
    if m:
        return _md(MONTHS.index(m[2]) + 1, int(m[1]), today)
    return None


def _md(month: int, day: int, today: date) -> date | None:
    for yr in (today.year, today.year + 1):
        try:
            d = date(yr, month, day)
        except ValueError:
            return None
        if d >= today:
            return d
    return None


def parse_hour(t: str, bare_ok: bool) -> int | None:
    if "noon" in t:
        return 12
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)", t)
    if m:
        h, mins, ap = int(m[1]), int(m[2] or 0), m[3][0]
        if mins:
            return -1                       # only whole hours are bookable
        if ap == "p" and h < 12:
            h += 12
        if ap == "a" and h == 12:
            h = 0
        return h
    m = re.search(r"\b(\d{1,2}):(\d{2})\b", t)
    if m:
        return int(m[1]) if m[2] == "00" else -1
    if bare_ok:
        m = re.fullmatch(r"\s*(?:at\s+)?(\d{1,2})\s*(?:o'?clock)?\s*", t)
        if m:
            h = int(m[1])
            return h + 12 if 1 <= h <= 8 else h
    return None


def parse_name(raw: str, awaiting_name: bool) -> str | None:
    t = raw.strip()
    pats = [r"(?:my name is|this is|name'?s|it'?s|call me)\s+([A-Za-z]+)(?:\s+([A-Za-z]+))?"]
    if awaiting_name:
        pats += [r"(?:i am|i'm)\s+([A-Za-z]+)(?:\s+([A-Za-z]+))?", r"^([A-Za-z]+)(?:\s+([A-Za-z]+))?[.!]?$"]
    for p in pats:
        m = re.search(p, t, re.I)
        if m and m[1].lower() not in NAME_STOP:
            parts = [m[1]]
            if m.lastindex and m.lastindex >= 2 and m[2] and m[2].lower() not in NAME_STOP:
                parts.append(m[2])
            return " ".join(w.capitalize() for w in parts)
    return None


class RulesAgent:
    mode = "rules"

    def __init__(self, today: date | None = None):
        self.today = today or date.today()
        self.store = BookingStore(self.today)
        self.sessions: dict[str, Session] = {}

    # ---------- public API ----------
    def reply(self, session_id: str, text: str) -> TurnResult:
        s = self.sessions.setdefault(session_id, Session())
        t = text.lower().strip()
        res = self._turn(s, text, t)
        if res.outcome:
            s.outcome = res.outcome
        return res

    # ---------- internals ----------
    def _turn(self, s: Session, raw: str, t: str) -> TurnResult:
        if not t:
            return self._fallback(s)

        if HANDOFF.search(t):
            return self._escalate(s, "handoff_requested")

        if s.pending == "anything_else":
            s.pending = None
            if BYE.search(t) or (NO.search(t) and not BOOK.search(t)):
                return TurnResult("Thanks for calling. Have a great day!", "goodbye", done=True)

        correcting = False
        if s.pending in ("confirm_book", "confirm_cancel"):
            if YES.search(t) and not NO.search(t):
                return self._execute(s)
            if NO.search(t):
                if s.pending == "confirm_cancel":
                    s.pending = None; s.intent = None
                    return TurnResult("No problem, I won't cancel it. Anything else?", "cancel")
                s.pending = None
                correcting = True           # keep what we know; apply whatever the caller changes

        if GREET.match(t) and not (BOOK.search(t) or CANCEL.search(t)):
            s.fallbacks = 0
            return TurnResult("Hello, thanks for calling. I can book or cancel an appointment, or share our opening hours. How can I help?", "greeting")

        if (BYE.search(t) or re.search(r"never ?mind|forget it", t)) and not (BOOK.search(t) or CANCEL.search(t)):
            return TurnResult("No problem. Thanks for calling, have a great day!", "goodbye", done=True)

        # intent
        if CANCEL.search(t):
            s.intent = "cancel"; s.slots = {}
        elif BOOK.search(t) and s.intent != "book":
            s.intent = "book"
        elif HOURS_Q.search(t) and not s.intent:
            s.fallbacks = 0
            return TurnResult("We're open Monday to Saturday, 9 AM to 5 PM, and closed on Sundays.", "hours", outcome="info")
        elif SERVICES_Q.search(t) and not s.intent:
            s.fallbacks = 0
            return TurnResult("We offer a checkup, a cleaning and a consultation. Would you like to book one?", "services", outcome="info")

        # entity extraction
        before = dict(s.slots)
        if s.intent in ("book", "cancel"):
            for sv in SERVICES:
                if sv in t:
                    s.slots["service"] = sv
            d = parse_date(t, self.today)
            if d:
                s.slots["date"] = d
            h = parse_hour(t, bare_ok=s.awaiting == "hour")
            if h is not None and h != -1:
                s.slots["hour"] = h
            n = parse_name(raw, s.awaiting == "name")
            if n:
                s.slots["name"] = n
            if h == -1:     # e.g. "9:30": keep the other details, ask for a whole hour
                s.awaiting = "hour"; s.slots.pop("hour", None)
                return TurnResult("We book on the hour. Which hour works for you, for example 10 AM or 2 PM?", s.intent)

        if correcting and s.slots == before:
            s.awaiting = None
            return TurnResult("No problem. What would you like to change, the day, the time or the name?", "book")
        if s.intent == "book":
            s.fallbacks = 0
            return self._continue_booking(s)
        if s.intent == "cancel":
            s.fallbacks = 0
            return self._continue_cancel(s)
        return self._fallback(s)

    def _continue_booking(self, s: Session) -> TurnResult:
        sl = s.slots
        prompts = {
            "service": "Sure. Would you like a checkup, a cleaning or a consultation?",
            "date": "Which day would you like to come in?",
            "hour": "What time works for you? We book on the hour between 9 AM and 4 PM.",
            "name": "Can I have your name for the booking?",
        }
        if "date" in sl:
            d = sl["date"]
            if not self.store.is_open(d):
                sl.pop("date"); s.awaiting = "date"
                return TurnResult("Sorry, we're closed that day or it's too far ahead. We're open Monday to Saturday within the next two weeks. Which other day suits you?", "book")
        if "hour" in sl and sl["hour"] not in HOURS:
            sl.pop("hour"); s.awaiting = "hour"
            return TurnResult("Our appointments run from 9 AM to 4 PM. What time works for you?", "book")
        for key in ("service", "date", "hour", "name"):
            if key not in sl:
                s.awaiting = key
                return TurnResult(prompts[key], "book")
        free = self.store.available(sl["date"])
        if sl["hour"] not in free:
            s.slots.pop("hour"); s.awaiting = "hour"
            if not free:
                s.slots.pop("date"); s.awaiting = "date"
                return TurnResult(f"{fmt_date(sl['date'], self.today).capitalize()} is fully booked. Which other day works?", "book", tools=["check_availability"])
            opts = ", ".join(fmt_hour(h) for h in free[:3])
            return TurnResult(f"That time is taken. I have {opts} available. Which would you like?", "book", tools=["check_availability"])
        s.pending = "confirm_book"; s.awaiting = None
        return TurnResult(
            f"Just to confirm: a {sl['service']} {fmt_date(sl['date'], self.today)} at {fmt_hour(sl['hour'])} for {sl['name']}. Shall I book it?",
            "book", tools=["check_availability"])

    def _continue_cancel(self, s: Session) -> TurnResult:
        if "name" not in s.slots:
            s.awaiting = "name"
            return TurnResult("Sure, I can help with that. What name is the booking under?", "cancel")
        found = self.store.find(s.slots["name"])
        if not found:
            s.intent = None; s.slots = {}; s.pending = "anything_else"
            return TurnResult("I couldn't find a booking under that name. Is there anything else I can help with?", "cancel", tools=["find_booking"])
        d, h, b = found[0]
        s.slots["date"] = d
        s.pending = "confirm_cancel"
        return TurnResult(f"I found a {b['service']} {fmt_date(d, self.today)} at {fmt_hour(h)}. Shall I cancel it?", "cancel", tools=["find_booking"])

    def _execute(self, s: Session) -> TurnResult:
        sl = s.slots
        if s.pending == "confirm_book":
            r = self.store.book(sl["service"], sl["date"], sl["hour"], sl["name"])
            if not r["ok"]:
                s.pending = None; sl.pop("hour", None); s.awaiting = "hour"
                return TurnResult("Sorry, that slot was just taken. What other time works?", "book", tools=["book_appointment"])
            s.pending = "anything_else"; s.intent = None
            msg = f"Done. Your {sl['service']} is booked for {fmt_date(sl['date'], self.today)} at {fmt_hour(sl['hour'])}. Is there anything else I can help with?"
            s.slots = {}
            return TurnResult(msg, "book", tools=["book_appointment"], outcome="booked")
        r = self.store.cancel(sl["name"], sl.get("date"))
        s.pending = "anything_else"; s.intent = None
        s.slots = {}
        if not r["ok"]:
            return TurnResult("Sorry, I couldn't cancel that. Is there anything else I can help with?", "cancel", tools=["cancel_appointment"])
        return TurnResult("Your appointment is cancelled. Is there anything else I can help with?", "cancel", tools=["cancel_appointment"], outcome="cancelled")

    def _fallback(self, s: Session) -> TurnResult:
        s.fallbacks += 1
        if s.fallbacks >= 2:
            return self._escalate(s, "repeated_fallback", fallback=True)
        return TurnResult("Sorry, I didn't catch that. I can book or cancel an appointment, or share our opening hours. What would you like?",
                          "unknown", fallback=True)

    def _escalate(self, s: Session, why: str, fallback: bool = False) -> TurnResult:
        return TurnResult("Of course. I'm transferring you to a team member now.", why, fallback=fallback,
                          tools=["handoff_to_human"], outcome="escalated", done=True)

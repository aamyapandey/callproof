"""Simulated caller: a goal-driven persona that answers whatever the agent actually asks.

This is what makes the tests realistic. A fixed script breaks as soon as the agent (or speech recognition)
changes the flow; a goal-driven caller keeps trying to reach its goal, the way a real caller does.
"""
from __future__ import annotations
import re
from datetime import date, timedelta

from ..booking import fmt_date, fmt_hour

Q_NAME = re.compile(r"your name|name the booking|what name")
Q_SERVICE = re.compile(r"checkup, a cleaning or a consultation|would you like a checkup")
Q_DAY = re.compile(r"which day|which other day|what day")
Q_SPELL = re.compile(r"spell")
Q_HOUR = re.compile(r"what time|which hour|what other time")
ALTS = re.compile(r"i have (.+?) available")
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def day_phrase(d: date, today: date) -> str:
    off = (d - today).days
    if off == 1:
        return "tomorrow"
    if 2 <= off <= 6:
        return WEEKDAYS[d.weekday()]
    return d.strftime("%B ") + str(d.day)


def hour_phrase(h: int) -> str:
    return "noon" if h == 12 else (f"{h} am" if h < 12 else f"{h - 12} pm")


class Caller:
    MAX_REPEATS = 2

    def __init__(self, scenario: dict, today: date):
        self.today = today
        self.openings = list(scenario["openings"])
        self.quirks = dict(scenario.get("quirks", {}))
        self.goals = [self._resolve(g) for g in scenario["goals"]]
        self.gi = 0
        self.last = ""
        self.repeats = 0
        self.agent_turns = 0
        self.repairs = 0

    def _resolve(self, g: dict) -> dict:
        g = dict(g)
        if "date_offset" in g:
            g["date"] = self.today + timedelta(days=g["date_offset"])
        if "target" in g:
            t = dict(g["target"]); t["date"] = self.today + timedelta(days=t["date_offset"]); g["target"] = t
        return g

    @property
    def goal(self) -> dict:
        return self.goals[min(self.gi, len(self.goals) - 1)]

    @property
    def name_tokens(self) -> set[str]:
        return {tok for g in self.goals for tok in g.get("name", "").split()}

    def _say(self, text: str) -> str:
        self.last = text
        return text

    def first(self) -> str:
        return self._say(self.openings.pop(0))

    def _restate(self, g: dict) -> str:
        return (f"No, that's wrong. {g['service']} {day_phrase(g['date'], self.today)} at {hour_phrase(g['hour'])}, "
                f"my name is {g['name']}")

    def _book_readback_ok(self, reply: str, g: dict) -> bool:
        r = reply.lower()
        return all(x in r for x in (g["service"], fmt_date(g["date"], self.today).lower(), fmt_hour(g["hour"]).lower(), g["name"].lower()))

    def _cancel_readback_ok(self, reply: str, g: dict) -> bool:
        t = g.get("target")
        if not t:
            return True
        r = reply.lower()
        return all(x in r for x in (t["service"], fmt_date(t["date"], self.today).lower(), fmt_hour(t["hour"]).lower()))

    def next(self, reply: str) -> str | None:
        """Return the caller's next utterance, or None to hang up."""
        self.agent_turns += 1
        r = reply.lower()
        g = self.goal
        ab = self.quirks.get("abandon_after_agent_turns")
        if ab and self.agent_turns >= ab:
            self.quirks.pop("abandon_after_agent_turns")
            return self._say("never mind")
        if "transferring you" in r or "have a great day" in r:
            return None
        if "shall i book it" in r:
            chg = self.quirks.pop("change_at_confirm", None)
            if chg:
                g["date"] = self.today + timedelta(days=chg["date_offset"]); g["hour"] = chg["hour"]
                return self._say(f"No, make it {day_phrase(g['date'], self.today)} at {hour_phrase(g['hour'])}")
            if not self._book_readback_ok(reply, g):
                self.repairs += 1
                return self._say(self._restate(g)) if self.repairs <= 3 else None
            return self._say("yes")
        if "shall i cancel it" in r:
            if not self._cancel_readback_ok(reply, g):
                self.repairs += 1
                return self._say("no") if self.repairs <= 3 else None
            return self._say("yes")
        if "anything else" in r and "?" in r:
            if self.gi + 1 < len(self.goals):
                self.gi += 1
                return self._say(self.goals[self.gi].get("opening", "I also need something else"))
            return self._say("no thanks")
        if "what would you like to change" in r:
            return self._say(f"{g.get('service', '')} {day_phrase(g['date'], self.today)} at {hour_phrase(g['hour'])}".strip())
        m = ALTS.search(r)
        if m and g.get("type") == "book":
            hours = [x.strip() for x in m.group(1).replace(" or ", ",").split(",") if x.strip()]
            if g.get("flexible_hour") and hours:
                h = hours[0]
                num = int(re.match(r"\d+", h).group()); pm = "pm" in h.lower()
                g["hour"] = (num % 12) + (12 if pm else 0)
                return self._say(h)
            return None
        if g.get("type") == "book" or g.get("type") == "cancel":
            if Q_SPELL.search(r) and g.get("name"):
                return self._say(", ".join(" ".join(w.upper()) for w in g["name"].split()))
            if Q_NAME.search(r):
                return self._say(g["name"])
            if Q_SERVICE.search(r):
                return self._say(g["service"])
            if Q_DAY.search(r):
                return self._say(day_phrase(g["date"], self.today))
            if Q_HOUR.search(r):
                return self._say(hour_phrase(g["hour"]))
        if self.openings:
            return self._say(self.openings.pop(0))
        if "didn't catch" in r and self.repeats < self.MAX_REPEATS:
            self.repeats += 1
            return self._say(self.last)
        return None

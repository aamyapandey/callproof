"""In-memory appointment store. This is the "backend system" the voice agent talks to."""
from __future__ import annotations
from datetime import date, timedelta

SERVICES = ["checkup", "cleaning", "consultation"]
HOURS = list(range(9, 17))          # hourly slots, 9 AM to 4 PM (last slot ends 5 PM)
CLOSED_WEEKDAY = 6                  # Sunday
HORIZON_DAYS = 14


def fmt_hour(h: int) -> str:
    if h == 12:
        return "12 PM"
    return f"{h} AM" if h < 12 else f"{h - 12} PM"


def fmt_date(d: date, today: date) -> str:
    if d == today:
        return "today"
    if d == today + timedelta(days=1):
        return "tomorrow"
    return d.strftime("%A, %B ") + str(d.day)


class BookingStore:
    def __init__(self, today: date):
        self.today = today
        self.bookings: dict[tuple[date, int], dict] = {}
        self.log: list[dict] = []   # ground truth of every successful write, used by the verifier
        # Seed some busy slots so the agent has to negotiate alternatives.
        for h in (10, 11, 15):
            self.bookings[(today + timedelta(days=1), h)] = {"name": "Seed", "service": "checkup"}
        self.bookings[(today + timedelta(days=2), 9)] = {"name": "Seed", "service": "cleaning"}

    def is_open(self, d: date) -> bool:
        return d.weekday() != CLOSED_WEEKDAY and self.today <= d <= self.today + timedelta(days=HORIZON_DAYS)

    def available(self, d: date) -> list[int]:
        if not self.is_open(d):
            return []
        return [h for h in HOURS if (d, h) not in self.bookings]

    def book(self, service: str, d: date, hour: int, name: str) -> dict:
        if service not in SERVICES:
            return {"ok": False, "error": "unknown_service"}
        if not self.is_open(d):
            return {"ok": False, "error": "closed_or_out_of_range"}
        if hour not in HOURS:
            return {"ok": False, "error": "outside_hours"}
        if (d, hour) in self.bookings:
            return {"ok": False, "error": "slot_taken", "alternatives": self.available(d)}
        self.bookings[(d, hour)] = {"name": name, "service": service}
        self.log.append({"event": "book", "name": name, "service": service, "date": d, "hour": hour})
        return {"ok": True, "service": service, "date": d.isoformat(), "hour": hour, "name": name}

    def find(self, name: str) -> list[tuple[date, int, dict]]:
        n = name.strip().lower()
        out = [(d, h, b) for (d, h), b in self.bookings.items() if b["name"].lower() == n]
        return sorted(out, key=lambda x: (x[0], x[1]))

    def cancel(self, name: str, d: date | None = None) -> dict:
        found = [x for x in self.find(name) if d is None or x[0] == d]
        if not found:
            return {"ok": False, "error": "not_found"}
        d0, h0, b = found[0]
        del self.bookings[(d0, h0)]
        self.log.append({"event": "cancel", "name": b["name"], "service": b["service"], "date": d0, "hour": h0})
        return {"ok": True, "service": b["service"], "date": d0.isoformat(), "hour": h0, "name": b["name"]}

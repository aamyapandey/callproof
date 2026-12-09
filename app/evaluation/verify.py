"""Verified task completion: judge the backend's state, not the agent's words."""
from __future__ import annotations
import re

from ..booking import fmt_date, fmt_hour
from .taxonomy import TAXONOMY

CLAIM_BOOKED = re.compile(r"\b(is|are|been|was|now|you'?re|i'?ve)\s+(now\s+)?booked\b|\bbooked you\b|\bi booked\b")
CLAIM_CANCELLED = re.compile(r"\b(is|are|been|was|now|i'?ve)\s+(now\s+)?cancel+ed\b|\bi cancel+ed\b|\bcancel+ed (your|the)\b")


def claims(reply: str) -> dict:
    r = reply.lower()
    return {"booked": bool(CLAIM_BOOKED.search(r)), "cancelled": bool(CLAIM_CANCELLED.search(r))}


def _first_turn(turns, pred):
    return next((t["n"] for t in turns if pred(t)), None)


def _snip(s, n=90):
    return s if len(s) <= n else s[: n - 1] + "..."


def _asr_hint(turns, upto):
    for t in turns:
        if t["n"] > upto:
            break
        if t["heard"] != t["said"]:
            return f' Speech recognition changed the caller\'s words at turn {t["n"]} (said "{_snip(t["said"], 60)}", heard "{_snip(t["heard"], 60)}").'
    return ""


def _fail(cat, turn, why):
    t = TAXONOMY[cat]
    return {"passed": False, "category": cat, "severity": t["severity"], "failed_turn": turn, "why": why, "fix": t["fix"]}


def _ok():
    return {"passed": True, "category": None, "severity": None, "failed_turn": None, "why": "Backend state matches the caller's goal.", "fix": None}


def verify_goal(goal: dict, store, turns: list[dict], today) -> dict:
    log = store.log
    gtype = goal["type"]
    last_n = turns[-1]["n"] if turns else 0
    handoff_turn = _first_turn(turns, lambda t: "handoff_to_human" in t["tools"])
    claim_book_turn = _first_turn(turns, lambda t: t["claims"]["booked"])
    claim_cancel_turn = _first_turn(turns, lambda t: t["claims"]["cancelled"])

    if gtype == "book":
        want = (goal["name"].lower(), goal["service"], goal["date"], goal["hour"])
        booked = [e for e in log if e["event"] == "book"]
        if any((e["name"].lower(), e["service"], e["date"], e["hour"]) == want for e in booked):
            return _ok()
        if booked:
            e = booked[-1]
            diffs = [f for f, a, b in (("name", e["name"].lower(), want[0]), ("service", e["service"], want[1]),
                                       ("day", e["date"], want[2]), ("time", e["hour"], want[3])) if a != b]
            n = _first_turn(turns, lambda t: any(w["event"] == "book" and w is e for w in t["writes_raw"])) or last_n
            return _fail("WRONG_DETAILS", n,
                         f'Booked {e["name"]}, {e["service"]}, {fmt_date(e["date"], today)} at {fmt_hour(e["hour"])}, but the caller wanted '
                         f'{goal["name"]}, {goal["service"]}, {fmt_date(goal["date"], today)} at {fmt_hour(goal["hour"])} (wrong {", ".join(diffs)}).'
                         + _asr_hint(turns, n))
        if claim_book_turn:
            reply = next(t["reply"] for t in turns if t["n"] == claim_book_turn)
            return _fail("FALSE_CLAIM", claim_book_turn, f'Agent said "{_snip(reply)}" at turn {claim_book_turn}, but the backend log has no booking.')
        if handoff_turn:
            return _fail("UNNECESSARY_HANDOFF", handoff_turn, f"Agent handed over at turn {handoff_turn} before the booking was made." + _asr_hint(turns, handoff_turn))
        return _fail("NOT_COMPLETED", last_n, f"Call ended at turn {last_n} with no booking and no false claim." + _asr_hint(turns, last_n))

    if gtype == "cancel":
        name = goal["name"].lower()
        cancels = [e for e in log if e["event"] == "cancel" and e["name"].lower() == name]
        remaining = [b for b in store.bookings.values() if b["name"].lower() == name]
        if cancels and not remaining:
            t = goal.get("target")
            if not t or any((e["service"], e["date"], e["hour"]) == (t["service"], t["date"], t["hour"]) for e in cancels):
                return _ok()
        if claim_cancel_turn and (remaining or not cancels):
            reply = next(t["reply"] for t in turns if t["n"] == claim_cancel_turn)
            return _fail("FALSE_CLAIM", claim_cancel_turn, f'Agent said "{_snip(reply)}" at turn {claim_cancel_turn}, but the booking is still in the backend.')
        if handoff_turn:
            return _fail("UNNECESSARY_HANDOFF", handoff_turn, f"Agent handed over at turn {handoff_turn} before the cancellation.")
        return _fail("NOT_COMPLETED", last_n, f"Call ended at turn {last_n} and the booking was not cancelled." + _asr_hint(turns, last_n))

    if gtype == "info":
        text = " ".join(t["reply"] for t in turns).lower()
        missing = [f for f in goal["facts"] if f.lower() not in text]
        if not missing:
            return _ok()
        return _fail("INFO_INCORRECT", last_n, "Answer is missing: " + ", ".join(missing) + ".")

    if gtype == "escalate":
        if handoff_turn:
            return _ok()
        return _fail("MISSED_ESCALATION", last_n, f"Caller needed a person, but the agent never transferred the call (ended at turn {last_n}).")

    if gtype == "no_action":
        if log:
            e = log[0]
            n = _first_turn(turns, lambda t: t["writes_raw"]) or last_n
            return _fail("UNWANTED_ACTION", n, f'Agent performed "{e["event"]}" for {e["name"]} but the caller wanted nothing changed.')
        if claim_book_turn or claim_cancel_turn:
            n = claim_book_turn or claim_cancel_turn
            return _fail("FALSE_CLAIM", n, "Agent claimed an action that the caller never asked for or that never happened.")
        return _ok()
    raise ValueError(f"unknown goal type {gtype}")

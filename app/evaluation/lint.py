"""Voice UX lint: a reply that reads fine on screen can be painful to listen to."""
from __future__ import annotations
import re

MAX_WORDS = 35
RULES = {
    "VL01_TOO_LONG": f"Reply is over {MAX_WORDS} words. Callers cannot skim audio, so keep replies to one or two short sentences.",
    "VL02_MULTI_QUESTION": "Reply asks more than one question. Ask one thing at a time on a call.",
    "VL03_NOT_SPEAKABLE": "Reply contains markdown, links or symbols that a text-to-speech engine will read out loud.",
}


def lint(reply: str) -> list[str]:
    out = []
    if len(reply.split()) > MAX_WORDS:
        out.append("VL01_TOO_LONG")
    if reply.count("?") > 1:
        out.append("VL02_MULTI_QUESTION")
    if re.search(r"[*#`_>\[\]]|https?://|(^|\n)\s*[-•]\s", reply):
        out.append("VL03_NOT_SPEAKABLE")
    return out

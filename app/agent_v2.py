"""Agent V2: V1 plus two fixes that CallProof's noisy-call findings pointed to.

  1. Name spell-back: before booking, ask the caller to spell their name (speech recognition mishears names).
  2. Fuzzy booking lookup on cancel, so "Kabi Sethi" still finds "Kabir Sethi".
"""
from __future__ import annotations
import difflib
import re

from .models import TurnResult
from .rules_agent import RulesAgent

NAME_PHRASE = re.compile(r"(my name is|name'?s|this is|call me)\s+[a-z]+(\s+[a-z]+)?", re.I)


class AgentV2(RulesAgent):
    mode = "v2-rules"

    def __init__(self, today=None):
        super().__init__(today)
        original_find = self.store.find

        def fuzzy_find(name: str):
            exact = original_find(name)
            if exact:
                return exact
            n = name.strip().lower()
            hits = [(d, h, b) for (d, h), b in self.store.bookings.items()
                    if difflib.SequenceMatcher(None, n, b["name"].lower()).ratio() >= 0.8]
            return sorted(hits, key=lambda x: (x[0], x[1]))
        self.store.find = fuzzy_find

    def _continue_booking(self, s):
        res = super()._continue_booking(s)
        if res.reply.startswith("Just to confirm") and not s.slots.get("spelled"):
            s.pending = None
            s.awaiting = "spell"
            return TurnResult("Thanks. To be sure I get your name right, could you spell it for me?", "book", tools=res.tools)
        return res

    def _turn(self, s, raw, t):
        if s.awaiting == "spell":
            toks = raw.replace(",", " , ").split()
            letters = [x for x in toks if x != ","]
            if letters and all(len(x) == 1 and x.isalpha() for x in letters):
                words, cur = [], []
                for x in toks:
                    if x == ",":
                        if cur: words.append("".join(cur)); cur = []
                    else:
                        cur.append(x)
                if cur: words.append("".join(cur))
                s.slots["name"] = " ".join(w.capitalize() for w in words)
                s.slots["spelled"] = True
                s.awaiting = None
                return self._continue_booking(s)
            s.slots["spelled"] = True            # caller did not spell; do not ask again
            s.awaiting = None
        elif s.slots.get("spelled"):
            raw = NAME_PHRASE.sub("", raw)       # never let a later misheard name overwrite the spelled one
            t = raw.lower().strip()
        return super()._turn(s, raw, t)

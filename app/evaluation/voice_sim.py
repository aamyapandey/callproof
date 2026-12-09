"""Simulates what a speech recogniser does to a caller's words.

CallProof tests the agent's logic on the TRANSCRIPT it would receive, so we model the main voice-only failure:
the transcript is not what the caller said. Profiles are deterministic (seeded) so runs are repeatable.
"""
from __future__ import annotations
import random
import re

PROFILES = {
    "clean": dict(p_drop=0.0, p_name=0.0, p_hom=0.0, p_split=0.0),
    "mild":  dict(p_drop=0.03, p_name=0.25, p_hom=0.15, p_split=0.05),
    "heavy": dict(p_drop=0.08, p_name=0.50, p_hom=0.35, p_split=0.15),
}
HOMOPHONES = {"2": "to", "two": "to", "4": "for", "four": "for", "one": "won", "ate": "eight"}


def mutate_name(tok: str, rng: random.Random) -> str:
    """Phonetic-style mistakes: Priya -> Pria, Meera -> Mira, Rahul -> Rahool."""
    ops = [
        lambda t: t.replace("ee", "i", 1),
        lambda t: t.replace("y", "i", 1),
        lambda t: re.sub(r"([aeiou])", "", t, count=1) if len(t) > 3 else t,
        lambda t: t.replace("u", "oo", 1),
        lambda t: t[:-1] if len(t) > 3 else t,
        lambda t: t.replace("sh", "s", 1),
    ]
    rng.shuffle(ops)
    for op in ops:
        out = op(tok.lower())
        if out != tok.lower():
            return out.capitalize()
    return tok


def to_heard(text: str, profile: str, rng: random.Random, name_tokens: set[str] | None = None) -> str:
    p = PROFILES[profile]
    if profile == "clean":
        return text
    name_tokens = {n.lower() for n in (name_tokens or set())}
    spelling = sum(1 for x in text.split() if len(x.strip(".,")) == 1 and x.strip(".,").isalpha()) >= 3
    out = []
    for tok in text.split():
        core = tok.strip(".,!?").lower()
        if spelling and len(core) == 1 and core.isalpha():     # letter-by-letter spelling is recognised reliably
            out.append(tok); continue
        if core in name_tokens and rng.random() < p["p_name"]:
            out.append(mutate_name(core, rng)); continue
        if core in HOMOPHONES and rng.random() < p["p_hom"]:
            out.append(HOMOPHONES[core]); continue
        if core in ("pm", "am") and rng.random() < p["p_split"]:
            out.append(core[0] + " " + core[1]); continue
        if rng.random() < p["p_drop"]:
            continue
        out.append(tok)
    return " ".join(out) if out else text

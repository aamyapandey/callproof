from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class TurnResult:
    reply: str
    intent: str = "unknown"
    fallback: bool = False
    tools: list[str] = field(default_factory=list)
    outcome: str | None = None      # booked | cancelled | info | escalated | None
    done: bool = False

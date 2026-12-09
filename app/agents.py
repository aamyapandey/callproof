"""Registry of agents CallProof can test. Add your own by returning an object with .reply(session_id, text) and .store."""
from __future__ import annotations
import os
from datetime import date

from .flawed_agent import FlawedAgentV0
from .agent_v2 import AgentV2
from .rules_agent import RulesAgent

AGENTS = {
    "v0_flawed": {"label": "Agent V0 (flawed baseline)", "factory": lambda today: FlawedAgentV0(today)},
    "v1_rules": {"label": "Agent V1 (rules, fixed)", "factory": lambda today: RulesAgent(today)},
    "v2_rules": {"label": "Agent V2 (name spell-back, fuzzy lookup)", "factory": lambda today: AgentV2(today)},
}


def _claude(today: date):
    from .llm_agent import ClaudeAgent
    return ClaudeAgent(today=today)


if os.getenv("ANTHROPIC_API_KEY"):
    AGENTS["claude"] = {"label": "Claude agent (tool calling)", "factory": _claude}


def make(agent_id: str, today: date):
    return AGENTS[agent_id]["factory"](today)

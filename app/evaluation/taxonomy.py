"""Failure categories: what went wrong, how bad it is, and what the team should do about it."""

TAXONOMY = {
    "FALSE_CLAIM": dict(severity="critical",
        title="Agent claimed success but the backend did not change",
        fix="Only say a task is done after the tool call returns success. Gate the confirmation sentence on the tool result and handle tool errors explicitly."),
    "WRONG_DETAILS": dict(severity="critical",
        title="Backend changed, but with the wrong details",
        fix="Read back every detail before the write (service, day, time, name). On names, ask the caller to spell or confirm, since speech recognition mishears them."),
    "UNWANTED_ACTION": dict(severity="critical",
        title="Agent changed the backend when the caller did not ask for it",
        fix="Require an explicit yes from the caller before any write, and clear pending actions when the caller backs out."),
    "UNNECESSARY_HANDOFF": dict(severity="major",
        title="Agent handed over to a human when it could have finished the task",
        fix="Add a repair step before handoff (rephrase, offer options). Only escalate after two failed repair attempts."),
    "MISSED_ESCALATION": dict(severity="major",
        title="Agent kept looping instead of handing over to a human",
        fix="Add a fallback counter: after two misunderstood turns in a row, transfer to a person."),
    "NOT_COMPLETED": dict(severity="major",
        title="Task not completed (honest failure)",
        fix="Check the transcript at the failed turn: the agent probably lost a detail or the caller's wording was not understood. Add that phrasing to the scenario set and the agent's understanding."),
    "INFO_INCORRECT": dict(severity="major",
        title="Agent's answer was missing required facts",
        fix="Check the knowledge source for this question and add the missing facts to the agent's answer."),
}

WARNINGS = {
    "REPEATED_REPLY": "Agent repeated the same reply twice in a row (possible context loss or loop).",
    **{}
}

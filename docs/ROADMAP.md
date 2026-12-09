# Roadmap

Prioritised by learning value and by what a real team would ask for next. Story IDs refer to [USER_STORIES.md](USER_STORIES.md).

## Shipped
| Version | What shipped |
|---|---|
| v0.1 | VoiceDesk demo: a clinic receptionist voice agent in the browser (Web Speech API), rules agent and Claude agent, live call analytics, 15 tests. |
| v0.2 | Evaluation engine: goal-driven callers, speech-recognition noise, backend verification, failure taxonomy, voice UX lint, release gate, flawed baseline agent. |
| v0.3 | CallProof dashboard: run history, scorecard, failure list with fixes, conversation replay, version comparison, regression detection, Agent V2, CI workflow. |

## Next (the next 2 sprints)
| Item | Why | Story |
|---|---|---|
| Local audio mode: upload a recording, transcribe with a free local speech-to-text model, run the same checks | Closes the biggest honesty gap: noise is simulated today | CP-14 |
| Import real transcripts and map them to backend events | Moves from pre-launch tests to production quality checks | CP-16 |
| Scenario packs for other domains (e-commerce orders, banking) | Shows the platform is not tied to one agent | new |

## Later
| Item | Why | Story |
|---|---|---|
| LLM judge for tone, helpfulness and groundedness, with a rubric | Rules cannot judge open-ended quality | CP-15 |
| Interruption and silence simulation (barge-in, long pauses) | Core voice failure modes not yet covered | new |
| Scenario generation from an agent description | Faster coverage | CP-17 |
| Hosted, multi-user version with auth | Needed for team use | new |

## Not planned
Building a voice agent platform, buying phone numbers, or competing on call volume. The aim is a quality layer, not another voice stack.

## Success measures for the roadmap
- Time from "prompt changed" to "release decision" under 5 minutes.
- Share of production failure types that exist as scenarios (target: every new failure becomes a regression test within a day).
- Zero false claims shipped.

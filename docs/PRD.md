# PRD: CallProof, a quality and release-readiness platform for voice agents

**Status:** v0.3 shipped (prototype) | **Owner:** Aamya Pandey | **Last updated:** December 2026

## 1. Problem
Teams that deploy voice agents often cannot tell whether the agent is doing its job. A call can sound fine while the task silently fails.

Failure patterns teams report (and that CallProof reproduces in its test agent):
- The agent says "your appointment is cancelled", but the cancellation was never executed (**false claim**).
- The agent books the wrong detail because speech recognition misheard a name or a time (**wrong details**).
- The agent loops on a confused caller instead of handing over to a person (**missed escalation**).
- Replies that read fine on screen are too long or unspeakable when read aloud (**voice UX**).
- Nobody notices until customers complain, and a prompt or model change can quietly break something that worked.

Existing commercial testing tools address this space (see [COMPETITOR_ANALYSIS.md](COMPETITOR_ANALYSIS.md)). They are paid, hosted products. CallProof is a free, open, transparent implementation focused on one idea: judge the **outcome in the backend**, then turn the result into a **release decision**.

## 2. Users and jobs to be done
| User | Job to be done |
|---|---|
| Product manager of a voice agent | "Tell me whether this version is safe to ship, and what to fix first." |
| QA / conversation designer | "Cover edge cases (noise, corrections, handoffs) without calling the agent by hand." |
| Engineer | "Show me exactly which turn failed and why, so I can fix it and re-run." |

## 3. Product principles
1. **Outcomes over words.** Success is what changed in the backend, not what the agent said.
2. **Explain every failure:** which turn, what category, why, and what to do next.
3. **A score is not a decision.** The output is SHIP or HOLD with named blockers.
4. **Voice is different from chat.** Test for recognition errors and speakable replies.
5. **Free to run.** No phone number, no paid API required.

## 4. Scope
| In scope (v0.3) | Out of scope (later, see [ROADMAP.md](ROADMAP.md)) |
|---|---|
| Goal-driven simulated callers, 17 scenarios | Real audio and telephony tests |
| Simulated speech-recognition noise (3 profiles) | LLM-as-judge for open-ended quality |
| Verified task completion from the backend log | Production call import and monitoring |
| Failure taxonomy with fix recommendations | Multi-tenant accounts, auth |
| Voice UX lint, modelled latency | Scenario auto-generation |
| Version comparison and regression detection | Hosted deployment |
| Release gate (SHIP / HOLD), CLI and CI use | Red-team and security testing |
| Web dashboard, run history, conversation replay | |

## 5. Metrics
**Signature metric: verified completion rate** = scenarios whose goal is confirmed by the backend log / task scenarios.

| Metric | Definition | Why it matters |
|---|---|---|
| Verified completion | Goal confirmed in backend / task scenarios | Did the agent really do the job? |
| Agent-reported success | Scenarios where the agent said or logged completion | Compared with verified, exposes false claims |
| False claims | Agent claimed success, backend disagrees | The most damaging failure |
| Critical failures | False claims + wrong details + unwanted actions | Release blockers |
| Recovery rate | Calls that needed a repair or fallback and still succeeded / calls that needed one | Resilience to misunderstanding |
| Unnecessary handoffs | Escalations when the task was completable | Hidden cost of giving up too early |
| Voice UX lint rate | Lint violations per reply | Speakability |
| Latency p95 (modelled) | Speech-to-text + agent + text-to-speech, per turn | Natural-feeling conversation |

## 6. Release gate (default thresholds, configurable in `app/evaluation/gate.py`)
Verified completion >= 90%, critical failures = 0, unnecessary handoffs <= 1, modelled latency p95 <= 1,500 ms, lint violations <= 5% of replies, and zero regressions against the chosen baseline.

## 7. Key product decisions
| Decision | Why |
|---|---|
| Test at the transcript level first, audio later | Fast, free and repeatable. Audio adds cost and flakiness. Recognition errors are simulated instead. |
| Goal-driven callers, not fixed scripts | A script breaks when the agent's flow changes. A caller with a goal behaves like a real person. |
| Verify the backend, not the transcript | The agent can sincerely claim what never happened. |
| Seeded noise | Runs must be repeatable, otherwise a "regression" could be luck. |
| Gate thresholds are visible and editable | Teams must be able to argue with the rules. |

## 8. Assumptions and how to validate them
No customer interviews were conducted for this prototype. The problem framing comes from public vendor documentation, an academic paper on voice-testing quality, and hands-on work building conversational agents. To validate before building more:
1. Interview 5 voice-agent builders: how do they test today, and what failure cost them most?
2. Ask whether backend verification is already in their stack (it may be, via mocked tools).
3. Check whether a SHIP / HOLD gate fits their release process or whether they only want dashboards.

## 9. Risks
| Risk | Impact | Mitigation |
|---|---|---|
| Simulated noise is too simple to predict real accuracy | High | Be explicit in the README. Roadmap adds real audio and production call import. |
| Rules-based test agents flatter the platform | Medium | A Claude agent adapter ships in the repo. Results will depend on the model. |
| Thresholds feel arbitrary | Medium | They are visible and editable. Start from the team's own baseline. |
| Modelled latency mistaken for measured latency | Medium | Labelled "modelled" everywhere in the UI and report. |

## 10. Launch criteria for v0.3 (all met)
- All user stories marked Done in [USER_STORIES.md](USER_STORIES.md) have passing tests.
- The flawed baseline agent (V0) is blocked by the gate for the right reasons, and the fixed agent (V2) ships on all three noise profiles.
- A regression is detected and blocks the release when the order of versions is reversed.

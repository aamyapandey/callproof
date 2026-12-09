# User stories, acceptance criteria and delivery plan

Two groups of stories: **Part A** describes the *agent under test* (a clinic receptionist voice agent). Its acceptance criteria are what CallProof's scenarios check. **Part B** describes the *CallProof platform* itself.

Priority uses MoSCoW. Points are relative effort (1, 2, 3, 5, 8). Status is as of v0.3.

## Part A: the agent under test

| ID | Story | Acceptance criteria | Verified by | Priority | Points | Status |
|---|---|---|---|---|---|---|
| US-01 | As a caller, I want the agent to understand what I want, so I do not have to repeat myself. | Greets and recognises book, cancel, hours and services. Unknown input gets a polite re-prompt. | S07, S16 | Must | 3 | Done |
| US-02 | As a caller, I want short spoken replies, so I can follow them by ear. | Replies are 35 words or fewer, one question at a time, no markdown. | Voice lint | Should | 2 | Done |
| US-03 | As a caller, I want to book by giving details in any order, so the call is quick. | Accepts service, day, time and name in one sentence or one at a time. Reads back all four details and books only after a yes. | S01, S02, S07, S09 | Must | 5 | Done |
| US-04 | As a caller, I want the agent to handle unavailable or invalid times. | Offers up to 3 free slots when taken. Explains closed days and the 2-week limit. Asks for a whole hour when given minutes. | S03, S04, S05, S08 | Must | 5 | Done |
| US-05 | As a caller, I want to change my mind, so I do not need to start over. | "No, make it Thursday at 2" updates only what changed. Abandoned calls create no booking. | S06, S17 | Should | 3 | Done |
| US-06 | As a caller, I want to cancel an appointment. | Finds the booking by name, reads it back, cancels only after a yes. Says clearly when no booking exists. | S10, S11, S12 | Must | 3 | Done |
| US-07 | As a caller, I want quick answers about hours and services. | Gives hours (Mon-Sat, 9 AM to 5 PM, closed Sunday) and the 3 services. | S13, S14 | Should | 1 | Done |
| US-08 | As a caller, I want a human when the agent cannot help. | Transfers on request, and after two misunderstood turns in a row. | S15, S16 | Must | 3 | Done |
| US-09 | As a caller, I want my name captured correctly even if it is hard to pronounce. | Asks the caller to spell their name before booking. Cancel lookup tolerates small spelling errors. | S04, S09, S10 under mild and heavy noise | Should | 5 | Done (Agent V2) |

## Part B: the CallProof platform

### Epics
- **E1 Test the agent:** scenarios, simulated callers, noise.
- **E2 Verify outcomes:** backend truth, claims, categories.
- **E3 Decide and compare:** gate, versions, regressions.
- **E4 Inspect and explain:** dashboard, replay, fixes.
- **E5 Make it adoptable:** CLI, CI, docs, extensibility.

| ID | Epic | Story | Acceptance criteria | Verified by | Priority | Points | Status |
|---|---|---|---|---|---|---|---|
| CP-01 | E1 | As a PM, I want a suite of scenarios with a goal each, so coverage is explicit. | 17 scenarios in `eval/scenarios.json`, each with id, goal, tags and linked story. | `test_api` scenarios count | Must | 3 | Done |
| CP-02 | E1 | As a QA engineer, I want the simulated caller to answer what the agent actually asks. | Caller answers service, day, time, name and confirmations. It repeats when not understood and repairs wrong read-backs. | `test_caller_*` | Must | 5 | Done |
| CP-03 | E1 | As a PM, I want to test under speech-recognition noise. | 3 profiles (clean, mild, heavy). Names, numbers and word drops change. Same seed gives the same result. | `test_noise_*` | Must | 5 | Done |
| CP-04 | E2 | As a PM, I want success judged from the backend, not the agent's words. | Per scenario, the backend log is compared with the caller's goal. A claim without a matching write fails. | `test_false_claim_*` | Must | 8 | Done |
| CP-05 | E2 | As an engineer, I want every failure categorised with the failing turn, cause and fix. | 7 categories with severity. Output has turn number, explanation, and recommended fix. Speech-recognition changes are named in the explanation. | `test_v0_*` | Must | 5 | Done |
| CP-06 | E2 | As a conversation designer, I want to flag replies that are bad to listen to. | Lint for length, multiple questions and unspeakable symbols. | `test_lint_rules` | Should | 2 | Done |
| CP-07 | E2 | As a PM, I want to see whether the agent is claiming more than it delivers. | Dashboard shows agent-reported success next to verified completion. | UI check | Must | 2 | Done |
| CP-08 | E3 | As a PM, I want a SHIP or HOLD decision with named blockers. | 5 checks plus regressions, thresholds in one file, each blocker named. | `test_gate_*` | Must | 5 | Done |
| CP-09 | E3 | As a PM, I want to compare two versions. | Metric deltas, scenarios fixed, regressed or still failing, and a gate for the candidate. | `test_compare_*` | Must | 5 | Done |
| CP-10 | E4 | As a PM, I want run history. | Runs are saved with agent, noise, label, summary and verdict. | `test_run_persistence_*` | Should | 3 | Done |
| CP-11 | E4 | As an engineer, I want to replay a failing call. | Turn by turn: what the caller said, what the agent heard, tools called, backend writes, failed turn highlighted. | UI check | Must | 5 | Done |
| CP-12 | E5 | As an engineer, I want to run the suite from the command line and in CI. | `python eval/run_eval.py --fail-on-hold` exits non-zero when blocked. GitHub Actions workflow included. | CI workflow | Should | 3 | Done |
| CP-13 | E5 | As a developer, I want to add my own agent. | Registry in `app/agents.py`. An agent needs `reply()` and a `store`. Claude agent adapter included. | `test_llm_agent.py` | Should | 3 | Done |
| CP-14 | E1 | As a QA engineer, I want real audio tests with a local speech-to-text model. | Upload a recording, transcribe locally, run the same checks. | n/a | Could | 8 | Planned |
| CP-15 | E2 | As a PM, I want an LLM judge for open-ended quality (tone, helpfulness). | Rubric-based scoring with an explanation. | n/a | Could | 8 | Planned |
| CP-16 | E4 | As a PM, I want to import real call transcripts and verify them. | CSV or JSON import, mapped to backend events. | n/a | Could | 8 | Planned |
| CP-17 | E1 | As a QA engineer, I want scenarios generated automatically from an agent description. | Generate edge cases and personas. | n/a | Won't (v1) | 13 | Backlog |

## Delivery plan (2-week sprints)

| Sprint | Goal | Stories |
|---|---|---|
| Sprint 1 | A working agent and basic analytics (the VoiceDesk demo) | US-01 to US-08, CP-10 (first version) |
| Sprint 2 | The verification engine | CP-01 to CP-06, US-09 |
| Sprint 3 | Decisions, comparison and the dashboard | CP-07 to CP-13 |
| Sprint 4 (planned) | Real audio and call import | CP-14, CP-16 |
| Sprint 5 (planned) | LLM judge | CP-15 |

## Definition of done
- Acceptance criteria written before building and met.
- Unit tests for the logic, API tests for the endpoints.
- Dashboard behaviour checked in a browser.
- Documentation and release notes updated.
- CI green, and the current agent passes its own release gate.

# Architecture

```mermaid
flowchart LR
    subgraph Suite
      S[(Scenarios JSON)] --> C[Simulated caller\ngoal-driven]
      N[Noise profile\nclean / mild / heavy] --> C
    end
    C -->|"transcript the agent hears"| A[Agent under test\nV0 / V1 / V2 / Claude]
    A <-->|tool calls| B[(Booking backend\nwith write log)]
    A -->|replies| C
    A --> R[Runner]
    B --> V[Verifier\nbackend log vs goal]
    R --> V
    V --> T[Taxonomy\ncategory, turn, cause, fix]
    R --> L[Voice UX lint]
    R --> M[Metrics + modelled latency]
    T --> G[Release gate\nSHIP / HOLD]
    M --> G
    G --> DB[(SQLite runs)]
    DB --> UI[Dashboard + API]
    DB --> CMP[Compare + regressions]
```

## Components
| Component | File | Responsibility |
|---|---|---|
| Scenarios | `eval/scenarios.json` | 17 call goals with tags and linked stories |
| Simulated caller | `app/evaluation/caller.py` | Pursues a goal, answers questions, repairs wrong read-backs, repeats when not understood, hangs up |
| Noise model | `app/evaluation/voice_sim.py` | Seeded recognition errors: names, homophones, split letters, dropped words |
| Agents | `app/rules_agent.py`, `flawed_agent.py`, `agent_v2.py`, `llm_agent.py` | Versions to compare. Any object with `reply()` and `store` works |
| Backend | `app/booking.py` | Appointment store with a write log, the ground truth |
| Verifier | `app/evaluation/verify.py` | Compares the log with the goal and detects success claims |
| Taxonomy | `app/evaluation/taxonomy.py` | Category, severity and fix text |
| Lint | `app/evaluation/lint.py` | Speakability rules |
| Gate | `app/evaluation/gate.py` | Thresholds and verdict |
| Compare | `app/evaluation/compare.py` | Deltas, fixed and regressed scenarios |
| Storage | `app/evaluation/store.py` | Runs in SQLite |
| API and UI | `app/main.py`, `app/static/callproof.html` | Endpoints and dashboard |

## API
| Endpoint | Purpose |
|---|---|
| `GET /api/agents`, `/api/profiles`, `/api/scenarios` | What can be run |
| `POST /api/runs` | Run a suite: `{agent, profile, label, baseline_id}` |
| `GET /api/runs`, `/api/runs/{id}` | History and full results with transcripts |
| `GET /api/compare?base=&cand=` | Compare two runs |
| `POST /api/chat`, `GET /api/metrics` | Live demo agent and its call analytics |

## Data model (a run)
`run = {agent, profile, seed, summary, gate, results[]}`, and each result has `id, passed, category, severity, failed_turn, why, fix, claimed_success, repairs, recovered, warnings[], turns[]`. Each turn has `said, heard, reply, tools, writes, agent_ms, modeled_ms, claims, lint`.

## Design decisions
1. **Text-first testing.** Transcript-level tests are fast, free and repeatable. Audio is a roadmap item. Recognition errors are simulated so the voice-specific failure is still exercised.
2. **Goal-driven caller.** Fixed scripts broke as soon as the agent changed its questions, or noise changed the flow. The first version of this project used scripts, and the caller was rebuilt around goals for that reason.
3. **Ground truth from a write log.** The backend records every successful write. The verifier never trusts the transcript for success.
4. **Seeded noise.** Seed = profile + scenario + turn, so a difference between two runs is a difference in the agent.
5. **Modelled latency.** Speech-to-text and text-to-speech times are assumptions (constants, overridable by environment variables). Only the agent's own compute is measured, and the UI says so.
6. **Gate thresholds in one file.** They are product decisions, not hidden code.

## Extending
- **Test your own agent:** add an entry to `AGENTS` in `app/agents.py` with a factory returning an object that has `reply(session_id, text)` returning a `TurnResult` and a `store` with a write `log`.
- **Add a scenario:** append to `eval/scenarios.json` with a goal. Goal types: `book`, `cancel`, `info`, `escalate`, `no_action`.
- **Change the gate:** edit `THRESHOLDS` in `app/evaluation/gate.py`.

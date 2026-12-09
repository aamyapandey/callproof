# Competitor analysis

*Researched December 2026 from public vendor pages and docs. Products change quickly, so verify details before quoting them. Several sources are written by vendors and are marketing material.*

## Landscape
Voice-agent testing is an established category. Teams pick between **dedicated testing platforms** and **testing built into a voice platform**.

| Product | Type | What it offers (per public sources) | Source |
|---|---|---|---|
| **Cekura** | Dedicated testing and monitoring | Automated QA across the agent lifecycle: pre-production simulation and evaluation, production call monitoring, CI/CD setup. Generates scenarios with different personas. Works with Pipecat and Telnyx. | [Y Combinator profile](https://www.ycombinator.com/companies/cekura-ai), [Pipecat docs](https://docs.pipecat.ai/pipecat/fundamentals/evaluations/cekura) |
| **Hamming AI** | Dedicated testing and monitoring | Simulated callers ("characters"), thousands of test calls, tests for background noise, long silences and interruptions, production call analytics, prompt management. | [Y Combinator profile](https://ycombinator.com/companies/hamming-ai), [Product Hunt launch](https://producthunt.com/products/hamming-ai-yc-s24) |
| **Vapi** (Test Suites, now Simulations) | Built into a voice platform | An AI tester follows a scripted scenario against your agent, by chat or by voice. Docs recommend chat testing because it is faster. Test Suites is being replaced by Simulations. | [Vapi docs](https://docs.vapi.ai/test/test-suites), [chat testing](https://docs.vapi.ai/test/chat-testing.md) |
| **Retell AI** (Simulation Testing Suite) | Built into a voice platform | Graded test cases of three types: text, audio and transcription. Saved cases are re-run after each change to catch regressions. | [Retell docs](https://docs.retellai.com/test/simulation-testing.md), [buyer's guide](https://www.retellai.com/blog/voice-agent-testing-buyers-guide) (vendor-authored) |
| Research | Academic | A paper on how to measure the quality of voice testing platforms, separating *simulation quality* (realistic test conversations) from *evaluation quality* (judging the agent correctly). | [arXiv 2511.04133](https://arxiv.org/pdf/2511.04133v2) |

## What this means for CallProof
CallProof does **not** claim to be a new category. Commercial tools already do simulation, regression testing and monitoring, and several cover real audio and telephony. CallProof is a learning-grade, open implementation with a sharper edge in three places.

| CallProof emphasis | How it differs |
|---|---|
| **Backend-state verification as the headline metric** | Success is checked against what changed in the system of record. The dashboard puts "agent-reported success" next to "verified completion" so the gap is visible. (Other tools may offer tool-call checks. Compare before claiming parity.) |
| **Release gate** | Metrics roll up into SHIP or HOLD with named blockers and visible thresholds. |
| **Free and transparent** | Runs offline with no account, phone number or API key. All logic is readable in a small codebase. |

## Where CallProof is weaker (and should be honest about it)
| Gap | Commercial tools |
|---|---|
| No real audio or telephony tests | Offer phone-based and audio testing |
| Simple simulated noise | Offer accent, voice and noise variation at scale |
| Rule-based verification only | Use LLM judges for open-ended quality |
| No production call monitoring | Monitor live calls |
| Prototype scale | Run thousands of parallel calls |

## Positioning statement
For product teams shipping voice agents who need to know whether an agent really completed the task, CallProof is an open, free evaluation harness that verifies outcomes in the backend and returns a release decision. Unlike hosted platforms, it runs on a laptop with no phone line. It is a prototype and a teaching tool, not a replacement for production-grade testing.

## How to use this research
Before a real build decision, trial two of the products above on the same scenario and compare: how they define success, how they simulate noise, and how they communicate a release decision.

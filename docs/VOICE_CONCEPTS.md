# Voice agent concepts behind this project

## The pipeline
A voice agent is a chain, and every link can fail:

```
Caller audio -> speech-to-text (STT) -> language model + tools -> text-to-speech (TTS) -> caller audio
```

| Stage | What can go wrong | How CallProof covers it |
|---|---|---|
| Telephony / audio in | Noise, accents, dropouts | Noise profiles (simulated at transcript level) |
| STT | Misheard names, numbers, dropped words | Seeded recognition errors, names mutated |
| Language model + tools | Wrong tool, no tool call, invented claims | Backend verification, false-claim detection |
| Business backend | Slot taken, closed day | Scenarios with unavailable slots, closed days |
| TTS | Long or symbol-heavy text sounds bad | Voice UX lint |
| Turn-taking | Talking over the caller, long pauses | Not simulated yet (roadmap) |

## Latency
Callers hear every delay as silence. The total wait is roughly STT + model + tools + TTS. CallProof's gate uses a **1,500 ms p95 budget as an assumption** (a product choice, not an industry standard), with STT and TTS times modelled as constants. For real numbers, measure on a real call path.

## Turn-taking and barge-in
- **Endpointing:** deciding the caller has finished speaking. Too early cuts them off, too late feels slow.
- **Barge-in:** the caller interrupts, and the agent must stop speaking and listen. The VoiceDesk demo cancels speech when the mic opens. CallProof does not simulate interruptions yet.

## Why names and numbers are risky
Names are unbounded and often unusual, and numbers sound alike ("two" and "to", "fifteen" and "fifty"). Voice agents therefore use **confirmation strategies**:
- **Read-back:** repeat the details and ask for a yes before any write (Agent V1).
- **Spell-back:** ask the caller to spell a name (Agent V2).
- **Fuzzy matching** against known records (Agent V2 on cancel lookup).
- **Fallback channels** such as sending a text message or a link for hard-to-capture data.

## Escalation design
A voice dead end is worse than a chat dead end, because the caller cannot scroll or click away. Good agents count misunderstandings and hand over to a person after a small number (here: two in a row).

## Writing for the ear
Short sentences, one question at a time, no lists or symbols, say "2 PM" and not "14:00". The lint rules encode this.

## Testing without buying a phone number
| Approach | Cost | What it proves |
|---|---|---|
| Transcript-level simulation (this project) | Free | Conversation logic, tools, recovery |
| Browser voice demo (Web Speech API in Chrome or Edge) | Free | The experience with real speech, in a browser |
| Local STT/TTS models | Free, uses your laptop | A real audio path, more setup (roadmap) |
| Telephony provider free trial | Usually trial credit, check current terms | The real phone network path |

## What transcript-level testing cannot tell you
Real accent coverage, background-noise effects on recognition, true latency, and telephony quality. That is why the roadmap starts with local audio mode, and why this prototype's results are a method demonstration, not a statement about real-world accuracy.

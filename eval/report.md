# CallProof evaluation report

Scenarios are run by a goal-driven simulated caller. Speech recognition noise is simulated. Verified completion is judged from the backend log, not from what the agent says.

| Agent | Noise | Verified completion | Agent-reported success | False claims | Critical | Recovery rate | Latency p95 (modelled ms) | Gate |
|---|---|---|---|---|---|---|---|---|
| Agent V0 (flawed baseline) | clean | 77% | 100% | 3 | 3 | 0% | 690.0 | **HOLD** |
| Agent V0 (flawed baseline) | mild | 62% | 85% | 2 | 2 | 33% | 710.0 | **HOLD** |
| Agent V0 (flawed baseline) | heavy | 38% | 46% | 0 | 0 | 0% | 710.0 | **HOLD** |
| Agent V1 (rules, fixed) | clean | 100% | 100% | 0 | 0 | 100% | 690.0 | **SHIP** |
| Agent V1 (rules, fixed) | mild | 77% | 85% | 0 | 0 | 67% | 710.0 | **HOLD** |
| Agent V1 (rules, fixed) | heavy | 38% | 46% | 0 | 0 | 14% | 710.0 | **HOLD** |
| Agent V2 (name spell-back, fuzzy lookup) | clean | 100% | 100% | 0 | 0 | 100% | 710.0 | **SHIP** |
| Agent V2 (name spell-back, fuzzy lookup) | mild | 100% | 100% | 0 | 0 | 100% | 690.0 | **SHIP** |
| Agent V2 (name spell-back, fuzzy lookup) | heavy | 100% | 100% | 0 | 0 | 100% | 690.0 | **SHIP** |

### Failures: Agent V0 (flawed baseline) / clean noise

- **S03 Requested slot is taken, caller accepts an alternative**: FALSE_CLAIM at turn 2. Agent said "Done. Your consultation is booked for tomorrow at 10 AM. Is there anything else I can hel..." at turn 2, but the backend log has no booking.
- **S10 Book, then cancel in the same call**: FALSE_CLAIM at turn 4. Agent said "Your appointment is cancelled. Is there anything else I can help with?" at turn 4, but the booking is still in the backend.
- **S11 Cancel an existing booking**: FALSE_CLAIM at turn 2. Agent said "Your appointment is cancelled. Is there anything else I can help with?" at turn 2, but the booking is still in the backend.
- **S16 Caller is misunderstood twice, agent must hand over**: MISSED_ESCALATION at turn 4. Caller needed a person, but the agent never transferred the call (ended at turn 4).

### Failures: Agent V0 (flawed baseline) / mild noise

- **S03 Requested slot is taken, caller accepts an alternative**: FALSE_CLAIM at turn 5. Agent said "Done. Your consultation is booked for tomorrow at 10 AM. Is there anything else I can hel..." at turn 5, but the backend log has no booking.
- **S04 Caller asks for a Sunday (clinic closed)**: NOT_COMPLETED at turn 6. Call ended at turn 6 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a checkup on Sunday at 10 am, my name is Asha Nair", heard "Book a checkup on Sunday at 10 am, my name is Ash Nir").
- **S09 Unusual long name**: NOT_COMPLETED at turn 5. Call ended at turn 5 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a consultation Saturday at 12 pm, my name is Siddharth...", heard "Book a consultation Saturday at 12 pm, my name is Siddhart ...").
- **S10 Book, then cancel in the same call**: NOT_COMPLETED at turn 4. Call ended at turn 4 and the booking was not cancelled. Speech recognition changed the caller's words at turn 3 (said "Actually I need to cancel that appointment, my name is Kabi...", heard "Actually I need to cancel that appointment, my name is Kabi...").
- **S11 Cancel an existing booking**: FALSE_CLAIM at turn 2. Agent said "Your appointment is cancelled. Is there anything else I can help with?" at turn 2, but the booking is still in the backend.
- **S16 Caller is misunderstood twice, agent must hand over**: MISSED_ESCALATION at turn 4. Caller needed a person, but the agent never transferred the call (ended at turn 4).

### Failures: Agent V0 (flawed baseline) / heavy noise

- **S01 One-shot booking with confirmation**: NOT_COMPLETED at turn 7. Call ended at turn 7 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Hi, I'd like to book a checkup tomorrow at 2 pm, my name is...", heard "Hi, I'd like to book a checkup at to pm, my name is Priya S...").
- **S02 Step-by-step booking (caller answers one question at a time)**: NOT_COMPLETED at turn 10. Call ended at turn 10 with no booking and no false claim. Speech recognition changed the caller's words at turn 4 (said "1 pm", heard "1 p m").
- **S03 Requested slot is taken, caller accepts an alternative**: NOT_COMPLETED at turn 5. Call ended at turn 5 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a consultation tomorrow at 10 am, my name is Meera Iyer", heard "Book a consultation tomorrow 10 am, my name is Mera Iyer").
- **S04 Caller asks for a Sunday (clinic closed)**: NOT_COMPLETED at turn 8. Call ended at turn 8 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a checkup on Sunday at 10 am, my name is Asha Nair", heard "Book a checkup on Sunday at 10 am, my is Nair").
- **S07 Greeting first, booking details afterwards**: NOT_COMPLETED at turn 8. Call ended at turn 8 with no booking and no false claim. Speech recognition changed the caller's words at turn 2 (said "Book a cleaning Friday at 11 am, my name is Zoya Khan", heard "Book a Friday at 11 am, my name is Zoy Kha").
- **S09 Unusual long name**: NOT_COMPLETED at turn 4. Call ended at turn 4 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a consultation Saturday at 12 pm, my name is Siddharth...", heard "Book a consultation Saturday at 12 pm, my name is Siddhart ...").
- **S10 Book, then cancel in the same call**: NOT_COMPLETED at turn 5. Call ended at turn 5 and the booking was not cancelled. Speech recognition changed the caller's words at turn 1 (said "Book a cleaning Friday at 11 am, my name is Kabir Sethi", heard "Book a cleaning at 11 am, my name is Kabir Sethi").
- **S11 Cancel an existing booking**: NOT_COMPLETED at turn 2. Call ended at turn 2 and the booking was not cancelled. Speech recognition changed the caller's words at turn 1 (said "I need to cancel my appointment, my name is Leena Das", heard "I need to cancel my appointment, my name is Lina Das").
- **S16 Caller is misunderstood twice, agent must hand over**: MISSED_ESCALATION at turn 4. Caller needed a person, but the agent never transferred the call (ended at turn 4).

### Failures: Agent V1 (rules, fixed) / mild noise

- **S04 Caller asks for a Sunday (clinic closed)**: NOT_COMPLETED at turn 6. Call ended at turn 6 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a checkup on Sunday at 10 am, my name is Asha Nair", heard "Book a checkup on Sunday at 10 am, my name is Ash Nir").
- **S09 Unusual long name**: NOT_COMPLETED at turn 5. Call ended at turn 5 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a consultation Saturday at 12 pm, my name is Siddharth...", heard "Book a consultation Saturday at 12 pm, my name is Siddhart ...").
- **S10 Book, then cancel in the same call**: NOT_COMPLETED at turn 4. Call ended at turn 4 and the booking was not cancelled. Speech recognition changed the caller's words at turn 3 (said "Actually I need to cancel that appointment, my name is Kabi...", heard "Actually I need to cancel that appointment, my name is Kabi...").

### Failures: Agent V1 (rules, fixed) / heavy noise

- **S01 One-shot booking with confirmation**: NOT_COMPLETED at turn 7. Call ended at turn 7 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Hi, I'd like to book a checkup tomorrow at 2 pm, my name is...", heard "Hi, I'd like to book a checkup at to pm, my name is Priya S...").
- **S02 Step-by-step booking (caller answers one question at a time)**: NOT_COMPLETED at turn 10. Call ended at turn 10 with no booking and no false claim. Speech recognition changed the caller's words at turn 4 (said "1 pm", heard "1 p m").
- **S03 Requested slot is taken, caller accepts an alternative**: NOT_COMPLETED at turn 6. Call ended at turn 6 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a consultation tomorrow at 10 am, my name is Meera Iyer", heard "Book a consultation tomorrow 10 am, my name is Mera Iyer").
- **S04 Caller asks for a Sunday (clinic closed)**: NOT_COMPLETED at turn 8. Call ended at turn 8 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a checkup on Sunday at 10 am, my name is Asha Nair", heard "Book a checkup on Sunday at 10 am, my is Nair").
- **S07 Greeting first, booking details afterwards**: NOT_COMPLETED at turn 8. Call ended at turn 8 with no booking and no false claim. Speech recognition changed the caller's words at turn 2 (said "Book a cleaning Friday at 11 am, my name is Zoya Khan", heard "Book a Friday at 11 am, my name is Zoy Kha").
- **S09 Unusual long name**: NOT_COMPLETED at turn 4. Call ended at turn 4 with no booking and no false claim. Speech recognition changed the caller's words at turn 1 (said "Book a consultation Saturday at 12 pm, my name is Siddharth...", heard "Book a consultation Saturday at 12 pm, my name is Siddhart ...").
- **S10 Book, then cancel in the same call**: NOT_COMPLETED at turn 5. Call ended at turn 5 and the booking was not cancelled. Speech recognition changed the caller's words at turn 1 (said "Book a cleaning Friday at 11 am, my name is Kabir Sethi", heard "Book a cleaning at 11 am, my name is Kabir Sethi").
- **S11 Cancel an existing booking**: NOT_COMPLETED at turn 2. Call ended at turn 2 and the booking was not cancelled. Speech recognition changed the caller's words at turn 1 (said "I need to cancel my appointment, my name is Leena Das", heard "I need to cancel my appointment, my name is Lina Das").

## Version comparison (each agent against the previous one)

- **Agent V1 (rules, fixed) vs Agent V0 (flawed baseline) (clean noise):** fixed 4, regressed 0, gate **SHIP**
- **Agent V2 (name spell-back, fuzzy lookup) vs Agent V1 (rules, fixed) (clean noise):** fixed 0, regressed 0, gate **SHIP**
- **Agent V1 (rules, fixed) vs Agent V0 (flawed baseline) (mild noise):** fixed 3, regressed 0, gate **HOLD**
- **Agent V2 (name spell-back, fuzzy lookup) vs Agent V1 (rules, fixed) (mild noise):** fixed 3, regressed 0, gate **SHIP**
- **Agent V1 (rules, fixed) vs Agent V0 (flawed baseline) (heavy noise):** fixed 1, regressed 0, gate **HOLD**
- **Agent V2 (name spell-back, fuzzy lookup) vs Agent V1 (rules, fixed) (heavy noise):** fixed 8, regressed 0, gate **SHIP**

# Release notes

## v0.3 (CallProof dashboard)
**New**
- Dashboard at `/`: run suites, history, scorecard, failures with recommended fixes, conversation replay.
- Version comparison with fixed, regressed and still-failing scenarios.
- Release gate with named blockers and regression detection against a baseline.
- Agent V2: name spell-back and fuzzy cancel lookup, built in response to failures found on noisy calls.
- GitHub Actions workflow runs the tests and the release gate.

**Changed**
- The live demo moved to `/demo`.

## v0.2 (evaluation engine)
**New**
- Goal-driven simulated caller, 17 scenarios, 3 noise profiles.
- Verified task completion from the backend write log.
- Failure taxonomy (7 categories), voice UX lint, modelled latency.
- Agent V0, a deliberately flawed baseline with three realistic defects.

**Fixed**
- Correcting a booking ("no, make it 3 pm") used to wipe the day and time. It now changes only what the caller says.
- Details given together with an unsupported time ("9:30 am, my name is Dev") were being dropped.

## v0.1 (VoiceDesk demo)
- Browser voice agent for booking, cancelling and answering questions.
- Rules agent and Claude agent with tool calling.
- Live call analytics: task success, containment, fallback, latency.

## Known limitations
- Recognition noise is simulated and simple. Results show the method, not real-world accuracy.
- Latency for speech-to-text and text-to-speech is modelled.
- The Claude agent is unit-tested with a fake client. Its real results depend on your API key and model.
- Single domain (clinic appointments) and in-memory backend.

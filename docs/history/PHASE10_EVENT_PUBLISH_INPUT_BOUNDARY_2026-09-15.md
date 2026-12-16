# Phase 10 — Event Publish Input Boundary

**Date:** 2026-09-15  
**Status:** Complete and locally validated

## Scope

Harden the backend event publish request boundary so event identifiers cannot be empty or whitespace-only and event payload dictionaries are isolated per request.

## Repository evidence

`backend/api/events.py` defines `EventRequest` for `POST /api/v1/events/publish`. Before this slice, `type`, `request_id`, and `provider` were typed only as `str`, allowing blank values to reach `event_manager.publish()`. The request model also used `data: dict = {}`.

## Implementation

`EventRequest` now:

- validates `type`, `request_id`, and `provider` as non-empty strings after trimming whitespace;
- rejects invalid event identifiers through Pydantic validation before `event_manager.publish()` is called;
- uses `Field(default_factory=dict)` for an isolated default `data` dictionary per request.

## Commits

- Production: `5edb2ec7c31c4926f3e617e1a39bb24167093954`
- Tests: `de66608ff48ede263591e820da11e7848ed25c13`

## Local validation evidence

User-provided local validation on 2026-09-15:

```text
python -m unittest tests/test_api_events_input_contract.py
....
Ran 4 tests in 0.012s
OK

python -m compileall -q agent api core main.py

python -m unittest discover -s tests -p 'test_*.py'
...
Ran 286 tests in 1.685s
OK
```

### Result

- Focused event publish input contract: **4/4 PASS**
- Backend full unit suite: **286/286 PASS**
- Backend Python compilation: **PASS**

No event delivery protocol, provider lifecycle, execution protocol, or ActionProtocol semantics were changed; this slice only hardens the existing event publish input boundary.

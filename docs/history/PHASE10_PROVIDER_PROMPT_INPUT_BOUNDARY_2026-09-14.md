# Phase 10 — Provider Prompt Input Boundary

**Date:** 2026-09-14  
**Status:** Complete and locally validated

## Scope

Harden the backend provider prompt request boundary so whitespace-only prompts are rejected before request lifecycle creation/submission.

## Repository evidence

`backend/api/providers.py` defines `PromptRequest` for `POST /api/v1/providers/{provider}/send`. Before this slice, `prompt` was typed only as `str`, allowing an empty or whitespace-only string to reach `request_manager.create()` and `request_worker.submit()`.

## Implementation

`PromptRequest.prompt` now uses a Pydantic field validator that rejects values for which `value.strip()` is empty, with the validation message:

`prompt must be a non-empty string`

Valid prompt values are returned unchanged.

## Commits

- Production: `7c49db8463abb5c6587dd222900c5272a6e81ce5`
- Tests: `9d5c88fcd162054dae679e0c0c006f5ef2f5c609`

## Local validation evidence

User-provided local validation on 2026-09-14:

```text
python -m unittest tests/test_api_provider_prompt_input_contract.py
...
Ran 3 tests in 0.010s
OK

python -m compileall -q agent api core main.py

python -m unittest discover -s tests -p 'test_*.py'
...
Ran 282 tests in 1.662s
OK
```

### Result

- Focused provider prompt contract: **3/3 PASS**
- Backend full unit suite: **282/282 PASS**
- Backend Python compilation: **PASS**

No backend execution protocol, provider lifecycle, or ActionProtocol semantics were changed; this slice only hardens the existing provider prompt input boundary.

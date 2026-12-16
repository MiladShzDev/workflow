# Phase 19 Batch 2 — Intent Understanding & Intake — 2026-09-22

## Status

**PASS — implemented, locally validated, and merged to main.**

- PR #192: Phase 19 Batch 2: Intent Understanding & Intake.
- Validated implementation head: `b4f558dae4e3a830b21f595b7576c5a16094098c`.
- Merge commit: `34cbc070317ce72c8b4ccc84759e48d77950eb35`.

## Scope

Implemented the bounded Intent Understanding layer between Mission Intake and Intelligence:

`User Intent → Intent Intake → Intent Understanding → Intelligence`

The batch adds:
- replaceable `IntentUnderstanding` protocol;
- fail-closed `IntentUnderstandingBoundary`;
- deterministic `DeterministicIntentUnderstanding` baseline;
- explicit `mission:`, `project:`, and `task:` markers;
- conservative `AMBIGUOUS` classification for unmarked natural-language input;
- explicit bounded `acceptance:` criteria parsing;
- request identity preservation and malformed-output rejection;
- composition-root exposure without provider/model selection;
- direct contract and negative-path coverage;
- backend contract documentation.

## Guardrails

The batch does not:
- select or install a provider, model, or local LLM;
- introduce NLP or external model dependencies;
- materialize Mission / Project / ProjectPlan / TaskGraph;
- acquire Workspace, credential, provider-routing, scheduler/runtime, execution, or persistence authority;
- bypass deterministic downstream validation/materialization boundaries.

Mission/project requests without explicit acceptance criteria remain `AMBIGUOUS`; task requests may proceed without acceptance criteria.

## Local validation evidence

Executed locally from `backend` against the validated PR head:

```text
python -m unittest \
  tests.test_intent_understanding_contracts \
  tests.test_mission_intake_contracts \
  tests.test_intelligence_contracts \
  tests.test_software_factory_application_composition_root

Ran 34 tests ... OK

python -m unittest discover -s tests -p 'test_*.py'

Ran 977 tests in 3.918s
OK (skipped=2)

python -m compileall -q agent api core main.py

PASS

git diff --check

PASS
```

The full suite emitted one non-fatal Python 3.14 `ResourceWarning` for implicit `TemporaryDirectory` cleanup; the suite still completed successfully.

## Changed implementation

- `backend/agent/domain/intent_understanding.py`
- `backend/agent/domain/__init__.py`
- `backend/core/agent_container.py`
- `backend/tests/test_intent_understanding_contracts.py`
- `backend/tests/test_software_factory_application_composition_root.py`
- `docs/backend/INTENT_UNDERSTANDING_CONTRACT.md`
- `docs/backend/INTELLIGENCE_CONTRACTS.md`

## Outcome

Batch 2 is complete and merged to `main`. The next bounded scope is **Phase 19 Batch 3 — Mission / Project / ProjectPlan / TaskGraph Materialization**.

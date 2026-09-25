# Phase 22 Batch 229.1 — Generic Project Intent Classification — Local Validation — 2026-09-25

## Scope

Batch 229.1 closes the first identified architecture gap in Batch 229: unprefixed natural-language requests must be semantically classified by the configured Provider before entering autonomous Project orchestration.

The production boundary now distinguishes:

- `PROJECT`
- `TASK`
- `CHAT`
- `QUESTION`
- `AMBIGUOUS`

without a vendor, framework, IDE, language, or domain-specific allowlist.

Only a Provider-classified `PROJECT` with confidence >= 0.75 enters the existing generic Project Planner path. Non-project and low-confidence requests fail closed to the existing ordinary task path.

Provider output remains semantic data only; it does not gain mutation or execution authority.

## Local validation

Developer-machine command:

```bash
python -m unittest \
  tests.test_batch2291_generic_project_intent_classifier \
  tests.test_batch229_generic_autonomous_project \
  tests.test_project_workflow_intent \
  tests.test_semantic_nlu_integration \
  tests.test_natural_language_intent_resolver \
  tests.test_execution_engine_nlu_routing \
  tests.test_request_state_provider_required \
  tests.test_task_runner_project_execution_composition

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **24/24 tests PASS**
- **compileall PASS**
- **git diff --check PASS**

## Evidence covered

- Provider-backed unprefixed project classification without domain allowlists.
- Provider-backed chat classification.
- Explicit connected-Provider requirement.
- Unprefixed project admission into generic Project planning.
- Non-project requests remaining outside Project Planner.
- Low-confidence Project classification failing closed.
- Existing autonomous-project regression coverage.
- Existing semantic NLU, intent resolver, execution routing, Provider-required, and TaskRunner composition regressions.

## Implementation head

- PR: #230
- Branch: `phase22-batch229-generic-autonomous-project-orchestration`
- Validated head: `e29d162e7a274d0702ca74a9a2c037711bec618c`
- Base: `dbfed9701266a7fbaba0d46ac7d6c03f71c0f361`
- PR remains **open / Draft / unmerged** pending real Desktop E2E acceptance.

## Acceptance status

**PASS — Batch 229.1 local validation complete.**

This evidence does not by itself close Batch 229 or Phase 22. The next acceptance step is real Desktop execution of an unprefixed project request, followed by inspection of the generated project workspace and `.myagent` control-plane documents, TaskGraph, execution state, terminal result, and artifact/verification evidence.

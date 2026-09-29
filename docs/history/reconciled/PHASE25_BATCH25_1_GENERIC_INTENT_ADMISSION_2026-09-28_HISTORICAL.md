> Historical evidence preserved from `phase25-generic-autonomous-project-orchestration`. This artifact is retained for auditability and does not override the current R1 contracts or implementation.

# Phase 25 Batch 25.1 — Generic Intent Resolution Contract & Admission — 2026-09-28

## Status

**CLOSED — PASS**

## Validated Head

`af87b1c7d5dcb9f5d731fdaf2b45d7fdca7e5acf`

## Scope

Batch 25.1 establishes the non-executing generic semantic admission boundary:

`User Request → Provider-backed Semantic Resolution → Canonical Intent`

Canonical intents are exactly:

- PROJECT
- TASK
- CHAT
- QUESTION
- AMBIGUOUS

## Implementation Evidence

- `backend/agent/domain/generic_intent.py` defines the immutable canonical request/resolution contract and fail-closed admission rules.
- `backend/agent/semantic/nlu.py` normalizes provider semantic output into the canonical intent vocabulary.
- Provider output is treated as untrusted semantic data and cannot directly execute Actions or mutate Workspace.
- Explicit `project:` / `mission:` / `task:` prefixes remain compatible inputs.
- PROJECT admission requires sufficient confidence, semantic evidence and a project candidate.
- Low-confidence non-AMBIGUOUS results converge to AMBIGUOUS.
- Malformed canonical provider output is rejected.
- Domain/framework/vendor names remain content rather than classification allowlists.

## Validation Evidence

Developer-machine commands:

```
python -m unittest tests.test_generic_intent_resolution

python -m compileall agent tests

git diff --check

git diff main...HEAD --check

git status --short
```

Observed:

- **12/12 tests PASS**
- compileall **PASS**
- git diff --check **PASS**
- git diff main...HEAD --check **PASS**
- working tree contains only unrelated pre-existing developer/runtime changes.

## Acceptance Result

All Batch 25.1 acceptance criteria are satisfied. The batch introduces no Project execution, TaskGraph execution, Workspace mutation, scheduler, Task executor, verification or recovery authority.

**Batch 25.1 is CLOSED.**

## Next Batch

**25.2 — Provider-backed Generic Project Planning**

Boundary:

`Canonical PROJECT Intent → Provider Planning → Validated Project Plan`

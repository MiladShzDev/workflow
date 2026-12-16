# Phase 25 Batch 25.1B — Validation Evidence — 2026-09-29

## Scope

Canonical Phase 25 live-admission closure for the generic five-class intent boundary.

This bounded slice closes two production-path gaps found during the Batch 25.1 acceptance audit:

1. `TaskRunner.run()` previously used only the synchronous intent-integration method, allowing the production task-submission path to bypass the canonical asynchronous Phase 25 admission boundary.
2. `NaturalLanguageIntentResolver` previously synthesized legacy evidence even when an explicit Phase 25 `intent_class` was supplied with empty evidence, weakening the canonical fail-closed evidence rule.

## Validated implementation head

`2627c54b831547e27e00cbe06e3ad7b944298ecf`

## Developer-machine validation

Executed locally on the developer machine:

```bash
python -m unittest \
  tests.test_phase25_batch25_1_intent_resolution \
  tests.test_application_intent_integration \
  tests.test_task_runner_project_execution_composition

python -m compileall agent tests

git diff --check
git diff main...HEAD --check

git status --short
git rev-parse HEAD
```

Results:

- Focused/regression tests: **23/23 PASS**
- `python -m compileall agent tests`: **PASS**
- `git diff --check`: **PASS**
- `git diff main...HEAD --check`: **PASS**
- `git status --short`: **clean**
- HEAD: `2627c54b831547e27e00cbe06e3ad7b944298ecf`

The two runtime-generated `data/requests/*.json` artifacts found during the first validation attempt were removed before the final clean-tree gate. No repository source was discarded.

## Acceptance coverage

The combined 25.1A + 25.1B evidence proves:

- PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS canonical classification;
- confidence threshold and fail-closed behavior;
- malformed classification/evidence rejection;
- explicit `project:` / `mission:` compatibility;
- generic domain-neutral Project admission;
- TASK/CHAT/QUESTION preservation outside Project admission;
- AMBIGUOUS rejection at the generic Project boundary;
- explicit non-ambiguous classification with empty evidence fails closed;
- production `TaskRunner` reaches the async Phase 25 admission boundary;
- the synchronous compatibility path is not invoked when the async boundary is available.

## Architectural boundary

No planner, scheduler, ProjectExecutionLoop, Workspace mutation, verification, revision, or recovery authority was added or replaced.

The bounded production path is:

`TaskRunner → Phase 25 admission → existing downstream routing`.

The canonical Workspace mutation boundary remains unchanged.

## Closure status

**PASS — Batch 25.1 is CLOSED.**

Batch 25.1A established the canonical five-class semantic contract; Batch 25.1B proves that the production task-submission path reaches that contract and preserves its fail-closed evidence semantics.

No GitHub Actions result is used as acceptance evidence.

# Phase 25.1A — Canonical Five-Class Intent Resolution Contract

## Status

**IMPLEMENTATION COMPLETE — LOCAL VALIDATION PASS**

This bounded slice implements the Phase 25 admission contract without creating a second execution authority.

## Canonical classification

The provider-backed semantic boundary exposes exactly five Phase 25 classes:

- PROJECT
- TASK
- CHAT
- QUESTION
- AMBIGUOUS

The classification is immutable after normalization.

## Provider contract

Provider semantic JSON may include:

- intent_class: one of the five canonical classes;
- confidence: number in [0.0, 1.0];
- evidence: non-empty factual strings for non-ambiguous classifications.

The provider result remains untrusted semantic data.

Malformed intent_class, malformed evidence, invalid confidence, and invalid operation structures are rejected by the existing NLU canonicalization boundary.

## Confidence and fail-closed policy

The Phase 25 admission threshold is:

MIN_CONFIDENCE = 0.60

A classification below the threshold is projected to AMBIGUOUS.

A non-ambiguous classification without evidence is projected to AMBIGUOUS.

AMBIGUOUS is never promoted to Project planning.

## Admission routing

PROJECT continues through the existing CanonicalApplicationIntentAdapter and existing intelligence/materialization path.

TASK, CHAT, and QUESTION remain unhandled by the Project admission boundary so the existing downstream action/conversation paths retain authority.

AMBIGUOUS is rejected at the generic Project admission boundary.

## Domain-neutral invariant

Generic unprefixed Project admission no longer consults the legacy Flutter/Android Studio/counter recognizer.

The legacy recognizer remains available for its existing synchronous/domain-specific path and tests; it is not an admission prerequisite for generic Phase 25 Project intent.

## Compatibility

Explicit project: and mission: requests retain their existing deterministic path.

Legacy provider payloads without intent_class remain compatible for the existing create_project and literal file operation forms. Their Phase 25 classification is conservatively derived from the validated legacy operation.

## Non-goals

This contract does not introduce:

- Project planning authority;
- TaskGraph execution;
- scheduler authority;
- Workspace mutation;
- verification;
- a new ProjectExecutionLoop;
- Desktop E2E.

## Validation

Developer-machine validation recorded in `docs/history/PHASE25_BATCH25_1A_VALIDATION_2026-09-29.md` is PASS:

- focused Batch 25.1 tests;
- existing application-intent integration regressions;
- python -m compileall agent tests;
- git diff --check;
- git diff main...HEAD --check;
- clean working tree.

No GitHub Actions result is part of acceptance.


## Batch 25.1B — Live Admission Closure

**Status: CLOSED — locally validated and implementation-ready for merge**

Batch 25.1B closes the production admission gaps identified during the Batch 25.1 acceptance audit:

- `TaskRunner.run()` uses the canonical asynchronous Phase 25 admission boundary when available, so production task submission cannot bypass canonical intent resolution through the synchronous compatibility path.
- Explicit Phase 25 `intent_class` values with empty `evidence` remain empty; legacy synthetic evidence is only derived when `intent_class` is absent. Therefore the Phase 25 evidence rule remains fail-closed.
- Regression coverage proves both boundaries.

### Batch 25.1B local acceptance

Validated implementation head: `2627c54b831547e27e00cbe06e3ad7b944298ecf`

- Focused/regression tests: **23/23 PASS**
- `python -m compileall agent tests`: **PASS**
- `git diff --check`: **PASS**
- `git diff main...HEAD --check`: **PASS**
- `git status --short`: **clean**
- GitHub Actions is not acceptance evidence.

### Batch 25.1 closure

With 25.1A canonical intent resolution and 25.1B live-admission integration both validated, **Batch 25.1 is CLOSED**. The canonical five-class contract is enforced on the production admission path without introducing a second execution, planning, mutation, verification, scheduler, or recovery authority.

History: `docs/history/PHASE25_BATCH25_1B_VALIDATION_2026-09-29.md`.

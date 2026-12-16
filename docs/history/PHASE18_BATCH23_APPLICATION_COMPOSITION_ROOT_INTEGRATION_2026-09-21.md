# Phase 18 Batch 23 — Software Factory Application Composition Root Integration

Date: 2026-09-21

## Scope

Connect the already implemented Software Factory application/runtime boundaries to the application composition root:

`Application caller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

## Implementation

- `AgentContainer` constructs the Software Factory runtime boundary, application integration boundary and typed application entry point.
- `SoftwareFactoryRuntimeBoundary` supports request-scoped construction of the existing Project E2E composition.
- The Project E2E factory reuses existing ProjectLifecycleExecutor, ProjectLifecycleComposer, ProjectVerificationIntegrator, ArtifactManager, ActionExecutor, Software Factory lifecycle/action/artifact/completion boundaries and the existing TaskGraph/Mission/Project E2E composition boundaries.
- Added composition-root and runtime factory regression coverage.
- The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged.
- No new HTTP endpoint or orchestration authority was introduced.

## Architectural constraints preserved

- Provider output is not executed directly; canonical Action execution remains authoritative.
- Workspace mutation remains behind existing filesystem/action boundaries.
- Verification, recovery, artifact and completion remain owned by existing authorities.
- No new scheduler, planner, provider-selection, retry/failover, verification, recovery, artifact, completion or persistence authority was introduced.
- The in-memory checkpoint store is composition-only and non-persistent; it does not replace the canonical persistence abstraction.
- Request-scoped composition does not create an additional execution loop.

## Validation Evidence

- PR #153 final head: `49ecf5f4cae0dad0547b25b2d95788d800699ad6`
- Merge commit: `d51444bd29cf705962072a58360b9d6d0dc005ef`
- Focused Phase 18 tests: **25/25 PASS**
- Full backend: **910 PASS, 2 skipped**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- A non-fatal Python 3.14 `ResourceWarning` occurred during full unittest discovery.
- Generated `backend/data/` runtime changes were not part of the implementation.

## Result

Batch 23 is implemented, validated and merged to `main`. Phase 18 remains active; the next batch must be selected only after fresh repository/code/contract inspection.

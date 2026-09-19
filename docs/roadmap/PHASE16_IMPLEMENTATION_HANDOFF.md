# Phase 16 — Implementation Handoff

## Status

Phase 15 is complete and locally validated. Phase 16 is the current implementation phase. Batches 1–3 are complete and locally validated.


### Batch 3 — Artifact Contract + Bounded Artifact Management — Completed

- Implementation head before documentation sync: `95a9adea89399b4671529ac618faa39a83fa0480`.
- Added `docs/backend/PROJECT_ARTIFACT_CONTRACT.md`.
- Added `backend/agent/domain/project_artifact.py` and `backend/tests/test_project_artifact.py`.
- Extended `FileSystemManager` with secure, streaming file metadata and SHA-256 calculation.
- Artifact metadata is immutable, bounded and contains no file content or secret material.
- Artifact paths are relative to Workspace; absolute paths, parent traversal, symlinks and directories are rejected.
- ArtifactManager is an in-memory bounded registry and does not introduce a second filesystem authority or durable persistence.

### Batch 3 Validation Evidence

Local validation performed on 2026-09-19:

- `python -m unittest tests.test_project_artifact` — **7/7 PASS**
- `python -m unittest tests.test_project_artifact tests.test_project_lifecycle tests.test_project_lifecycle_executor tests.test_process_action tests.test_process_manager` — **38/38 PASS**
- `python -m unittest discover -s tests -p 'test_*.py'` — **671 PASS, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

The local test run generated expected mutable fixture/request data under `backend/data`; these generated working-tree changes are not Phase 16 implementation changes and must not be committed.

### Batch 2 — Bounded Project Operation Execution — Completed

- Implementation head: `ef8bb986b7c2d6bab6430825ea2cd56851275c0a`.
- Added `backend/agent/project/project_lifecycle_executor.py`.
- Added `backend/tests/test_project_lifecycle_executor.py`.
- BUILD → `flutter build`.
- TEST → `flutter test`.
- LINT → `flutter analyze`.
- FORMAT → `dart format --output=none --set-exit-if-changed .`.
- Execution remains behind the canonical `ActionProtocol → ActionValidator → ActionExecutor → ProcessManager` boundary.
- Process execution is bounded by the existing timeout/capacity controls, workspace-scoped through the canonical action boundary, and cancellable through `ProcessManager.cancel()`.
- Successful operations return the lifecycle to READY; execution failures transition to FAILED.
- VERIFY remains explicitly outside this batch.
- No artifact persistence, scheduling, provider selection, retry/recovery loop, durable lifecycle persistence, or second execution authority was introduced.

### Batch 2 Validation Evidence

Local validation performed on 2026-09-19:

- `python -m unittest tests.test_project_lifecycle_executor` — **7/7 PASS**
- `python -m unittest tests.test_project_lifecycle tests.test_process_action tests.test_process_manager` — **24/24 PASS**
- `python -m unittest discover -s tests -p 'test_*.py'` — **664 PASS, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

The local test run generated expected mutable fixture/request data under `backend/data`; these generated working-tree changes are not Phase 16 implementation changes and must not be committed.


## Objective

Phase 16 — Software Project Lifecycle:

- project lifecycle from bootstrap through build/test/lint/format;
- artifact management;
- project verification;
- resumable state.

## Repository evidence inspected

- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-19.md`
- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`
- `docs/roadmap/CURRENT_PHASE.md`
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `backend/agent/domain/models.py`
- `backend/agent/domain/intake.py`
- `backend/agent/domain/task_graph.py`
- `backend/agent/project/project_manager.py`
- `backend/agent/context/project_context.py`
- `backend/agent/process_manager.py`
- `backend/agent/actions/process.py`
- existing Phase 15 lifecycle/verification/recovery boundaries.

## First bounded batch

**Project Lifecycle Contract + Resumable Checkpoint Contract**

This batch defines immutable, bounded, deterministic lifecycle state/transition and resume checkpoint contracts.

It does not execute commands, mutate Workspace, persist artifacts, select providers, retry tasks, schedule work, or implement an autonomous loop.

### Acceptance criteria

- project identity is preserved;
- lifecycle states and transitions are explicit and fail-closed;
- build/test/lint/format/verify operations are typed;
- checkpoint identity and operation association are validated;
- checkpoint bounds are enforced;
- no secrets/credentials/raw provider output are accepted;
- focused contract tests cover valid transitions, invalid transitions, terminal states, identity mismatch and checkpoint bounds.

## Subsequent bounded batches

1. ~~Bounded build/test/lint/format operation execution over the existing process/action boundary~~ — completed above.
2. Artifact contract and bounded artifact management.
3. Project verification integration.
4. Durable/resumable lifecycle state integration.
5. End-to-end lifecycle composition and real project validation.

These are planning directions, not completed work. Each batch requires repository evidence and local validation before promotion.

## Guardrails

- Provider never mutates Workspace directly.
- Raw LLM output never executes directly.
- Existing Action validation/execution boundary remains canonical.
- Process execution remains bounded, cancellable and workspace-scoped.
- No unbounded retry/recovery/scheduling loop is introduced by Phase 16.
- Project lifecycle does not become a second provider-selection or task-execution authority.### Batch 3 — Artifact Contract + Bounded Artifact Management — Completed

- Implementation head before documentation sync: `95a9adea89399b4671529ac618faa39a83fa0480`.
- Added `docs/backend/PROJECT_ARTIFACT_CONTRACT.md`.
- Added `backend/agent/domain/project_artifact.py` and focused `backend/tests/test_project_artifact.py`.
- Extended `FileSystemManager` with secure, streaming file metadata and SHA-256 calculation.
- Artifact metadata is immutable, bounded and contains no file content or secret material.
- Artifact paths are relative to Workspace; absolute paths, parent traversal, symlinks and directories are rejected.
- ArtifactManager is an in-memory bounded registry and does not introduce a second filesystem authority or durable persistence.

### Batch 3 Validation Evidence

Local validation performed on 2026-09-19:

- `python -m unittest tests.test_project_artifact` — **7/7 PASS**
- `python -m unittest tests.test_project_artifact tests.test_project_lifecycle tests.test_project_lifecycle_executor tests.test_process_action tests.test_process_manager` — **38/38 PASS**
- `python -m unittest discover -s tests -p 'test_*.py'` — **671 PASS, 2 skipped**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

The local test run generated expected mutable fixture/request data under `backend/data`; these generated working-tree changes are not Phase 16 implementation changes and must not be committed.

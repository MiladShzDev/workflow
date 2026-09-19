# Phase 16 — Implementation Handoff

## Status

Phase 15 is complete and locally validated. Phase 16 is the current implementation phase. **Batches 1–4 are complete and locally validated. Batch 5 design boundary is now defined; implementation and local validation are pending.**

### Batch 5 — Durable Lifecycle and Checkpoint Persistence — Design Started

- Added `docs/backend/PROJECT_LIFECYCLE_PERSISTENCE_CONTRACT.md`.
- The next implementation must provide a bounded repository-style persistence adapter for validated `ProjectLifecycleCheckpoint` records.
- Required properties: typed round-trip validation, exact `(project_id, workspace_id)` isolation, fail-closed corruption handling, bounded storage, atomic replacement, deterministic serialization and explicit absence semantics.
- Persistence must not execute commands, resume processes, schedule work, select providers, mutate Workspace or become a second lifecycle authority.
- Focused tests and full local backend validation are required before Batch 5 can be marked complete.

### Batch 4 — Project Verification Integration — Completed

- Added `backend/agent/project/project_verification_integrator.py`.
- Added `backend/tests/test_project_verification_integrator.py`.
- Added `docs/backend/PROJECT_VERIFICATION_INTEGRATION_CONTRACT.md`.
- Reuses the existing Phase 15 `VerificationEngine`; no second verification engine is introduced.
- Requires project lifecycle state `READY` and matching project identity.
- Composes `READY → VERIFYING → COMPLETED` for `VERIFIED` results.
- Composes `READY → VERIFYING → FAILED` for `FAILED` or `BLOCKED` results.
- Does not execute commands, access Workspace/filesystem, mutate tasks or TaskGraph, select providers, persist data, retry, schedule, or run an autonomous loop.
- Local validation: focused integrator **4/4 passed**; focused lifecycle/execution/verification regression **39/39 passed**; full backend **675 passed, 2 skipped**; compileall **PASS**; git diff check **PASS**.
- Validation record: `docs/history/PHASE16_BATCH4_PROJECT_VERIFICATION_INTEGRATION_VALIDATION_2026-09-19.md`.

### Batch 3 — Artifact Contract + Bounded Artifact Management — Completed

- Implementation head before documentation sync: `95a9adea89399b4671529ac618faa39a83fa0480`.
- Added `docs/backend/PROJECT_ARTIFACT_CONTRACT.md`.
- Added `backend/agent/domain/project_artifact.py` and `backend/tests/test_project_artifact.py`.
- Extended `FileSystemManager` with secure, streaming file metadata and SHA-256 calculation.
- Artifact metadata is immutable, bounded and contains no file content or secret material.
- Artifact paths are relative to Workspace; absolute paths, parent traversal, symlinks and directories are rejected.
- ArtifactManager is an in-memory bounded registry and does not introduce a second filesystem authority or durable persistence.

### Batch 2 — Bounded Project Operation Execution — Completed

- Implementation head: `ef8bb986b7c2d6bab6430825ea2cd56851275c0a`.
- Added `backend/agent/project/project_lifecycle_executor.py`.
- Added `backend/tests/test_project_lifecycle_executor.py`.
- BUILD → `flutter build`; TEST → `flutter test`; LINT → `flutter analyze`; FORMAT → bounded `dart format`.
- Execution remains behind the canonical Action/ProcessManager boundary.

## Objective

Phase 16 — Software Project Lifecycle: project lifecycle from bootstrap through build/test/lint/format; artifact management; project verification; resumable state.

## Guardrails

- Provider never mutates Workspace directly.
- Raw LLM output never executes directly.
- Existing Action validation/execution boundary remains canonical.
- Process execution remains bounded, cancellable and workspace-scoped.
- No unbounded retry/recovery/scheduling loop is introduced by Phase 16.
- Project lifecycle does not become a second provider-selection or task-execution authority.

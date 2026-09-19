# Phase 16 — Implementation Handoff

## Status

Phase 15 is complete and locally validated. Phase 16 is the current implementation phase. Batches 1–3 are complete and locally validated. Batch 4 implementation is committed and awaits local validation.

### Batch 4 — Project Verification Integration — Implemented, validation pending

- Added `backend/agent/project/project_verification_integrator.py`.
- Added `backend/tests/test_project_verification_integrator.py`.
- Added `docs/backend/PROJECT_VERIFICATION_INTEGRATION_CONTRACT.md`.
- Reuses the existing Phase 15 `VerificationEngine`; no second verification engine is introduced.
- Requires project lifecycle state `READY` and matching project identity.
- Composes `READY → VERIFYING → COMPLETED` for `VERIFIED` results.
- Composes `READY → VERIFYING → FAILED` for `FAILED` or `BLOCKED` results.
- Does not execute commands, access Workspace/filesystem, mutate tasks or TaskGraph, select providers, persist data, retry, schedule, or run an autonomous loop.

Required local validation:

- `python -m unittest tests.test_project_verification_integrator`
- relevant lifecycle and verification regression tests
- `python -m unittest discover -s tests -p 'test_*.py'`
- `python -m compileall -q agent api core main.py`
- `git diff --check`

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

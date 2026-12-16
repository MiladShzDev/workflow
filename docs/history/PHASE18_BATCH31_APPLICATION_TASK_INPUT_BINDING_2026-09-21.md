# Phase 18 Batch 31 — Application TaskGraph Input Binding — 2026-09-21

## Scope

Close the application-to-runtime input binding gap between the admitted ProjectPlan / TaskGraph and the existing canonical Software Factory submission path.

## Implementation

- Added `backend/agent/runtime/software_factory_application_task_input_binding.py`.
- Extended `SoftwareFactoryApplicationSubmissionBoundary` with `submit_project(...)`.
- Wired `SoftwareFactoryApplicationTaskInputBindingBoundary` in `backend/core/agent_container.py`.
- Added focused tests for deterministic binding, identity safety, submission delegation, and composition-root wiring.
- Added `docs/backend/SOFTWARE_FACTORY_APPLICATION_TASK_INPUT_BINDING_CONTRACT.md`.

## Canonical boundary

`Mission / Project / ProjectPlan / TaskGraph → TaskInputBindingBoundary → ApplicationSubmissionBoundary.submit_project(...) → existing preparation/invocation chain → RuntimeBoundary → Project E2E`.

The batch does not introduce a planner, raw natural-language interpreter, provider execution authority, Action/process execution, scheduler, retry/failover, verification, diagnosis/recovery, artifact/completion authority, persistence, Workspace mutation, HTTP route, or Desktop authority.

## Validation evidence

- PR #170 implementation merge: `33b46435accb7861ad2a71b3fb0d8c93c3acbb79`.
- Focused Batch 31 + related Phase 18 application regression: **35/35 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS; no errors reported**.
- `git diff --check`: **PASS; no errors reported**.
- GitHub combined status for implementation head: no registered status checks.
- Local developer validation is the authoritative acceptance evidence under project rules.

## Closure

Batch 31 implementation is merged and its documentation closure is recorded by the Phase 18 documentation-closure PR following this history entry.

Status: **Closed**.


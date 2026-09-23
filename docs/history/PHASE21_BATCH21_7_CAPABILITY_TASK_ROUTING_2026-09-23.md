# Phase 21.7 — Capability-based Task Routing — 2026-09-23

## Scope

Batch 21.7 establishes a bounded project-scoped routing seam that resolves provider intelligence per Task from explicit capability/modality requirements while preserving existing provider-routing authority.

## Implementation

- `backend/agent/domain/project_task_routing.py`
- `backend/agent/domain/__init__.py`
- `backend/tests/test_project_task_routing.py`
- `docs/backend/PROJECT_TASK_CAPABILITY_ROUTING_CONTRACT.md`

The batch introduces:

- immutable `ProjectTaskRoutingRequirements` with bounded identity and exact canonical TaskGraph coverage;
- immutable `ProjectTaskRoutingResult`;
- `ProjectTaskCapabilityRoutingBoundary`;
- explicit dependency on the Phase 21.6 Task → Executable Operation binding;
- per-Task delegation to the existing `ProviderRoutingCoordinator` / `TaskRouter`;
- fail-closed identity, requirement-coverage and non-routable-provider behavior.

## Architectural boundary

The routing boundary selects/creates the existing provider session for one project Task. It does not execute provider work, execute Actions, mutate Workspace/filesystem state, schedule the TaskGraph, persist routing state, retry/fail over, verify results, or replan.

Executable local authority remains downstream of routing and the existing Action / Workspace boundaries.

## Validation

User-reported local validation:

```bash
python -m unittest \
  tests.test_project_task_routing \
  tests.test_project_executable_operation \
  tests.test_project_execution_model \
  tests.test_project_execution_state

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **25/25 tests PASS**
- **compileall PASS**
- **git diff --check PASS**

The only implementation correction required during validation was a test-fixture API mismatch: `ProviderDefinition` uses `display_name`, not `name`. The correction changed only the test fixture.

## Merge

- PR #215: Phase 21.7 — Capability-based Task Routing
- Validated implementation head: `3f87045d6d927b034bcd5cc12464065f93df04dc`
- Squash merge commit: `ba53f4cd546e7573e78b072530d0d12e437b4a19`

## Next

**Batch 21.8 — Project Execution Loop**

The next batch composes Scheduler + capability routing + executable-operation binding + execution + verification + persistent state into the bounded project execution loop.

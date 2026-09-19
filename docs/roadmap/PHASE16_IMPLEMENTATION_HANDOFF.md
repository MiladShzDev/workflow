# Phase 16 — Implementation Handoff

## Status

Phase 15 is complete and locally validated. Phase 16 is the current implementation phase.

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

1. Bounded build/test/lint/format operation execution over the existing process/action boundary.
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
- Project lifecycle does not become a second provider-selection or task-execution authority.

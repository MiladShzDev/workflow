# Phase 25 Acceptance Checklist

## Contract Acceptance

- [ ] PROJECT intent accepted generically.
- [ ] TASK intent does not enter Project Planner.
- [ ] CHAT intent does not enter Project Planner.
- [ ] QUESTION intent does not enter Project Planner.
- [ ] AMBIGUOUS fails closed.
- [ ] malformed provider semantic output is rejected.
- [ ] provider output never becomes executable raw input.

## Planning Acceptance

- [ ] Mission is materialized.
- [ ] Project is materialized.
- [ ] Architecture intent is represented.
- [ ] Phase/Batch decomposition is represented.
- [ ] TaskGraph is valid and acyclic.
- [ ] Task dependencies resolve.
- [ ] Task capabilities are explicit.
- [ ] Task modality is explicit.
- [ ] verification intent is explicit.
- [ ] planning is side-effect free.

## Control-Plane Acceptance

- [ ] Project/workspace/plan identities are durable.
- [ ] exact retry is idempotent.
- [ ] conflicting retry fails closed.
- [ ] restart/reload preserves identity.
- [ ] materialization does not mutate Workspace.

## Routing Acceptance

- [ ] capability mismatch excludes Provider.
- [ ] modality mismatch excludes Provider.
- [ ] unavailable Provider is excluded from normal routing.
- [ ] rate-limited Provider is excluded from normal routing.
- [ ] bounded failover is proven where compatible capacity exists.
- [ ] routing evidence is durable/auditable.
- [ ] routing never executes a Task itself.

## Execution Acceptance

- [ ] generic Project enters existing ProjectExecutionLoop.
- [ ] no second ProjectExecutionLoop exists.
- [ ] no second scheduler exists.
- [ ] Task execution uses existing execution authority.
- [ ] Workspace mutation uses ActionProtocol → ActionValidator → ActionExecutor.
- [ ] terminal Task progress is durable.
- [ ] execution failure uses existing recovery.
- [ ] verification remains separate from execution.
- [ ] resume does not duplicate already-terminal verified work.

## Domain Independence Acceptance

- [ ] no production classifier allowlist for Flutter.
- [ ] no production classifier allowlist for Android Studio.
- [ ] no production classifier allowlist for counter apps.
- [ ] at least one unrelated domain is accepted generically.
- [ ] adding another domain does not require classifier code changes.

## Real Desktop E2E Acceptance

- [ ] request submitted through real Desktop UI.
- [ ] request contains no `project:` or `mission:` prefix.
- [ ] PROJECT classification is observable.
- [ ] provider-backed planning is observable.
- [ ] durable Project control-plane artifacts exist.
- [ ] TaskGraph exists.
- [ ] capability/modality routing evidence exists.
- [ ] execution reaches existing ProjectExecutionLoop.
- [ ] real Workspace artifact is produced.
- [ ] terminal execution state is persisted.
- [ ] verification evidence is persisted/observable.
- [ ] no duplicate execution is observed.
- [ ] no direct Provider Workspace mutation is observed.

## Phase Closure

- [ ] Batches 25.1–25.8 CLOSED.
- [ ] local validation evidence recorded.
- [ ] architecture/context/roadmap synchronized.
- [ ] changelog synchronized.
- [ ] final acceptance document created.
- [ ] implementation merged to main.

## Post-Batch-25.8 Audit

- [x] Batch 25.8 is merged to `main` via PR #258 at `98db2e8e68e2ab6ba12fc7368806b9c80a9bccf5`.
- [x] Batch 25.8 local targeted evidence is recorded: 53/53 backend + 11/11 Desktop.
- [ ] Batches 25.1–25.7 have independently auditable canonical closure records.
- [ ] Required real unprefixed Desktop PROJECT E2E evidence is recorded.
- [ ] Phase 25 final acceptance document is complete and closure-ready.

Audit record: `docs/history/PHASE25_FINAL_ACCEPTANCE_AUDIT_2026-09-29.md`.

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

## Post-Batch-25.8 / Phase 25 Final Acceptance Audit — updated 2026-10-14

- [x] Batch 25.8 is merged to `main` via PR #258 at `98db2e8e68e2ab6ba12fc7368806b9c80a9bccf5`.
- [x] Batch 25.8 local targeted evidence is recorded: 53/53 backend + 11/11 Desktop.
- [x] Batch 25.1 closure evidence recovered: 25.1A validation record + 25.1B live-admission validation record; implementation PRs #261 and #262 are merged.
- [x] Batch 25.2 closure evidence recovered: 25.2A + 25.2B local validation records; PRs #264 and #265 are merged.
- [x] Batch 25.3 local validation record exists; implementation PR #268 is merged.
- [x] Batch 25.4 local validation record exists; implementation PR #269 is merged.
- [x] Batch 25.5 local validation record exists; implementation PR #274 is merged.
- [x] Batch 25.6 local validation record exists; implementation PR #276 is merged.
- [x] Batch 25.7 artifact-content and restart-free UI visibility subcriteria are USER-CONFIRMED PASS: the user confirmed exact contents for `Batch25Acceptance/README.md` and `Batch25Acceptance/acceptance.txt`, and confirmed both appeared without restarting Desktop.
- [ ] Execute a separate real Desktop request admitted as unprefixed `PROJECT`; the supplied `log.txt` for the artifact task reports `intent_class=TASK` and therefore does not satisfy this requirement.
- [ ] Complete Batch 25.7 evidence record for the full canonical path: request/project/task identities, intent, provider planning, durable control-plane artifacts, TaskGraph, routing, existing ProjectExecutionLoop, canonical Action mutation boundary, durable terminal/verification evidence.
- [ ] Explicitly record duplicate-execution exclusion and absence of direct Provider Workspace mutation for the acceptance run.
- [ ] Complete and merge the final Phase 25 acceptance record.
- [ ] Phase 25 closure gate: remain blocked until all preceding unchecked criteria are proven.

Audit record: `docs/history/PHASE25_FINAL_ACCEPTANCE_AUDIT_2026-09-29.md`.

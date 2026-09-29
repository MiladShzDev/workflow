# Phase 25.7 — Real Desktop E2E & Product Acceptance

**Issue:** #277  
**Branch:** `phase25-batch25-7-real-desktop-e2e-acceptance`

## Objective

Execute and record the first real developer-machine Desktop acceptance of the Phase 25 generic autonomous Project orchestration path.

This is primarily an acceptance batch. Production code changes are allowed only if the real E2E exposes a concrete composition defect required to satisfy the already-established Phase 25 contracts. No parallel orchestration authority may be introduced.

## Canonical boundary

```
Desktop UI
  → Backend
  → Generic Intent Resolution
  → Provider-backed Planning
  → Project Materialization
  → Capability/Modality-aware Routing
  → Existing ProjectExecutionLoop
  → ActionProtocol
  → ActionValidator
  → ActionExecutor
  → Workspace
  → Verification / Durable Evidence
```

## Required scenario

Submit at least one **unprefixed natural-language PROJECT request** from the real Desktop application.

The request MUST NOT use `project:` or `mission:`. It must be concrete enough to produce a bounded executable Project plan and an observable Workspace artifact.

The run must exercise the production composition rather than a test-only shortcut.

## Acceptance criteria

- **AC-1 — Desktop submission:** the request is submitted through the real Desktop UI.
- **AC-2 — Generic intent:** the request is admitted as PROJECT through the canonical semantic intent boundary.
- **AC-3 — Provider planning:** provider-backed planning produces a validated generic Project plan.
- **AC-4 — Durable materialization:** Project/Mission/TaskGraph/Phase/Batch control-plane state is created or reused idempotently.
- **AC-5 — Routing:** Task capability/modality requirements produce auditable provider assignment evidence.
- **AC-6 — Canonical execution:** execution enters the existing ProjectExecutionLoop; no second scheduler/executor is introduced.
- **AC-7 — Canonical mutation:** Workspace changes occur through ActionProtocol → ActionValidator → ActionExecutor.
- **AC-8 — Real artifact:** a real artifact is observable in the generated Project workspace.
- **AC-9 — Durable terminal state:** execution reaches a durable terminal state with Project/Task identity preserved.
- **AC-10 — Verification:** verification evidence is observable and associated with the resulting execution/project state.
- **AC-11 — Exactly-once/resume safety:** already-terminal work is not executed again; where applicable, restart/resume preserves canonical state.
- **AC-12 — Provider isolation:** no provider directly mutates Workspace or bypasses the canonical Action boundary.
- **AC-13 — Domain independence:** admission is not caused by a hard-coded domain recognizer. A second unrelated-domain request is recommended where practical.

## Evidence protocol

Record, at minimum:

1. exact Desktop request text;
2. resulting task/project identifiers;
3. canonical intent classification evidence;
4. provider planning evidence;
5. materialized `.myagent` control-plane artifacts;
6. TaskGraph and Task identities/dependencies;
7. routing/provider assignment evidence;
8. execution-stage and durable state evidence;
9. Workspace artifact path(s) and concise content summary;
10. verification result/evidence;
11. terminal Project/execution state;
12. evidence of no duplicate execution and no direct provider mutation;
13. exact local commands, logs, screenshots or equivalent evidence needed to reproduce the acceptance.

Developer-machine evidence is authoritative. GitHub Actions is informational only.

## Domain-independence requirement

The primary request may use any concrete domain. Domain-specific content such as Flutter, Android Studio or a counter application is permitted only as ordinary acceptance content; it is not an admission mechanism.

If practical, execute a second unrelated-domain request and record that it traverses the same generic admission/planning path.

## Non-goals

- No new scheduler.
- No new ProjectExecutionLoop.
- No second Task executor.
- No second Workspace mutation authority.
- No second verifier/recovery/reconciliation engine.
- No domain-specific production recognizer.
- No replacement of existing Project lifecycle authorities.
- No architectural redesign of Desktop unless the E2E exposes a necessary existing composition defect.

## Closure

Batch 25.7 closes only when the real Desktop E2E evidence satisfies the acceptance criteria and is recorded in a history/validation document.

The resulting evidence must be sufficient for the Phase 25 final acceptance audit to conclude C12.

**Phase 26 MUST remain undefined until Phase 25 is fully closed.**

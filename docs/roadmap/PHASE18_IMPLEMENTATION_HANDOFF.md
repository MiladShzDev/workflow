# Phase 18 — Autonomous Software Factory E2E — Implementation Handoff

## Status

**CLOSED.**

Phase 18 has completed its defined implementation and acceptance scope. Batch 33 was the final defined batch.

Canonical Phase 18 closure:
`docs/history/PHASE18_CLOSURE_2026-09-21.md`

Canonical Phase 17 closure:
`docs/history/PHASE17_CLOSURE_2026-09-20.md`

Canonical roadmap:
`docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`

## Objective

Phase 18 is the final end-to-end acceptance phase for the autonomous software-factory lifecycle:

`Mission → Project → TaskGraph → dynamic routing → code generation → canonical execution → build/test/run → verification → recovery/failover → verified artifact → completion`

The objective is to compose already-existing bounded authorities into one verifiable end-to-end path without creating a parallel planner, executor, scheduler, provider selector, filesystem authority, recovery loop, or validation authority.

## Mandatory starting procedure

Before implementation:

1. Read `MYAGENT_PROJECT_RULES.md`.
2. Read `MYAGENT_PROJECT_CONTEXT_UPDATED.md`.
3. Read `docs/00_PROJECT_CONTEXT.md`, `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/03_ARCHITECTURE_DECISIONS.md`.
4. Read the relevant Phase 12–17 contracts, closure records and validation evidence.
5. Inspect the actual current `main` code and tests.
6. Map the existing authorities and identify the smallest missing E2E composition boundary.
7. Define a bounded Phase 18 batch before modifying code.

Do not assume that roadmap wording implies an existing API or implementation.

## Target lifecycle

The target acceptance chain is:

`Mission`
→ `Project / ProjectPlan / TaskGraph`
→ dynamic provider routing
→ provider-driven code generation
→ Semantic Layer / ActionProtocol
→ `ActionValidator → ActionExecutor`
→ project lifecycle / ProcessManager
→ build/test/run
→ `VerificationEngine`
→ diagnosis/recovery/failover where explicitly required and bounded
→ artifact evidence
→ verified completion.

Every transition must use the existing authoritative boundary for that concern.

## Phase 18 guardrails

- Provider never directly mutates Workspace.
- Raw LLM output is never directly executable.
- Action execution remains behind ActionProtocol → ActionValidator → ActionExecutor.
- Process execution remains behind ProcessManager.
- Project lifecycle remains behind the Phase 16 lifecycle authorities.
- Verification remains behind VerificationEngine.
- Recovery remains bounded and must not create an autonomous unbounded retry loop.
- Provider selection remains owned by TaskRouter / existing provider orchestration.
- Workspace and artifact boundaries remain authoritative.
- Secrets must not enter plans, memory, health, evidence or logs.
- No duplicate execution authority may be introduced.
- No new scheduler may be introduced as a shortcut for E2E composition.
- Acceptance must use real local evidence; GitHub Actions is informational only.

## Acceptance evidence required

Phase 18 must produce evidence for the actual integrated lifecycle, not only isolated unit contracts.

At minimum, the closure must establish:

- mission/project/task graph identity preservation;
- dynamic provider routing and bounded provider execution;
- canonical action execution;
- real project build/test/run behavior where supported by the repository;
- verification result propagation;
- bounded failure diagnosis/recovery/failover behavior;
- artifact identity and physical evidence;
- terminal completion semantics;
- no false success on failed/blocked/cancelled paths;
- workspace/security boundaries remain enforced;
- generated artifacts and temporary test data are cleaned or explicitly accounted for.

## Phase 18 non-goals unless repository evidence requires them

- adding a new general-purpose scheduler;
- replacing TaskGraph;
- replacing TaskRouter;
- replacing ProcessManager;
- replacing VerificationEngine or RecoveryManager;
- introducing provider-specific execution authority;
- adding unsupported Computer Use capabilities merely to satisfy an acceptance script;
- broad UI/IDE redesign.

## Closure state

The planned Phase 18 acceptance requirements are closed by the integrated evidence from Batch 32 and Batch 33. The implementation handoff is retained as the historical Phase 18 scope/guardrail record; it is no longer a start-work handoff.

Final closure evidence:
- `docs/history/PHASE18_BATCH32_INTEGRATED_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`
- `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`
- `docs/history/PHASE18_CLOSURE_2026-09-21.md`

The current roadmap terminates at Phase 18. No Batch 34 is defined. Any future phase must be introduced through a new bounded roadmap/architecture definition after fresh repository inspection.

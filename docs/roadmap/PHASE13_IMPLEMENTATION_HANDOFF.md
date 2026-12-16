# MYAGENT — Phase 13 Implementation Handoff

## Purpose

این فایل handoff رسمی برای شروع یک session جدید پیاده‌سازی Phase 13 است. مرجع تصمیم‌گیری همچنان Repository و validation واقعی است؛ این فایل scope و نقطه شروع را تثبیت می‌کند و جایگزین Code/Tests/Architecture نیست.

## Current State

Phase 12 کامل و validated است.

Phase 13 با هدف **Autonomous Project Planner** فعال است:

```text
Mission / Project intent
        ↓
      Planner
        ↓
   ProjectPlan
        ↓
    TaskGraph
        ↓
     Scheduler
        ↓
   TaskRouter
        ↓
Provider Session / Intelligence
        ↓
 Existing ExecutionEngine
```

Phase 13.1 through 13.7 are now implemented, merged, and locally validated:

- 13.1 — PR #84, merge `1ee340ed238cd2985fb3f91fc0c94e99cb758693`
- 13.2 — PR #85, merge `4a33ed106646ebb3f5867459731db21d21067364`
- 13.3 — PR #88, merge `4a33ed106646ebb3f5867459731db21d21067364`
- 13.4 — PR #91, merge `0af19438c0ffcf03fa80f13acbd4a9f0cfc55bc6`
- 13.5 — PR #95, merge `506509459f66ebda5425ac0ea19214590135915b`
- 13.6 — PR #100, merge `84c877926bf02df26a67e6e68dc96dd44f9e6fb4`
- 13.7 — PR #102, merge `a5d47ba345e36977d4536c652c188f246dc2185f`
- Phase 13.5 final validation: 10/10 focused, 39/39 planner regression, 535/535 full backend with 2 skipped, compileall PASS, diff-check PASS.
- Phase 13.6 final validation: 38/38 focused/regression, 541/541 full backend with 2 skipped, compileall PASS, diff-check PASS.
- Phase 13.7 final validation: 47/47 focused/regression, 550/550 full backend with 2 skipped, compileall PASS, diff-check PASS.

## Implemented Planner Boundary

Files:

- `backend/agent/domain/planner.py`
- `backend/tests/test_planner_contracts.py`
- `backend/agent/domain/__init__.py`
- `docs/backend/PLANNER_PROJECT_PLAN_CONTRACTS.md`

Current contracts:

- `ReplanPolicy`
- `ProjectPlanRequest`
- `ProjectPlan`

Current guarantees:

- immutable planner contracts
- bounded architecture rules
- bounded replanning policy data
- mission/project scope consistency
- canonical `TaskGraph` remains authoritative
- bounded task/dependency/parallelism configuration
- no side effects

## Existing Inputs Available to Phase 13

Phase 12 already provides:

- Mission / Project / Task / TaskGraph domain contracts
- deterministic TaskGraph validation and topological ordering
- Mission Intake classification and Project Bootstrap planning contracts
- bounded Mission / Task / Provider memory
- evidence-based Provider Capability Profile
- Provider Health / Quota lifecycle
- deterministic Task Router

Relevant canonical files:

- `backend/agent/domain/models.py`
- `backend/agent/domain/task_graph.py`
- `backend/agent/domain/intake.py`
- `backend/agent/domain/planner.py`
- `backend/agent/providers/intelligence.py`
- `backend/agent/providers/health.py`
- `backend/agent/providers/quota.py`
- `backend/agent/providers/routing.py`
- `backend/agent/memory.py`

## Phase 13 Architectural Scope

The roadmap defines Phase 13 as:

- تبدیل Mission به Project Plan و Task Graph
- تعریف rules
- تعریف architecture
- تعریف acceptance criteria
- ساخت dependency graph
- bounded replanning

The canonical architecture places the Planner above TaskGraph/Scheduler and below Mission-level intent. The Planner must not become an execution engine.

### Explicitly out of scope for the Planner boundary

Unless a later slice explicitly establishes the contract:

- direct Provider execution
- Workspace mutation
- Action execution
- arbitrary shell/process execution
- scheduling/execution loops
- verification execution
- recovery execution
- unbounded retry
- unbounded TaskGraph growth
- credential inspection
- secret storage
- persistence side effects
- direct bypass of the canonical Action pipeline

## Source-of-Truth Rule for the Next Slice

Slices 13.6 and 13.7 are now implemented and merged. The next implementation session must inspect the current repository, roadmap, architecture/ADR constraints, and GitHub issue/PR history before selecting the next bounded slice. Do not infer a new slice solely from roadmap aspirations or conversation memory.

Before writing production code:

1. Re-read `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`.
2. Re-read `docs/roadmap/CURRENT_PHASE.md`.
3. Re-read `docs/02_SYSTEM_ARCHITECTURE.md` and `docs/03_ARCHITECTURE_DECISIONS.md`.
4. Inspect the current planner/domain/task-graph/intake code and tests.
5. Search GitHub issues/PR history for any newly added Phase 13/planner/replanning requirement.
6. Define one bounded next slice only after that evidence review.
7. If no explicit slice exists, document the proposed contract boundary and rationale before implementation; do not jump directly into NLP/provider/execution behavior.

## Current Architectural Position After 13.7

The Phase 13 planner path now has the following bounded composition:

```text
validated ProjectPlanRequest
        ↓
SemanticPlanner
        ↓
SemanticPlannerProposal (untrusted)
        ↓
SemanticPlannerProposalValidator
        ↓
MissionPlanSpecificationCompiler
        ↓
ProjectPlanBuilder
        ↓
ProjectPlan / TaskGraph
```

13.6 establishes the provider-independent planner orchestration boundary. 13.7 materializes validated proposals into the existing deterministic ProjectPlan/TaskGraph boundary. Neither slice introduces provider calls, scheduling, execution, persistence, credential handling, or Workspace mutation.

## Safe Likely Evolution — Not Yet an Approved Scope

The architecture now has a bounded untrusted semantic-planner proposal boundary. The next missing layer is the semantic planner behavior itself, but its concrete Slice 13.6 scope is not yet approved and must be established from repository/GitHub evidence before implementation.

This is an architectural observation, **not an approved Slice 13.2 specification**.

Any such implementation must first establish:

- deterministic input/output contract
- bounded task generation
- preservation of acceptance criteria
- explicit dependency semantics
- architecture/rule propagation
- bounded replanning semantics
- deterministic ordering
- clear failure behavior
- no provider/workspace/execution side effects
- focused regression tests

Natural-language decomposition, LLM planner integration, scheduling, provider calls and autonomous execution should not be introduced merely because they are future roadmap concepts.

## Required Validation Pattern

For each Phase 13 implementation slice:

```bash
cd /Users/milad/Documents/Develop/myagent-e2e-validation
git fetch origin
git checkout main
git pull --ff-only origin main

source backend/.venv/bin/activate
cd backend

python -m compileall -q agent api core main.py

# focused tests for the slice
python -m unittest <focused_test_module> -v

# full regression
python -m unittest discover -s tests -p 'test_*.py'

git diff --check
```

Expected acceptance evidence:

- compile passes
- all focused tests pass
- full backend regression passes
- no diff-check errors
- no unrelated user changes are removed
- validation evidence is recorded in `docs/history/VALIDATION_LOG.md`
- architecture/status docs are synchronized after successful validation

## Git / Delivery Rules

- Production changes are developed in a dedicated feature branch.
- Merge target is always `main`.
- User validation happens only from `main`.
- Keep commits small and thematic.
- Do not reset/delete unrelated working-tree changes.
- Do not claim a slice is complete before local validation evidence exists.
- CI remains informational if GitHub Actions fails before execution steps; local validation remains the acceptance gate under the established project policy.

## New-Chat Starting Prompt

برای شروع session جدید، این context کافی است:

> Phase 13 — Autonomous Project Planner را از روی repository ادامه بده.
>
> ابتدا `docs/roadmap/PHASE13_IMPLEMENTATION_HANDOFF.md`، `docs/roadmap/CURRENT_PHASE.md`، roadmap رسمی، architecture و ADRها را بخوان.
>
> Slices 13.1 through 13.7 قبلاً کامل، merge و locally validated شده‌اند.
>
> قبل از هر کدنویسی، با evidence واقعی repository و GitHub issue/PR history مشخص کن که Slice بعدی دقیقاً چیست. چون در حال حاضر Slice 13.2 به‌صورت صریح در repository تعریف نشده، scope را حدس نزن.
>
> سپس یک bounded slice برای Phase 13 تعریف و پیاده‌سازی کن؛ production changes را روی feature branch انجام بده، PR به main بساز/merge کن، و بعد validation را روی main برای من آماده کن.
>
> در این Phase فعلاً Planner نباید Workspace را mutate کند، Provider را مستقیم اجرا کند، raw LLM output را اجرا کند، وارد scheduling/execution/recovery شود یا TaskGraph را بدون budget رشد دهد.

## Canonical References

- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`
- `docs/roadmap/CURRENT_PHASE.md`
- `docs/02_SYSTEM_ARCHITECTURE.md`
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `docs/backend/PLANNER_PROJECT_PLAN_CONTRACTS.md`
- `backend/agent/domain/planner.py`
- `backend/agent/domain/task_graph.py`
- `backend/agent/domain/intake.py`
- `docs/history/VALIDATION_LOG.md`

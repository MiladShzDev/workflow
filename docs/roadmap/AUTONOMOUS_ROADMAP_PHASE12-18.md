# MYAGENT — Autonomous Roadmap: Phase 12–18

این سند roadmap رسمی معماری جدید است. هر Phase باید با implementation، focused regression evidence و documentation sync بسته شود.

## Phase 12 — Autonomous Mission Foundation + Dynamic Provider Intelligence
Mission/Project/Task/TaskGraph، Mission intake، Project bootstrap، CapabilityProfile/Evidence، health/quota lifecycle، Task routing contracts و memory boundaries.

## Phase 13 — Autonomous Project Planner
تبدیل Mission به Project Plan و Task Graph؛ تعریف rules، architecture، acceptance criteria، dependency graph و bounded replanning.

## Phase 14 — Intelligent Multi-Provider Orchestration
Task-level routing، capability/complexity/context matching، Provider Session Manager، bounded collaboration و failover بر اساس health/quota.

## Phase 15 — Autonomous Execution & Recovery
حلقه Execute → Verify → Diagnose → Recover → Retry/Replan با VerificationEngine، RecoveryManager و budgetهای صریح.

## Phase 16 — Software Project Lifecycle
مدیریت lifecycle پروژه از bootstrap تا build/test/lint/format، artifact management، project verification و resumable state.

## Phase 17 — General Computer & IDE Agent
گسترش Computer Use به application/window discovery، screen observation، guarded input، terminal/process و workflowهای IDE-agnostic با adapterهای platform-specific.

## Phase 18 — Autonomous Software Factory E2E — **Completed / Closed**
Acceptance نهایی: Mission → Project → TaskGraph → dynamic routing → code generation → canonical execution → build/test/run → verification → recovery/failover → verified artifact → completion.

Closure evidence:
- Batch 32 — integrated application E2E happy-path acceptance.
- Batch 33 — negative-path application E2E acceptance and false-success prevention.
- Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.

Phase 18 is the final phase currently defined by this roadmap. No Batch 34 or Phase 19 is implied; future continuation requires a new roadmap definition after fresh repository inspection.

## Cross-Phase Guardrails
- Provider مستقیماً Workspace را mutate نمی‌کند.
- Raw LLM output مستقیماً اجرا نمی‌شود.
- همه mutationها از canonical Action pipeline عبور می‌کنند.
- Provider specialization به vendor خاص hard-code نمی‌شود.
- quota/rate-limit از سایر failureها جداست و cooldown/re-probe دارد.
- retry/recovery/fan-out و TaskGraph growth bounded هستند.
- secretها در profile/health/memory/evidence ذخیره نمی‌شوند.
- Android Studio/Flutter فقط acceptance scenario هستند، نه scope معماری.
- هر Phase فقط با evidence واقعی closure می‌شود.

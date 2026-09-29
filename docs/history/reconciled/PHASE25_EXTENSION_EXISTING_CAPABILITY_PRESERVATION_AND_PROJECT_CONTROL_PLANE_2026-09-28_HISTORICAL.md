> Historical evidence preserved from `phase25-generic-autonomous-project-orchestration`. This artifact is retained for auditability and does not override the current R1 contracts or implementation.

# Phase 25 Extension — Existing Capability Preservation, Runtime Reliability & Project Control Plane

## Purpose

این extension بخشی از **Phase 25** است و Phase جدیدی ایجاد نمی‌کند. هدف آن تکمیل قابلیت‌های موجود و رفع gapهای کشف‌شده در ممیزی واقعی است، بدون حذف، جایگزینی یا موازی‌سازی capabilityهای ساخته‌شده در Phaseهای قبلی.

## Non-Negotiable Preservation Contract

هیچ‌یک از capabilityهای موجود زیر حذف یا با authority جدید جایگزین نمی‌شود:

- Mission / Project / ProjectPlan / Architecture intent
- Phase / Batch / TaskGraph و dependency semantics
- TaskScheduler / TaskDispatcher
- Provider Routing و capability/modality selection
- ProjectExecutionLoop
- Durable Project Execution State
- ActionProtocol / ActionValidator / ActionExecutor
- Verification
- Recovery / Reconciliation / Replan
- Project Revision Control Plane
- Resume / Revisable execution
- Legacy domain workflows؛ در صورت نیاز فقط از طریق compatibility boundary

هر اصلاح فقط باید یکی از این کارها را انجام دهد: **preserve, repair, complete, expose, observe, harden**.

## Extended Canonical Flow

```
Desktop Project Intake
  ↓
Generic Intent Resolution
  ↓
Provider-backed Project Planning
  ↓
Mission → Project → Architecture → Phase/Batch → TaskGraph
  ↓
Existing Task Routing
  ↓
Existing ProjectExecutionLoop
  ↓
Existing Scheduler / Dispatcher
  ↓
Existing Operation + ActionProtocol / Validator / Executor
  ↓
Workspace
  ↓
Existing Verification / Recovery / Revision / Resume
  ↓
Durable Observable Project State
  ↓
Desktop Project Control Plane
```

## Batch 25.8 — Canonical Execution Path Preservation Audit & Regression Hardening

**Status:** PLANNED

### Scope

ممیزی و اثبات end-to-end مسیر واقعی:

`GenericProjectOrchestrationBoundary → GenericProjectExecutionComposition → ProjectExecutionApplicationBoundary → ProjectExecutionLoop → TaskScheduler → TaskDispatcher`

### Acceptance Criteria

- TaskGraph generic بدون collapse به single-task حفظ شود.
- تمام Task IDها و dependencyها تا Scheduler بدون drift حفظ شوند.
- Scheduler دقیقاً همان canonical TaskGraph را مصرف کند.
- Dispatcher هر Task آماده را از همان authority اجرا کند.
- ProjectExecutableOperationBinding برای هر Task حفظ شود.
- execution state برای Taskها به‌صورت durable ثبت شود.
- verification/recovery/replan/revision به authorityهای موجود delegate شوند.
- generic path به Legacy adapter وارد نشود مگر explicit compatibility case.
- هیچ second scheduler/loop/executor ایجاد نشود.
- regression test ثابت کند یک multi-task DAG واقعی از planning تا scheduler بدون تغییر ساختاری عبور می‌کند.
- هر defect کشف‌شده فقط در همین slice اصلاح شود.

### Evidence

- trace/test evidence برای TaskGraph identity و dependencies
- scheduler input/output evidence
- dispatcher evidence
- operation binding evidence
- durable state evidence
- local focused + regression validation

---

## Batch 25.9 — Provider WebView Response Correlation, Timeout & Runtime Reliability

**Status:** PLANNED

### Scope

رفع blocker فعلی Desktop E2E در provider-backed planning: پاسخ دوم WebView/OpenAI باید با request جاری correlate شود و response قدیمی یا متعلق به request دیگر نباید به‌عنوان پاسخ معتبر پذیرفته شود.

### Acceptance Criteria

- هر provider request دارای correlation identity قابل ردیابی باشد.
- observer فقط response متناظر با همان request را consume کند.
- stale/previous response به request جدید نسبت داده نشود.
- concurrent یا sequential requests باعث cross-request contamination نشوند.
- timeout bounded و قابل مشاهده باشد.
- cancellation باعث orphan observer/task نشود.
- successful response قبل از timeout ثبت و consume شود.
- failure/timeout evidence در lifecycle باقی بماند.
- هیچ provider مستقیم به Workspace mutation دسترسی نداشته باشد.
- fix generic باشد و به OpenAI literal وابسته نشود.
- existing provider/WebView behavior regression نکند.

### Evidence

- focused correlation tests
- stale-response test
- sequential request test
- timeout/cancellation test
- existing provider regression suite
- local validation

---

## Batch 25.10 — Project Control Plane UI/UX Contract & Observable State Surface

**Status:** PLANNED

### Scope

تبدیل Desktop از یک surface عمدتاً task-centric به یک Project control-plane surface، بدون ساختن execution authority جدید.

### Required UI/UX Surfaces

1. **Project Overview**
   - Mission
   - Project identity
   - lifecycle state
   - progress
   - current phase/batch

2. **Plan**
   - Architecture intent
   - Phase/Batch decomposition
   - TaskGraph
   - dependencies
   - task states

3. **Execution**
   - Submitted
   - Planning
   - Materializing
   - Routing
   - Executing
   - Verifying
   - Recovering/Replanning
   - Completed/Failed

4. **Provider Routing**
   - selected provider
   - capability/modality
   - relevant bounded health/routing evidence

5. **Workspace / Artifacts**
   - workspace identity
   - artifact paths
   - artifact status
   - verification evidence

6. **Recovery / Resume / Revision**
   - resumable state
   - recovery status
   - revision identity
   - change request/status
   - impact/conflict information where already exposed by canonical control plane

### Contract Rules

- UI consumes canonical backend/control-plane state.
- UI does not schedule Tasks.
- UI does not execute Actions.
- UI does not independently verify Workspace.
- UI does not implement a second lifecycle.
- UI status must represent asynchronous progress instead of appearing hung.
- Any missing backend observability must be exposed through existing canonical state seams or a narrowly scoped read-only projection; no parallel execution model is allowed.

### Acceptance

- UI/UX contract documented.
- Every displayed lifecycle state maps to an existing backend authority.
- No invented state machine exists in Desktop.
- Required read-only fields and evidence sources are identified.
- accessibility/error/loading/retry/resume behavior is specified.

---

## Batch 25.11 — Project Control Plane Desktop Implementation

**Status:** PLANNED

### Scope

پیاده‌سازی قرارداد Batch 25.10 در Flutter Desktop با حفظ architecture فعلی.

### Acceptance Criteria

- generic Project request از همان intake فعلی وارد lifecycle شود.
- Project overview و lifecycle progress قابل مشاهده باشد.
- Plan/Phase/Batch/TaskGraph قابل مشاهده باشد.
- Task dependencies و stateهای واقعی نمایش داده شوند.
- provider routing/capability/modality evidence قابل مشاهده باشد.
- workspace/artifact/verification evidence قابل مشاهده باشد.
- failure/recovery/resume/revision state در صورت وجود از canonical backend نمایش داده شود.
- loading/queued/running states مانع نمایش false failure یا apparent hang شوند.
- هیچ execution/scheduling logic جدید در UI ایجاد نشود.
- existing task-centric behavior backward-compatible باقی بماند.
- Desktop tests و relevant integration tests اضافه/اصلاح شوند.

---

## Batch 25.12 — Full Real Product Acceptance, Domain Independence & Lifecycle Continuity

**Status:** PLANNED

### Scope

اجرای acceptance واقعی پس از Batchهای 25.8–25.11 و اثبات اینکه capabilityهای قبلی همچنان intact هستند.

### Mandatory Acceptance Scenarios

#### Scenario A — Generic Project

درخواست بدون prefix و بدون domain-specific admission:

`Create a generic software project that produces a file named phase25_acceptance.txt in the current workspace. The file must contain exactly this text: PHASE25-GENERIC-DESKTOP-ACCEPTANCE`

باید ثابت شود:

Desktop → Intent → Provider Planning → Materialization → TaskGraph → Routing → Existing Scheduler/Dispatcher → ProjectExecutionLoop → ActionProtocol/Validator/Executor → Workspace → Verification → Durable Evidence → Desktop.

#### Scenario B — Unrelated Generic Domain

یک Project مستقل با domain متفاوت، بدون Flutter/Android/counter-specific admission.

#### Scenario C — Resume / Recovery

Project چندمرحله‌ای که پس از interruption بتواند از durable state ادامه دهد، بدون duplicate terminal execution.

#### Scenario D — Revision Continuity

Project موجود با change request وارد Revision Control Plane شود و revision جدید از همان execution authorities عبور کند.

### Final Acceptance Criteria

- هیچ capability قبلی حذف نشده باشد.
- هیچ authority موازی ایجاد نشده باشد.
- Generic TaskGraph واقعاً توسط scheduler موجود اجرا شده باشد.
- provider response correlation پایدار باشد.
- Desktop lifecycle state با backend canonical state همگام باشد.
- Workspace mutation فقط از Action boundary عبور کند.
- verification/recovery/revision/resume همان authorityهای قبلی باشند.
- حداقل دو domain generic بدون hard-coded admission dependency عبور کنند.
- local validation و real Desktop evidence ثبت شود.
- documentation/context/changelog/validation log با Repository sync شوند.

## Dependency Order

```
25.8 Execution Path Audit
        ↓
25.9 Provider Runtime Reliability
        ↓
25.10 UI/UX Contract
        ↓
25.11 Desktop Implementation
        ↓
25.12 Full Product Acceptance
```

## Definition of Done for the Extension

Extension زمانی کامل است که Batchهای 25.8 تا 25.12 هرکدام با local evidence بسته شده باشند و Final Phase Acceptance در roadmap اصلی Phase 25 برقرار باشد.

این extension **Phase 26 نیست**؛ ادامه مستقیم Phase 25 است تا gapهای runtime و product-surface باقی‌مانده بسته شوند.

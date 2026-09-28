# Phase 24 — Project Revision Control Plane Contract

## 1. Purpose

Phase 24 تکمیل بخش باقی‌مانده از مدل اصلی Resumable & Revisable Autonomous Project Lifecycle است که در Phase 23 تا سطح durable replan/revised execution پیاده‌سازی شده اما هنوز یک Project Revision Control Plane کامل و user-facing ندارد.

این قرارداد موارد باقی‌مانده از قرارداد 40 موردی Phase 23 را پوشش می‌دهد:

- 21 ProjectChangeRequest
- 22 target types
- 23 Target Resolution
- 24 ProjectDependencyGraph مستقل از TaskGraph
- 25 Impact Analysis
- 26 Revision Scope
- 27 Revision Plan
- 28 Revision Preview
- 29 Versioned Project State
- 30 User-owned Artifact Protection
- 31 Conflict Detection
- 32 Conflict Resolution / Reconciliation
- 33 Transactional Revision
- 34 Revision During Execution
- 36 Selective Regeneration
- 39 Revision History / Audit Trail
- 40 Arbitrary-point Project Editing

موارد 35، 37 و 38 که در audit قبلی دارای implementation معتبر هستند، در این Phase فقط باید با Control Plane جدید integrate و acceptance شوند؛ بازطراحی موازی آن‌ها مجاز نیست.

## 2. Architectural Boundary

Canonical flow:

User Change → ProjectChangeRequest → Target Resolution → ProjectDependencyGraph → Impact Analysis → Revision Scope → Revision Plan → Revision Preview → Conflict Detection / Reconciliation → Transactional Revision → Selective Invalidation / Regeneration → Replanning → Revision-aware Verification → Version / Audit History → Prepared / Paused / Executing

Control Plane هیچ‌یک از authorityهای زیر را جایگزین نمی‌کند:

- Planner / Intelligence → تولید plan/revision candidate
- ProjectExecutionLoop → orchestration
- Existing TaskGraph reconciliation/replan authorities → task-level revision
- ActionProtocol → canonical action
- ActionValidator → action safety
- ActionExecutor → workspace mutation
- Verification → verification/evidence admission
- Provider → reasoning/generation only

Provider هرگز مجاز به اعمال Revision یا mutation مستقیم نیست.

## 3. ProjectChangeRequest

حداقل contract:
- request_id
- project_id
- requester/actor identity when available
- target_kind
- target_reference
- requested_change
- constraints
- expected_scope as optional user hint
- base_project_version
- created_at
- idempotency_key

Rules:
1. request immutable است.
2. target و base version باید explicit و قابل resolve باشند.
3. user-provided scope hint فقط ورودی است و جای Impact Analysis را نمی‌گیرد.
4. stale base version باید fail-closed یا وارد Conflict Resolution شود.
5. درخواست ambiguous نباید حدس زده شود.

## 4. Target Types and Resolution

Canonical target kinds:
PROJECT, MISSION, ARCHITECTURE, PHASE, BATCH, TASK, FILE, ARTIFACT, VERIFICATION

هر target باید به یک canonical project identity و stable reference متصل شود.

Target Resolution باید exact target را resolve کند؛ not-found، ambiguity، cross-project، خارج از workspace و stale reference را به‌صورت explicit مدیریت کند و هرگز حدس نزند.

## 5. ProjectDependencyGraph

ProjectDependencyGraph از TaskGraph مستقل است.

Canonical levels:
Mission → Architecture → Phase → Batch → Task → Artifact → File → Verification

Graph باید upstream dependencies و downstream dependents را حفظ کند. TaskGraph همچنان graph اجرای task است و ProjectDependencyGraph نباید جایگزین آن شود.

هر node باید stable identity، version/reference و relationship metadata داشته باشد.

## 6. Impact Analysis

Impact Analysis از target + requested change + current version شروع می‌شود و برای هر affected node یکی از statusهای زیر را تعیین می‌کند:

PRESERVE, MODIFY, INVALIDATE, REGENERATE, REVERIFY

Classification باید deterministic، explainable و persisted باشد. قرار گرفتن در مسیر graph به‌تنهایی دلیل invalidation نیست؛ dependency باید semantic باشد.

## 7. Revision Scope / Plan / Preview

Scopeهای canonical: LOCAL, DOWNSTREAM, PROJECT.

Scope نتیجه analysis است، نه انتخاب arbitrary توسط provider.

RevisionPlan باید immutable candidate باشد و شامل change_request_id، base_project_version، target set، impact set، invalidation set، regeneration set، re-verification set، preserved set، conflict set، execution-state effect، required generation work، verification requirements و resulting project version باشد.

RevisionPreview باید قبل از mutation قابل ارائه و durable باشد و حداقل Changed، Invalidated، Regenerated و Preserved را همراه conflict و verification consequences نشان دهد.

Preview authority تصمیم mutation نیست؛ Apply فقط RevisionPlan معتبر و approved را مصرف می‌کند.

## 8. Versioned Project State

حداقل identity:
- project_version
- parent_project_version
- revision_id
- change_request_id
- created_at
- state snapshot/reference
- active execution lineage when applicable

نسخه قبلی overwrite نمی‌شود. هر revision یک lineage روشن دارد: V(n-1) → Revision R(n) → V(n).

Restart/resume باید دقیقاً active version/revision را مصرف کند و stale version را fail-closed کند.

## 9. User-owned Artifact Protection

Artifactهای user-owned باید ownership metadata داشته باشند: owner، origin، last_known_version/fingerprint و managed_by_agent.

Agent نباید user-owned artifact را صرفاً برای satisfy کردن Revision overwrite یا delete کند.

Mutation destructive روی user-owned artifact نیازمند explicit impact evidence، conflict check، authorization قابل اعمال و verification requirement است.

## 10. Conflict Detection / Resolution

سه منبع حقیقت جداگانه مقایسه می‌شوند:
- USER CHANGE
- AGENT CHANGE
- CURRENT PROJECT STATE

Conflict حداقل زمانی ایجاد می‌شود که requested base state با current state برابر نباشد یا agent-generated state با user-owned state ناسازگار باشد.

Resolution outcomeهای canonical:
ACCEPT_USER, ACCEPT_AGENT, MERGE, REQUIRE_USER_DECISION, ABORT

اگر merge deterministic و safe نباشد، REQUIRE_USER_DECISION یا ABORT الزامی است. Silent overwrite ممنوع است.

## 11. Transactional Revision

Canonical transaction:
Change Request → Resolve → Impact → Plan → Validate → Stage → Apply → Verify → Commit

failure before commit باید old project state را authoritative نگه دارد. staged state ناقص نباید active شود. active revision identity فقط در commit تغییر می‌کند و execution نباید روی revision uncommitted ادامه یابد.

این transaction جایگزین mutation authorities نیست؛ staging/apply باید از authorityهای موجود استفاده کند.

## 12. Revision During Execution

Canonical lifecycle:
EXECUTING → CHECKPOINT → PAUSED → REVISING → IMPACT_ANALYSIS → REPLAN / REGENERATE → PREPARED / PAUSED / EXECUTING

mutation مستقیم در وسط bounded task execution مجاز نیست. preserved verified work دوباره اجرا نمی‌شود، invalidated work دیگر VERIFIED نیست و resume فقط از durable revised state انجام می‌شود.

## 13. Selective Invalidation / Regeneration / Replanning

Selective invalidation باید از existing task-level reconciliation استفاده کند و آن را دور نزند.

Selective regeneration فقط برای nodes صریحاً در regeneration set انجام می‌شود؛ blanket project regeneration ممنوع است.

Regeneration باید deterministic target binding، user-owned protection و canonical semantic/action pipeline داشته باشد و verification requirement جدید تولید کند.

بعد از revision:
Impact Analysis → TaskGraph Update → ProjectDependencyGraph Update → Execution Plan Update

Task-level replan authority موجود حفظ می‌شود؛ Phase 24 فقط composition/control-plane را اضافه می‌کند.

## 14. Revision-aware Verification

Verification باید revision_id و project_version را به evidence متصل کند.

Evidence نسخه قدیمی بدون rule معتبر بودن برای نسخه جدید نباید به‌عنوان verification جاری پذیرفته شود.

Classification حداقل شامل PRESERVED_VALID، INVALIDATED، REVERIFY_REQUIRED و VERIFIED_NEW_REVISION است.

## 15. Revision History / Audit Trail

هر revision باید immutable audit record داشته باشد:
revision_id، change_request_id، actor، target، base_version، resulting_version، impact summary، conflicts، resolution، invalidated/regenerated/preserved sets، verification result، execution transition، timestamps و failure reason when aborted.

History append-only است و نباید secret را در خود نگه دارد.

## 16. Arbitrary-point Project Editing

کاربر باید بتواند تغییری را با اشاره به هر target معتبر درخواست کند.

System باید exact target را resolve کند، base version را bind کند، dependency impact را محاسبه کند، affected artifacts/tasks/verifications را تعیین کند، preview بسازد، conflicts را resolve یا برای تصمیم کاربر متوقف کند، selectively invalidate/regenerate کند، graph/plan را update کند، verify کند و resulting version را commit کند.

این capability به معنی پذیرش arbitrary raw mutation نیست؛ تمام mutationها همچنان از canonical authority chain عبور می‌کنند.

## 17. Security / Idempotency / Restart Safety

- untrusted provider output is never an authority؛
- target references باید project/workspace boundary را validate کنند؛
- path traversal، absolute-path escape و symlink escape همچنان کنترل می‌شوند؛
- user-owned artifact protection قابل bypass توسط planner/provider نیست؛
- revision apply نمی‌تواند ActionValidator/ActionExecutor را bypass کند؛
- destructive changes نیازمند policy/evidence هستند؛
- secrets در revision history persist نمی‌شوند؛
- ambiguous target/conflict fail-closed است؛
- duplicate idempotency_key نباید revision دوم بسازد؛
- revision commit باید idempotent باشد؛
- restart در staging/apply/verification/resume نباید active revision دوم بسازد.

## 18. Non-Goals

Phase 24 معرفی نمی‌کند:
- second planner
- second TaskGraph
- second ProjectExecutionLoop
- second scheduler
- second verification engine
- second recovery engine
- provider direct execution
- generic filesystem rollback
- arbitrary shell execution
- Git-based source-control replacement
- Desktop UI redesign
- distributed database transactions
- speculative conflict auto-merge when deterministic merge is unavailable

## 19. Bounded Batch Structure

### Batch 24.1 — Change Request & Target Resolution
پوشش 21–23 و target-resolution بخش 40.

### Batch 24.2 — Project Dependency Graph & Impact Planning
پوشش 24–28.

### Batch 24.3 — Versioning, Ownership & Conflict Control
پوشش 29–32.

### Batch 24.4 — Transactional Revision & In-Execution Revision
پوشش 33–34 و integration موارد 35–37 بدون جایگزینی authority موجود.

### Batch 24.5 — Revision Verification, History & Arbitrary Editing Acceptance
پوشش 38–40 با تمرکز بر gapهای واقعی 39–40 و end-to-end acceptance.

## 20. Completion Criteria

Phase 24 فقط زمانی کامل است که همه remaining original Phase 23 revision capabilities یا implemented و locally accepted شده باشند یا به‌صورت صریح proven integrated باشند.

Minimum final acceptance:
- arbitrary target change from PROJECT through VERIFICATION؛
- deterministic target resolution؛
- dependency impact traversal؛
- preview before mutation؛
- user-owned artifact conflict protection؛
- transactional failure leaves old version authoritative؛
- selective invalidation/regeneration؛
- revision during execution through checkpoint/pause؛
- restart/resume on exact revised version؛
- revision-aware verification؛
- append-only history؛
- duplicate change request idempotency؛
- no stale revision execution؛
- no provider/action/security boundary bypass؛
- local regression suite PASS؛
- compileall PASS؛
- git diff --check PASS؛
- documentation and validation evidence synchronized.

## 21. Batch 24.4 Implementation Closure

Batch 24.4 is **CLOSED**.

Implemented:
- durable STAGED → APPLIED → VERIFIED → COMMITTED revision transaction;
- old active version remains authoritative until commit;
- idempotent commit and partial-commit recovery;
- durable pending revised-execution activation across the project-commit/execution-activation crash window;
- exact project_version / project_revision_id / execution_lineage_id restart binding;
- durable PAUSED lifecycle checkpoint requirement for revision during execution;
- persisted transaction-stage progression in the lifecycle checkpoint;
- integration with existing TaskGraph reconciliation and ProjectExecutionLoop/replan authorities;
- selective task invalidation/replan composition without duplicate authority;
- atomic state replacement directory fsync hardening.

Validation:
- **91/91 PASS** on the developer machine;
- compileall PASS;
- git diff checks PASS;
- focused activation-interruption recovery PASS;
- focused partial-commit recovery/idempotency PASS.

Batch 24.5 remains responsible for revision-aware verification, append-only revision history and arbitrary-point editing acceptance.

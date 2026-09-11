# MYAGENT — Project Context

> **Canonical entrypoint for project documentation.** وضعیت واقعی Repository بر هر مستند یا فرض قبلی اولویت دارد.

## Documentation Architecture

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
├── desktop/
├── protocols/
├── roadmap/
└── history/
```

## Reading Order

1. `00_PROJECT_CONTEXT.md` — وضعیت، اصول و navigation
2. `01_PRODUCT_VISION.md` — هدف محصول و scope
3. `02_SYSTEM_ARCHITECTURE.md` — معماری canonical
4. `03_ARCHITECTURE_DECISIONS.md` — تصمیمات معماری الزام‌آور
5. Contractهای backend/protocols — interface و invariantها
6. `roadmap/CURRENT_PHASE.md` — کار جاری
7. `history/VALIDATION_LOG.md` — شواهد validation
8. `history/CHANGELOG.md` — تاریخچه تغییرات

## Non-Negotiable Rules

- Provider مستقیماً Workspace را mutate نمی‌کند.
- هیچ خروجی خام LLM مستقیماً اجرا نمی‌شود.
- مسیر execution: `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
- Workspace boundary، path traversal و symlink escape باید enforce/reject شوند.
- command execution امن و بدون `shell=True` غیرضروری است.
- Actionها whitelist و validate می‌شوند.
- Multi-Provider bounded است و Action فقط یک‌بار و فقط از winner اجرا می‌شود.
- cancellation، timeout و concurrency بخشی از lifecycle contract هستند.
- تعداد taskهای queued/running در RequestWorker نیز bounded است.
- API نباید rejection یا failure را به‌صورت false success گزارش کند.
- هیچ checkbox بدون evidence واقعی تکمیل محسوب نمی‌شود.

## Current State

- Secure Workspace/FileSystem و Action execution pipeline: validated
- Semantic/Action pipeline و Provider Web architecture: validated
- Request persistence/lifecycle/worker: validated
- cancellation/concurrency/timeout/metrics/history: validated
- Provider response validation و command security: validated
- Real Provider Web → Flutter → FastAPI → Agent Core → Local Agent → Workspace E2E: validated
- Bounded Multi-Provider Execution: validated
- Decision/Aggregation و integration در ExecutionEngine: validated
- Phase 7 lifecycle + multi-provider regression: **25/25 OK**
- Backend CI baseline: Run `34589824690` — **success**
- Phase 8 malformed provider result resilience: Run `34590225994` — **success**
- Phase 8 RequestWorker → ExecutionEngine failure lifecycle: Run `34590322670` — **success**
- Phase 8 Execution Boundary / ActionExecutor failure injection: Run `34590739621` — **success**
- Phase 8 Provider Action Validation E2E: Run `34591178061` — **success**
- Phase 8 Request pending-task resource limit: Run `34591506827` — **success**
- Phase 8 Task API queue-saturation hardening: Run `34592053483` — **success**
- Phase 9 Slice 9.1 Task API contract: **6/6 Flutter tests passed**
- Phase 9 Slice 9.2 Bridge input/contract boundary: **validated**
- Phase 9 Slice 9.3 Bridge lifecycle hardening: **16/16 Flutter tests passed**

## Current Phase

**Phase 9 — Desktop ↔ Backend Integration & E2E Hardening: Slice 9.3 Complete / Slice 9.4 Next**

### Phase 8 Closure
Phase 8 — Production Hardening is complete. Its backend CI, failure-path, resource-limit, and Task API queue-saturation evidence is recorded in the roadmap and validation history.

### Phase 9 Completed Slices

#### Slice 9.1 — Task API Contract Hardening
`TaskService` submit/status handling was hardened against rejected, malformed, and request-ID-missing responses. Validation: `flutter analyze` passed and `flutter test` passed **6/6**.

#### Slice 9.2 — Bridge Input / Contract Hardening
Bridge request validation was hardened for malformed JSON, malformed request objects, missing/blank request IDs, unknown providers, and invalid response queries. Application-level provider failures remain `success: false` rather than becoming false success.

#### Slice 9.3 — Bridge Lifecycle Hardening
Bridge request lifecycle now tracks active request IDs, supports cancellation and cleanup, enforces JavaScript and response timeouts, detects provider disconnect/replacement, supports provider unregister, and exposes `POST /cancel` with explicit active/inactive semantics.

Relevant implementation/test commits:
- `faff53f2f07a1f6ec9dba5c36a790884aa72235b`
- `a906c9674facaa6231305d54a3404a47f935d4fe`
- `6173051ee0213688fa13c2e728773cb71db44fd8`

Local validation:
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **passed** (`00:00 +15: All tests passed!`, 16/16)

### Phase 9 Guardrails
- Repository implementation and existing contracts are authoritative; do not invent API semantics.
- Provider output remains untrusted and cannot bypass the canonical execution boundary.
- Do not duplicate Phase 8 concurrency/resource-limit validation.
- No slice is complete without reproducible validation evidence.
- Synchronize documentation after validated implementation changes.

### Current Next Action
**Slice 9.4 — Cross-layer Desktop ↔ Bridge ↔ FastAPI lifecycle validation.** Prove request identity and truthful terminal-state propagation across the complete boundary for success, failure, cancellation, and timeout, using the minimum additional E2E coverage required by repository evidence.

## Documentation Governance

هر مرحله واقعی باید implementation، validation، commit SHA، وضعیت فعلی و next step را در اسناد مرتبط ثبت کند. Changelog مرجع تصمیم معماری نیست؛ ADR و contractها مرجع هستند.

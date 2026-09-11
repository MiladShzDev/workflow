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
- Phase 9 Slice 9.4 Cross-layer lifecycle hardening: **140 backend tests passed in CI; 16/16 Desktop tests passed**
- Phase 10 Slice 10.1 Task History → Execution Detail integration: **2/2 focused tests passed; 17/17 Desktop tests passed**

## Current Phase

**Phase 10 — Desktop Task History & Execution Detail Integration: Slice 10.1 Complete**

### Phase 8 Closure
Phase 8 — Production Hardening is complete. Its backend CI, failure-path, resource-limit, and Task API queue-saturation evidence is recorded in the roadmap and validation history.

### Phase 9 Closure

Phase 9 — Desktop ↔ Backend Integration & E2E Hardening is complete.

Key validated outcomes:
- Task API identity and lifecycle handling validated.
- Desktop bridge input contract validated.
- Desktop bridge lifecycle, timeout and cancellation validated.
- Backend cancellation propagation validated.
- Timeout and failure terminal states remain truthful.
- Backend CI and Desktop local validation passed.

Backend CI Run `34611589485` passed with **140 tests**. Local Desktop validation passed with `flutter analyze` and **16/16 tests**.

### Phase 10 Objective

Connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior.

### Slice 10.1 — Task History → Execution Detail Integration

Implemented:
- Task History selection preserves the exact `request_id`.
- Historical task detail is loaded through the existing `GET /api/v1/task/{request_id}` contract.
- Historical task details open in the existing Task Execution Viewer.
- Existing statuses remain unchanged: `completed`, `failed`, `cancelled`, `queued`, and `running`.
- Failed detail lookup remains fail-closed and does not invoke successful selection.

Implementation/test commits:
- `0b084ba` — connect Task History selection to Task Execution Detail.
- `1af7a73` — preserve the task history detail navigation contract.
- `1af6603` — open historical task details from the Execution Viewer.
- `26eddff` — validate Task History detail navigation.

Validation evidence:
- Dedicated widget tests: **2/2 passed**.
- `flutter analyze`: **passed** (`No issues found!`).
- Full Desktop test suite: **17/17 passed**.
- `git diff --check`: **passed**.

### Phase 10 Guardrails
- Reuse existing Task API and request identity contracts; do not invent a second history/detail protocol.
- Historical task selection must resolve through the exact persisted `request_id`.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- A slice is complete only with reproducible validation evidence.

### Current Next Action
**Repository inspection for the next concrete Phase 10 requirement.** Before defining Slice 10.2, inspect the current Desktop task/history/detail implementation, related contracts, tests, and remaining user-visible gaps. Do not invent Slice 10.2 from assumptions or expand architecture without an evidence-backed requirement.

## Documentation Governance

هر مرحله واقعی باید implementation، validation، commit SHA، وضعیت فعلی و next step را در اسناد مرتبط ثبت کند. Changelog مرجع تصمیم معماری نیست؛ ADR و contractها مرجع هستند.

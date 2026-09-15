# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است.

## Documentation Architecture

مرجع کامل مستندات در `docs/00_PROJECT_CONTEXT.md` قرار دارد.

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

## قانون استفاده

برای هر کار مهندسی ابتدا `docs/00_PROJECT_CONTEXT.md`، سپس سند domain مربوطه و در نهایت Repository واقعی بررسی شود.

ترتیب مرجع:

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

## وضعیت فعلی

**Phase 10 — Desktop Task History & Execution Detail Integration: Task History/Execution Detail integration, Desktop selection/lifecycle hardening, Provider/WebView lifecycle hardening, and Action execution failure-boundary hardening complete and validated. Latest validated backend suite: 303/303; latest validated Desktop suite: 139/139. Continue evidence-backed repository inspection; do not invent a Slice 10.3.**

### Phase 7 Final Status

Phase 7 — Multi-Provider Lifecycle Hardening با validation واقعی کامل شد:
- Request cancellation و queued cancellation
- Request-level timeout و cleanup
- Terminal-state integrity
- Request و provider bounded concurrency
- Multi-provider execution و forwarding
- Decision/Aggregation integration
- جلوگیری از orphan/duplicate execution

Validation: **25/25 OK**.

### Phase 8 — Production Hardening — Final

Phase 8 با validation واقعی کامل شد:
1. CI Baseline — Run `34589824690` — success
2. Malformed Provider Result Resilience — Run `34590225994` — success
3. RequestWorker → ExecutionEngine Failure Lifecycle — Run `34590322670` — success
4. Execution Boundary / ActionExecutor Failure Injection — Run `34590739621` — success
5. Provider Action Validation E2E — Run `34591178061` — success
6. Request pending-task resource limit — Run `34591506827` — success
7. Task API queue-saturation hardening — Run `34592053483` — success

### Phase 9 Objective

Validate and harden the production boundary between Flutter Desktop, WebView/Provider Bridge, FastAPI Task API, and backend request lifecycle without duplicating backend hardening already completed in Phase 8.

### Slice 9.1 — Task API Contract Hardening — Complete

Desktop `TaskService` now enforces the actual Task API submit/status contract and does not enter polling on rejected, malformed, or request-ID-missing submissions.

Validation: `flutter analyze` passed; `flutter test` passed **6/6**.

### Slice 9.2 — Bridge Input / Contract Hardening — Complete

The Flutter bridge boundary validates JSON/object shape, provider, prompt and request identity, returns client errors for malformed JSON/request payloads, and preserves application-level provider failures as `success: false` responses.

### Slice 9.3 — Bridge Lifecycle Hardening — Complete

The Provider WebView bridge lifecycle has explicit request tracking, cancellation, cleanup, JavaScript timeout, response timeout, provider-disconnect detection, unregister support, and cancellation endpoint handling.

Local validation:
- `flutter analyze` — **passed** (`No issues found`)
- `flutter test` — **passed** (`16/16`)

### Slice 9.4 — Cross-Layer Lifecycle Hardening — Complete

Implementation:
- `3709deb00ea266bc69a44ff861bee05715562220` — propagate cancellation from backend ProviderBridge to Desktop Bridge.
- `208d885eac3b95404dc5474b0b44df4c236fd3e3` — deduplicate engine cancellation per request ID.
- `d6598caec10e0045354466ffb349a331698d1050` — Task API request identity lifecycle coverage.

Validation evidence:
- Backend CI Run `34611589485` — **success**.
- Backend tests: **140 tests passed**.
- Local Desktop: `flutter analyze` passed; `flutter test` passed **16/16**.

**Phase 9 is closed.**

### Phase 10 — Desktop Task History & Execution Detail Integration

**Status:** Task History/Execution Detail integration and the latest evidence-backed Desktop/backend hardening batches are complete and validated.

Objective: connect historical tasks selected from Desktop Task History to the existing Task Execution Detail view while preserving request identity, Task API contracts, lifecycle semantics, and fail-closed behavior. Phase 10 also records evidence-backed Desktop surface hardening discovered through repository inspection without inventing a new backend protocol.

### Latest Validated Batches

#### ProviderPanel / WorkspaceExplorer Lifecycle Hardening

**Status:** Complete and validated.

Concrete gaps:
- `ProviderPanel` did not dispose its owned `AIWebViewManager`.
- `WorkspaceExplorer` lacked a generation guard for asynchronous file-open responses.

Implementation commits:
- `dc33b1f6b659765d4de27099ac3b501404af913b`
- `7901bb9e2d04bf31f52486e92fcbd775affa4c13`

Regression/timing commits:
- `96a571c2a96dbad5dbd1c1d6150653343297d259`
- `196d8b3f03ea7d23b36b77f9666dbfa66778f74e`

Validation:
- `flutter test test/screens/workspace_explorer_test.dart` — **4/4 passed**.
- `flutter test` — **137/137 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

#### AIWebViewManager Lifecycle Generation Hardening

**Status:** Complete and validated.

Implementation commit: `dc07b81b67b33a677786831d9e9f9d0dfe55cad7`.
Test commit: `1d8d7bd53e1956e0a8122880f95c00622d1e7b22`.

Validation:
- `flutter test test/webviews/ai_webview_manager_test.dart` — **4/4 passed**.
- `flutter test` — **139/139 passed**.
- `flutter analyze` — **passed**.
- `git diff --check` — **passed**.

#### ActionExecutor Validation Failure Boundary Hardening

**Status:** Complete and validated.

Concrete gap:
- `ActionExecutor.execute()` previously invoked `ActionValidator.validate()` without an exception boundary, allowing internal validation failures to escape the canonical Action execution boundary.

Implementation commit: `9744f21190f73abadc80d39117839f79c2002edf`.
Test commit: `0b9c07162ffba1a3b14c5cc1c71d1d99346f4aab`.

Validation:
- Focused ActionExecutor/ActionProtocol/Planner tests — **22/22 passed**.
- Full backend suite — **303/303 passed**.
- `python -m compileall -q agent api core main.py` — **passed**.
- `git diff --check` — **passed**.

### Phase 10 Guardrails

- Reuse existing Task API and request identity contracts.
- Do not introduce a second history/detail protocol.
- Do not add backend lifecycle states for a Desktop presentation concern.
- Do not report task-detail loading as successful when the detail request fails.
- Keep the canonical execution boundary unchanged.
- Keep provider/WebView runtime composition separate from shell-level Task navigation.
- Task request identity must remain type-safe and must not be widened through implicit string coercion.
- Desktop asynchronous selection responses must not overwrite newer selections or disposed widget state.
- Provider/WebView lifecycle cleanup must not restore stale runtime registration after disconnect/dispose.
- Action validation failures must remain inside the canonical Action execution failure boundary.

### Current Next Action
Continue evidence-backed Phase 10 repository inspection. The latest Desktop lifecycle/selection and backend Action validation boundaries are implemented, regression-covered, and validated. Select the next concrete requirement from actual repository code/contracts/tests; do not invent a Slice 10.3 from assumptions.

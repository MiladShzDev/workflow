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

**Phase 9 — Desktop ↔ Backend Integration & E2E Hardening: Complete**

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
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **passed** (`00:00 +15: All tests passed!`, **16/16**)

### Slice 9.4 — Cross-Layer Lifecycle Hardening — Complete

Implementation:
- `3709deb00ea266bc69a44ff861bee05715562220` — propagate cancellation from backend ProviderBridge to Desktop Bridge.
- `208d885eac3b95404dc5474b0b44df4c236fd3e3` — deduplicate propagated engine cancellation per request ID.
- `d6598caec10e0045354466ffb349a331698d1050` — Task API request identity lifecycle coverage.

Validated contracts:
1. One `request_id` is preserved through Task API submit, status, cancellation and terminal state.
2. Cancellation propagates through RequestWorker → ExecutionEngine → ProviderBridge, with duplicate cancellation suppressed.
3. Desktop Bridge cancellation remains explicit and terminal and cannot become false success.
4. Request timeout becomes terminal `failed`, invokes engine cancellation once and cleans the running task.
5. Engine/provider failures remain terminal `failed` and are not converted into false completion by the Desktop status lifecycle.

Validation evidence:
- Backend CI Run `34611589485` — **success**.
- Backend job `103303150159` — compilation passed; full unittest discovery passed.
- Backend tests: **140 tests passed**.
- Local Desktop: `flutter analyze` passed; `flutter test` passed **16/16**.

The first identity-test CI attempt exposed an invalid test assumption (`created → running`). The test was aligned with the actual lifecycle contract (`created → queued`), and the subsequent CI run passed.

### Phase 9 Exit Criteria

- Task API identity and lifecycle: validated
- Desktop bridge input contract: validated
- Desktop bridge lifecycle/timeout/cancellation: validated
- Backend cancellation propagation: validated
- Timeout/failure truthful terminal states: validated
- Desktop local validation: validated
- Backend CI validation: validated

**Phase 9 is closed.**

### Next Step

Proceed to Phase 10 only after reviewing the Phase 10 roadmap and current repository state. Do not expand architecture until the next concrete requirement is identified and validated.

هر slice باید قبل از slice بعدی با evidence واقعی بسته و docs آن sync شود.

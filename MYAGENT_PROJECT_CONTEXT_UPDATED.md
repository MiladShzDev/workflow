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

**Phase 9 — Desktop ↔ Backend Integration & E2E Hardening: Slice 9.3 Complete / Slice 9.4 Next**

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

The API now exposes RequestWorker queue rejection as an explicit failed task response (`success: false`) and preserves a coherent terminal failed request state. Full backend CI passed after the fix.

### Phase 9 Objective
Validate and harden the production boundary between Flutter Desktop, WebView/Provider Bridge, FastAPI Task API, and backend request lifecycle without duplicating backend hardening already completed in Phase 8.

### Slice 9.1 — Task API Contract Hardening — Complete

Desktop `TaskService` now enforces the actual Task API submit/status contract and does not enter polling on rejected, malformed, or request-ID-missing submissions.

Validation: `flutter analyze` passed; `flutter test` passed **6/6**.

### Slice 9.2 — Bridge Input / Contract Hardening — Complete

The Flutter bridge boundary now validates JSON/object shape, provider, prompt and request identity, returns client errors for malformed JSON/request payloads, and preserves application-level provider failures as `success: false` responses. Bridge boundary tests cover malformed JSON, malformed object, missing/blank request IDs, unknown providers, and invalid response queries.

Relevant commits:
- `134cea882f26fb9769418b391d9f216d1a0ef5e9`
- `dc96bff40cc907807e56df31072a257ae4ca212f`
- `42ad6cd040870827ea5143eda45d288de31386cc`
- `7354d40b366616899866257a3a17de08289eed6e`

Validation: `flutter analyze` passed; `flutter test` passed before the lifecycle slice.

### Slice 9.3 — Bridge Lifecycle Hardening — Complete

The Provider WebView bridge lifecycle now has explicit request tracking, cancellation, cleanup, JavaScript timeout, response timeout, provider-disconnect detection, unregister support, and cancellation endpoint handling.

Relevant commits:
- `faff53f2f07a1f6ec9dba5c36a790884aa72235b` — bridge lifecycle, timeout, cancellation and cleanup hardening
- `a906c9674facaa6231305d54a3404a47f935d4fe` — cancellation endpoint
- `6173051ee0213688fa13c2e728773cb71db44fd8` — cancellation contract tests

Validated failure reasons include `cancelled`, `javascript_timeout`, `response_timeout`, and `provider_disconnected`; active requests are cleaned up in `finally`, and response polling stops after cancellation or provider replacement/disconnect.

Local validation evidence:

```text
cd /Users/milad/Documents/Develop/myagent/desktop
flutter analyze
flutter test
```

Results:
- `flutter analyze` — **passed** (`No issues found!`)
- `flutter test` — **passed** (`00:00 +15: All tests passed!`, 16/16 tests)

### Phase 9 Guardrails

- Repository implementation and existing contracts are authoritative; do not invent API semantics.
- Provider output remains untrusted and cannot bypass the canonical execution boundary.
- Do not duplicate Phase 8 concurrency/resource-limit validation.
- A slice is complete only with reproducible validation evidence.
- Documentation must be synchronized after validated implementation changes.

### Next Step — Slice 9.4
Validate the complete Desktop → Bridge → FastAPI → Agent Core lifecycle as one integration boundary, focusing on evidence-backed cross-layer request identity and truthful terminal states for success, failure, cancellation and timeout. Reuse existing unit/contract coverage and add only the minimum E2E coverage needed to prove the cross-layer contract.

هر slice باید قبل از slice بعدی با evidence واقعی بسته و docs آن sync شود.

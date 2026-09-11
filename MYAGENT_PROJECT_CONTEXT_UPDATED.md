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

**Phase 8 — Production Hardening: Complete**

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

### Phase 8 — Validated Slices
1. CI Baseline — Run `34589824690` — success
2. Malformed Provider Result Resilience — Run `34590225994` — success
3. RequestWorker → ExecutionEngine Failure Lifecycle — Run `34590322670` — success
4. Execution Boundary / ActionExecutor Failure Injection — Run `34590739621` — success
5. Provider Action Validation E2E — Run `34591178061` — success
6. Request pending-task resource limit — Run `34591506827` — success
7. Task API queue-saturation hardening — Run `34592053483` — success

Latest API hardening commits:
- test: `04bd4c94a16d735c15ccff673af4b265cd424256`
- fix: `719198b4d7faa831d5626e792cf9873ac84c8ed2`

The API now exposes RequestWorker queue rejection as an explicit failed task response (`success: false`) and preserves a coherent terminal failed request state. Full backend CI passed after the fix.

### Phase 8 Final Status
Phase 8 — Production Hardening is formally complete. Release-readiness evidence and documentation are synchronized across the roadmap, validation log, changelog, project context, and canonical entrypoint.

### Next Step
Start the next roadmap phase from the canonical roadmap. Before implementation, inspect the relevant contracts, architecture decisions, and current repository state, then define the first evidence-backed slice.

هر slice باید قبل از slice بعدی با evidence واقعی بسته و docs آن sync شود.

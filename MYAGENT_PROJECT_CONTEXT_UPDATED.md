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

**Phase 10 — Desktop Task History & Execution Detail Integration: Task History/Execution Detail integration, Desktop selection/lifecycle hardening, Provider/WebView lifecycle hardening, Action execution failure-boundary hardening, RequestWorker terminal response-race hardening, and repository Desktop CI infrastructure are complete and validated. A new TaskRunner failure-response contract hardening is implemented but awaits final CI/local validation.**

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

### Phase 9 Closure

Phase 9 — Desktop ↔ Backend Integration & E2E Hardening is complete.

### Phase 10 — Desktop Task History & Execution Detail Integration

**Status:** Task History/Execution Detail integration and the latest evidence-backed Desktop/backend hardening batches are complete and validated. The latest TaskRunner failure-response hardening is implemented and currently pending validation.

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

Implementation commit: `9744f21190f73abadc80d39117839f79c2002edf`.
Test commit: `0b9c07162ffba1a3b14c5cc1c71d1d99346f4aab`.

Validation:
- Focused ActionExecutor/ActionProtocol/Planner tests — **22/22 passed**.
- Full backend suite — **303/303 passed**.
- `python -m compileall -q agent api core main.py` — **passed**.
- `git diff --check` — **passed**.

#### RequestWorker Timeout / Exception Response-Race Hardening

**Status:** Complete and validated.

Concrete gap:
- Timeout and engine-exception branches did not honor a failed `RequestStateManager.set_response()` caused by a concurrent terminal-state transition.
- This could return a failure result inconsistent with the terminal response already persisted by the request manager.

Implementation commit:
- `2d9fac39fb8457d6f95977c9c4413586f6bc27bd` — centralize response persistence through `_store_response()` for timeout and exception paths.

Test commit:
- `ae5ca9c11339457b92fe5c6405ea6006a4ae275f` — add timeout and exception response-persistence race regressions.

Validation:
- `python -m unittest tests/test_request_worker.py tests/test_request_state_response_contract.py` — **27/27 passed**.
- `python -m unittest discover -s tests -p 'test_*.py'` — **306/306 passed**.
- `python -m compileall -q agent api core main.py` — **passed**.
- `git diff --check` — **passed**.

#### Desktop CI Infrastructure

**Status:** Complete and validated.

Implementation commit:
- `2aa00b5e763fdc4bf6256defeb4284b18ac58663` — add `.github/workflows/desktop-ci.yml` for Flutter/macOS CI.

Validated CI behavior:
- Desktop CI installs Flutter stable on `macos-latest`.
- `flutter pub get` succeeds.
- `flutter analyze` succeeds with no issues.
- Full Desktop suite passes **139/139**.
- Backend CI triggered by the same main-branch push also succeeds.

CI evidence:
- Desktop CI run `34992337081` — **success**.
- Backend CI run `34992337189` — **success**.

#### RequestWorker Submission Failure Hardening

**Status:** Implemented; final validation pending.

Concrete gaps:
- `RequestWorker.submit()` could leave a request queued when `asyncio.create_task()` failed.
- The coroutine created for a failed task submission could remain unclosed.
- Timeout and exception response paths had already been hardened, but submission failure needed the same terminal-state discipline.

Implementation commits:
- `4b066facb6f99a89d199c901add1ab53987467aa` — record submission failures as terminal failures.
- `e1a12774675fcd450c18df8aadc7f70f99168491` — close an unsubmitted coroutine when task creation fails.

Regression test commit:
- `d17593e336218cef828d3de4134f2922d3f7572a` — verify task-creation failure becomes terminal and truthful.

#### TaskRunner Failure-Response Contract Hardening

**Status:** Implemented; final validation pending.

Concrete gap:
- When `RequestWorker.submit()` rejects before entering the queue, `TaskRunner` previously changed `created` directly to `failed` without storing a terminal failure response.
- This produced a terminal request whose `response` could remain `None`, weakening the RequestState terminal-response contract and making later status/detail consumers less deterministic.

Implementation commit:
- `66153daa1f927da042ff4e0b8051287911a22e0f` — persist `success: false`, `status: failed`, and reason `Task could not be queued` through `RequestStateManager.set_response()` and return the persisted failure payload in the TaskRunner response.

Regression test commit:
- `384f0381880e955b21130328cd350e52887a1fe3` — extend Task API queue-saturation regression coverage to require the persisted terminal failure response.

Validation status:
- Backend CI run `34994168608` — **in progress** at documentation update time.
- Desktop CI run `34994168618` — **in progress** at documentation update time.
- Local focused/full-suite evidence for this exact head is not yet recorded; therefore this batch is **not yet marked PASS/VALIDATED**.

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
- RequestWorker response persistence must remain consistent with terminal RequestStateManager state under cancellation/timeout/exception races.
- Terminal failed requests created by submission rejection must carry a persisted failure response rather than only a status transition.
- Backend and Desktop changes must have executable CI coverage where the repository supports it.

### Current Next Action
Finish validation of the TaskRunner failure-response hardening at the exact current `main` head. Only after focused regression, full backend suite, compile/static checks, and CI completion succeed should this batch be marked validated. Then continue evidence-backed Phase 10 repository inspection for the next concrete requirement; do not invent a Slice 10.3 from assumptions.

### Runtime response freshness guard

- Added a guard rejecting configured response text already present in the pre-submit page baseline (minimum normalized length 12).
- Added a regression test for the stale `You said: Say hello` response.
- Local validation and repeat real smoke are pending.


## 2026-10-02 — Phase 25.7.0.17 — Behavioral calibration reliability

- Real Desktop smoke exposed a generated React ID becoming stale and calibration accepting a pre-existing response as a fresh response.
- Selector generation now prefers semantic attributes and rejects common generated React IDs.
- Response calibration snapshots pre-submit content and requires a fresh/change transition; attribute-only mutations are ignored.
- Focused test assertions added. Developer-machine validation and repeat real smoke are pending.

## 2026-10-02 — Phase 25.7.0.17 — Calibration script lint correction

- Corrected the generated JavaScript whitespace regex so Dart analyzer no longer reports an unnecessary escape.
- Preserves the intended `\\s+` behavior inside the WebView calibration script.
- `flutter analyze` must be rerun; focused Desktop tests were already 26/26 PASS before this lint-only correction.
## 2026-10-02 — Phase 25.7.0.17 — Real Desktop calibration bootstrap hardening

- First real Desktop smoke reached WebView navigation but calibration failed with a WebKit `FWFEvaluateJavaScriptError`.
- Reworked the generated behavioral-calibration script for a conservative WebKit runtime surface.
- Added explicit DOM root selection, guarded observer/listener installation and calibration error-state exposure.
- Internal syntax and mock-DOM initial execution checks PASS.
- PR #288 remains DRAFT pending developer-machine rerun and real arbitrary-provider smoke.

## 2026-10-01 — Phase 25.7.0.17 — Revised Desktop focused validation PASS

- `flutter analyze`: **PASS — No issues found**.
- Focused Desktop tests: **26/26 PASS**.
- Behavioral discovery, Provider panel lifecycle, submit strategy, machine response and AI WebView manager coverage all pass.
- Backend focused validation remains **33/33 PASS** with compileall and diff checks PASS.
- Remaining gate: real arbitrary-provider Desktop smoke with behavioral calibration and a second automated request.
- PR #288 remains DRAFT pending that real smoke.

## 2026-10-01 — Phase 25.7.0.17 — Desktop validation blocker fixes

- Backend focused validation on the revised behavioral calibration architecture: **33/33 PASS**.
- Fixed Desktop compile/analyze blockers from the architecture revision.
- Provider runtime no longer passes or derives an `authenticated` lifecycle flag.
- Calibration JavaScript no longer contains unnecessary Dart string escapes.
- Obsolete provider lifecycle helper removed.
- Status: **VALIDATION IN PROGRESS — Desktop rerun and real arbitrary-provider smoke pending**.

## 2026-10-01 — Phase 25.7.0.17 — Behavioral Web Interaction Calibration

- Replaced the manual Web Interaction configuration UI with behavioral calibration.
- New Web Providers require one real user message in the WebView to discover composer, submit action and response transition.
- Generated `configuration.web_interaction` version 2 profiles are persisted automatically.
- Web execution fails closed before a valid interaction profile exists.
- Removed the MYAGENT internal login-confirmation gate; Provider runtime readiness no longer depends on an `authenticated` configuration flag.
- Added focused Desktop discovery-service and calibrated-profile regression coverage.
- Status: **IMPLEMENTED — developer-machine validation pending**.


## 2026-10-01 — Phase 25.7.0.17 — Backend focused validation PASS

- Developer-machine focused backend suite: **31/31 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff --check`: **PASS**.
- Baseline-to-HEAD `git diff ... --check`: **PASS**.
- Only a non-failing Python `datetime.utcnow()` deprecation warning was emitted.
- Batch remains open only for the required real arbitrary-provider Desktop smoke.

## 2026-10-01 — Phase 25.7.0.17 — Desktop focused validation PASS

- Developer-machine `flutter analyze`: **PASS — No issues found**.
- Focused Desktop tests: **22/22 PASS** across provider panel lifecycle, submit strategy, machine response and AI WebView manager coverage.
- Stale vendor-specific test helpers and the outdated `interactionConfiguration` fake-manager contract are resolved on the current branch.
- Batch remains open pending backend focused validation, compile/diff checks and real arbitrary-provider Desktop smoke.

## 2026-10-01 — Phase 25.7.0.17 — Validation failure recorded

- Developer-machine backend suite: **30/31 PASS**; API error-mapping test expected **422** but received **409**.
- `python -m compileall agent tests`: **PASS**.
- Flutter analyze reports **5 issues** from stale test contracts after removal of vendor-specific helpers and addition of `interactionConfiguration`.
- Batch remains **NOT VALIDATED** and PR #288 remains **DRAFT**.
- Handoff: `docs/history/PHASE25_BATCH25_7_0_17_VALIDATION_HANDOFF_2026-10-01.md`.

## 2026-10-01 — Phase 25.7.0.17 — Truly Dynamic User-Defined Web Provider Interaction

- قرارداد declarative `web_interaction` برای Web Providerها اضافه شد.
- composer، submit و response در Desktop از configuration خود Provider استفاده می‌کنند و دیگر از Provider ID یا domain برای انتخاب adapter استفاده نمی‌شود.
- adapterهای vendor-specific قدیمی از runtime codebase حذف شدند.
- UI امکان تعریف و ویرایش selectorها و submit action را فراهم می‌کند.
- Issue: #287.
- وضعیت: **IMPLEMENTED — developer-machine validation pending**.

## 2026-09-29 — Phase 25.1 Generic Intent Admission — CLOSED

- Batch 25.1A: canonical PROJECT/TASK/CHAT/QUESTION/AMBIGUOUS resolution and domain-neutral generic Project admission.
- Batch 25.1B: production `TaskRunner` async-admission wiring and fail-closed explicit-classification evidence semantics.
- Validated implementation head: `2627c54b831547e27e00cbe06e3ad7b944298ecf`.
- Local validation: **23/23 focused/regression tests PASS; compileall PASS; diff checks PASS; clean working tree**.
- History: `docs/history/PHASE25_BATCH25_1B_VALIDATION_2026-09-29.md`.
- Status: **Batch 25.1 CLOSED**.

# Engineering Changelog

این سند فقط تاریخچه است؛ مرجع تصمیم معماری یا وضعیت فعلی نیست.

## Semantic / Action Foundation
- `84393c6c08199a8d955b09c5e600765dfae47aef` — semantic ActionMapper
- `6c036ab3610317d237093421b2396a81a1c3fbd6` — semantic tests
- `650dfd6912c288aa24f5b4edd22ae14e0f13e5d3` — unittest TestCase fix
- `d98ae724442bbc43c5f66f60dcbe7ace98132e4a` — IntentConverter fix
- `6d56279475a543d774831e65179ee6d71ee94bf5` — full semantic flow tests
- `024a530db5f5c2ccd3eec5484c61ded6182cadf3` — strict ActionProtocol normalization
- `9a3b5d2c074b1203935489a560378c9f56f3e3a5` — ProviderBridge fail-closed
- `57ee8fe6653e5a139e1f7eb255bc1876baf2e792` — ActionProtocol tests

## Desktop / Observability / History
- `d192de0d376b979a9ef16b0e2de55329fa1fa7d6` — UI overflow fix
- `9159cc65442bb3f7d16b2c09a44be84fbd3d0416` — Task viewer Material isolation
- `1eb3211d20b8e437b065136fb324ffe5bfb3e658` — History viewer isolation
- `6542359a58532f6798056a3efda41db8e017fe01` — Workspace explorer isolation
- `66b787e9c5c8d27fee25718045a3c62d1a120f65` — cancellation UI
- `75d0508328c5a696ef99fa0fd34d8f54a235c405` / `3d4f6413c9e88a6753dedba32418787cb308495a` — metrics
- `721647546e183a20f8ecf7b13702af82b19f337b` / `ce5a36fadd78fc30d1f68f93fe0d4f4dd6575755` — metrics API
- `36f9c24d16759693aa2c49a7965c561e60957544` / `b625199913490dabcbaf82d2bf079444ba16df7c` — desktop metrics
- `2f824b2a30bc976a90cf2e1dfe511e0f4d58d12b`, `80fa4969153824d4d51a4bf29e3d1fce300c2ee3`, `7ed75387bf3df68d7a9b385452b857844f40c97e` — observability semantics
- `d4a43999038539ab14147117b5f28c2a5b95ba49`, `852aee025ff4bea7b245241266b3e6951e7d9300`, `7567dff99f065dbff41cf2813b6573bf58c0ed7c`, `c314e3359502a96804f058f737c0cd8560789a53` — history
- `202e6b17ad0ffee81bbecd51d8883165eefe1ea0`, `7aa06df742399f3279906d14679454e729c35d7f`, `f8968f61dfc20e5a9b0e5819cff89c65f2f2c9b4` — desktop history
- `1b317efbb83c4f07c0ddd8b49d55147291d59a3d`, `fc97fcadfee0007387748ce45e3827b1ed92f0a4`, `ea712c4d17faecb035f80a8185063b5d68db08ee` — history hardening

## Provider / Security
- `3cd3387cba2229ad83a5458ae7468b8b8d1b2b25`, `1959f07e8878b01a9597f4e57f162d21f6e2c415` — provider response contract/normalization
- `e717b9ed28414ca62b1f0f68b2be6c824120916c`, `941a7de16d87a130062b917c8c103f481d7746e1`, `4cdc51fcf5ce706eec59567215a8dc3fabea0b05` — command security
- `b0daab38c81c8deaf052c0d56cf491f49e5f61a6`, `f5f119375723fff827a1fb9d48f2192f9641099a`, `f5d2e805e138a3101d37f068b1db512a5aba9560` — provider integration

## Multi-Provider
- `f60b962306d4d10c07206d6f31d6d20026b6994d`, `77cf9709ad3a876946863dfb648a4ef95212e14a` — bounded execution contract/hardening
- `25e91eb05c8dc10cc20a7ebd5a9932f3f90664aa`, `e2f002c2db2e9f451d534819e286fcad74518835` — Decision/Aggregator
- `6f73c19445011697750a65f9a55cb290b0ac0fb1` — ExecutionEngine integration
- `8212659bf8e7093f8f97d2018b38430ce32369ba` — contract hardening
- `1a11feb018f0fbd9934654780425d806e7fc18e4` — regression tests

## Documentation Architecture Migration
این milestone ساختار documentation را از فایل‌های monolithic/domain-mixed به context، architecture، ADR، contracts، roadmap و history تفکیک می‌کند.

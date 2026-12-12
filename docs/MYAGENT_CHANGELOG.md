## 2026-12-12 — Batch F ComfyUI model-family-neutral execution composition (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/inference/comfyui_workflow_execution.py` to compose the immutable workflow catalog, measured node-package closure, live node inventory, managed-artifact resolver, typed compiler and bounded execution API. Each invocation selects an exact application-owned template ID/version; caller workflow JSON is not accepted. The service re-verifies package closure, live socket schemas and managed artifact digests before compilation, then checks output node identity and image/video task kind after execution. This is the shared model-family-neutral execution pipeline for image and video templates.

Production family templates/package records, ComfyUI process supervision and OS isolation, UMRP-bound package acquisition/installation, Driver/Provider/API/Chat registration and model-backed qualification remain pending. Developer-local validation is pending; no PASS is claimed.

## 2026-12-12 — Batch F ComfyUI execution transport hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The compiled-workflow execution transport now requires an injected process-shared execution lease in addition to the process-ownership verifier. The lease serializes all MYAGENT clients that share one ComfyUI process, preventing the global ComfyUI interrupt endpoint from racing another MYAGENT workflow. Execution uses an end-to-end asyncio deadline, interrupts submitted work on cancellation/failure, rejects completed error histories immediately, and validates the exact declared output-node set. Focused regression coverage was updated. This remains a transport component, not a registered image/video Driver; local validation is pending.

## 2026-12-12 — Batch F ComfyUI bounded execution API transport (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ADR-144 Batch F now includes a bounded ComfyUI execution transport in `backend/agent/inference/comfyui_execution_api.py`. It accepts only compiler-produced workflow values, checks a caller-supplied MYAGENT process-ownership predicate before every request, restricts transport to numeric loopback, and limits requests to prompt submission, exact prompt history, interruption and output retrieval. It serializes executions per client, bounds graph/response/output sizes, binds retrieved outputs to declared output nodes, rejects path traversal and validates media signatures plus SHA-256. Focused tests are in `backend/tests/test_comfyui_execution_api.py`.

This is a source increment only. Process supervision, isolated Custom Node installation/execution, production workflow/package catalogs, image/video Driver and API/Chat composition, exact model-family/host qualification and model-backed acceptance remain unimplemented. Local validation is pending; no PASS is claimed.

## 2026-11-21 — Batch 06 signed-manifest runtime probe policy integration (SOURCE COMMITTED; VALIDATION PENDING)

- Added optional signed Runtime Manifest v2 package `probe_policy` metadata with bounded health/capability argv, timeout and environment.
- Candidate fingerprints bind the policy when present; manifests without the optional field preserve their previous fingerprint canonicalization.
- The consent provider resolves policies only for exact installed artifacts in a fresh, trust-verified dependency closure. A bounded resolver caches by full artifact identity and only reuses an unexpired manifest with the same sequence/digest.
- Activation composition and the Backend release hook now use these signed policies to construct health/capability callbacks. Desktop/HTTP cannot supply command arguments or environment; missing policy fails closed.
- Added manifest, fingerprint, provider, policy resolver and composition tests. Exact source commits and required local commands are recorded in `docs/history/VALIDATION_LOG.md`.
- Local pytest, compileall and Ruff are **PENDING**. This is not full Batch 06 or production acceptance; concrete signed release policies, Windows supervision, packaged trust/replay and actual inference routing remain open.

## 2026-11-21 — Batch 06 runtime probe callback validation

The focused runtime probe callback/activation regression slice now has developer-reported local validation PASS: 42 tests passed (plus 2 subtests), targeted compileall completed without errors, and the final targeted Ruff rerun returned `All checks passed!`. The final `__all__` deduplication/order correction is commit `9a73acb0d2733c2d6e8da98470134f1db91a3638`.

This is a focused validation result only; Batch 06 and production acceptance remain incomplete. Release-owned probe policy provisioning, Windows process-tree supervision, packaged activation acceptance, and real inference routing remain open.

## 2026-09-29 — Phase 25.1 Generic Intent Admission — CLOSED

- Batch 25.1A: canonical PROJECT/TASK/CHAT/QUESTION/AMBIGUOUS resolution and domain-neutral generic Project admission.
- Batch 25.1B: production `TaskRunner` async-admission wiring and fail-closed explicit-classification evidence semantics.
- Validated implementation head: `2627c54b831547e27e00cbe06e3ad7b944298ecf`.
- Local validation: **23/23 focused/regression tests PASS; compileall PASS; diff checks PASS; clean working tree**.
- History: `docs/history/PHASE25_BATCH25_1B_VALIDATION_2026-09-29.md`.
- Status: **Batch 25.1 CLOSED**.

# Engineering Changelog

## 2026-11-11 — ADR-076 Batch 7 TYPE_TEXT Operation integration (FOCUSED VALIDATION PASS)

- Trusted Operation-approved text resolution, authenticated exact-content approval preview, durable TYPE_TEXT dispatch-context integration and independent fresh AX read-back verifier implemented.
- Developer-reported focused Backend validation: **47/47 passed**; exact tested checkout SHA was not included in the terminal output. See `docs/history/VALIDATION_LOG.md`.
- CLICK/PRESS_KEY verifier integration and live macOS/TCC/E2E remain open. No new Action catalogue entry enabled.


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


## 2026-12-04 — Batch 3 output receiver and Installer handoff

Added the verified Worker Runtime output handoff into the existing managed Installer staging/publication transaction. The source now has focused developer-reported validation: Python compileall, Ruff, 38 Backend pytest cases, 13 XPC adapter unittests, focused output-manifest Runner XCTest and full Runner XCTest all passed. This is not end-to-end installation acceptance: live Worker/XPC orchestration, effective sandbox/network denial, real offline Diffusers installation, Registry activation/recovery and MPS inference remain open. Both Worker execution gates remain disabled.

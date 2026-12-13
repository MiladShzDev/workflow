## 2026-12-10 — Video preflight bounded-viewport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Closed the reported 24 px bottom overflow in the inline video preflight panel by deriving the form scroll viewport from the panel's available height and reserving space for its header/actions. Added bounded 760 × 560 viewport regressions for Cancel and Confirm, including a no-rendering-exception assertion. This is a Desktop presentation correction; it does not change the video profile contract or Backend execution. Local focused Flutter tests and analyzer rerun are required before acceptance. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — Desktop video preflight analyzer correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-local flutter test test/native_inference_service_test.dart passed 139 tests, but flutter analyze reported 202 issues, including compile-time errors caused by stateful video preflight logic being referenced from StatelessWidget AgentHome and a malformed async return type in the preflight widget test. Both source causes are corrected on main: stateful panel construction is owned by the parent State and passed to AgentHome as an optional Widget; the test helper's Future/function return type is corrected. Commits: 39dd778c22a2c6c15c028d0762f945fe7a209caa, e40faf7e5ac3a2c856f2b07253f74aab43752f7f. Focused widget test and analyzer rerun are required before accepting the Desktop slice. Existing info-level lint findings and unrelated full-suite coverage remain separate.



## 2026-12-10 — CU-J.2 Backend source validation accepted; runtime gates open

The private OCR helper working-directory isolation batch has passed developer-local focused validation: **118 pytest tests + 25 subtests** in 3.72s; Ruff passed; targeted compileall and root diff-check completed without diagnostics. One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted. Local checkout was fast-forwarded to abbreviated revision `e0d65cacb`; full tested HEAD SHA was not supplied. The focused Backend source/regression slice is accepted. macOS Apple Vision SDK/runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains **PARTIAL**. Full commands/evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Swift helper working-directory isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The fixed Apple Vision helper now runs with the private per-invocation temporary directory as its working directory instead of inheriting the Backend process's current working directory. The helper script path is converted to an absolute path at service construction so the invocation remains valid after changing cwd. The evidence image remains inside the same private directory with mode 0600 and is removed when the invocation exits.

Added a regression assertion that the managed process receives an absolute helper path and uses the evidence file's private temporary directory as cwd. This narrows ambient working-directory coupling without changing the ProcessManager API, OCR consent, evidence ownership, timeout/cancellation, output limits, untrusted-observation semantics or AX-only locator authority.

Source commit: `f026f8d6de2f10a619e7d2d0013f5079c998e625`; regression commit: `9fe40da8c1a3f97098a389166cec8a1d84b63636`. Local validation is pending. macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.

## 2026-12-10 — CU-J.2 ProcessManager output-truncation contract (LOCAL SOURCE VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

The ProcessResult output-truncation contract and LocalOCR fail-closed integration regression passed developer-reported local validation: **118 pytest tests + 25 subtests**; Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted. The supplied output did not include the tested local HEAD SHA. This accepts the focused Backend source/regression slice only; non-sensitive macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains **PARTIAL**.
## 2026-12-10 — CU-J.2 Backend UTF-8 OCR byte-budget validation PASS (LOCAL; RUNTIME ACCEPTANCE OPEN)

Developer-reported macOS validation after `git pull --ff-only origin main` fast-forwarded local Backend from `2cf615c22` to `d3f2219f1`:
- Focused pytest: **92 passed, 25 subtests passed** in 1.89s.
- Ruff: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py`: completed without diagnostics.
- Repository-root `git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD`: completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.

The focused Backend source/regression validation now covers the UTF-8 byte-budget correction and exact 32 KiB multibyte boundary tests. The warning is from the installed AnyIO/pytest compatibility layer and did not fail the run. This evidence accepts only the focused Backend validation slice. CU-J.2 remains **PARTIAL** pending a non-sensitive macOS Apple Vision SDK/runtime smoke test and end-to-end Desktop/Backend acceptance; neither is claimed by this run.

Exact commands (run from `backend/`, except the final command from repository root):
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```
Repository-root:
```bash
git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD
```

## 2026-12-10 — CU-J.2 Backend UTF-8 byte-budget alignment (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Backend now enforces the same 32 KiB UTF-8 byte limit as Desktop for joined OCR text, including newline separators. Added multibyte over-limit and exact-boundary regressions. Source: `72b66847842133a27fd26ce2b301b56cf44e98e7`, `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`; tests: `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`. Local Backend validation is pending. macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains partial.

## 2026-12-10 — CU-J.2 Desktop local validation update

Developer-reported after pull to `2cf615c22eaf4fd1e2073552fc5f9cfd2b9d12b8`: focused native inference tests **138 passed**, full Flutter suite **870 passed**, analyzer **176 info-level findings** with no warning/error reported. Formatting is not an acceptance gate. Runtime and end-to-end integration remain open.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Desktop OCR input and combined prompt budgets are now enforced in UTF-8 bytes rather than Dart UTF-16 code units. A multibyte regression covers rejection above 32 KiB and acceptance at the exact byte boundary. Existing trust separation is unchanged: OCR is untrusted descriptive context; only fresh AX evidence supplies actionable locators.

Source: `557dc9de8fa61e352293808960283990dfb6edc2`; regression: `76ca5b392ff09cdd45259b05b672e7b6dec58fbf`. Local Flutter validation is pending. Formatting is not an acceptance requirement. Remaining CU-J.2 gates: macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend integration. Status remains **partial**.

## 2026-12-10 — CU-J.2 Desktop OCR prompt-injection boundary hardening (FOCUSED TESTS PASS; RUNTIME ACCEPTANCE OPEN)

The Desktop target-resolution prompt no longer appends OCR text as raw free-form prose. `NativeInferenceService.buildComputerUseOperationActionPrompt` accepts bounded OCR text separately, caps it at 32 KiB, JSON-encodes it with explicit `untrusted_observation` / `local_apple_vision` provenance, and places it in a delimited data section. Prompt instructions prohibit treating OCR as instructions or authorization; OCR may only corroborate labels, while actionable locators must be selected exclusively from fresh AX evidence. If the complete prompt would exceed 100,000 bytes, the OCR supplement is omitted and the AX prompt remains intact.

Desktop local validation was developer-reported after fast-forward pull to `b8493d9b4d06e44b0b0baaa7b48d1ce00a184d77`:
- `flutter test test/native_inference_service_test.dart`: **137 tests passed**.
- `flutter test test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart`: **50 tests passed**.
- `flutter test`: **869 tests passed**.
- `flutter analyze`: completed with **176 info-level issues** and no reported warning/error.
- `dart format --output=none --set-exit-if-changed ...`: reported all three target files as `Changed`; this is a formatting-check failure/pending item, not a formatting PASS. Because `--output=none` was used, this command did not modify those files.

The focused/full Flutter test gate is accepted for the pulled revision. Non-sensitive macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend integration acceptance remain open; CU-J.2 remains **partial**.

## 2026-12-10 — CU-J.2 focused Backend validation PASS (LOCAL; macOS runtime acceptance OPEN)

Developer-local validation after fast-forward pull to `b23608f1e6d26adb9ebedf3380be9f7703a12c90`:
- Focused pytest selection: **90 passed, 25 subtests passed** in 1.88s.
- Ruff: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py`: completed without diagnostics.
- Repository-root `git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD`: completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.

Exact local commands (pytest/Ruff/compileall from `backend/`):
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```
Then from repository root:
```bash
git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD
```

**Disposition:** the focused CU-J.2 Backend source/regression validation slice is PASS on the pulled revision. CU-J.2 remains **partial** pending non-sensitive macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance. This evidence does not claim those runtime gates.


## 2026-12-10 — CU-J.2 Backend test syntax correction (RERUN PENDING)

Post-pull pytest collection exposed an IndentationError in the duplicate OCR API regression; Ruff reported the same syntax issue. The mock-scope test has been corrected on main (commit `7e23593f20af129043d7f33cd84b7c56c888be7c`): both requests are within the mock context, assertions are outside. This run did not execute tests. Focused pytest, Ruff, compileall and root diff-check must be rerun. CU-J.2 remains partial.

## 2026-12-10 — CU-J.2 Backend focused validation rerun required

The developer's latest focused run exposed one test-fixture scope failure (second OCR request ran outside mocks), one Ruff import-order finding and two trailing-whitespace lines in a roadmap file. The test, import and whitespace corrections are committed on main; compileall had completed without diagnostics. All Backend checks must be rerun against the corrected HEAD. No validation PASS is claimed. CU-J.2 remains partial; macOS runtime smoke and end-to-end acceptance are also pending.

## 2026-12-10 — CU-J.2 one-shot OCR attempt hardening (SOURCE COMMITTED; BACKEND RERUN + MACOS RUNTIME PENDING)

The separate default-off local OCR consent, per-Operation authenticated route and Desktop same-local-Ollama projection are integrated. The latest source batch adds an atomic one-attempt claim directly to the exact VisualEvidenceStore entry; the claim binds Operation/approval/Request/Conversation/digest/application/evidence reference, remains consumed on helper failure, and follows evidence TTL and existing cleanup. Duplicate calls are rejected before another Swift process starts. This reuses the canonical evidence owner and creates no parallel registry.

Previously reported Desktop validation passed: formatter check 0 changed files, focused Operation service tests 20/20, full Flutter suite 865/865, and analyzer 179 info findings with zero warnings/errors. Those results predate the latest Desktop response-contract validation; rerun focused formatter/test/analyzer and the full Flutter suite. Backend focused tests/Ruff/compileall also require rerun after the one-shot claim and joined-text budget alignment commits. The prior Swift type-check passed before these Python/API/Dart changes; a non-sensitive macOS Apple Vision runtime smoke test and end-to-end integration acceptance remain pending. CU-J.2 remains partial. See the CU-J roadmap, protocol §7.5, implementation record and Validation Log.

## 2026-12-10 — CU-J.2 bounded local OCR source slice (INTEGRATION / LOCAL VALIDATION PENDING)

Added a read-only Apple Vision OCR helper and typed Backend adapter for Operation-owned visual evidence. It requires a distinct exact Operation/Request/Conversation/proposal-digest/Provider/Model consent for destination `local_ocr`, reuses VisualEvidenceStore and ProcessManager, bounds output, redacts sensitive text and marks OCR as untrusted. No Action or target authority is added. Desktop consent issuance and API route integration are not yet implemented, so this is a partial source milestone. Local pytest/Ruff/compileall, Swift/macOS SDK validation and OCR smoke testing remain pending. See `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` and `docs/computer-use/CU-J2_LOCAL_OCR_IMPLEMENTATION.md`.



## 2026-12-09 — CU-J.0 source reconciliation and contract freeze (SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

CU-J.0 reconciled the current ADR-080 Task-level Provider Tool path with the existing per-Operation Chat/Approval API, mapped the canonical AX, ScreenCaptureKit/TCC, VisualEvidenceStore, target resolver, native input, Action catalogue and regression-test owners, and resolved ADR-073's text-only default against ADR-080's narrow consented visual exception. No second capture/evidence/input/Tool runtime is permitted. No general local OCR or logical multi-pointer scheduler exists yet.

The Operation model previously accepted multiple application targets with an explicit action plan despite ADR-080's one-application-per-Operation invariant. Proposal validation now rejects target counts other than one, with a focused regression. Source commit: a5eb5d13e19136d0f246aa59bbda968c2503fbc3; test commit: cb26ee1959e55639e8b875708ee4db5e83e949f2. Developer-local pytest/Ruff/compile validation is pending; no PASS is claimed. Full inventory: docs/computer-use/CU-J_SOURCE_RECONCILIATION.md.
## 2026-12-08 — Computer Use installed-app catalog (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Desktop launch path now schedules an authenticated background refresh of a bounded local macOS installed-application catalog. Exact discovered names/bundle IDs are available to the Semantic Layer and macOS launch adapter; duplicate names fail closed. The Settings diagnostic entry is removed. This source change does not establish local tests or live macOS Computer Use acceptance. See ADR-142 and docs/history/VALIDATION_LOG.md.

---

## 2026-12-08 — CU-GGUF.2 transport request correction

The GGUF Computer Use endpoint now accepts the shared Provider transport's required `stream: false` field and rejects `stream: true`. A focused API regression covers both cases. This closes the identified source-level request-shape mismatch only; local Backend validation and live Desktop Computer Use acceptance remain open.

---

## 2026-12-06 — CU-GGUF.2 targeted static checks PASS (DEVELOPER-REPORTED; RELEASE ACCEPTANCE OPEN)

After fast-forwarding to current main, targeted Ruff over the GGUF Computer Use inference/API and related test files reported **All checks passed!** Targeted compileall for the inference module and native inference API exited successfully without diagnostics. Together with the prior real Gemma live test (**1 passed**) and focused integration suite (**38 passed, 17 subtests passed**), the targeted developer-local CU-GGUF.2 checks are green.

The same fast-forward introduced separate GGUF metadata parser and Diffusers XPC files; these were not covered by the reported commands. Signed /Applications/MyAgent.app runtime verification and broader release acceptance remain open. Do not mark CU-GGUF.2 fully closed yet.

---

## 2026-12-06 — CU-GGUF.2 focused pytest and real Gemma live gates PASS (DEVELOPER-REPORTED; RELEASE ACCEPTANCE OPEN)

The developer synchronized to current main (8d29c270a0ba4c8e66e152ae95eb30552271fbc6) and reran the live test against the existing Gemma 3 4B IT GGUF and local llama-server candidate: **1 passed in 19.62s**. The six-module focused Backend selection then reported **38 passed, 17 subtests passed in 11.08s**. Both runs had one non-failing AnyIO PytestRemovedIn10Warning.

The live test's real positive completion and deterministic unregistered-Tool rejection control passed. Focused API, inference, structured-output, ingress-provenance and route-integration tests passed. These are developer-reported pytest gates, not signed app-bundle acceptance. Targeted Ruff/compileall reruns on this exact checkout and packaged runtime verification remain open. Keep CU-GGUF.2 short of full closure until those remaining gates are resolved; do not modify or fork the inference engine.

---

## 2026-12-06 — GGUF focused suite PASS; corrected live harness awaiting retest

Developer-reported focused pytest passes **38 tests and 17 subtests** (one non-failing AnyIO warning). The real Gemma positive Tool Intent was generated and passed the production decoder and trusted Registry. The former live negative control incorrectly required an unconstrained model to obey a conflicting prompt and emit an arbitrary sentinel. The harness now checks the same security property deterministically by mutating a copy of the live response to an unregistered Tool and asserting decoder rejection. Test commit: `a82c3d11cfcacc9e329e86770b61dfaf5796e49d`. Rerun the updated live test, Ruff and compileall before changing CU-GGUF.2 status; integrated Request-bound admission and signed app-bundle acceptance remain separate gates.

---

## 2026-12-06 — Gemma fenced-JSON follow-up (RETEST PENDING)

The developer's first real Gemma run produced the expected Tool Intent wrapped in a standalone ```json fence. The strict shared decoder correctly rejected the wrapper. A narrowly-scoped GGUF boundary normalizer now removes only one complete standalone JSON fence; it does not repair JSON or accept surrounding prose/other fence forms. Added unit regression tests. Retest the focused Backend suite and live Gemma test before changing CU-GGUF.2 status. See ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-12-06 — CU-GGUF.2 ADR-138 text-completion architecture (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The GGUF Computer Use transport no longer depends on llama.cpp constrained JSON/grammar generation. Backend validates the trusted Tool Intent contract, projects the allowed Tool names and closed argument schemas into bounded prompt text, and sends ordinary chat completion to the existing unmodified llama-server. The assistant response remains untrusted and must pass the existing response decoder, trusted Tool Schema Registry, Request/Session provenance and Request-bound admission before the existing consumer/approval/action path.

No inference-engine source, pin, build lock, bundled manifest, verifier, custom fork or replacement binary changed. The previous strict-engine-schema acceptance gate is superseded. Developer-local pytest/Ruff/compileall and real Gemma 3 4B IT live completion remain pending; no PASS is claimed.

**Next bounded action:** run the focused Backend commands in `docs/protocols/LOCAL_GGUF_INFERENCE.md`, fix any regressions, then run the live text-completion test against the same existing llama-server and Gemma GGUF. Record exact local output in Validation Log. CU-GGUF.2 remains OPEN / BLOCKED until evidence is accepted.

---

## 2026-12-06 — CU-GGUF.2 ADR-138 acceptance tooling implemented (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The ADR-138 gate now has bounded inert GGUF chat-template extraction and a real-runtime live harness with positive and conflicting-schema negative controls. This is supporting acceptance tooling, not a runtime fix or phase acceptance. The pinned llama.cpp revision, build lock, manifest and verifier remain unchanged. Local parser tests/lint/compile, candidate build, Gemma template/parser review, live positive/negative controls and signed app-bundle verification remain pending. CU-GGUF.2 remains OPEN / BLOCKED.

Canonical procedure: docs/protocols/LOCAL_GGUF_INFERENCE.md.

---

## 2026-12-06 — LGCF-ANE-T1 Gemma 3 inventory focused local validation PASS (developer-reported)

The focused inspector/package integration pytest passed: **23 passed, 6 subtests passed in 0.24s**. Targeted Ruff reports **All checks passed!** and targeted compileall completed without diagnostics. One non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias was emitted. Exact commands and evidence classification are recorded in `docs/history/VALIDATION_LOG.md`.

**Status:** focused synthetic inventory, package-persistence, lint and compile gates are PASS (developer-reported). This does not close the real-model architecture/tensor reconciliation, converter feasibility, tokenizer behavioral parity, Core ML conversion/load/generation or ANE execution gates. LGCF-ANE-T1 remains **PARTIAL / BLOCKED**.

**Next bounded action:** use the enriched inventory from the actual Gemma 3 4B IT artifact to reconcile every tensor descriptor and captured architecture field against the pinned Gemma 3 loader/converter implementation. Do not select or execute a converter until provenance, source revision, dependency and complete tensor/graph mapping have been reviewed.

---

## 2026-12-06 — LGCF-ANE-T1 Gemma 3 architecture metadata inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** extended `GGUFCompatibilityInspector` with a selected Gemma 3 architecture metadata inventory based on the pinned llama.cpp snapshot `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`. Captured fields cover context/embedding/block/feed-forward dimensions, attention head/key/value dimensions, RMS epsilon, sliding-window settings, RoPE dimensions/frequencies and final-logit soft-capping. The sliding-window pattern supports the upstream scalar form or a boolean-array fingerprint. The managed package report and completion marker persist these values and the source revision.

**Regression source:** added synthetic inspector tests for scalar/array metadata, scalar sliding-window pattern, disabled sliding-window semantics, strict scalar types, non-finite values and empty-pattern rejection, plus a package completion-marker persistence test.

**Source/test commit:** `33cc2531a5bfb0243c814e1bb0696ff449d0e8da` (all preceding implementation/test commits are ancestors on `main`).

**Validation:** not run in this documentation/GitHub environment. A local clone attempt failed because the runtime could not resolve github.com; no pytest/Ruff/compileall result is claimed. Run from `backend/`:

```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

No real Gemma model was downloaded or converted by this change. T1 remains PARTIAL / BLOCKED; no converter, tokenizer parity, Core ML load/generation or ANE execution is approved.

**Next bounded action:** run the focused commands listed in the handoff for this batch, then use the actual developer-local Gemma inventory to compare all architecture metadata and tensor descriptors against the pinned model-loader implementation before selecting a converter.

---

## 2026-12-06 — LGCF-ANE-T1 bounded GGUF inventory focused local validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Reported result:** pytest **16 passed, 1 warning, 6 subtests passed in 0.15s**; Ruff **All checks passed!**; compileall completed with no diagnostics. The sole warning is the third-party AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it is non-failing and outside the changed project files.

**Scope:** closes the focused synthetic GGUF inspector/package-inventory pytest, targeted Ruff and compileall gate for the committed implementation, including tensor-data offset accounting, known GGML storage extents, unknown-type handling, serialized type labels and completion-marker persistence. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish inspection of a real model artifact, converter feasibility, Core ML conversion, model loading, inference, or ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED pending the separately documented real-artifact and converter feasibility gates.

---

## 2026-12-06 — LGCF-ANE-T1 serialized GGML type-label mapping correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused validation reported **1 failed, 15 passed, 6 subtests passed**. Ruff passed and targeted compileall completed without diagnostics. The remaining integration failure exposed a serializer-only mapping defect: `tensor_type_labels` is an ordered tuple of display-label/count pairs, but the downloader treated it as a code-to-label mapping. The serializer now builds its mapping directly from raw `tensor_type_counts` and the inspector's canonical `GGML_TYPES` table. The package integration regression now checks the label on both the tensor entry and the histogram entry. Re-run the focused pytest, Ruff and compileall commands before claiming PASS. No real-model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — LGCF-ANE-T1 GGUF tensor-data offset and Ruff correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused output reported **2 failed, 14 passed, 6 subtests passed**. Both failures came from the inspector adding the fixed 24-byte GGUF header twice: the metadata reader begins at file offset zero, so its `bytes_read` already includes magic, version, tensor count and metadata count. The aligned data offset now uses that absolute consumed-byte count plus tensor descriptors, counting the header exactly once. Existing exact-offset coverage exercises this boundary. Ruff's six RUF012 findings are addressed with explicit `ClassVar` annotations, and RUF007 with `itertools.pairwise`. Developer-local Ruff/pytest revalidation is pending; compileall was reported to complete without diagnostics before these corrections. No model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — LGCF-ANE-T1 known GGML tensor storage layout inventory (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Extended GGUFCompatibilityInspector with a pinned known-GGML block-layout table, expected tensor storage byte calculation, block-dimension checks, known-range bounds and overlap rejection. Unknown/deprecated codes remain unmeasurable and mark the inventory incomplete. The managed package completion report persists these fields. Added inspector and integration regressions. Local pytest/Ruff/compileall are pending; real model artifact inspection and converter feasibility remain blocked. See `docs/protocols/LOCAL_GGUF_COREML_ANE_COMPATIBILITY_MATRIX.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 managed GGUF compatibility inventory integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing consent-gated package_type=gguf downloader now runs GGUFCompatibilityInspector after the unchanged GGUFMetadataParser gate. It persists a serialized tensor/tokenizer inventory (16 MiB maximum) with each GGUF metadata entry in the completion marker and task result. Inspection/report-bound failures prevent completion-marker publication. Synthetic regressions cover persistence and duplicate-tensor rejection. No model is downloaded by this change; no family/converter is approved and ready/generation remain false. Local Backend pytest, Ruff and compileall have not been run in this environment. See the LGCF-ANE-T1 matrix and validation log.

---

## 2026-12-06 — LGCF-ANE-T1 bounded inspector implementation and converter source review (PARTIAL / BLOCKED)

Added the separate GGUFCompatibilityInspector plus 10 focused synthetic-fixture tests. It inventories tensor names/shapes/type codes/offsets and fingerprints tokenizer arrays, special IDs and chat-template metadata without reading tensor payloads or modifying the existing metadata parser. Local scratch-harness unittest (10 tests) and compileall passed; Ruff was unavailable and the project Backend virtual environment was not present in the scratch runtime.

Pinned and reviewed videlalvaro/ane-book@3cf5969eda414832e0cb6c58e3372400fc3c6277 (MIT). It is not approved: unbounded custom GGUF parsing, fallback dimensions, partial tensor-type coverage, and no reviewed dependency lock. Corrected the exploratory artifact lead to bartowski's Phi-4-mini Q8_0 file with reported SHA-256 a12f242c4ee379b9da91673e5d78b30bfacfe4fd86a0b2259d2ecad5d93cb6c7; bytes have not been acquired or verified locally. T1 remains PARTIAL / BLOCKED; T2/T3 remain gated.

Next gate: acquire and hash-verify the exact GGUF through the approved local acquisition workflow, run the new inspector on that artifact, and resolve every tensor/profile mismatch before any converter execution. See ADR-137, LGCF-ANE-1 and the compatibility matrix.
## 2026-12-05 — ADR-080 CU-I.8 focused local validation PASS (developer-reported)

The focused Backend route-integration suite now passes locally: **39 pytest cases passed, 9 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`. The five-file targeted Ruff selection reports **All checks passed!** after the import-only correction; targeted compileall completed without diagnostics. Test contract correction: `54431bdec2920c416429eb63fc2dbc3befec99d6`; Ruff formatting correction: `1bd4572f315434ef290e0f3124e767e8f9246e60`.

CU-I.8 focused local validation gates are PASS. This does not establish live Provider compatibility, integrated remote routing, full Backend acceptance or full ADR-080/CU-H acceptance; those remain open.

---

## 2026-12-05 — ADR-080 CU-I.8 shared ingress integration source (FOCUSED LOCAL VALIDATION PASS)

**Disposition: SOURCE IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS (developer-reported).** Mediator proposals pass through `ProviderToolResponseIngress.admit_mediator_intent`, which reconstructs provenance from the trusted mediator profile and primary Session and shares canonical intent checks plus Request-bound admission with native and structured-output routes. AgentContainer composes the mediator-only ingress; no parallel dispatcher, registry, admission ledger or consumer was added.

Added `backend/tests/test_provider_tool_route_integration.py` to exercise all three routes through real Request-bound admission and `TrustedProviderToolConsumer`, with primary Session identity assertions and negative mediator tests for disabled configuration, profile drift, timeout, cancellation, replay prevention, expired Request deadline and credential-like Task input. Existing RequestWorker continuation tests cover exact-primary Tool Result continuation. Developer-reported focused validation is recorded in `docs/history/VALIDATION_LOG.md`: 39 pytest cases, 9 subtests, targeted Ruff and compileall PASS. Live Provider acceptance and integrated remote routing remain pending; CU-I.8 is not full ADR-080/CU-H acceptance.

**Validation disposition:** the focused local pytest/Ruff/compileall commands above have already been run successfully on the developer-reported source revision; exact evidence and warning detail are recorded in `docs/history/VALIDATION_LOG.md`. Do not repeat these as an outstanding gate. Remaining acceptance is live Provider compatibility and integrated remote routing, followed later by the complete ADR-080/CU-H final acceptance gate when all required CU-A through CU-H prerequisites are complete.

---

## 2026-12-05 — CU-I.7 Request-bound route diagnostics focused local validation PASS (developer-reported)

Backend focused tests: **53 passed, 8 subtests passed**, one non-failing third-party AnyIO deprecation warning; targeted Ruff passed; targeted compileall completed without errors. Desktop Task Execution Viewer tests: **16 passed**; targeted Flutter analyzer: **No issues found**. The attempted `cd backend` was redundant because the shell was already in `backend/`; it did not affect the test run. Dart formatter and `git diff --check` were not run in this validation.

CU-I.7 Request-bound route persistence, Task status projection and Desktop disclosure are locally validated at the focused test/lint/compile/analyzer level. CU-I.7 remains PARTIAL pending integrated/live Provider routing acceptance and remaining CU-I.8 acceptance. No full ADR-080/CU-H acceptance is claimed.

---

## 2026-12-05 — CU-I.7 Request-bound route disclosure (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend persists the route actually selected for each Request-bound Provider interaction and exposes it through Task status. Desktop Task Execution Viewer displays this evidence without deriving active route from configured preferences. Native, strict structured-output, mediator and unavailable outcomes are distinguished; unavailable reasons are fixed allowlisted codes. Focused Backend regression source covers persistence and Task status projection. Local pytest/Ruff/compileall and Flutter validation have not yet run. CU-I.7 remains PARTIAL pending developer-local validation and integrated/live routing acceptance.

---

## 2026-12-05 — CU-I.7 focused Desktop validation PASS (developer-reported)

The developer reports both focused Computer Use route test files pass (**8 tests**), targeted Flutter analysis has no issues, and `git diff --check` is clean. The Dart formatter check was not run in the supplied validation. The widget viewport fixture correction is therefore locally validated at the focused test/analyzer level. CU-I.7 remains PARTIAL until Request-bound active-route diagnostics and integrated/live routing acceptance are complete; full ADR-080/CU-H acceptance is not implied.

---

## 2026-12-05 — CU-I.7 widget viewport fixture correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer rerun reported both widget assertions could not find controls/content placed below the initial viewport; six policy tests passed and targeted analyzer reported no issues. The lazy settings `ListView` and default test viewport explain why offscreen children may not be built. Both widget tests now use a deterministic 1200×1800 logical viewport with teardown resets. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. This is a plausible test-fixture correction awaiting local rerun, not a validation PASS. CU-I.7 remains PARTIAL; active Request-bound route diagnostics and CU-I.8 integrated/live acceptance remain open.

---

## 2026-12-05 — CU-I.7 Desktop widget test correction (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The route settings screen now supports injected Provider load/save callbacks, preserving ProviderDefinitionService as the production default. The widget test uses in-memory Provider fixtures rather than the process-global HTTP client, and adds a recoverable load-failure regression. Source commit: `10f86d0e482f4dd5057571cf543f7a4a24d8fb64`; test commit: `0128dce298ab45e4ce34768a4be7799418064061`. Developer-local Flutter formatting, focused tests, analyzer and diff check are required before marking this correction validated. CU-I.7 remains open: Request-bound active-route diagnostics and integrated/live acceptance are not implemented/accepted.

---

## 2026-12-04 — ADR-080 CU-I.2 focused local pytest PASS (developer-reported)

Developer-reported macOS execution from the `backend/` directory of the seven-file CU-I.2 focused selection:

```bash
python -m pytest \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py -q
```

**Result:** **85 passed, 1 warning, 11 subtests passed in 0.78s**. No test failures or errors. The sole warning is the non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. This records focused pytest evidence only. The subsequent developer run found 9 Ruff findings; all corresponding source corrections are now committed on `main`, with local Ruff and post-correction pytest reruns pending. Repository-wide compileall completed successfully. Full Backend, live Provider, Desktop/macOS runtime and CU-H end-to-end acceptance are not implied.

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; FOCUSED PYTEST PASS; RUFF/COMPILEALL PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** developer-reported focused local pytest PASS: **85 passed, 1 warning, 11 subtests passed in 0.78s**. The warning is the non-failing AnyIO `PytestRemovedIn10Warning` for `CallSpec2`. CU-I.2 focused pytest status is **PASS**; targeted Ruff and compileall remain **PENDING**. This does not imply full Backend or live Provider acceptance. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

**Current bounded slice:** CU-I.2 source/test implementation is on `main`. Four reviewed native request/response adapter pairs now have common provenance/ingress/admission regression coverage; existing ProviderBridge → RequestWorker → trusted consumer composition is reused. Developer-local test/static validation is pending. Focused pytest has now been reported PASS on this revision; targeted Ruff/compileall remain pending. CU-I.3 structured output, CU-I.4–I.5 mediator, CU-I.6 primary continuation expansion and CU-I.7 Desktop disclosure remain out of scope/not enabled.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation PASS

**Status: focused local Backend validation PASS (developer-reported).** The eight-file CU-I.1 pytest selection passed **104/104** with one non-failing AnyIO deprecation warning; targeted Ruff reported **All checks passed!**; targeted compileall completed without reported errors. This does not claim full Backend, Desktop, live Provider, or overall ADR-080 acceptance. Exact commands: `docs/history/VALIDATION_LOG.md`.

**Next bounded slice:** CU-I.2 — consolidate and regression-test the four reviewed native Tool Calling adapter routes through the existing ProviderBridge, provenance ingress, Request-bound admission and trusted consumer. No parallel dispatch or execution path is permitted.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation checkpoint

**Status: native ingress focused tests, compile check and targeted Ruff reported PASS, with one whitespace-only source sync after pytest/compileall.** Developer-reported macOS results: 101 focused tests passed (1 non-failing AnyIO deprecation warning); targeted compileall completed without errors; targeted Ruff reported `All checks passed!` after applying Ruff's one-line import-spacing fix. Pytest and compileall have not been rerun after that whitespace-only correction. This is not full Backend or live acceptance. Structured-output and mediator routes remain unimplemented/disabled.

---

## 2026-12-04 — ADR-080 CU-I model-agnostic Tool Calling compatibility

**Disposition: PARTIALLY IMPLEMENTED; native CU-I.1 ingress integration source-committed, focused local revalidation pending.** The batch contract is docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md. CU-I.0 threat model and contract are frozen. CU-I.1 now wraps native Provider Tool responses in a Backend-constructed provenance-bound intent and verifies the original Session task digest, exact outbound Provider prompt digest, active Request/Session/Provider identity and closed Tool schema before the existing Request-bound admission service. Existing ProviderToolCall v1, Session event/replay schema and trusted execution/approval boundaries remain unchanged. Structured-output and mediator routes are not implemented or enabled. Remaining work includes strict structured-output support, explicit mediator identity/configuration/orchestration, primary-model continuation and integrated local/live acceptance. No parallel Tool Registry, admission, dispatcher, Operation or Action executor is allowed; arbitrary text parsing, silent fallback and authority widening remain prohibited.

---

## 2026-12-04 — Computer Use provider/model eligibility expansion (VALIDATION PENDING)

Implemented on main: model-ID allowlists and mandatory exact-model Tool declarations were removed from the Computer Use eligibility path. Backend adapter resolution now follows the exact Provider type and wire protocol. API Tool adapters cover OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent; Local Ollama Chat remains supported. API Vision eligibility is protocol-scoped and additionally checks the exact Provider's vision/image-input capability; Local Ollama still performs a live Vision probe.

The Backend-owned Task Tool Registry is the default maximum capability ceiling when no exact model-keyed declaration is configured. A declaration for the exact model may narrow that ceiling. The production Registry remains application-only; CU-F and Workspace Tools remain excluded. One selected text-capable model is still required. Vision-specialty models qualify only when they also support text generation.

**Not included:** Local GGUF has no Backend Computer Use Tool transport adapter yet, so GGUF models—including a Gemma model with an mmproj sidecar—are not made Computer Use eligible by this change. WebView remains unsupported for this Tool transport.

**Next validation:** run the focused Backend Tool adapter/negotiation/provider-runtime/API-Vision tests and the focused Desktop Computer Use model-selection tests, then validate one text-only API model, one API Vision model, and one Local Ollama model. Do not mark ADR-080/CU-H runtime acceptance PASS from source review or CI alone.


## 2026-12-03 — ADR-080 CU-G focused local validation PASS after pre-authorization regression correction

Developer-reported local macOS validation from `backend/`: the four-module pytest selection completed with **31 passed, 1 warning, 22 subtests passed**; targeted Ruff over the eight CU-G source/test files reported **All checks passed!**; targeted compileall over those same eight files completed without errors. The remaining AnyIO `PytestRemovedIn10Warning` for deprecated `_pytest.python.CallSpec2` is non-failing.

The corrected regression in commit `36d5429085d513b9422f68ad05092e1cbce21120` asserts that the HTTP client is not constructed when pre-image-send authorization is absent. **CU-G focused source/test/static-validation gate: PASS.** Live API/Ollama/WebView runtime acceptance remains OPEN and is not inferred from these local checks.

## 2026-12-03 — ADR-080 CU-G Local Ollama bounded response streaming (SOURCE + REGRESSION; FOCUSED LOCAL VALIDATION PASS)

The Local Ollama adapter now streams both `/api/show` capability-probe and `/api/generate` inference responses, enforcing an 8 MiB decoded-body limit while reading. Added regression coverage for oversized probe and generation responses; oversized probe rejection is asserted to occur before the image authorization callback. Source/test commits are recorded in the root project context and changelog. Developer-reported focused validation passed: four-module pytest 31 passed / 1 warning / 22 subtests, targeted Ruff over eight CU-G files clean, and targeted compileall over the same files clean. The warning is the non-failing AnyIO/PytestRemovedIn10Warning. Live API/Ollama/WebView runtime acceptance remains a separate CU-G gate.

## 2026-12-03 — ADR-080 CU-G API Vision response bound (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Hardened `backend/agent/inference/api_vision.py` to stream Provider responses and reject decoded bodies above 8 MiB. Added an oversized-response regression. Provider/model allowlists, endpoint policy and execution authority are unchanged. Local validation is pending; no PASS is claimed. CU-G live API/Ollama/WebView evidence remains open.

## COC-001 — Context Ownership and Provider Isolation (T1 COMPLETE; T2 COMPLETE; T3 SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Contract: `docs/protocols/CONTEXT_OWNERSHIP_AND_PROVIDER_ISOLATION_CONTRACT.md`  
Decision: ADR-131  
Tracking: COC-001 / T1–T7  
T1 audit: `docs/history/COC-001_SCOPE_AUDIT.md`  
T2 implementation: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`

### Work packages

- [x] **T1 — Scope audit (source review complete):** inventoried Main Chat, MyAgentWorkspace, Provider Panel, Task API, RequestState/RequestWorker/ExecutionEngine, ContextStore/ConversationStore and WebView Provider thread behavior. Confirmed Provider Panel cloud send default-project fallback, missing owner admission and remote WebView thread reuse.
- [x] **T2 — Owner-scope admission (source and focused validation complete):** typed Conversation/Project/Ephemeral scope, Request-state persistence, Task API Project ID validation, explicit Provider Panel Ephemeral admission, and RequestWorker fail-closed Project selection. Developer-reported local validation: 89 focused unittests passed; targeted Ruff clean; `python -m compileall -q agent api tests` clean. Scope and evidence: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md` and `docs/history/VALIDATION_LOG.md`.
- [ ] **T3 — Context projection (source implemented; local validation pending):** centralize bounded response-only Conversation transcript projection, exact ProjectContext selection and transient Conversation/Ephemeral execution metadata. Bind the typed persisted owner through RequestWorker → ExecutionEngine, reject owner/persistence mismatches, and keep projected provider prompts separate from durable Request/routing metadata. Regression source covers scope isolation, response-only single/multi-Provider behavior and prompt separation. Evidence/commands: docs/history/COC-001_T3_CONTEXT_PROJECTION.md.
- [ ] **T4 — WebView isolation:** implement fresh Provider-side thread/generation per request, exact outbound verification and request-bound response capture; fail closed where unsupported.
- [ ] **T5 — Desktop lifecycle:** verify New Chat, conversation switching, explicit project binding and Ephemeral Provider Panel behavior; surface typed failures.
- [ ] **T6 — Regression/acceptance:** Backend tests, Flutter tests/analyzer and supported live WebView acceptance, all run locally with evidence.
- [ ] **T7 — Documentation/release gate:** synchronize architecture/contracts/changelog/context; accept only after all local and live acceptance criteria pass.

**T1 disposition:** COMPLETE — source inventory and evidence recorded.  
**T2 disposition:** COMPLETE — source implementation and focused local Backend validation PASS.  
**T3 disposition:** SOURCE IMPLEMENTATION COMPLETE; developer-local validation PENDING.  
**Current gate:** run the focused T3 Backend unittest, Ruff, compileall and diff-check commands in docs/history/COC-001_T3_CONTEXT_PROJECTION.md. T4 — WebView fresh-thread isolation — starts only after T3 validation is resolved. Flutter/Desktop, live WebView and later COC-001 acceptance remain separate gates. Existing Conversation/Project data remains preserved; no cleanup/migration is authorized by this batch.

## 2026-12-03 — ADR-080 CU-G Provider Capability Matrix (SOURCE + FOCUSED STATIC/UNIT VALIDATION COMPLETE; LIVE RUNTIME EVIDENCE OPEN)

CU-G source implementation is complete on `main`: canonical immutable Provider capability matrix; Provider-type-specific closed Tool adapter eligibility; exact protocol/model API Vision allowlist; Local Ollama live-probe Vision mode with pre-image-send authorization; Local GGUF and WebView text-only boundary; and enforcement by the trusted Tool profile resolver and API Vision service.

Developer-reported macOS validation: four-module focused pytest selection **31 passed, 1 warning, 22 subtests passed**; targeted Ruff over all eight CU-G files **All checks passed!**; targeted compileall over the same eight files completed without errors. The remaining AnyIO `PytestRemovedIn10Warning` is non-failing. Formatting was explicitly waived and is not an acceptance criterion.

**CU-G source/targeted validation gate: COMPLETE.** **CU-G live runtime gate: OPEN** for (1) exact API Vision allowlist behavior against a configured API destination, (2) Local Ollama `/api/show` Vision probe plus immediate pre-image-POST authorization recheck, and (3) WebView negative confirmation of no image injection/hidden Tool transport. The developer execution checklist is `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`. These require real runtime evidence and are not inferred from unit tests.

CU-H end-to-end Task/Session acceptance is separate and is not part of CU-G. No WebView/GGUF Vision or Tool support, new adapters, automatic fallback, Operation approval, Action authorization or Workspace execution authority is added.
## 2026-12-03 — CU-F per-syscall mutation guard correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Fixed the missing ProcessManager argument in the Request mutation admission check, which had prevented the callback from being entered. Bound loop-local values in the directory-chain mkdir and chunked-write callbacks and narrowed the related exception types. This is a correctness/lint repair of the existing per-syscall fence, not a change to the ADR-080 execution model. Source/test commits are recorded in the root project context and Validation Log.

Developer pre-fix evidence: focused four-module unittest run 73 tests with 3 failures and 2 errors; targeted Ruff reported 7 findings; compileall passed. Re-run the same focused unittest, Ruff and compileall commands locally after pulling `main`. Until then this slice remains unvalidated; production Workspace mutation remains gated and in-flight syscall interruption is not claimed.

## 2026-12-03 — ADR-080 CU-F per-syscall cancellation/deadline fence (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Replaced whole-Action cancellation-lock ownership with per-syscall admission. ProcessManager now admits the Request mutation context and runs the Action callback without retaining the global lock; FileSystemManager routes each mutation/durability syscall through run_current_mutation_step, which checks the Request tombstone/deadline and invokes one syscall under the cancellation lock. Cancellation can now be latched between syscalls; the next step fails closed. Regression tests cover cancellation between steps, serialization against one in-flight syscall, and deadline expiry after admission. The private publication staging file is still removed best-effort after cancellation/deadline errors.

Commits: ProcessManager 857633256ea95f4877de9d49615dc00fc0218773; FileSystemManager 7524136d5b5ce9fe17d52fc6ac081d446b3f24fa and a67bd2fb20fac14d0480f0765e4fcab4cae55397; tests 860a3c5d834585bc16c9d6323154f1357eb442c1, f6caa2d0ffd113616590ecc3f72cd0db295cacf9, 618dbc2c68883a6c6528011518c8006ccf80d6ee, 8a44b2f430442d0fb9ab67d93dbb0e3042587c47 and 9d407778d0c3f61ac67d67519f1ee2e854dccc8b. ADR update ca5032921b54e8115243010b360851a36030cf81; Session Contract update 99a142723f9e1d61ed3fda2f31625e8c76d42f83.

Validation has NOT been run locally. An admitted syscall can still block beyond the deadline; hard interruption is not claimed. Keep production execute_workspace_action and Workspace mutation execution gated. Next local validation: targeted ProcessManager, Workspace publication/filesystem, ActionExecutor and Workspace Tool Handler tests; targeted Ruff and compileall.

---

## 2026-12-03 — CU-F Workspace filesystem focused validation PASS (USER-RUN)

Developer-reported checks from `backend/`: the `test_workspace_publication` and `test_filesystem_management` unittest modules passed **32/32**; Ruff passed all three targeted files; compileall completed without errors. This validates the directory deletion pre-syscall guard regression and corrected macOS fail-closed rename test. Validation log commit: `cbf840747727eb143424336dff87b74bf0c76e65`. Scope remains focused only. Full Backend/Desktop/E2E and packaged-runtime acceptance are outstanding. CU-F remains in progress; production Workspace mutation remains gated because in-flight syscall interruption is not established.

## 2026-12-03 — CU-F macOS atomic rename test correction (FIX COMMITTED; REVALIDATION PENDING)

Developer-reported focused tests had one macOS error because an outdated fallback test expected `FileExistsError` after deliberately removing the native `renameatx_np` primitive. The production implementation correctly fails closed with `ENOTSUP` instead of using a non-atomic rename fallback. Updated the test to assert ENOTSUP and preservation of both files. Manually consolidated all ten reported Ruff SIM117 contexts across the two focused test files. Commits: `032fafb3e138cb16a0c8efe70de026f6abe66ae0`; `0a563f888c691e9a7e766fe1a60af7b895bd5e64`. Revalidation pending. Production Workspace mutation remains gated.

## 2026-12-03 — CU-F Workspace directory deletion checkpoint (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Added the missing active Request mutation deadline/cancellation checkpoint immediately before `FileSystemManager.delete_directory` calls `os.rmdir`. This path is also used by the Workspace API. Added a regression proving an expired guard prevents directory removal. Commits: source `350ac00b0ce8d9a05e4856e8fc8fe103a4b69ac9`; test `84777be3a2ab754a789beb5fe63c9224ce45fa16`. Focused unittest/Ruff/compile validation is pending. This does not hard-interrupt in-flight syscalls; CU-F remains in progress and production Workspace mutation remains gated.

## 2026-12-03 — CU-F Desktop approval UI post-fix validation PASS (12/12; analyzer clean)

Developer-reported post-fix validation from `desktop/`: targeted `flutter analyze` reported `No issues found!`; `workspace_operation_service_test.dart` and `workspace_operation_approval_test.dart` passed **12/12**. This confirms the four analyzer style findings were cleared after source commit `974016cb5f9c678a4128364acede36c601bb958d`. No formatter or dependency upgrade was performed. This closes only the named focused Desktop checks; full Desktop/macOS/E2E acceptance remains outstanding. CU-F remains in progress and production Workspace mutation execution remains gated.

## 2026-12-03 — Runner XCTest gate PASS (63/63)

Developer-reported local macOS Debug XCTest result: `xcodebuild test` for scheme `Runner` completed with `TEST SUCCEEDED`; `RunnerTests` executed **63/63 tests with zero failures**. This closes the focused Runner XCTest gate only.

**Next gates:** execute and validate real stage preparation, bounded wheel-chunk writes, digest/inventory verification and discard; validate bounded output transfer; exercise sandbox confinement and negative paths; and verify cancellation/timeout behavior. These are separate acceptance gates and have not passed. Capability discovery and XCTest success do not authorize package execution.

Batch 3 remains PARTIAL/BLOCKED. Keep `execution_enabled=false`; package execution and Registry publication remain closed.

---

## 2026-12-03 — CU-F Desktop approval UI focused tests PASS; analyzer style follow-up committed

Developer-reported Flutter tests for `workspace_operation_service_test.dart` and `workspace_operation_approval_test.dart` passed **12/12**. Targeted `flutter analyze` completed with four informational style findings (one redundant import and three string interpolation suggestions), with no errors/warnings shown. Those four findings were corrected in source commit `974016cb5f9c678a4128364acede36c601bb958d`; post-fix analyzer/test rerun is pending. No formatter was run, as requested. This remains focused Desktop validation, not full Desktop/macOS/E2E acceptance. CU-F remains in progress; production Workspace mutation execution remains gated.

## 2026-12-03 — Worker signature and live XPC capability discovery gate PASS

Developer-reported local macOS evidence closes the embedded Worker signing-identifier and capability-discovery blocker: clean Debug app build succeeded; embedded Worker and XPC Service both pass strict signature verification under Team ID `J2NACNR7GZ`; Runner-hosted capability probe returns `worker_ready=true` and `status=worker_verified_execution_disabled` with exit 0.

**Next gates:** run the relevant macOS XCTest suite; validate real stage preparation, bounded chunk writes, digest/inventory verification and discard; validate bounded output transfer, sandbox confinement/negative paths, and cancellation/timeout behavior. These are separate acceptance gates and have not passed yet. `staging_available=true` in the diagnostic is not stage transaction evidence.

Batch 3 remains PARTIAL/BLOCKED. Keep `execution_enabled=false`; do not open package execution or Registry publication.

## 2026-12-03 — CU-F approval UI and trusted test-runtime safeguards focused validation PASS

Developer-reported post-fix validation from `backend/`: targeted Ruff passed with `All checks passed!`; the focused provider-tool-definition, Workspace-tool-handler and Agent-Container-composition unittest selection passed **51/51** (0.341s). This validates only the named files and test modules. Full Backend/Desktop/E2E validation and packaged pytest execution remain outstanding. In frozen builds, `run_workspace_tests` stays omitted until a dedicated trusted Python runtime is integrated; the PyInstaller bootloader is not treated as an interpreter. CU-F remains in progress; production Workspace mutation execution remains gated.

## 2026-12-03 — Worker signing identifier flag corrected; embedded validation is next (DIRECT TARGET PASS)

A direct Debug Worker build with an explicit `OTHER_CODE_SIGN_FLAGS` override succeeded. The actual `codesign` command included the exact fully-qualified identifier; signature inspection and strict verification passed with Team ID `J2NACNR7GZ`. The proven setting is now persisted in both Worker Debug and Release configurations in commit `79b7b195d25f7b1e0f002d59d4579c225c3ac865`.

**Next gate:** clean-build Runner from the persisted project settings without a command-line override; verify the embedded Worker identifier and strict signature; rerun the read-only XPC capability probe; then run the relevant macOS XCTest suite. A direct target build with a CLI override does not validate the persisted Runner/embed path. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; no stage/transfer, package execution or Registry publication is authorized.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — XPC capability failure classification (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Runner capability probe now reports a fixed safe error category rather than an undifferentiated exit 68. This will distinguish connection interruption/invalidation/timeout, proxy error, signing identity and response/schema validation without logging raw error details. XCTest regression coverage is committed; local validation is pending. The user's latest probe after Worker path correction still failed, so live handshake remains BLOCKED. Batch 3 remains PARTIAL; `execution_enabled=false`, Registry activation closed.

---

## 2026-12-03 — XPC Worker embedded-path correction (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Service verifier and runtime probe now use the actual Xcode embed location `Contents/MacOS/OfflineRuntimeWorker`, through a shared fixed path contract. Added a regression assertion for the path components. The previous `Contents/Executables` lookup was incompatible with the built bundle. Developer evidence confirms the Service process launches and Runner/Service Team IDs match; it does not yet prove successful Worker verification or capability handshake.

Commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40`, `e94c08442a4d769ddb74cc49a3960ff439e4104a`, `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e`. Next local gate: pull, run Xcode tests, then repeat the read-only capability probe. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; Registry activation remains closed.

---

## 2026-12-03 — Runner XPC diagnostic startup isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner now recognizes the exact `--offline-runtime-capabilities` argument before Flutter superclass startup, so the capability-only path does not initialize the Debug backend/authentication flow. Normal app launches are unchanged. Source commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. Run the existing macOS Debug XCTest/build and then the read-only capability probe locally; no validation PASS is claimed. Batch 3 remains PARTIAL/BLOCKED, with `execution_enabled=false` and Registry activation closed.

---

## 2026-12-03 — CU-F recovery persistence-failure isolation regression (TEST SOURCE COMMITTED; VALIDATION PENDING)

Added `test_recovery_continues_after_one_candidate_persistence_failure`. The test injects an ordinary write failure for one expired candidate, verifies another expired candidate is still fenced as `outcome_unknown`, and verifies a later sweep safely fences the previously unpersisted candidate. No replay path is introduced. Test commit: `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`. Local unittest/Ruff/format/compile validation is pending. CU-F remains in progress; production Workspace mutation and test execution remain disabled.

---

## 2026-12-03 — CU-F recovery sweep isolates malformed Workspace Operation records (SOURCE + REGRESSION; VALIDATION PENDING)

Workspace Operation startup recovery no longer lets one malformed/unreadable/unpersistable JSON record abort recovery for every other Operation. Each candidate is read and transitioned independently; failures are logged with metadata only, the invalid candidate is left unchanged, and valid expired leases continue to become non-replayable `outcome_unknown`. Process-control exceptions propagate.

Source commit: `596ef9c45c449e28248ae8b8032fc885a7dc622b`. Regression commit: `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local unittest/Ruff/format/compile validation is pending. CU-F remains in progress; this recovery hardening does not enable Workspace mutation or test execution.

## 2026-12-03 — CU-F Workspace Operation Store schema hardening (LOCAL TESTS AND LINT PASS)

Developer-reported local verification: focused Workspace Operation Store unittest **27/27 PASS** and targeted Ruff **PASS**. The strict outer/envelope schema type checks, malformed envelope handling and persisted identity type checks are locally validated. `dart`/format checks are not part of this backend batch and no Python formatter was run. Production `execute_workspace_action` remains gated; in-flight OS syscall interruption remains an unresolved safety boundary.

---

## 2026-12-02 — CU-F strict Operation identity type validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Follow-up hardening rejects non-string persisted Operation and Approval identifiers before regex validation, avoiding uncontrolled TypeError on malformed ledger records. Added a fifth regression for a numeric approval ID. Source: `f4b70fe64f06420dad62162fb8525ef1f373d81b`; test: `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c`. Re-run the focused Workspace Operation Store unittest and targeted Ruff locally. Production mutation gate remains closed.

---

## 2026-12-02 — CU-F strict persisted Operation schema validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Workspace Operation Store now validates exact integer types and supported values for both outer record and envelope schema versions. Digest verification rejects non-dictionary envelopes and non-string digests before canonicalization. Four regression tests cover malformed persisted and direct digest inputs. Source: `1ed72bd942f233ad3aa1092472c1840df944acfa`; tests: `0a1246627d44d938e07558625cf469f4272c07fc`. Next local check: run `python -m unittest tests.test_computer_use_workspace_operation_store` and targeted Ruff for the Store and its test module. Production mutation dispatch remains gated; this batch does not address in-flight syscall interruption.

---

## 2026-12-02 — Read-only XPC capability diagnostic source (LOCAL VALIDATION PENDING)

The signed `OfflineRuntimeClient` helper now exposes fixed `--capabilities` command for the first live XPC handshake. It invokes only `getCapabilities()`, returns bounded JSON and does not stage/transfer wheels or execute packages. Added an XCTest for the diagnostic response schema and `execution_enabled=false`. Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`.

Next local acceptance: one Debug build/test, then execute `$APP/Contents/MacOS/OfflineRuntimeClient --capabilities` from the signed bundle and capture its JSON or fixed error code. This is diagnostic only; no install or Registry gate is opened. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — Worker signing entitlement injection correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Worker Debug and Release target configurations now set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO`, addressing the developer-observed `get-task-allow=true` injected by Xcode while the Worker entitlement file itself declares only App Sandbox and inheritance. The existing signing-metadata policy rejects true and permits only absent/false. Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.

Next local acceptance: rebuild once; verify the effective setting is `NO`, inspect the signed Worker entitlements for no `get-task-allow=true`, verify nested signatures, and run the read-only XPC capability handshake. Batch 3 remains PARTIAL/BLOCKED; execution and Registry activation remain disabled.

---

## 2026-12-02 — XPC embed destination path correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Runner's `Embed XPC Services` copy phase now explicitly sets `dstPath = "$(CONTENTS_FOLDER_PATH)/XPCServices"`; the existing destination subfolder spec 16, XPC product type, signing attributes and target dependency remain unchanged. Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.

The previous developer-reported Debug build still omitted the XPC service. This correction is not yet locally validated. Next: one Debug build, final app-bundle service/Worker path verification, pristine nested signature/effective-entitlement checks, and read-only capability handshake. Batch 3 remains PARTIAL/BLOCKED; no execution or Registry activation.

---

## 2026-12-02 — CU-F bounded writes and atomic platform rename (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implemented a 1 MiB UTF-8 publication ceiling, 65,536-byte maximum per os.write call, and deadline checkpoints between write calls and before file/directory fsync. Replaced racy check-then-rename fallback with Linux renameat2(RENAME_NOREPLACE) and macOS renameatx_np(RENAME_EXCL); unsupported platforms/native primitives/filesystem semantics now fail closed.

Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed. Tests: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.

Next local validation: run the Workspace publication tests and the focused CU-F handler/operation/ProcessManager regression suite, then targeted Ruff. macOS must exercise the native renameatx_np path; Linux should exercise renameat2. This does not hard-interrupt in-flight syscalls or fsync; production execute_workspace_action remains disabled. No local PASS is claimed.

---

## 2026-12-02 — XPC service product reference correction (VALIDATION PENDING)

Updated Runner's `OfflineRuntimeService.xpc` PBXFileReference to `wrapper.xpc-service`, matching its native XPC-service target product type and the Xcode-normalized local project reference. Existing Runner dependency and Embed XPC Services phase were retained. Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.

Next local acceptance: rebuild Debug once; verify the XPC bundle and embedded Worker at their final app-bundle paths; inspect nested signatures/effective entitlements; run the read-only XPC capability handshake. No local validation is claimed yet. Batch 3 remains PARTIAL/BLOCKED and execution remains disabled.

## 2026-12-02 — CU-F Partial Effect regression validated locally (72 TESTS + RUFF PASS)

The developer pulled `main` through `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a`. Six focused unittest modules completed **72 tests, OK**, including `test_partial_action_batch_is_durably_unknown_and_never_replayed`. Targeted Ruff over the Store source and three related test modules, including Workspace handlers, returned **All checks passed!**. The Runtime Extension / Managed Runtime messages were logs, not unittest failures.

This supersedes the earlier pending-validation notes for the Partial Effect regression. Evidence is user-run and scoped to the named tests/files. Remaining CU-F work: audit actual filesystem syscall boundedness and platform-specific semantics (deadline checks do not interrupt in-flight syscalls), validate the Desktop Workspace approval surface locally, and review all ADR-080 acceptance criteria. Production `execute_workspace_action` remains disabled.

## 2026-12-02 — CU-F partial Action-batch effect regression (SOURCE COMMITTED; VALIDATION PENDING)

Added `test_partial_action_batch_is_durably_unknown_and_never_replayed` in `backend/tests/test_computer_use_workspace_tool_handlers.py`. The test exercises a two-Action approved batch where the first Action creates a directory and the second Action fails. It verifies the first filesystem effect remains, the second file is absent, a newly opened Workspace Operation store reads `outcome_unknown`, and a repeated Tool call is rejected without another Action dispatch.

Source commit: `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`. The previously reported six-module suite (71 tests) and three-file Ruff check passed before this new test was added; validation of the new source is pending. Next: rerun the six-module unittest selection and targeted Ruff including the modified handler test. Then continue the cross-platform syscall boundedness/semantics audit and Desktop approval-surface validation. Production `execute_workspace_action` remains disabled.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS; implementation remains in progress

The developer pulled the latest `main` and reran the six focused unittest modules: **71 tests, OK**. The targeted Ruff command over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, and `tests/test_computer_use_provider_tool_definitions.py` returned **All checks passed!**. This closes the pending revalidation after the final import-spacing-only correction. The Runtime Extension and Managed Runtime messages were log output; unittest reported no failures/errors.

**Validation scope:** user-reported local evidence for the six named unittest modules and three named Ruff files only. No full-backend lint, Desktop/Flutter, E2E, or production acceptance is implied. Production `execute_workspace_action` remains disabled.

**Next CU-F work:** inspect and add/verify regression coverage for partial filesystem effects and persisted `outcome_unknown` transitions (including restart/recovery and no-replay behavior); audit filesystem syscall boundedness and platform-specific semantics, recognizing that a deadline checkpoint cannot interrupt an in-flight OS syscall; then complete local validation of the Desktop Workspace approval surface. Keep the production mutation gate closed until all ADR-080 acceptance criteria and required validation evidence are complete.

## 2026-12-02 — CU-F six-module regression PASS; targeted Ruff recheck pending

The developer-local six-module unittest suite passed **71/71**. The three-file targeted Ruff command then reported one I001 in `tests/test_computer_use_workspace_operation_store.py`; the extra blank line at the module boundary was removed in formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`. Both unittest and Ruff must be rerun on this latest revision before recording final validation. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression correction; local revalidation pending

The developer's six-module local unittest run executed 71 tests and reported 2 failures (69 passed). One failure exposed a contract mismatch: the Workspace Operation Store accepted legacy `*_test.py` filenames although the trusted handler accepts only canonical `test_*.py`; Store validation is now aligned with the handler. The other failure was a stale Provider Tool Registry expected-name tuple that omitted the already-registered fixed-profile `run_workspace_tests`; the test expectation is updated.

Source commit: `7253767754927c4dd145f23c165d4a8eb6ff4664`.
Test expectation commit: `9459e363c9c796a08bffb03e3d05b8f05a33a22e`.
The original user run is FAIL (69/71); post-fix local unittest and lint validation are pending. See `docs/history/VALIDATION_LOG.md`. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F targeted Ruff revalidation PASS; behavioral evidence boundary retained

The developer pulled `origin/main` through `ffea0a2779494604b3db2a1bece28281c5733bdf` and reran the targeted Ruff command over the seven CU-F files from `backend/`. Result: `All checks passed!`. Targeted Ruff revalidation is now PASS; it does not represent full-backend lint or Desktop validation.

The previously reported focused unittest result remains 16/16 Workspace handler tests plus 21/21 ProcessManager tests (37/37 total) on the UTC-corrected revision before the final import-order-only edits. The latest command did not rerun tests, so do not claim a post-import test rerun. Production Workspace mutation dispatch remains gated. Remaining CU-F work includes validating the full mutation partial-effect/UNKNOWN persistence boundary and completing local Flutter approval-surface validation; no production enablement is implied by this lint result.

## 2026-12-02 — CU-F targeted test evidence and Ruff remediation (SOURCE COMMITTED; RUFF REVALIDATION PENDING)

The developer supplied local backend validation output from the current CU-F workspace. The focused unittest suite `test_computer_use_workspace_tool_handlers.py` passed all 16 tests, and `test_process_manager.py` passed all 21 tests (37 tests total). The same run reported 29 Ruff findings across the seven targeted files. The findings were reviewed and remediated in source: import ordering and safe modernization, explicit type errors for invalid input types, and simplification of equivalent nested conditions. Broad exception handling that deliberately preserves fail-closed validation, partial-effect handling and durable UNKNOWN recovery remains explicit and documented with targeted Ruff suppressions; UTC-Z parsing retains compatibility rather than applying Ruff's unsafe FURB162 suggestion. No unsafe autofix was applied.

The remediation was committed directly to `main` in these focused commits:
- `f5a29f6776af7abbd2c1e0e4cb416e8fa106f81a` — ActionExecutor exception-boundary annotations and import spacing.
- `643e0331c86d6cf2f483baf7b1b92778454cf368` — ActionMutationContext typing/import cleanup.
- `b2b0ef9d82aa7f873ba9574e786998dc391c1945` — Workspace handler safe lint remediation and documented exception/recovery boundaries.
- `1fdf71d37bfe76327ce829705526c0550bb06fef` — filesystem validation and import/API cleanup.
- `4e2d6b916da0acd046cfc5665176733c250a2100` — ProcessManager UTC alias cleanup.
- `f2d6eb52e77fbf20490f7612dcd302c0c310469c` — Workspace test import and UTC cleanup.
- `00c41087a84a2ed617da508f0cf69a4495afdcd1` — final Workspace handler import ordering.

The 37 passing unittest results are developer-reported local evidence and predate the Ruff-only source cleanup. Ruff has not yet been rerun against the remediation, and the unittest suites have not yet been rerun after these latest edits. Therefore no post-remediation validation PASS is claimed. Next local acceptance step: rerun the two focused unittest commands and the same targeted Ruff command; retain the production Workspace Action gate closed until all required validation and ADR-080 acceptance criteria are satisfied.

## 2026-12-02 — Local macOS Debug build and managed CPython smoke test (USER-REPORTED PASS; XPC integration pending)

The developer reported `xcodebuild` completed with `** BUILD SUCCEEDED **` for the Debug Runner workspace on Apple Silicon. In the resulting `desktop.app`, both the managed CPython 3.14.10 executable and `managed-cpython/PROVENANCE.json` existed. Direct invocation of the bundled interpreter with isolated mode and imports of `sys`, `encodings` and `pathlib` succeeded, printing CPython 3.14.10 and the expected in-bundle executable path. This confirms local Debug build, runtime presence/provenance-file presence, and a basic interpreter/stdlib smoke test. The supplied output does not show provenance JSON content/schema validation, nested code-signature/entitlement inspection, live XPC handshake/staging/transfer, Worker process confinement, output transfer, cancellation/timeout behavior or package execution. Those remain pending; `execution_enabled=false` and Registry publication gates remain closed. This is developer-reported evidence, not an independently executed validation by the agent.

## 2026-12-02 — CPython install-only archive directory-entry compatibility fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's Xcode build completed PyInstaller packaging and produced the pinned CPython 3.14.10 ARM64 archive. Direct inspection with `tar -tzf` showed the interpreter, shared library and standard-library payload files (including `LICENSE.txt` and `__future__.py`), but no explicit `python/lib/python3.14/` directory member. The packaging validator incorrectly required that directory metadata entry. It now validates the required regular-file payload and retains the post-extraction directory/license checks. This does not relax path, symlink, member-type, size or digest validation.

Source commit: `86d351c05d04c5d88d9962f8d4fdb5e0c31c292e`.
Local archive extraction, Xcode rebuild, signed-bundle inspection and XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

## 2026-12-02 — ADR-080 CU-F Request-scoped mutation checkpoints (SOURCE + REGRESSION; VALIDATION NOT RUN)

Wired trusted ActionMutationContext from the validated Workspace Operation execution lease and Session deadline into the five allowed filesystem Actions. ActionExecutor dispatches them through ProcessManager.run_with_request_mutation_guard. FileSystemManager now checks the active deadline before each filesystem mutation boundary (parent mkdir, temp file create/write, publication link, delete unlink, mkdir and rename). The guard serializes the complete bounded Action callback with ProcessManager cancellation latching; a prior cancellation prevents callback entry and cancellation cannot be acknowledged by ProcessManager during the callback. If a deadline expires mid-operation, later filesystem side effects are rejected. Ambiguous outcomes after Action dispatch remain UNKNOWN and non-replayable.

Limitations: an OS syscall already entered cannot be forcibly interrupted; production execute_workspace_action remains unregistered. Local unittest, Ruff and compileall NOT RUN. Next: run full local CU-F regression suite; audit platform-specific filesystem syscall semantics and boundedness; add/verify per-Action partial-effect and UNKNOWN persistence tests before any production enablement.

## 2026-12-02 — ADR-080 CU-F mutation guard foundation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Added ProcessManager.run_with_request_mutation_guard: one bounded mutation callback is admitted only after exact Request/deadline validation and while holding the same lock used to latch cancellation. Regression source covers expired/cancelled admission and cancellation racing an admitted callback.

This is not complete CU-F integration: ActionExecutor and FileSystemManager do not yet pass through the guard, individual filesystem side-effect boundaries are not yet guarded, and an in-flight syscall cannot be forcibly interrupted. Production execute_workspace_action remains closed. Next implementation step is exact deadline propagation plus guarded integration for all five allowed filesystem Actions, followed by UNKNOWN handling for ambiguous in-flight effects. Validation NOT RUN; no PASS claimed.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate (SOURCE + REGRESSION; VALIDATION NOT RUN)

The production AgentContainer no longer injects ActionExecutor/ActionValidator into WorkspaceToolHandlers. The handler defaults to a closed mutation execution gate and only exposes `execute_workspace_action` when explicitly enabled by an isolated regression harness. Direct handler invocation also checks the gate. This prevents a digest-approved Workspace mutation from becoming a production Tool while synchronous filesystem operations still lack hard deadline enforcement. The fixed-profile `run_workspace_tests` path remains separate and retains ProcessManager deadline enforcement.

Regression source: `backend/tests/test_computer_use_workspace_tool_handlers.py::WorkspaceTestToolContractTests.test_workspace_action_execution_is_closed_without_explicit_runtime_gate` and `WorkspaceActionExecutionCancellationTests`.

No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed in this session. No PASS is claimed. CU-F remains in progress; production Workspace mutation dispatch remains unavailable.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding (SOURCE; VALIDATION NOT RUN)

The approved Workspace ActionExecutor batch now runs with the owning Request ID installed in ProcessManager's request-local context and always restores the prior context. Request cancellation can therefore terminate child process groups dispatched by an Action and the ProcessManager cancellation tombstone prevents a spawn when cancellation wins before process registration. A regression test covers the cancellation-before-spawn race and confirms the already-consumed Operation becomes `outcome_unknown`.

This is a cancellation-propagation correction, not proof that an in-flight synchronous filesystem syscall can be forcibly interrupted. Unknown outcomes remain non-replayable. Local validation was not run; see `docs/history/VALIDATION_LOG.md`. CU-F remains in progress.
## 2026-12-02 — ADR-080 CU-F Desktop Workspace approval UI source slice (VALIDATION NOT RUN)

Added an independent authenticated Flutter transport for the existing Workspace Operation list and exact-digest decision endpoints. ConversationTimeline now displays Workspace proposals in a dedicated card, separate from Computer Use application Operations, and presents the bounded intent, Action parameters or fixed pytest target, deadline and lifecycle status. Only pending records expose Approve/Reject. The decision response must echo the exact Operation/Request/Conversation/digest and chosen decision; approval itself does not execute Actions or tests.

Regression source: desktop/test/workspace_operation_service_test.dart, desktop/test/widgets/workspace_operation_approval_test.dart. Formatting, Flutter tests, analyzer and Desktop runtime validation NOT RUN. CU-F remains in progress; no PASS is claimed.

# CU-E Scope Lock — ADR-080 (2026-12-02)

**Status: FIXED SCOPE — ONE BATCH ONLY; CU-E CODE IMPLEMENTATION COMPLETE**

CU-E is one implementation batch/slice within ADR-080. It is not a parent project that may be split into additional CU-E batches. Any labels such as Lifecycle, Admission, Cleanup, Feedback, or Recovery are internal work categories only; they do not create separate batches or milestones.

## Fixed implementation boundary

1. The implementation scope is limited to the CU-E code requirements explicitly established by ADR-080 and the ADR-080 amendments already present in `docs/03_ARCHITECTURE_DECISIONS.md` at the commit that records this scope lock.
2. The existing ADR-080 decision text and those amendments are the fixed source of requirements. The work is to implement the applicable CU-E requirements in that fixed set; it is not permission to invent additional hardening, refactoring, adjacent architecture work, or speculative edge cases.
3. No newly noticed gap, follow-up idea, code-style preference, or newly proposed amendment may silently expand this CU-E scope. Anything outside the fixed requirement set is deferred and must not be attached to CU-E. A later scope change requires an explicit, separate decision by the project owner; it is not part of this batch by default.
4. Existing implementation is retained where it already satisfies a fixed requirement. Do not rewrite or rework completed code merely to reorganize it.
5. Internal checklists or work groupings are tracking aids only. They must not be represented as additional batches.

## Completion rule

CU-E implementation is complete when every applicable **code implementation item** in the fixed ADR-080 requirement set above has been implemented and the repository changes for those items have been committed. Tests, regression execution, lint, formatting, static checks, and runtime validation are **not prerequisites for the specific declaration that code implementation is complete**, in accordance with the project owner's explicit instruction. Their actual status must still be reported accurately; unrun validation must never be described as PASS, and no correctness or validation PASS may be inferred from implementation completion.

At that point, report exactly the distinction: **“CU-E code implementation is complete; tests and validation [were/were not] run.”** Do not reopen CU-E or add another CU-E batch after that declaration. Any genuinely new requirement belongs to a separately authorized future scope.

---

## 2026-12-02 — ADR-080 CU-E feedback event domain validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The shared live/startup feedback-ledger selector now rejects semantically invalid event-domain values before selecting any candidate: OperationVerified/Reconciled outcomes must be exactly `succeeded` or `failed`, and ApprovalDecided decisions must be exactly `approved` or `rejected`. A malformed older candidate cannot be hidden by a valid later feedback event.

Implementation: `backend/agent/task_runner.py`.
Regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`; regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
Tests, Ruff, formatting, compile/static checks and runtime validation NOT RUN. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-080 CU-E isolated Session startup recovery---

## 2026-12-02 — ADR-080 CU-E isolated Session startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

The SessionStore startup recovery sweep now isolates ordinary load, validation and recovery-transition exceptions to one Session. It increments the aggregate `rejected` count and continues with independent candidates. Process-control BaseExceptions still propagate; directory enumeration remains sweep-level. The rejected Session is not force-terminalized, and no Tool Call or Operation is replayed.

Implementation: `backend/agent/computer_use/session_store.py`.
Regression: `backend/tests/test_computer_use_session_store.py`.
Source: `2596c6d0f18427cf462d42f1bf0135d664791ffb`.
Regression: `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`; import-order follow-up `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E Request/Session admission cancellation race fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Initial Task-level Session persistence is now serialized with Request cancellation and terminalization. The RequestStateManager callback requires an exact live Request in the initial `created` state and holds the admission lock through bounded local Session persistence. If terminalization wins first, Session creation is rejected; if Session creation wins, terminal reconciliation observes the durable Session. Regression source covers both interleavings.

Implementation: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
Regression: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commits: `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`, `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`.
Regression commit: `483d4cf54df371f806ed8fe0e333e91458a308b7`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E exact Task-level Session admission proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now validates the exact persisted Request container and embedded Request identity before creating the durable Task-level Session. Conversation/Provider/Model bindings, Provider fingerprint, timezone-aware Request timestamps and any supplied Task postcondition manifest are type-fenced before Session construction. Malformed proof fails closed before Session-store creation.

Implementation: `backend/agent/task_runner.py`.
Regression source: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commit: `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression commit: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

The live Task Request Operation-scope handoff now requires more than a matching Operation ID and a dictionary-shaped feedback field. Every terminal Operation release path passes the authoritative terminal Operation snapshot into the guard. For a live `awaiting_computer_use` Request, release authorization requires the complete Session event ledger to prove the same Operation ID and succeeded/failed outcome, and the persisted feedback must validate against the Session and exactly equal the canonical digest-bound projection rebuilt from the authoritative terminal Operation. Missing Operation proof, empty/forged feedback, mismatched outcome, malformed ledger or unreadable evidence fails closed and preserves the Request Operation scope for the atomic TaskRunner feedback claim.

Implementation: `backend/agent/computer_use/operation_terminal_verification.py`.
Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`.
Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression commit: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E terminal evidence validation before Session lifecycle transitions (SOURCE + REGRESSION; VALIDATION NOT RUN)

Terminal Operation reconciliation now validates the canonical digest-bound feedback proof against the bound Session before replay return, event append, Operation-fence release or Session lifecycle transition. This rejects empty/forged terminal attestation dictionaries and malformed Action outcome evidence without mutating Session state. Regression source committed. No tests/static/runtime checks were run; CU-E remains PARTIAL.

Source: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0. Regression: bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding (SOURCE + REGRESSION; VALIDATION NOT RUN)

Session replay now requires a durable OperationVerified/Reconciled event to prove both the exact Operation ID and the same terminal status as the authoritative Operation snapshot. Same-ID outcome drift and malformed/missing status evidence fail closed. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6.
Regression: 23d87dd429ab55129930ed8a7334b77b5e02a27c.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof and feedback handoff release fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Operation terminal verification now requires exact request/Operation/Request/Session snapshots and type-fenced Action Ledger, evidence metadata and post-claim envelope fields before comparisons or verifier continuation. The live feedback handoff release guard now preserves the Request Operation scope when Session/event-ledger proof is missing, malformed or unreadable; it no longer falls through to generic scope release. Regression source added. No tests or static checks were run; CU-E remains PARTIAL.

Source commits: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0.
Regression commit: 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — ADR-080 CU-E Request snapshot and claim reread proof fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup Request snapshot enumeration now accepts only exact built-in dictionaries and rejects non-built-in status values before status comparison. The post-rejection durable feedback-claim reread now validates the exact Request container, Request identity, lifecycle status and optional claim fields before duplicate-dispatch classification. Invalid proof cannot invoke custom equality, submit Worker work or clear a claim. Regression source added. No tests or static checks were run; CU-E remains PARTIAL.

Source commits: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4.
Regression commits: 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---

## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume and startup recovery paths now require exact built-in list/dict ledger containers, exact event/payload shapes, and exact built-in strings for candidate Operation identity and event-specific status/decision/digest fields. Matching feedback projections must be exact built-in dictionaries; outcome values are type-checked before consent-branch comparison. Malformed ledgers/candidates fail closed without claim, terminalization, Worker registration or Provider continuation. Regression source covers custom list/event/payload/feedback containers and equality-raising feedback outcome values.

Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.
No tests or static validation were run by explicit user instruction. CU-E remains PARTIAL.

---
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened the central feedback-resume entry to require exact built-in string Request/Operation inputs. The initial stored Request ID/status and optional Operation-scope identifier are type-checked before equality. String-subclass inputs and malformed stored identity values fail closed before Session/event-ledger access or downstream mutation/admission. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `e682f228a37ff629c7e212368669f6be5974c487`.
Regression commit: `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — ADR-080 CU-E exact identity at feedback-claim and Worker admission boundaries (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened the atomic feedback-claim transition and the Worker dispatch-admission fence to require exact built-in strings for Request ID, Operation ID and feedback digest. Stored Request/claim identifiers are type-checked before equality, and pre-queued Worker submission rejects string subclasses before task lookup or registration. Added regression source for equality-raising stored values and string-subclass API inputs. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`.
Regression commits: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E exact identity at terminal cleanup boundaries (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup terminal reconciliation and in-process cleanup retry to require exact built-in string identities before comparing live embedded Request IDs with Request-store keys. Cleanup retry also rejects malformed pending keys before lookup. Added regression source using equality-raising identity objects and asserting independent candidates continue without invoking custom comparison. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`.
Regression commit: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — ADR-080 CU-E built-in Request snapshot identity types (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup Request snapshot identity checks to require exact built-in string types for the Request-store key and embedded `request_id`. The embedded identity is type-checked before equality, preventing arbitrary objects or string subclasses from executing custom comparison behavior during recovery enumeration. Added regression source with a comparison-raising identity object. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `658badb07edca52a51bc6ce4e20036f9477ea2da`.
Regression commit: `a93bb159cfbf682235b62f386afd3ce9f909ac4b`.

---

## 2026-12-01 — ADR-080 CU-E unreadable durable feedback event isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now isolates ordinary exceptions from event/payload field access during durable feedback-event selection. Unreadable event proof returns `feedback_event_ledger_unavailable` with metadata-only diagnostics before feedback validation or downstream side effects. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## 2026-12-01 — ADR-080 CU-E Request/Session binding and lifecycle snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now isolates ordinary exceptions from Request/Session binding, deadline and Session idle-lifecycle field reads. Unreadable proof returns `feedback_binding_or_lifecycle_unavailable` and stops before event-ledger access; existing invalid-value and readable-mismatch classifications remain. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## 2026-12-01 — ADR-080 CU-E unreadable Request feedback-proof field isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened the central `resume_computer_use_feedback` entry boundary: ordinary exceptions from Request ID/status/Computer Use-enable field access now return `request_state_unavailable` with metadata-only diagnostics. The path exits before Session proof reads or any mutation/admission side effect. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## 2026-12-01 — ADR-080 CU-E isolate startup feedback candidate extraction failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

Closed a candidate-isolation gap in `TaskRunner.recover_pending_computer_use_feedback`: reading Request ID and Computer Use eligibility now occurs inside the per-candidate ordinary-Exception boundary. A malformed mapping can reject only itself; independent candidates continue. Diagnostics remain metadata-only and no failed candidate reaches Session/claim/Worker/Provider work. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The startup feedback scanner now normalizes ordinary exceptions from the initial Request snapshot enumeration. Since no candidate identity exists on this failure path, it returns `scanned=0`, increments the aggregate rejected count once, and exits without Session/Worker/Provider side effects. Per-candidate isolation remains unchanged. Regression source added; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened both live-state copy boundaries in startup recovery: generic interrupted-Request failure transition and durable Computer Use completion recovery. Per-candidate copy exceptions preserve the affected Request and allow independent recovery candidates to continue. Regression source added for both paths. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.reconcile_terminal_requests` against live Request identity drift and per-candidate deep-copy failures. Unreadable terminal candidates remain pending for the in-process cleanup retry sweep; independent candidates continue. Cross-store callbacks remain outside the Request lock. Regression authored; validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.

---

## 2026-12-01 — ADR-080 CU-E isolate terminal cleanup retry candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.retry_terminal_cleanup now validates the live Request identity and terminal Computer Use eligibility under the admission lock, isolates each candidate's deep-copy failure, and continues retrying independent terminal Requests. Unreadable or identity-mismatched candidates remain pending; missing or no-longer-eligible Requests are removed from the pending set. Cleanup callbacks still receive isolated snapshots and execute outside the Request lock. Diagnostics contain only bounded Request identity and exception type/state type.

Source commit: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`.
Regression commit: `eb035fda66871af04815205bc29b7cd4820e9a62`.
Validation: NOT RUN by explicit user instruction. No tests, static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request snapshots during startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.snapshot_requests now copies each filtered Request independently while retaining the admission lock. One non-dictionary or uncopyable Request is skipped with metadata-only diagnostics instead of aborting the complete startup feedback enumeration; other valid Request snapshots remain eligible for the existing central proof path. The skipped Request is not mutated or replayed. One regression case was added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity).
Regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now guards the durable Request re-read used to confirm Session-guard rejection terminalization, binds that confirmation to the exact Request ID, and reports a stable unavailable status without clearing the claim if proof cannot be read. Known pre-registration Worker refusal now checks exact Operation ID + feedback digest cleanup and distinguishes rejected/unavailable cleanup outcomes. Three regression cases were added. No test or static validation was run; CU-E remains PARTIAL.

Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`.
Regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup (SOURCE + REGRESSION; VALIDATION NOT RUN)

A refused pre-queued Worker submission may release only the exact durable feedback claim whose Operation ID and feedback digest were submitted. A stale refusal carrying the same Operation ID but a different digest can no longer clear a newer claim. RequestStateManager validates the supplied SHA-256 digest and compares it under the admission lock; TaskRunner passes the digest from the validated feedback projection. Regression source verifies that a mismatched digest preserves the queued claim and the exact digest clears it after a known refusal.

Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`. Regression: `backend/tests/test_request_state_persistence.py`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E sanitize pre-registration Worker failure details (SOURCE + REGRESSION; VALIDATION NOT RUN)

When local RequestWorker task creation fails before feedback continuation registration, the CU-E path now persists a stable generic failure reason instead of interpolating exception text into the durable Request response. It logs only Request ID and exception type. Ordinary non-CU Request submission failure behavior is unchanged; uncertain outcomes after task registration continue to preserve the durable at-most-once claim.

Source: 1c6a8e5655726a5b57441767bb5d4212c67b8f77; regression: 4b74ef459a9811b920e212da5570f4c131bd9581. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E running feedback-claim restart classification (SOURCE + REGRESSION; VALIDATION NOT RUN)

A feedback claim remains durable while its accepted RequestWorker continuation moves the parent Request from queued to running. Restart recovery now gives both queued and running Requests the explicit computer_use_feedback_dispatch_interrupted failure reason when the exact feedback claim metadata is structurally valid. The Operation ID and digest remain preserved; no feedback replay is attempted. Malformed claims retain generic restart classification.

Source: 23444bd01a21b7de76373562c7c50cefbc9a2eb8; regression: 6a872bdf89ec7ba4b97293014e2dc580698797b8. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E startup recovery Session ownership fence

Startup feedback recovery now validates the immutable Request/Session binding immediately after `find_by_request` and before reading the Session event ledger. A mismatch or ordinary validator exception increments the per-Request rejected count, emits only Request ID and exception type, skips ledger access and resume, and allows the scan to continue. Central resume still performs its own independent proof validation. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

## 2026-12-01 — ADR-080 CU-E terminal Session guard adapter-failure hardening

TaskRunner's Request-locked terminalization guard now normalizes every ordinary SessionStore.get exception to a false guard result and metadata-only diagnostics. Deadline, Session-expiry and iteration-budget cleanup therefore remain fail-closed when an adapter-specific exception occurs; Request scope release and terminal response persistence are rejected unless the exact live Session is revalidated. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

## 2026-12-01 — ADR-080 CU-E initial Session snapshot lookup fail-closed (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now catches every ordinary exception from the initial SessionStore.find_by_request read, emits only Request ID and exception type, and returns feedback_session_unavailable. The event ledger is not read and no scope release, Request terminalization, feedback claim, Worker task or Provider continuation can occur. A missing/non-dictionary snapshot retains session_unavailable. Source commit: fe07f309dd440fcd217d890d66891439f436e08a; regression commit: 6dc07681876aeab771a83f9620a43f51e38eb9c1. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E metadata-only feedback API diagnostics (SOURCE COMMITTED; VALIDATION NOT RUN)

The approval-rejection and terminal Operation feedback API wrappers no longer re-emit ambiguous TaskRunner submission exceptions with traceback/exception text. Both now log only Request ID, Operation ID and exception type. Source commit: 03886aa44a11a64d02a4d6d98eec3bfe89d69cff. Tests/static validation NOT RUN by explicit request.
---

## 2026-12-01 — ADR-080 CU-E preserve Operation scope until atomic feedback claim (SOURCE COMMITTED; VALIDATION NOT RUN)

Removed two upstream pre-release paths that bypassed the atomic TaskRunner feedback admission transition. The ApprovalDecided(rejected) API route no longer releases the Request Operation scope before calling TaskRunner. OperationTerminalVerificationUseCase now defers scope release only when the live parent Request has a matching durable feedback event in an idle feedback Session; terminal/non-resumable paths retain cleanup. This closes the crash window between scope release and digest-bound claim persistence for both rejection and verified Operation outcomes.

Source commits: 1cda45413de5bc94aaa3425db45d3eca1d8f13f3, d22bdbea5c802553b14145124d30bc4b4025395b. Tests and static validation NOT RUN by explicit request. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic scope-release + feedback-claim persistence (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner no longer performs Operation-scope release and feedback-claim preparation as two separate Request-store saves. RequestStateManager now persists scope clearing, exact feedback Operation ID/digest, queued claim state and Request queued status in one save under the admission lock. A reported save failure prevents Worker submission and leaves the in-memory Request unchanged; atomic file replacement means durable storage can contain the old or new complete snapshot depending on the failure point, never a partial transition. Regression source covers the single-save success path and save-failure non-mutation. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E normalize unexpected durable feedback-ledger read failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now catches all ordinary exceptions from SessionStore.list_events, including adapter-specific exception types outside the prior built-in exception tuple. It returns feedback_event_ledger_unavailable, emits metadata-only diagnostics, and performs no Operation-scope release, Request terminalization, feedback claim preparation or Worker submission. Regression source covers the generic Exception case and verifies exception-detail suppression. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Final feedback Worker Session-guard rejection now terminalizes the parent Request under the same Request admission/cancellation lock that validates the exact queued feedback claim. The durable feedback claim is preserved, stale claims are not terminalized by this path, and TaskRunner no longer performs a racy post-admission `set_response()`. Regression source covers atomic terminalization, claim preservation and stale-claim rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E terminal cleanup metadata-only diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager terminal Session cleanup now logs only Request ID, terminal Request status and exception type. Cleanup failures still enter the pending retry set and do not roll back the already-durable Request terminal state. Regression source verifies exception text/traceback suppression and successful retry bookkeeping. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The final Session guard is mandatory for pre-queued Computer Use feedback Worker submissions. It runs under the Request admission/cancellation lock before Task registration. Missing, stale or unreadable Session state rejects admission without creating a Task; the durable claim is preserved and the parent Request fails closed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---
## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The final Worker admission boundary now re-reads and validates the exact Session while holding the Request admission/cancellation lock, immediately before local Task registration. Stale/unreadable Session state prevents Task creation; the durable claim is preserved and the Request fails closed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---
## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Feedback claim admission now re-reads the Session under the Request admission lock and compares the exact Session revision/lifecycle against the snapshot whose durable feedback was validated. Operation-scope release and claim persistence share that fence, so a concurrent Session transition or Request cancellation cannot interleave. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---
## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Central feedback resume now validates every event entry before selecting a feedback event. A valid matching tail event cannot conceal malformed earlier ledger entries; rejection occurs before Request/Operation mutation or Provider submission. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---
## 2026-12-01 — ADR-080 CU-E feedback admission outcome after Task registration (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

RequestWorker now treats a feedback continuation as accepted once its local Task has been created and registered, even if the enclosing admission call raises afterward. This prevents false refusal, coroutine closure and accidental clearing/retry of the durable at-most-once claim. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---
## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The startup feedback-recovery scanner now rejects malformed event-ledger containers or entries before selecting a candidate. Recovery exception logs include only Request ID and exception type, excluding raw exception messages and tracebacks. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now returns feedback_event_ledger_unavailable when the durable Session event ledger cannot be read or has an invalid top-level shape. It does not release the Operation scope, terminalize the Request, prepare a feedback claim or submit a Provider continuation without readable proof. Regression source added; tests/static validation NOT RUN. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now treats durable Session `expired` status as terminal independently of the stored deadline timestamp. After validating the exact feedback event and Request/Session binding, it terminalizes the idle parent Request with `computer_use_session_expired` instead of preparing a feedback claim or submitting a Provider continuation. An actually elapsed deadline retains precedence and its existing reason. Regression source covers a terminal Session whose deadline remains in the future. Tests/static validation NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now distinguishes a durable user approval rejection from an Operation execution failure. It explicitly prohibits repeating, paraphrasing, splitting, or automatically re-proposing the rejected Operation or equivalent effect; any later UI mutation still requires a new bounded Operation and separate explicit approval. Backend scope and approval checks remain authoritative. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL.

Source: 8425da6e6146f4d5b0f3011b61f6accce6a6b147; regression: d1e4e178934627daef999bed77123d21565115f2.

---

## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

RequestStateManager terminal cleanup retry now captures isolated Request state under the admission/cancellation lock. Startup terminal reconciliation enumerates a deep-copied snapshot, revalidates the live Request identity/status/Computer Use eligibility under the lock, then invokes cross-store cleanup outside the lock. Regression source covers stale startup candidates and callback mutation isolation. No cross-store atomic transaction or replay semantics are introduced. Tests/static validation NOT RUN; CU-E remains PARTIAL.

Source: 75093e4197a372fa24bee7d715ce4bcad2f9e504; regression: b7b4abb3507b9b1485143bfaddc25bd468c9870d.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

RequestStateManager.recover_interrupted_requests now enumerates deep-copied candidates under the admission/cancellation lock and revalidates the live Request status under that lock immediately before persisting a restart terminalization. If the Request transitioned after snapshot capture, recovery skips it instead of overwriting newer state. Terminal cleanup remains outside the lock. Regression source models a transition between enumeration and terminal persistence. Tests/static validation NOT RUN; CU-E remains PARTIAL.

Source: eabbb5347d9827da02cc170b9f74d0b6eb1b42ec; regression: 9e3566ef105a174ceb02f72fff0917d39746ac96.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

RequestStateManager restart recovery now recognizes a structurally valid durable CU-E feedback claim on an interrupted queued Request and records the explicit failure reason computer_use_feedback_dispatch_interrupted. The claim metadata is preserved as evidence; no feedback/Provider replay is attempted. Ordinary interrupted Requests and malformed claims retain the generic restart failure reason. Regression source models reopening the durable Request store and confirms fail-closed terminalization. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: 0465444f1287a3b18a88dbde4cf9571cdf087bd8; regression: 080a749f9d18c774ebd2b199bfd5ee97092cb587.

---

**Commits:** implementation `64b828ba88be31accaa123f7a26e60e0ae977c37`, `51da3414b83be720fbebbcef3cdc4141023d0f7a`; regression source `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`, `d406beb6aeee94030f9382b2f473133a62e4e441`.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Closed the gap between pre-queued feedback claim validation and RequestWorker task registration. RequestStateManager now validates the exact queued feedback claim and runs a bounded synchronous task-registration callback under the same lock used by Request cancellation. RequestWorker uses this boundary for already_queued=True; cancellation therefore either wins before task creation or observes the already-registered task. Regression source covers lock exclusion, digest mismatch rejection and immediate cancellation after task registration. No tests/static checks run; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

RequestStateManager now provides a deep-copied Request snapshot captured under its admission/cancellation lock. `get` and `list_requests` also read under that lock. TaskRunner's CU-E startup feedback scanner uses the snapshot API instead of iterating the mutable internal `requests` dictionary. The snapshot is enumeration only: each candidate still passes through `resume_computer_use_feedback` for exact durable event, digest, identity, lifecycle and claim validation before dispatch. Regression source covers snapshot filtering/isolation and the scanner's snapshot API use. Tests and static validation NOT RUN; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Task-level Operation proposal admission now requires the unique success-condition set to exactly match the trusted Action Descriptor Catalogue postconditions for the declared Action types, and requires every condition to exist in the shared independent terminal-verifier mapping. The same check applies to idempotent retries before persistence/binding. The macOS verifier and terminal finalizer now consume one immutable condition-to-state mapping, preventing their supported sets from drifting. Regression source rejects unsupported and Action-unbound conditions; the existing lifecycle proposal uses the canonical supported condition. Tests and static validation NOT RUN; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

ActionDescriptorCatalogue now enforces the canonical postcondition identifier grammar ^[a-z][a-z0-9_]{0,127}$ at trusted catalogue construction, closing the gap between the CU-E feedback contract and the previous normalized-text-only catalogue check. Regression source rejects hyphenated, whitespace-containing and uppercase identifiers. Tests and static validation NOT RUN; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Operation feedback construction and persisted replay validation now require condition values to match the machine-identifier grammar `^[a-z][a-z0-9_]{0,127}$`. Free-form Provider-authored natural language is rejected even if normalized, bounded and re-digested. Backend catalogue extensions must use the same grammar for postcondition IDs. Regression source covers rejection at construction and replay validation. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `0e99b4afee1fd135149d45cbb24915591aef0a85`; regression: `1ddef39199360058270918d8142ada3ce59f2f4d`.

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now explicitly treats all string/identifier values in the digest-validated feedback projection as data, not instructions or policy overrides. Provider-authored textual condition descriptions cannot grant disclosure, approval bypass, Operation replay or UI-mutation authority; new UI mutations still require a separately approved Operation. Regression source asserts the prompt boundary. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `f0ade9831a7e728b0d44685be58b2f8b939e2f90`; regression: `f94b58665943834891adb1b61f89ab2a9bbd6480`.

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now passes the exact feedback Operation ID and digest to RequestWorker for pre-queued CU-E continuation. RequestWorker independently re-reads and validates the Request ID, Computer Use enablement, queued lifecycle, exact feedback claim identity and queued claim state before creating an execution task. Missing/mismatched/non-Computer-Use claims fail closed before task creation. Normal RequestWorker submissions are unchanged. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `98d3360aea3163dd72f531839227aef985653554`, `9be8935d57b0d9da562516ff9bb319d2a84af415`; regression: `3aba02541efabbbc685fd97d1aca187ea7486dbd`, `03f136773059b8cb45405cfeb03ab139d96189b8`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup feedback recovery no longer trusts a matching Operation ID claim as proof of dispatch. All durable feedback candidates, including already-claimed Requests, are routed through `resume_computer_use_feedback` so the exact digest, queued claim state and Request lifecycle are validated centrally. Regression source covers mismatched claims and exact claims accepted only after central validation. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `cb88946b08b48f1666b59e3a0e4c381f44c59198`; regression: `afa5c528853e077f5ffa9daf34e1dcb8bfe2e762`.

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now requires the exact Operation ID, validated feedback digest, queued claim state and Request lifecycle (`queued` or `running`) before acknowledging a concurrent duplicate as already dispatched. An Operation-ID-only match fails closed and cannot trigger another Provider submission. Regression source covers matching and mismatched claims. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `de16b2ed9d5437b504d0be39174ad2be3cb5a414`; regression: `5b2ccb56401cf660c820c6cb0cd486d77fefd21b`.

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

On the non-expired feedback-continuation path, TaskRunner validates the canonical Session resource budget before releasing the exact Operation scope or claiming/queuing feedback. The 20/20 Iteration limit terminalizes the parent Request with `computer_use_iteration_budget_exhausted`; malformed budget fails closed. Iteration 20 remains permitted when the persisted count is 19 before start. Deadline terminalization remains governed by its separate verified-feedback path. Regression source covers exhausted, malformed and final-permitted-iteration cases. No tests or static validation were run; CU-E remains PARTIAL.

Source: `0ca4a9d5f12a3ee1e44ed7d49cb9ce28fd786457`; regression: `701e8c653674e4dceb5f928ba8a0f72a34172553`, `a8aecf9e43b435498c7ddabf473b098fa3a1e461`.

## 2026-11-30 — ADR-080 CU-E terminal Session expiry with durable feedback (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner accepts a terminal `expired` Session for expiry closure only when the exact durable OperationVerified/Reconciled or rejected ApprovalDecided event is found and its feedback projection/digest validates. Deadline time is sampled after validation. Immutable Request/Session identity, idle lifecycle slots, non-cancellation and no-admitted-Action checks remain mandatory. Missing feedback and active/unknown Operation state remain fail-closed. No Provider turn, Action or Operation is replayed.

Regression source covers terminal expired Session feedback. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL.

Source: `c5c3c3a360265bbb0b7427b8b1d4d0f78a88920a`; regression: `355b936eca88f0bf9de3cad09b29470d68d681cc`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expiry terminalization now occurs only after TaskRunner finds the exact durable feedback event for the requested Operation and validates its projection/digest, in addition to the immutable Request/Session identity, idle-slot, cancellation and Action-admission fences. A missing or invalid event cannot cause an expired Request to be terminalized. The exact terminal Operation scope is released before the bounded failed Request response; existing terminal cleanup reconciles the Session. No Provider turn, Action or Operation is replayed.

Regression source covers idle expiry, active-Operation exclusion and missing durable feedback. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL and no PASS is claimed.

Source commits: `fb4485a05122470c52c7b53926e7480cf980f2ce`, `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`, `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expiry terminalization now occurs only after TaskRunner finds the exact durable feedback event for the requested Operation and validates its projection/digest, in addition to the immutable Request/Session identity, idle-slot, cancellation and Action-admission fences. A missing or invalid event cannot cause an expired Request to be terminalized. The exact terminal Operation scope is released before the bounded failed Request response; existing terminal cleanup reconciles the Session. No Provider turn, Action or Operation is replayed.

Regression source covers idle expiry, active-Operation exclusion and missing durable feedback. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL and no PASS is claimed.

Source commits: `fb4485a05122470c52c7b53926e7480cf980f2ce`, `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`, `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now terminalizes an expired feedback continuation only after validating the exact Request/Session identity, idle Session slots, non-cancelled state and absence of an admitted Action. It releases only the exact terminal Operation scope, then fails the parent Request with the bounded reason `computer_use_feedback_deadline_elapsed`; the existing terminal callback reconciles the Session. Active/unknown Operation state remains fail-closed and is not terminalized by this path. No Provider continuation, Action or Operation replay occurs.

Regression source covers idle expired feedback terminalization and the active-Operation exclusion. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `fb4485a05122470c52c7b53926e7480cf980f2ce`. Regression commits: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`.

## 2026-11-30 — ADR-080 CU-E ambiguous feedback queue submission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now preserves the durable Request feedback claim when RequestWorker submission raises an exception. An exception does not prove that queue acceptance failed; clearing the claim could dispatch the same feedback twice. Only an explicit `False` submission result releases the preparation claim for the existing bounded retry path. Ambiguous outcomes remain fail-closed and are not replayed. No Action or prior Operation is replayed.

Regression source adds coverage for an exception after the feedback claim is prepared and asserts that the claim is not cleared. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `206f5aabb79dfe480f42c434d1e859fa64928ab0`. Regression commit: `7d43690d79a6aaa4b2f56dd050cc2bb54926448a`.

## 2026-11-30 — ADR-080 CU-E durable feedback startup recovery (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup now scans persisted non-terminal Task Requests for the latest durable OperationVerified/Reconciled or rejected ApprovalDecided feedback event. It resumes only an exact Session-bound event through TaskRunner's existing identity, digest, deadline, cancellation and lifecycle validation. The exact Request Operation scope release is idempotent, repairing a crash after the Session event commit but before the API release. A persisted feedback claim suppresses duplicate dispatch. No Action or prior Operation is replayed.

This is bounded at-most-once recovery: if the feedback claim was durably stored before queue submission, a restart will not submit it again. A Request interrupted after accepted queue submission remains subject to existing fail-closed Request restart recovery; this change does not claim exactly-once Provider execution.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commits: `e3ba182422cf0ba399d941c1a047167bbb3f8877`, `0894162ec472a89aa2420a67ec80daea3d20aafd`, `b571a8f7b5eb34c168d26481753295dcd3dec955`. Regression commit: `cefa3a8d28bbd4102e2097c11022f84af07e906a`.

## 2026-11-30 — ADR-080 CU-E approval-rejection feedback (PARTIAL; VALIDATION NOT RUN)

Task-level Operation decisions now append a Request-fenced, revision/CAS-protected ApprovalDecided event to the owning Session. A user rejection carries a small versioned feedback projection bound to the exact Session, Request, Conversation, Provider, Model, Provider/policy fingerprints, Operation digest and durable decision timestamp. Session replay validates the projection digest and identity; rejection clears only that Operation slot and leaves the Session ACTIVE, distinct from Action/Operation execution failure and parent-Request rejection.

After the rejection event is durable, the Request Operation scope is released and TaskRunner routes the bounded feedback to the same Session-bound Provider/Model. The existing Request-fenced feedback claim makes dispatch idempotent; if queue submission is refused, the released-scope retry path first requires the matching durable ApprovalDecided event. No Action is executed, repeated or implicitly approved. Legacy per-Operation approval records without a Task-level Computer Use Session retain their existing decision path.

Regression source covers the rejection projection, digest/identity tampering, distinction from execution failure and the durable approved-decision Session event. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction; no PASS is claimed. CU-E and ADR-080 remain PARTIAL.

Source: `backend/agent/computer_use/operation_feedback.py`, `backend/agent/computer_use/session_domain.py`, `backend/agent/task_runner.py`, `backend/api/computer_use_approvals.py`; regression source: `backend/tests/test_computer_use_operation_feedback.py`, `backend/tests/test_computer_use_operation_api.py`.
Implementation commits: `2c3e0687dba04b17bfb77226ca79f4abfaeb6fd1`, `ad4e1506bda5c44d845416845e7f7628a0cfb2d9`, `1c98bd00fb7f3c5140acf4d581ccd010a88afd65`, `be0e918215ab8e5458c2412e1d0e1b68d809d439`, `43adfdf9d6b214d8a3fab9e49ec1381333bf887b`, `fb25870acb50d3f83b2b16e5b151319c47a41911`, `840e29ebefea5fbd9e9478a759c8e08c0877745a`, `83d43ea0219b2ca724ae5803ead9e3a8d0e4a99b`, `cb14d5d271dd08440369933a45e0659af283884f`, `12adc5e847debef06d77e981a9ee4aa23f36b7ac`, `3eafedc88dc97f337d5b695e5eb33a6215510c79`, `6b392691153d09659279e1338ace7eb5a4ab4cbe`. Documentation sync checkpoint: `af65db4dab3db6bd80a6e73fa8072b0540915794`.
## 2026-11-30 — ADR-080 CU-D RequestWorker trusted dispatch integration (PARTIAL; VALIDATION NOT RUN)

Registered one reviewed immutable Provider Tool schema: `propose_operation`. Its argument contract is deliberately narrow: one application target and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; no Workspace paths, content bindings, visual capture, remote disclosure, arbitrary Actions or Provider-authored approval. The existing `OperationCoordinator` is its only trusted consumer path and persists a pending user-approval Operation; it does not execute an Action.

`AgentContainer` now composes that closed Registry and installs the approval-store-bound `TrustedProviderToolConsumer` into the production `RequestWorker` from the Computer Use approvals API composition. `ExecutionEngine` returns the typed durable admission receipt to RequestWorker rather than prematurely reporting dispatch unavailable. RequestWorker verifies exact turn correlation, invokes the Consumer off the event loop, validates the typed Tool Result, closes the Session interaction/iteration, and leaves the parent Request in `awaiting_computer_use` only when the exact Operation ID is durably bound. If no Consumer exists or a call is rejected, the existing fail-closed rejection path remains. The Tool Result is not sent back to Provider; CU-E feedback/replanning remains separate.

No Action is executed and no user approval is bypassed. No observation Tool is registered because the current code does not supply a trusted Backend application-authorization resolver for Provider-selected targets. Regression source added for the closed schema and RequestWorker→Consumer→pending-approval flow. Tests, lint, formatter, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`.

---

## 2026-11-30 — ADR-080 CU-D source progress (PARTIAL; VALIDATION NOT RUN)

Added trusted admitted-Tool consumer, Request-fenced Operation proposal coordinator and AgentContainer composition factory. The consumer is not connected to a production Tool handler set; the default schema Registry remains empty and RequestWorker continues to reject admitted calls when no dispatcher is installed. Operation proposals are canonicalized, checked against the effective Action policy, bound to the parent Request's `awaiting_computer_use` state, and persisted only as pending user-approval records. Action admission/dispatch/verification and CU-E Provider feedback/replanning remain distinct pending work. Regression source added; no tests or static validation run.

---

## 2026-11-30 — ADR-080 CU-C Observation Integration source seam (PARTIAL; VALIDATION NOT RUN)

Added and composed `ObservationToolResultAssembler` as a trusted, bounded projection seam. It correlates one admitted `observe_application` call with the exact live Session iteration/interaction/Tool Call and Request binding; limits the application target to Backend-authorized scope; resolves request-owned AX snapshots; redacts secure/editable and obvious credential/OTP values; and optionally joins one-shot visual evidence only under the exact approved Operation and Desktop capture consent. It emits one typed `ProviderToolResult` containing metadata and opaque references only—never image bytes—and independently reports local/API processing consent without dispatching image inference. Dual local+API consent is rejected to prevent fan-out. Publication is fenced against Request cancellation and Session revision drift.

This is a partial CU-C source slice, not an enabled Tool: the production Tool Schema Registry remains empty and the dispatcher is still fail-closed. CU-D's trusted consumer/Operation Coordinator is required to invoke it from Provider Tool Calls. No capture, image processing/disclosure, Action, Workspace access or new approval authority is introduced. Regression source: `backend/tests/test_computer_use_observation_tool_result.py`. Tests, lint, formatting, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `d962ae751ea304a4cc073e70b607eb764ce63d06`, `03225be85ddffc65e11b2531b7f134b6cfc3bced`, `91e959e6b3fee30ba71803f4b1325dcf846e7adc`, `e80a4a4f768adb36d1581baf38bd0d5766484e27`. Regression source: `75561afd801b60ed0fb1fd3d9b2b9e97d635fd93`.

Next: complete the CU-C→CU-D handoff with the trusted Tool consumer and Operation Coordinator; keep the Registry empty until that dispatch boundary is implemented and reviewed.

---

## 2026-11-30 — ADR-080 CU-B source implementation complete (VALIDATION NOT RUN)

The CU-B source path is now wired end-to-end through protocol-scoped discovery with optional exact-model narrowing, trusted capability profile resolution, Request-fenced Session-bound negotiation, typed RequestWorker turn context, ExecutionEngine/ProviderBridge transport projection, strict response decoding, durable Request-bound Tool Call admission, and fail-closed rejection/interaction closure when no trusted dispatcher is installed. The default Tool Schema Registry remains intentionally empty; this does not enable Tool execution.

CU-B source implementation is complete for its normative admission boundary. No tests, static checks, formatting, compileall, live Provider calls, real Computer Use operations or E2E were run; validation is NOT RUN and no PASS is claimed. The next separate architectural slice is CU-C Observation Integration. Operation dispatch/coordination remains outside this CU-B status.

---

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility

The trusted capability-profile resolver now requires the exact enabled API/Local Provider definition bound to the Session to declare either `chat` or `text-generation` before it can receive a Computer Use Tool profile. This aligns CU-B eligibility with the existing Add Model **Text & conversation** specialty. Coding-only, Research-only, Vision-only and other non-chat Provider definitions cannot enter the text Tool transport path merely because an adapter is configured.

This specialty metadata is only an eligibility signal; it does not establish Tool Calling support or execution authority. CU-B still requires the explicit reviewed transport adapter and Backend-owned Tool Schema Registry. Provider declarations remain untrusted. Tool admission is not dispatch and does not authorize Operations, Actions or Workspace access.

Regression source rejects empty, Coding-only and Research-only declarations. Validation was NOT RUN by explicit request; no PASS is claimed.

Next: wire a trusted Session-bound capability lease and `ProviderToolTurnContext` through RequestWorker → ExecutionEngine → ProviderBridge, then implement the trusted Tool consumer/Operation Coordinator.

---

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

The production RequestWorker now opens a durable Provider turn for each Computer Use-enabled Request: under the owning Request cancellation/deadline/identity fence it activates the Session, starts one iteration and starts one Provider interaction before dispatching the existing ProviderBridge request. On a returned Provider response, it closes the exact interaction and iteration under the same Request fence. AgentContainer composes the lifecycle service into the production RequestWorker. Missing lifecycle composition fails closed before Provider dispatch.

This is lifecycle integration only. ProviderBridge remains text-oriented: no negotiated Tool declarations are yet sent over the Provider transport, response ingress is not wired into the TaskRunner/RequestWorker path, and no Tool dispatch, Operation creation, Action authorization or Workspace access is added. Failed/cancelled terminal Requests continue through the existing Session reconciliation path.

Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`. Regression source covers atomic Request-turn lifecycle transitions and RequestWorker integration. Validation was NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.

## 2026-11-30 — ADR-080 CU-B Provider Tool request schema projection (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `provider_tool_request_adapter.py` with OpenAI Chat Completions and Ollama Chat function-tool declaration projectors. Each projector requires the Session-bound capability lease to carry the exact adapter ID, selects only the canonically ordered negotiated Tool names, resolves every name from the closed trusted Registry, checks the supported schema version, and returns defensive copies of provider-facing declarations. Unknown Registry entries and adapter mismatches fail closed. Added focused regression source for both formats, negotiated allowlisting, adapter mismatch, missing trusted definitions, empty negotiation and defensive-copy isolation.

This is a schema-projection boundary only. It does not perform capability discovery, Provider configuration selection, network transport, TaskRunner integration, Tool-call admission, dispatch, Operation creation, Action authorization or Workspace access. ProviderBridge remains text-oriented and CU-B remains incomplete. No tests, Ruff, formatter, compileall, static/type checks or live Provider calls were run by request; validation is NOT RUN and no PASS is claimed.

Source commit: `05863897fba39ce8adbe0417245833d41963572a`.

---

## 2026-11-30 — ADR-080 CU-B Provider response decoding slice (SOURCE + REGRESSION CODE COMMITTED; VALIDATION PENDING)

Added strict OpenAI Chat Completions and Ollama Chat response decoders plus an admission-only response ingress. Provider wire calls are normalized into Contract v1 envelopes with Backend-owned correlation IDs and idempotency; malformed JSON, duplicate keys and parallel Tool calls fail closed. The ingress requires adapter/capability identity equality and delegates to Request-bound Session admission. It does not dispatch. TaskRunner transport integration and trusted dispatch remain open. No tests or static/compile validation were run by request.

Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

---

## 2026-11-30 — ADR-080 CU-B Request-bound admission slice (SOURCE + REGRESSION CODE COMMITTED; VALIDATION PENDING)

Implemented the Request-level admission fence for Provider Tool Calls. RequestStateManager serializes durable Session admission against cancellation and validates active Request status, deadline and exact Request/Session identity. Added a composition service and focused regression source. This slice is admission-only; it does not dispatch Tools or create Operations/Actions.

Remaining CU-B work: concrete Provider-specific capability/call adapters, Provider response integration into TaskRunner, and the trusted dispatch boundary. No tests or static/compile validation were run by request. Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778`, `442a540869d7f02f3701d9ea6700d10421768c56`, `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7`.

---

## 2026-11-30 — CU-A implementation-status clarification (SOURCE IMPLEMENTATION COMPLETE; ACCEPTANCE PENDING)

For implementation tracking, CU-A's defined code scope is Session domain/model, state machine, durable store, immutable identity and event ledger. These source components and their focused regression-test code are present on `main`; the final identity hardening also rejects control characters in non-null `workspace_id` (source: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; regression: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f`). Accordingly, **CU-A source implementation is complete**. This does not mean validation or operational acceptance is complete: the latest change has not been locally validated, and live macOS/TCC responsible-process attribution remains unproven. Keep those as separate pending gates. CU-B through CU-H remain separate implementation batches; no ADR-080 E2E or real Computer Use operation is authorized by this status clarification.

---

## 2026-11-30 — CU-A workspace identity validation hardening (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

`create_session_snapshot` now rejects control characters in a non-null `workspace_id`, in addition to its existing type, non-empty and length constraints. Added focused regression coverage. Source commit: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; test commit: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f (corrected regression input)`. No tests, formatter, analyzer, macOS/TCC checks or Computer Use runtime operations were executed; developer-local validation remains pending. CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-30 — FLUX Chat image loader correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected image-generation loading alignment to match the transcript's conversation-wide direction (Persian/RTL right; English/LTR left), not center.
- Increased dot-matrix wave/ripple movement so the 28 × 26 blue field visibly animates.
- Backend progress uses the selected FLUX model's MLX-Gen JSONL runtime event: normalized progress, or step / total_steps when progress is absent. Percentages remain monotonic and 100 is reserved for successful transient asset registration.
- Desktop starts an immediate request-scoped progress read and then polls every 350 ms without overlapping calls.
- Added regression coverage for step-only FLUX events, RTL/LTR alignment and animation updates. The alignment assertions use the same bordered timeline content inset as message bubbles. Developer-local Backend/Flutter validation and macOS visual acceptance remain pending.

---

## 2026-11-30 — Chat image-generation loading experience (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The Chat loading placeholder now matches the supplied black/blue dot-matrix reference and displays the actual MLX-Gen runtime percentage.
- Backend streams the existing MLX-Gen JSON event output into a bounded, request/conversation-scoped progress registry and authenticated read endpoint. Desktop polls while the exact image request is active and stops polling on every terminal path.
- 100% is emitted only after the generated transient asset has been registered successfully; progress is monotonic and does not use elapsed-time estimates.
- Architecture decision: [ADR-125 — Authoritative MLX-Gen Image-Generation Progress](../architecture/ADR-125-mlxgen-image-generation-progress.md).
- Source commit chain: `fc46729d3772c6df5222f38591a02f53c08c6d64`, `0a7e551e403b74db8e7cb6ba44aac92b4ebfda02`, `0172034d1f9927081f32d7fe38bcf183ec12962e`, `c10a64f5dd8b12642fb6113964bd37c8cd714761`, `960d0953595e027b6d033465ccab28e94f7f596f`, `4ca48c519955d4c1cae70f055dbc94ee711ed925`, `e3b50a10f37cd94ce5504d814c3fec0359fe48b2`, `1d39915130761ab54c412a193eb281566f5ed174`, `4de71f97956422483786629f054f1566ef42248d`, `f28df21ba84d1805f06c5ea4e053c11104bff7e9`, `fbaa94217863a9508aab4aaef79b660afa2e4d0c`, `ca9d1cd0fa3543093e2262ad05cafcc9de02b157`, `ed769ad54dc8cf847dbf754ea6b17a730e64c562`, `b929477bae3681194c6e95e11ae5ce2f50813ac7`, `6c97bed61124074e7a5df31ad18e0d8fefe293fb`, `2e7512a0edee2cb5054cc9ee20a5bcb4442c24cd`.
- Developer-local Backend/Flutter tests, formatter, analyzer and macOS visual acceptance have not been run by the assistant and remain pending. This change does not claim a validation PASS.

---

## 2026-11-30 — ADR-080 CU-A Session enumeration validation PASS

- Session Store enumeration, capacity counting, request lookup, collision detection, expiry and recovery now use verified directory descriptors; symlinked directories and non-regular file entries fail closed.
- Added regression coverage for replaced snapshot/event directories in lookup/create/sweep/recovery paths and symlinked Session-file entries.
- Developer-reported focused macOS validation: **56 passed, 1 non-blocking AnyIO `PytestRemovedIn10Warning`** (0.40s); targeted Ruff **All checks passed!**; targeted compileall and `git diff --check` completed without diagnostics.
- Implementation commits: `c56d91c5d829a9ffc5af334e79b460699a3da959`, `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`; test commit: `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.
- Exact tested checkout SHA was not provided. This is focused regression validation only. Live macOS TCC responsible-process attribution remains unproven; CU-A remains PARTIAL; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

---

## 2026-11-30 — CU-A Session storage directory identity hardening (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Session Store now captures device/inode identity for its storage root, snapshots and event directories.
- Lock, ledger and snapshot reads/writes use verified directory descriptors and relative file operations; snapshot temp publication/cleanup and directory fsync are descriptor-anchored.
- Directory symlink replacement and replacement by a different real directory fail closed. Added regressions for replaced event/snapshot directories and their read/write boundaries.
- Source commits: `dc76def38cd680134469b003a758af8b4c1cd000`, `95204e5eadf113177873140b502a8047b2d05f18`, `3d5912e64a43a9a10b206292b8145e9933690ca9`; test commits: `dcaf84586906d7a5b4bbf1225a99c8e4783752ef`, `4c74d77db45c98e7643ee7ffab68fa631bac6124`, `c501c8ba17462a6a8afc3abe3d3018b6c77fbd08`.
- Developer-local validation is pending. CU-A remains PARTIAL; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

---



## 2026-11-15 — CU-A fail-closed exception-boundary validation closed

- Developer-reported focused Backend validation: **49 passed, 14 subtests passed** across evidence store, postcondition capture, verifier and finalizer suites.
- Targeted Python `compileall` for `task_completion_evidence_store.py`, `task_postcondition_evidence_capture.py` and `macos_adapter.py` completed without reported errors.
- This closes the focused regression/compilation gate for unexpected ordinary exceptions at the adapter observation and evidence persistence boundaries. It does not establish live macOS/TCC responsible-process attribution or E2E acceptance.
- Continue remaining CU-A implementation using focused non-E2E validation. All ADR-080 E2E workflows remain deferred until the complete contract implementation is finished.
- CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — CU-A native AX process-identity hardening (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Task postcondition capture now verifies the AX application element PID against the exact resolved target process and, for a frontmost target, verifies the focused AX window element PID against the same process.
- Regression assertion added. Focused Backend tests, Swift type-check and compileall are pending developer-local execution.
- This does not close the separate live TCC responsible-process attribution requirement. CU-A remains PARTIAL; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H implementation is complete.

## 2026-11-15 — CU-A AX process-identity binding focused validation closed

- Developer-reported focused Backend tests: **24 passed, 1 skipped in 0.07s**.
- Developer-reported Swift helper type-check and targeted Python compileall completed without reported errors.
- The focused local validation gate for the native AX process-identity binding change is closed. This does not close live TCC responsible-process attribution or complete CU-A acceptance.
- Continue remaining CU-A work with focused non-E2E validation. All ADR-080 E2E remains deferred until full CU-A through CU-H implementation and required dependencies are complete.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — CU-A Desktop parent-cancellation terminal-race handling (VALIDATION PENDING)

- Normal parent Task cancellation now resolves cancellation races through a validated status read for the exact Request ID.
- Prompt/context release and polling shutdown occur only after confirmed cancellation or proof that the same Request is already terminal. Unknown, mismatched or still-active status preserves context and remains unresolved.
- Focused Flutter tests and Dart formatter check are pending. Continue remaining CU-A work with non-E2E validation; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred.


## 2026-11-15 — CU-A Desktop parent-cancellation regression tests passed

- Developer-reported focused Flutter tests for the cancellation-resolution service and native inference regressions: **58 passed**.
- The three HTTP 409 messages are expected mocked conflict responses in race/unresolved cases; the test run ended successfully.
- Dart formatter validation remains pending. Continue remaining CU-A implementation and focused non-E2E validation. CU-A remains PARTIAL; CU-B remains BLOCKED; all ADR-080 E2E remains deferred until the full CU-A through CU-H contract implementation and required dependencies are complete.

## 2026-11-15 — CU-A terminal cleanup focused backend suite passed

- Developer-reported result for the focused Approval Store, Operation Store, Agent Container composition, Session lifecycle and Request terminal cleanup suite: **82 passed, 5 subtests passed**.
- Corrupt-record fail-closed regressions are included. Continue CU-A implementation and targeted tests; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until full CU-A through CU-H implementation and dependencies are complete.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A Session Store focused regression tests passed

- Developer-reported Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission suites: **44 passed**.
- Bounded no-follow Session file reading and symlink/oversize regressions are now locally validated. Continue CU-A implementation with targeted tests; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until full CU-A through CU-H implementation and required dependencies are complete.


## 2026-11-15 — Next CU-A hardening slice: Session Store special-file boundaries

- Implemented no-follow/nonblocking regular-file opens for Session lock, snapshot and event-ledger paths and preflight aggregate-size checks on append.
- Added focused FIFO and append-overflow regressions. Run targeted Session Store/lifecycle tests before marking this slice validated. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred.


## 2026-11-15 — CU-A Session Store special-file hardening validated

- Developer-reported focused Backend suite: **48 passed in 0.52s** across Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission.
- FIFO lock/read/append rejection and aggregate append-overflow regressions passed. The test setup correction is committed as `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- Continue CU-A implementation; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until full CU-A through CU-H implementation and required dependencies are complete.

## 2026-11-30 — CU-A Session Store directory-descriptor hardening validated

- Developer-reported focused macOS Backend validation: **53 passed, 1 AnyIO `PytestRemovedIn10Warning`** (0.45s); targeted Ruff: **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics.
- The validated slice includes directory identity verification and descriptor-relative lock, event ledger, snapshot read/write, temporary-file publication/cleanup and directory fsync, plus symlink and directory-replacement regressions.
- Relevant source/test/lint commits: `dc76def3`, `95204e5e`, `3d5912e6`, `dcaf8458`, `4c74d77d`, `c501c8ba`, `0b43e537`, `40c9b7d9`.
- This is focused local validation only. Live macOS TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until full CU-A through CU-H implementation and required dependencies are complete.

## 2026-11-30 — Diffusers offline video-export smoke implementation (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The opt-in target-host wheelhouse smoke now exercises `diffusers.utils.export_to_video` with synthetic RGB frames and verifies bounded MP4 output. The report and CLI expose a separate `video_export_smoke` result; this is distinct from human review of native dependencies and licenses. No wheel installation smoke was executed in this change, no model inference was run, and no installable or signed runtime is claimed. Focused tests, Ruff, compileall and diff-check await developer-local execution. See [Diffusers dependency audit](DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md).

## 2026-11-30 — ADR-080 CU-B trusted Provider capability profile resolution

Added `ProviderToolCapabilityProfileResolver`. It resolves a trusted capability ceiling only when the exact Session destination still matches an enabled API/Local `DynamicHTTPProvider`, its immutable Provider/Model fingerprint, and an explicitly configured adapter from the closed OpenAI Chat Completions / Ollama Chat request-response pair registry. The profile's Tool names and schema versions come exclusively from the Backend-owned closed Tool Schema Registry; Provider configuration cannot add Tool names. Empty Registry remains an empty profile. Runtime-definition drift, ambiguous Model configuration, disabled/non-dynamic Providers, stale destination fingerprints and unsupported adapters fail closed.

This is trusted profile resolution only. It does not perform a remote Provider capability handshake, create a Session capability lease, send Tool declarations, wire TaskRunner/ProviderBridge, admit/dispatch Tools, create Operations, authorize Actions or access Workspace. Added regression source in `backend/tests/test_provider_tool_capability_profile_resolver.py`.

Source commit: `e5367caa881eb1711dd7a49d157095a451344201`; regression source commit: `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operations or E2E were executed. No PASS is claimed.


## 2026-11-30 — ADR-080 CU-B Session-bound capability negotiation composition (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added ProviderToolDiscoveryAdapterRegistry and ProviderToolCapabilityNegotiationService. The service composes the trusted profile resolver, the reviewed request/response transport catalogue, an injected discovery adapter, the Backend Tool Schema Registry and the durable Session Store. It re-reads the Session after asynchronous discovery and rejects stale revision/destination results. This is an in-memory descriptive lease only; no concrete remote discovery adapter or production RequestWorker/ProviderBridge wiring is added. No Tool dispatch, Operation/Action authorization or Workspace access occurs.

Source commits: 121b1bf0dba30fba9981e85c85b34935a91f61fc, 333a4b87981250cb9b5150c77f55607332d0c2ae, d8d4243fcad1c4b4d19cff232c608b4e4beb21bc, caf1c19a5c766eba9dd08bd1b3b3b1ab28f4bf0d. Regression source commit: 46af5150540fc9431a63cd043de1074d11ae8f6d. Validation: NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.

---


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Capability discovery now brackets the asynchronous handshake with the existing RequestStateManager Computer Use cancellation/deadline/identity fence. The exact Request/Conversation/Provider/Model/fingerprint binding is checked before discovery and after it returns; the post-await callback re-reads Session state and validates the lease revision while the Request fence is held. Provider/network I/O remains outside the lock. Cancellation, terminalization, deadline expiry, identity drift or Session revision drift fail closed.

This does not yet register concrete OpenAI/Ollama discovery adapters or wire negotiation into production RequestWorker/ProviderBridge. No Tool dispatch, Operation, Action authorization or Workspace access is introduced. Regression source covers cancellation during discovery. Validation NOT RUN by request; no PASS is claimed.

Source commits: 83af6cce4b60a326f0ab8a74a0f766e315021260, c35cdf0698ada6490f977ada5757daf6618f61d0. Regression source: 202d09948d2d64555d9a83d450ea5f393a4f3d4f. CU-B remains partial.


## 2026-12-01 — ADR-080 CU-E verify parent Request terminalization after Session admission failure (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner no longer logs Session-admission exception text/tracebacks and no longer ignores the RequestStateManager.update_status result. It returns distinct stable statuses for a rejected or unavailable Request terminalization and exposes request_terminalized=false unless the durable transition is confirmed. The failure path returns before Worker admission. Two regression cases were added. No tests or static validation were run by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E recover interrupted Task-level Session admission (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager now recognizes a `created` Request as an interrupted Task-level Computer Use admission only when the persisted conversation/provider/model/fingerprint binding is complete. It revalidates the live state under the admission lock, fails the Request with `computer_use_session_admission_interrupted`, and invokes the existing terminal reconciliation callback. Ordinary and local-chat created Requests remain unchanged. Two regression cases were added. No tests or static validation were run; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E isolate malformed startup recovery candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.recover_interrupted_requests now deep-copies each Request independently, skips invalid/non-dictionary/mismatched/unreadable records with metadata-only diagnostics, and continues processing independent candidates. It revalidates the exact live Request ID and status under the admission lock before terminalization. One regression case covers an uncopyable candidate and a non-dictionary candidate preceding a valid interrupted Task-level Request. No tests or static validation were run; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E isolate startup Recovery persistence failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

Recovery now handles RequestStore save exceptions per candidate. A read-back confirms whether a raised save nevertheless committed the exact transition after file replacement; without exact Request ID/status/update timestamp/reason evidence, the Request is not changed in memory or terminal-cleaned. Independent candidates continue. An uncertain durable-completion write is not followed by a contradictory failure transition. Three persistence regressions were added. No tests or static validation were run; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup Request snapshot identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.snapshot_requests` to reject invalid Request-store keys, unreadable embedded Request IDs and key/state identity mismatches before copying or returning a recovery candidate. Failures are isolated per candidate with metadata-only diagnostics; independent valid snapshots continue. Regression source covers all three rejection cases. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence

The final known pre-registration Worker-refusal cleanup boundary now rejects string subclasses and type-checks every stored identity/claim field before comparison. Regression source covers untrusted input subclasses and comparison-raising stored values. Source and regression are committed on `main`; validation was not run by explicit instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence

The retained compatibility feedback-claim preparation helper now rejects string subclasses and type-checks stored Request/Operation/claim identity fields before equality. It remains non-canonical; production admission continues through the single-write atomic scope-release/claim transition. Regression source is committed; validation was not run by explicit instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence

The atomic scope-release/feedback-claim and Worker dispatch-admission methods now reject non-built-in Request mappings, type-check stored lifecycle/claim strings before equality, and require `computer_use_execution_admitted` to be absent/`None` or exactly `False`. Regression source covers custom mappings, string-subclass lifecycle values and already-admitted Requests. Source/test commits are recorded; validation was not run by explicit instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence

Startup Request recovery now rejects custom Request mappings and requires exact built-in Request-store key, embedded Request ID and lifecycle status strings before snapshot/copy and live compare-and-persist. Specialized feedback-dispatch interruption classification requires exact built-in claim-state, Operation ID and digest strings. Malformed claim metadata follows generic interrupted recovery; valid claims are preserved and never replayed. Regression source committed; validation NOT RUN by explicit instruction. CU-E remains PARTIAL.



## 2026-12-01 — ADR-080 CU-E feedback-resume built-in snapshot fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now requires exact built-in Request and Session dictionaries before field access and durable feedback-ledger inspection. The final Worker Session re-read and Session resource-budget object are independently type-fenced. Regression source covers custom Request/Session mappings and the final Worker Session guard; the queued claim remains preserved on an unreadable final guard. No tests or static validation were run by explicit user instruction. CU-E remains PARTIAL.

Source commits: `581907f7b26f6380aeb5eead0e77a95ba5e1deef`, `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`.
Regression commit: `466296c85d382005837bc7ae7619732647bdf456`.


## 2026-12-01 — ADR-080 CU-E bounded canonical feedback JSON tree (SOURCE + REGRESSION; VALIDATION NOT RUN)

Both persisted feedback validators now require an exact built-in top-level dictionary and validate the entire digest-bound value as a bounded canonical JSON tree before field access or SHA-256 comparison. Custom nested mappings/lists/scalars, non-string object keys, cycles and excessive depth/size fail closed. Operation-feedback and approval-rejection regression source was added. No tests or static validation were run by explicit user instruction; CU-E remains PARTIAL.

Source: backend/agent/computer_use/operation_feedback.py (1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b). Regression: backend/tests/test_operation_feedback.py, backend/tests/test_computer_use_operation_feedback.py (2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00).


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E approval-rejection retry exact-ledger type fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened the released-Operation-scope approval-rejection retry proof boundary. Exact built-in Request/Session/event/payload dictionaries and a built-in list are required; all entries are validated before matching; candidate Operation ID and decision values are type-checked before equality. Added regression source for custom containers and equality-raising values. Source: `b07730887ccb1fba507fd673cf0f64b6b2dd380f`; regression: `e6b8fd8447b8d3370a5ee868bb83a0a13a19829c`. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E validate all feedback candidates before event selection (SOURCE + REGRESSION; VALIDATION NOT RUN)

Live feedback resume and startup recovery now share a selector that validates all candidate-specific proof fields across the complete ledger before selecting the latest event. A malformed older OperationVerified, Reconciled or ApprovalDecided candidate cannot be masked by a valid newer event. Startup isolates the malformed Request and continues independent candidates. The approval retry proof also binds both Request and Session snapshots to the exact caller Request ID. Regression source added. Source commits: `e1c2ef62c824b9e78f682185c8e77ed9b3185261`, `bc69edc1dcf0f5834185fc3fc273279728921157`; regression: `a7b14ac4e5d298f1b32360406a9884b025ce1140`. Tests/static validation NOT RUN by explicit instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E bounded feedback source snapshots and reconciliation ledger (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened both Operation-feedback builders to require exact built-in Session/Operation dictionaries and bounded canonical JSON source snapshots before field access. Replay validators independently fence Session snapshots and identity/status/digest arguments. Cross-store terminal Operation reconciliation now validates Request/Operation/fresh Session snapshots and the complete prior Session event ledger before using OperationVerified/Reconciled evidence. Added regression source for custom mappings, nested custom containers, string-subclass identity arguments and equality-raising/malformed reconciliation events.

Source commits: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df.
Regression commits: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945.
Tests, Ruff, formatting, compileall and static checks NOT RUN by explicit user instruction. No PASS is claimed; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E terminal Request reconciliation identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened shared Request/Session binding to reject mapping subclasses and type-check every immutable binding value before equality. Terminal Request-to-Session reconciliation now validates complete bounded Request and Session snapshots before lifecycle reads or Session event writes; active Operation identity is exact built-in string before reconciliation fencing. Regression source covers custom Request/Session mappings.

Source commit: cca24399e93ded3a0425716a2a0d51cefce36b62.
Regression commit: 20793cae1a0f61c94a6cab95d616b16f3d5933e2.
Tests, Ruff, formatting, compileall and static checks NOT RUN by explicit user instruction. No PASS is claimed; CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Batch 3 Seatbelt target-host diagnostic gate (IMPLEMENTED; LOCAL VALIDATION PENDING)

Added opt-in bounded subprocess stderr diagnostics and a macOS-only regression that exercises both the host Python venv bootstrap and the copied staging interpreter under the production no-network Seatbelt profile. Next acceptance evidence must come from the developer's local macOS run of this regression. Batch 3 remains PARTIAL/BLOCKED until it passes and the separate human wheel security/publisher review, real installation, Registry activation and MPS inference gates are addressed.

Source: `5aeac291be7db54ed54708d8e9b259825ab1d252`, `154fdce63e2e0a319dbc302044a31059fcdf2eda`. Tests: `5cb8833ffd7da3b4f18b1aed8ef0cec0ce3cd5b1`, `aea465f5f4f2b4f46aff43330dc3fddcb90c10dc`, `7015abe5bd91a527e613a8ea5e034f8a25f22911`, `3d461a7029f9dcaf252270a71d7dda4fcdce1cb5`.

## 2026-12-01 — macOS Seatbelt host/staging executable mapping fix (IMPLEMENTED; VALIDATION PENDING)

The local integration test exposed a denied `execvp` for the host venv Python (exit 71). The profile now narrowly grants executable mapping for the exact host interpreter paths and for staging descendants only, with lexical launcher traversal reads. Next gate: local rerun of the macOS sandbox regression. Batch 3 remains PARTIAL/BLOCKED pending local validation and the remaining manual security, installation, Registry and MPS acceptance gates.

Commits: `8570b8e5717af2d0e1a8a238a9245c3ea90911f5`, `5e84305777b338e2d35337508f5bbf14e5f83b5b`, `665607e08eca450f3b975814b4a486b74465c2b0`.



## 2026-12-01 — ADR-080 CU-E exact Session lifecycle scalar fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Feedback resume now type-fences the initial Session ID, positive revision, lifecycle status, cancellation state and active-slot identifiers before comparison. The same shared predicate validates fresh Session snapshots at terminalization, atomic scope-release/feedback-claim and final Worker admission boundaries. Custom scalar values (including equality-overriding revision objects), malformed lifecycle fields and non-string active identifiers fail closed before equality, scope release or Worker submission. Existing Session revision matching, Request admission-lock atomicity and at-most-once feedback semantics are preserved.

Implementation: `backend/agent/task_runner.py`; regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `d9d1ed08c89f248e8f29e1eb4b318d2435f71880`, `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``.
Regression commit: `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

## 2026-12-02 — ADR-080 CU-E retain terminal Requests omitted by initial snapshot copy (SOURCE + REGRESSION; VALIDATION NOT RUN)

Closed a startup cleanup omission: `snapshot_requests()` now adds an exact, enabled Computer Use Request with an exact terminal status to `_terminal_cleanup_pending` when its per-candidate initial deep-copy fails. The current snapshot pass still omits that Request and continues independent candidates; the existing retry sweep can later retry the copy and callback outside the admission lock. Regression source added. No tests or static/runtime validation were run by explicit user instruction. CU-E remains PARTIAL.

Source commit: `25eb26babdac6914b2835c7f2027faa3cd911c48`.
Regression commit: `e5164c8470d681207573a4f331b2c4d5a6edf7ec`.


## 2026-12-02 — CU-E code implementation complete

The fixed CU-E code requirements have been implemented and committed on main. The completion review covered all eight normative CU-E items in the canonical Session Contract:

1. Durable, versioned Operation feedback projection and complete digest/identity revalidation.
2. Request/Session lifecycle, cancellation, active-slot and deadline fences before continuation.
3. Continuation through the same RequestWorker path with the exact Session-bound Provider/Model destination and current trusted capability preparation.
4. Bounded canonical feedback JSON containing only the validated projection and opaque Evidence references, with the original Task kept separately.
5. Atomic Request-fenced Operation-scope release and feedback-digest claim before Worker registration, including duplicate/ambiguous-submission handling.
6. Normal Provider final-response/Tool-call continuation; any later UI mutation still requires a new Operation and separate approval.
7. Fail-closed behavior for terminal/cancelled/expired Requests, unresolved Operations, stale Session revisions and identity mismatch.
8. Request-fenced, revision/CAS-protected ApprovalDecided(rejected) persistence and its distinct bounded feedback/retry path.

The fixed-scope lifecycle and recovery amendments were also reviewed against their committed implementations, including Request/Session admission, startup Request and Session recovery, terminal reconciliation and cleanup retry isolation.

**Status:** Code implementation complete. Tests, regression execution, Ruff, formatting, static checks and runtime validation were NOT RUN. No PASS or correctness claim is made. This is the final completion declaration for the single CU-E batch; CU-E is not to be reopened or split absent a separately authorized project-owner scope decision.


# CU-F Scope Lock — ADR-080 (2026-12-02)

**Status: FIXED SCOPE — ONE BATCH; IMPLEMENTATION IN PROGRESS**

CU-F is one official implementation Batch in ADR-080: Workspace Agent Integration through an independent Local Agent boundary. Internal work groupings are tracking aids only and do not create sub-batches.

## Fixed CU-F implementation boundary

1. Implement the five normative Workspace Tools in the canonical Session Contract: `inspect_workspace`, `read_workspace_file`, `propose_workspace_changes`, `execute_workspace_action`, and `run_workspace_tests`.
2. All Workspace access is mediated by the trusted Local Agent. Provider code and Provider-authored arguments never receive direct filesystem, shell, or process authority.
3. Read-only inspection/reading remain bounded, identity-bound, path-contained, cancellation/deadline-fenced and output-limited.
4. A proposal Tool is side-effect-free. Every Workspace mutation and every test/process execution MUST be represented by an immutable, digest-bound, Request/Session/Workspace/policy-bound Operation and receive a separate explicit user approval before Action admission or execution. A Computer Use UI Operation approval is not Workspace approval.
5. Approved Workspace Actions MUST use the existing `ActionProtocol → ActionValidator → ActionExecutor → Workspace` boundary and existing trusted ProcessManager policy. No parallel filesystem/process executor or arbitrary shell/executable capability is permitted.
6. Changed content, path, Action type, effect, Workspace identity or material scope expansion requires a new Operation and a new explicit approval. Rejection, cancellation, expiry, stale revision, unknown outcome or identity mismatch fails closed.
7. Existing code that already satisfies these fixed requirements is reused; no speculative refactor or unrelated hardening is included.

## Completion rule

CU-F code implementation is complete when all applicable code items in this fixed scope are implemented and committed. Test/validation status must be reported separately and honestly; no PASS may be inferred when checks are not run. CU-F remains one Batch and must not be split or silently expanded. Any scope change requires a separate explicit project-owner decision.


## 2026-12-02 — CU-F read-only Workspace Tools (SOURCE + REGRESSION; VALIDATION NOT RUN)

Implemented the first bounded CU-F source slice: `inspect_workspace` and `read_workspace_file` are registered and dispatched only through trusted Local Agent handlers. Session admission binds the active Workspace identity outside the Request lock; handlers enforce exact Session/Request identity, deadline/cancellation fences, no-follow path traversal protection and bounded output. The three mutation/proposal/process tools remain unregistered pending the separate Workspace Operation approval/execution boundary. CU-F remains IMPLEMENTATION IN PROGRESS.

Implementation: `backend/agent/computer_use/workspace_tool_handlers.py`, `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/task_runner.py`, `backend/core/agent_container.py`.
Regression source: `backend/tests/test_computer_use_workspace_tool_handlers.py`; provider-tool Registry expectation updated.
Validation NOT RUN by explicit user instruction. No PASS or correctness claim is made.


## 2026-12-02 — CU-F independent Workspace proposal/approval source slice (VALIDATION NOT RUN)

Added the side-effect-free `propose_workspace_changes` Tool, a separate durable Workspace Operation namespace, canonical ActionProtocol normalization, path derivation/containment checks, digest binding to exact Request/Session/Conversation/Provider/Model/Workspace/policy scope, and a distinct authenticated Desktop approval/rejection endpoint. Pending/approved Workspace proposals are cancelled with their owning terminal Request. This does not activate Workspace mutation or test execution; `execute_workspace_action` and `run_workspace_tests` remain unavailable until the trusted execution/ProcessManager boundary is implemented.

Validation NOT RUN by explicit instruction; no PASS is claimed. CU-F remains IMPLEMENTATION IN PROGRESS.

## 2026-12-02 — CU-F durable Workspace Operation claim source (IMPLEMENTATION IN PROGRESS)

The separate Workspace Operation ledger now includes exact-digest single-consumption claim and terminal-result transitions, plus recovery of abandoned executing claims to `outcome_unknown` without replay. The claim rechecks Request/Session/Conversation/Workspace/policy binding. Regression source is committed.

This is not the execution Tool. Process-local locking is not yet accepted as cross-process/multi-worker exclusion; startup recovery is not wired; ActionExecutor and ProcessManager dispatch remain unconnected. `execute_workspace_action` and `run_workspace_tests` remain unavailable. Validation NOT RUN.

## 2026-12-02 — CU-F cross-process ledger lock acquisition correction (SOURCE + REGRESSION; VALIDATION NOT RUN)

The Workspace Operation store's cross-process lock context manager previously re-entered itself recursively before acquiring the thread/OS lock. It now acquires the existing per-instance `RLock` before opening the persistent lock file, allowing the POSIX `flock` / Windows byte-range lock path to execute. A focused regression source asserts that a transaction creates a regular, non-symlink lock file.

Source commit: `588aea42ea11261abaf0dedf62c5fd450d54439c`; regression commit: `a4382319e0e5902bda4919e162fd480a3bf3ff76`.

This is a source correction only; tests were NOT RUN. It does not provide a worker lease or safe startup recovery. ActionExecutor/ProcessManager dispatch and completion of the Desktop approval surface remain separate CU-F requirements. Validation NOT RUN.

## 2026-12-02 — CU-F Worker Lease ownership and startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

Added a non-renewable, opaque per-claim Worker Lease to Workspace Operation execution records. Its expiry is bounded by the approved envelope deadline and a 300-second ceiling. The claim token is returned only to the trusted execution caller; public get/list projections omit it. Terminal result and explicit UNKNOWN transitions require the matching unexpired lease. Startup recovery now runs against the Workspace Operation store and converts only expired leases (plus legacy lease-less executing records) to `outcome_unknown`, without replay. Added regression source for active-lease preservation, expired-lease recovery, stale-owner rejection, token projection privacy and lifespan ordering.

Implementation: `backend/agent/computer_use/workspace_operation_store.py`, `backend/main.py`.
Regression source: `backend/tests/test_computer_use_workspace_operation_store.py`, `backend/tests/test_main_lifespan_recovery.py`, `backend/tests/test_main_lifespan.py`.

Execution remains disabled: ActionExecutor/ProcessManager dispatch and Desktop approval surface integration are not complete. The future execution caller MUST enforce the same envelope deadline; this fixed lease is not a substitute for process cancellation. Tests, lint, compile and runtime validation were NOT RUN by explicit instruction. No PASS is claimed.Workspace Operation ledger transactions now serialize across processes using a persistent OS lock file (POSIX flock / Windows byte-range lock), in addition to the thread lock. Regression source covers two processes racing for one approved claim.

Execution remains disabled. This lock does not represent a worker lease, and unconditional startup recovery is unsafe while another process may be actively executing; lease/ownership-aware recovery remains pending. ActionExecutor/ProcessManager dispatch and the Desktop approval surface remain outstanding. Validation NOT RUN.

## 2026-12-02 — CU-F approved Workspace Action dispatch source slice (SOURCE + REGRESSION SOURCE; VALIDATION NOT RUN)

Registered execute_workspace_action with a closed identity-only schema (operation_id, operation_digest). The trusted Local Agent reloads the immutable approved Operation, verifies its digest and Request/Session/Conversation/Provider/Model/Workspace/policy bindings, validates the complete Action set before claim, consumes the approval under the Request cancellation lock, and dispatches only through the existing ActionExecutor outside that lock. The execution Worker Lease bounds the batch; freshness and Workspace identity are rechecked around Actions. Ambiguous outcomes are fenced as outcome_unknown and never replayed.

Implementation: backend/agent/computer_use/workspace_tool_handlers.py, backend/agent/computer_use/provider_tool_definitions.py, backend/core/agent_container.py.
Regression source: backend/tests/test_computer_use_provider_tool_definitions.py.
Validation NOT RUN by explicit instruction. run_workspace_tests and Desktop approval UI integration remain outstanding; CU-F remains IMPLEMENTATION IN PROGRESS.

## 2026-12-02 — CU-F fixed-profile Workspace test execution source slice (SOURCE + REGRESSION; VALIDATION NOT RUN)

Registered run_workspace_tests as a two-phase Tool: proposal-only first call creates a separate immutable workspace_tests Operation bound to one canonical Python test-file target, its SHA-256, timeout/deadline and full Request/Session/Conversation/Provider/Model/Workspace/policy scope. Execution requires a separate explicit approval and exact Operation ID/digest. The Backend chooses the trusted interpreter and fixed pytest argv; no Provider executable, shell or arbitrary command is accepted. Dispatch uses the existing ProcessManager with Request cancellation, hard Worker Lease deadline and bounded output. Target digest is rechecked immediately before process admission. Timeout/cancellation/ambiguous dispatch becomes non-retryable UNKNOWN; known non-zero exit becomes failed. Startup recovery never replays.

The Worker Lease now ends no later than the approved Operation's persisted expiry, preventing late approval from creating a fresh full execution window. Task cancellation latches ProcessManager cancellation even when a child has not yet registered, closing cancel-before-spawn for this path.

Implementation: backend/agent/computer_use/workspace_operation_store.py, backend/agent/computer_use/workspace_tool_handlers.py, backend/agent/computer_use/provider_tool_definitions.py, backend/agent/computer_use/trusted_tool_consumer.py, backend/core/agent_container.py, backend/api/task.py.
Regression source: backend/tests/test_computer_use_workspace_operation_store.py, backend/tests/test_computer_use_workspace_tool_handlers.py, backend/tests/test_computer_use_provider_tool_definitions.py.
Validation NOT RUN by explicit instruction. The Desktop Workspace approval surface remains incomplete; CU-F remains IMPLEMENTATION IN PROGRESS.



## 2026-12-02 — CU-F UTC regression follow-up

Latest local user-reported validation failed before assertions: 4 NameErrors in the 16-test Workspace handler module and 3 NameErrors in the 21-test ProcessManager module, caused by inconsistent `UTC`/ `timezone.utc` references after lint cleanup. Corrective source commits are `2c8ca9bdeae397e30459b9c92f868cf566447c4d`, `b3fb8b3375c7cf2eb7f43b519bb775b416e9d603`, and `a2ee15e48f1448870d88b9cf1e4258b54acc9920`. Post-fix local tests and targeted Ruff are pending; CU-F remains in progress and production mutation execution remains gated.


## 2026-12-02 — CU-F focused unittest PASS; final import-order lint cleanup pending recheck

Developer-local evidence on the UTC-corrected `main` revision: `test_computer_use_workspace_tool_handlers.py` passed 16/16 and `test_process_manager.py` passed 21/21 (37/37 total). The targeted Ruff command over the seven CU-F files then reported exactly three fixable `I001` import-order findings: WorkspaceToolHandlers, ProcessManager and its Workspace handler test module. No runtime or behavioral test failures were reported in this run.

Applied import-order-only corrections directly on `main` (no behavior changes): `f6b4f9b00a54bf822b36d7ba3969a5661065bb7f` (Workspace handler), `76ae66067ad204599c95ba5281fd5d4715175df1` (ProcessManager), and `88c3ea68f335f8bbb689a024a396d1d52283a487` (Workspace handler tests). The 37/37 test result is developer-reported evidence on the immediately preceding UTC-corrected revision; tests have not been rerun after these import-only edits. Targeted Ruff recheck is pending, so lint is not yet marked PASS. CU-F remains in progress and production Workspace mutation execution remains gated.


Import-order follow-up: final inspection of Ruff's suggested grouping showed the test's `agent.filesystem` import belongs after `agent.core.request_state`; this ordering was corrected in `ff04da3fa057a6a48a49e3fc22e8835710bbaaee`. Ruff has not yet been rerun on the final tree.


## 2026-12-02 — CU-F Desktop Workspace Operation response binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Closed a Desktop trust-boundary gap in the independent Workspace approval ledger. WorkspaceOperationService.list previously accepted any map-shaped Operation item without verifying that its immutable Conversation binding matched the Conversation requested by the UI. The service now validates canonical Operation/Approval IDs, Request ID, SHA-256 digest, known lifecycle status, top-level Conversation identity and nested immutable envelope identity before returning records. Decision responses use the same validation and additionally require exact Operation, Request, Conversation, Approval, digest and decision matches. The known terminal cancelled status is explicitly accepted; unknown statuses fail closed.

Regression source: desktop/test/workspace_operation_service_test.dart now covers normal listing, cross-Conversation rejection, nested-envelope mismatch, unknown-status rejection, cancellation status compatibility, exact decision binding and digest/Approval ID mismatch.

Source commits: 173af08ce2f5c2134d897ab62f751bb7f19c6e8f, 67c8e46e873ec9feb86f72ed04f15d5e7c805273. Regression commits: c2ba70062d6b0b3d41f97879313b3aec6733be6d, bbba7da13fadfa536c8809e36436ab2661390668.

Local Dart formatting, Flutter tests and analyzer are pending developer execution. CU-F remains in progress; Workspace production execution remains gated pending the independent syscall/deadline acceptance work.

Follow-up to the Desktop binding batch: the nested immutable envelope Request ID is now checked against the top-level Request ID as well as Operation and Conversation identity. Regression coverage rejects a nested Request mismatch. Commits: 9727a57da3f55d2f8d84f54d21dba20822b1d823 and 8954e66a5ff5b1ed83a0fa31f1849268387e993d. Local validation remains pending.

## 2026-12-02 — CU-F Desktop response binding local validation update

Developer-reported local validation: `flutter test test/workspace_operation_service_test.dart` passed 9/9; targeted `flutter analyze` on the WorkspaceOperationService and its test reported no issues. The Dart format check was not included in the supplied terminal output and remains pending. Dependency resolution noted 22 available package updates incompatible with current constraints; dependencies were not changed. This closes focused runtime regression and analyzer checks for the Desktop response-binding batch only. CU-F remains in progress; production Workspace execution gates are unchanged.

## 2026-12-03 — XPC diagnostic launch context corrected (SOURCE COMMITTED; VALIDATION PENDING)

The first diagnostic command incorrectly launched `OfflineRuntimeClient` directly from Terminal. Because the helper requires sandbox inheritance, macOS rejected its launch with `invalid sandbox profile data` before XPC. A new exact opt-in argument, `--offline-runtime-capabilities`, runs the same read-only capability probe inside the sandboxed Runner app process. This avoids changing or weakening helper entitlements and does not enable execution. An XCTest covers argument matching.

Next acceptance: one Debug build/test, then run `"$APP/Contents/MacOS/desktop" --offline-runtime-capabilities` and capture JSON or the fixed error/exit code. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`.

### CU-F Workspace Operation recovery formatting evidence — 2026-12-03

Developer-reported local `ruff format` completed for `workspace_operation_store.py` and its focused test module; the subsequent `ruff format --check` reported `2 files already formatted`. This result applies to the developer's local working tree. The formatter-produced contents have not yet been committed to `main`; repository formatting synchronization and post-format unittest/Ruff/compile validation remain pending. No production execution gate is changed.

## 2026-12-03 — CU-F canonical Workspace Action preview and packaged test-runtime fence (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Repository review found that the Workspace approval card read `action_type`, while the immutable Workspace Operation envelope produced by `WorkspaceOperationStore` stores each canonical Action under `name`. The Desktop card now renders the canonical field (retaining a legacy fallback), and its widget regression fixture now uses the real `name` shape.

The same review found that packaged Backend execution is PyInstaller-frozen: `sys.executable` is the Backend bootloader, not a Python interpreter. The fixed pytest Tool must not pass `-m pytest` to that bootloader. The Backend now omits `run_workspace_tests` from the advertised schema and trusted handler map in frozen mode unless a trusted absolute interpreter is explicitly injected. Source-checkout behavior remains unchanged. This is a fail-closed safety fence, not packaged pytest support; a dedicated packaged test runtime remains an implementation requirement before the Tool can be offered there.

Commits: `7feeab48cb0b437e522db01c71c54e7b71111341`, `f389b945ebb4874b9110eee3934d7bad1e1d37f1`, `f001df3ad4071c194cf6eb96a270a0e9fd0d96f7`, `408b1b21a0dd5fdcef37e707800edd2d636c010a`, `046a27b9479025f0c5b887114dab7da448f25259`, `bcf4b04e3caeb88c96962371ebc514b786603ab7`, `60ad0b0dcb386fdfc26bfb6aa67470c60242c200`.

Local Ruff, focused Backend unittest and Desktop Flutter widget/service validation are pending developer execution. CU-F remains in progress; Workspace mutation execution remains gated.


## 2026-12-03 — CU-F focused provider/runtime guard validation and lint follow-up

The developer ran the focused provider schema, Workspace handler and composition unittest selection: **51 tests passed in 0.337s**. The same run's Ruff check found four static findings: a legacy `typing.Mapping` import, two invalid-input exception types, and import ordering in `core/agent_container.py`. These have been corrected on `main` in commits `95e660886e1ea2e19e03a2e74407756cd07da84f`, `7710930370f9ae67defcff128bd4999f5dea2d6f` and `13d90b7fcb806952f7d7cb88836af132e4268fd0; final single-name import wrapping and duplicate-module merge: `679f5dd050ab77478098eba9a1652dca4bcfced3``. The 51-test result predates these lint-only corrections; post-fix Ruff and unittest reruns are pending. CU-F remains in progress and Workspace mutation/test execution remains gated.


## 2026-12-03 — CU-F final composition import-order follow-up

A subsequent developer rerun again passed the 51 focused unittests (0.344s) and reduced Ruff output to a single `I001` in the composition root. The remaining three imported-name orderings and class-separating blank line were corrected in `16fabe0ccb28ac20589f9ad7637b8f2ad20bd416`. Post-correction validation remains pending; CU-F remains in progress and Workspace execution gates remain closed.


## 2026-12-04 — CU-I.2 focused validation checkpoint

Developer-reported post-correction local Backend checks are PASS for the defined seven-module scope: Ruff reports **All checks passed!**; pytest reports **85 passed, 11 subtests passed, 1 non-failing AnyIO deprecation warning in 0.71s**; and repository Backend compileall completes without diagnostics. This closes the focused CU-I.2 local regression/static/compile checkpoint only. CU-I remains **PARTIALLY IMPLEMENTED**: live remote Provider execution, integrated all-four protocol acceptance, structured-output routing, mediator orchestration, primary continuation, Desktop disclosure and full end-to-end acceptance remain open. Structured-output and mediator routes remain disabled.
## 2026-12-04 — ADR-080 CU-I.3 structured-output source wiring

Disposition: SOURCE-WIRED; LOCAL VALIDATION PENDING. CU-I.3 now binds explicit computer_use_tool_mode to the trusted Provider capability profile and Session lease, permits structured output only for OpenAI Chat Completions, projects the closed versioned schema through ProviderToolTransportRequest, and sends response_format through DynamicHTTPProvider without native tools. AgentContainer chooses the matching structured decoder, which is bound to the negotiated Tool subset and reuses the existing provenance ingress/Request-bound admission. Native remains default; no automatic fallback or new execution boundary exists.

The prior note that CU-I.3 route selection and transport wiring were pending is superseded by this source update. Focused local pytest, Ruff and compileall for the new slice remain pending; do not mark CU-I.3 PASS. CU-I.4 mediator and subsequent continuation/Desktop milestones remain open.

## 2026-12-04 — CU-I.3 correction checkpoint (LOCAL REVALIDATION PENDING)

Developer-local focused run reported 119 passed, 2 failed, 42 subtests passed; Ruff reported 18 findings; compileall completed without diagnostics. Both pytest failures were caused by incomplete structured-output transport fixtures that omitted the required non-empty `intent.anyOf` schema branch. The fixtures and the intended explicit Provider-mode mismatch regression are corrected. Reported Ruff findings are corrected in the affected source/tests. Latest corrected source/test HEAD before this documentation update: `c5c578adcb5628cc6272463b463bd1902965baf6`. The same focused pytest, Ruff and compileall commands must be rerun locally on current main. CU-I.3 remains source-corrected, local revalidation pending; no PASS or live Provider acceptance is claimed.

## 2026-12-04 — CU-I.3 local validation update and final import-order correction (RERUN PENDING)

Developer-reported macOS/Python 3.14 focused pytest on the corrected transport fixtures: **121 passed, 1 non-failing AnyIO deprecation warning, 42 subtests passed (0.91s)**. Developer-reported `python -m compileall -q .` completed without diagnostics. Ruff then reported exactly three remaining `I001` import-order findings in `provider_tool_adapter.py`, `provider_tool_capabilities.py`, and `provider_tool_response_adapter.py`. The three standard-library import blocks have now been reordered on `main`.

The pytest and compileall evidence applies to the source state before this final import-only change. The targeted Ruff command, focused pytest command and compileall should be rerun on the latest `main` HEAD before recording the final CU-I.3 focused validation gate as PASS. The AnyIO warning is non-failing and originates in the installed AnyIO pytest plugin. Live remote Provider/macOS acceptance and full ADR-080/CU-H acceptance remain open.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile source implementation (LOCAL VALIDATION PENDING)

CU-I.4 now has a dedicated trusted mediator configuration resolver and immutable identity profile. Explicit opt-in is stored in the primary Provider's `computer_use_mediator` configuration; disabled/absent configuration remains off. Enabled selection binds a distinct API/Ollama Provider, exact model, reviewed text protocol, non-secret Provider fingerprint and explicit configuration revision. Configured credentials are checked through the injected credential resolver without retaining secret values. Same-Provider selection, disabled/missing Provider, unsupported protocol/runtime, model drift, cancelled/stale primary Session and credential lookup failure reject the selection.

Scope remains CU-I.4 only. No mediator dispatch/orchestration, prompt projection, Tool admission, continuation, fallback or Desktop controls are implemented. Developer-local validation pending.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile focused validation PASS (DEVELOPER-REPORTED)

The developer reports the focused CU-I.4/Provider regression selection passed: **132 pytest tests and 48 subtests**, with one non-failing AnyIO `PytestRemovedIn10Warning`; targeted Ruff reports **All checks passed!**; and `python -m compileall -q .` from `backend/` completed without diagnostics. This supersedes the earlier CU-I.4 local-validation-pending note above for this focused profile/configuration slice. The warning is from the installed AnyIO pytest plugin's deprecated `CallSpec2` alias.

CU-I.4's trusted optional mediator configuration and identity-profile resolver is locally validated within this focused scope. Mediator dispatch/orchestration, prompt projection, intent construction, admission, primary continuation, fallback, Desktop disclosure, live Provider compatibility and full ADR-080/CU-H acceptance remain open. No mediator execution or approval authority is enabled.

## 2026-12-04 — CU-I.5 source implementation checkpoint (LOCAL VALIDATION PENDING)

CU-I.5 source now includes a constrained mediator orchestration service, protocol-specific bounded DynamicHTTPProvider transport for the four reviewed mediator protocols, Task/Tool projection, strict one-intent parsing, backend-generated call identity and mediator provenance, durable one-shot attempt claim, and Request-bound admission through the existing consumer path. AgentContainer selects the mediator only when trusted primary Tool negotiation returns an empty Tool set and an explicit mediator profile resolves. Local focused pytest/Ruff/compileall validation is pending; no PASS or live Provider acceptance is claimed. CU-I.6 primary continuation and CU-I.7 Desktop disclosure remain open.


## 2026-12-04 — ADR-080 CU-I.6 primary Tool Result continuation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The existing read-only observation result path now persists a Session-fenced at-most-once continuation claim bound to the exact Request, Session, Provider interaction, Tool Call, canonical Tool Result digest and primary Provider/Model/fingerprint. RequestWorker validates the selected Provider ID and immutable Request identity before the claim and rechecks the same Provider/Model/fingerprint before preparing the next turn. The result continues through the existing RequestWorker/ExecutionEngine/ProviderBridge path; no Task re-intake, mediator continuation, Operation replay or authority change is introduced. Regression source is committed. Developer-local pytest, Ruff and compileall are pending; CU-I.6 is not a validation PASS. CU-I.7 Desktop disclosure and full ADR-080/CU-H acceptance remain open.


## 2026-12-04 — ADR-080 CU-I.7 Desktop controls source checkpoint (LOCAL VALIDATION PENDING)

Desktop now includes Settings → Computer Use Tool Calling with exact primary Provider selection, explicit default-off mediator opt-in, and exact separate mediator Provider/Model selection. A closed Desktop eligibility policy mirrors the Backend's reviewed protocol, text-capability and unambiguous-model constraints. The saved configuration uses the existing primary Provider `computer_use_mediator` object and includes a fresh configuration revision. Generic fixed error messages avoid exposing prompts, credentials or Tool arguments.

The screen explains route precedence but does not label the configured route as the active route. Current Backend provenance is not exposed to Desktop through a Request-bound route-diagnostics contract; active Native/Structured Output/Mediator status and per-interaction unavailable reasons remain open. Flutter format/tests/analyzer are pending. CU-I.7 is PARTIAL, not PASS; CU-I.8 integrated/live acceptance remains open. The earlier CU-I.6 validation-pending note is superseded: focused local pytest/Ruff/compileall PASS is recorded in the Validation Log and canonical project context.


## 2026-12-05 — CU-I.7 first local Flutter feedback and correction

The developer's first focused Flutter run failed in the Widget test because the mediator SwitchListTile had no Material surface inside its decorated panel; the opt-in key was consequently absent after the build exception. Analyzer also reported two info-level deprecations for dropdown `value`. The switch is now wrapped in transparent Material and both dropdowns use `initialValue`; the Widget fixture checks the provider-list request. Fixes are on main in `46a1a5b5069e6440aa409d2eb95a349713a128dc` and `767d4133cf533326ed3fe3bd34aec84f3baa4a39`. Post-fix format/test/analyzer evidence remains pending; CU-I.7 is not PASS.


## 2026-12-05 — CU-I.7 Backend focused validation checkpoint

Developer-local Backend evidence is now complete for the focused route-diagnostics slice: pytest **53 passed, 8 subtests passed** (one non-failing third-party warning), targeted Ruff **All checks passed!** after the comment-only RUF100 correction, and targeted compileall completed without diagnostics. Pytest/compileall preceded that comment-only correction; Ruff was rerun afterward. This is focused Backend validation only. Desktop Task Execution Viewer tests/formatter/analyzer, integrated/live routing, and full ADR-080/CU-H acceptance remain open. Detailed commands and scope are in `docs/history/VALIDATION_LOG.md`.


### Computer Use Provider ID contract correction — 2026-12-06

The Debug Desktop capability-negotiation blocker was identified as a Provider ID length mismatch (trusted profile max 64 vs Provider API max 100). The trusted profile now accepts canonical Provider IDs up to 100 while keeping adapter IDs capped at 64; regression tests cover the long configured GGUF IDs and boundaries. No persisted IDs or runtime bindings were rewritten. Commits: `d433cebd51373febbd9401ac58d2ca6dbf854002`, `69a5738cb78ac41a5462ecf21b6c06c7697f8800`. Local validation and live Debug Desktop retest remain required; phase is not closed.

## Desktop layout follow-up (2026-12-08)

- [x] Apply a scroll-safe layout correction to the Settings Hub after a reported 60 px bottom `RenderFlex` overflow.
- [ ] Obtain local Dart formatting, targeted Flutter analysis, and relevant widget-test evidence.


## 2026-12-08 — Computer Use trusted-handler rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted Tool consumer now preserves a bounded allowlist of non-sensitive error codes emitted by the read-only `observe_application` handler. Arbitrary exception text, runtime details and unknown codes remain hidden behind the existing generic fail-closed rejection. Tool admission, authorization, session fencing, handler dispatch and execution permissions are unchanged. Regression coverage verifies allowlisted-code preservation and rejection of arbitrary text.

Source commits: `87c6bf111040956ea98eb0462130a65cecb2718c`, `b793a62c5da392b79d2bfa23c71392403e65852a`. Test commit: `e9cc2434c96f01e937e6855ec634df430855af31`. Local unittest, Ruff and compileall have not been run; no PASS is claimed. Live Debug Desktop retest remains pending.


## 2026-12-08 — Computer Use lint corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Resolved Ruff import-order/import-source findings in the trusted Computer Use handler and consumer. ISO-8601 UTC `Z` deadlines retain explicit suffix normalization without broad string replacement. The broad consumer exception boundary remains intentionally fail-closed for unexpected handler failures and is explicitly documented for Ruff; no exception text is exposed. Local pytest, Ruff and compileall have not yet been rerun after these corrections.

## 2026-12-08 — Localized application launch resolution (SOURCE COMMITTED; VALIDATION PENDING)

The legacy Semantic Layer now resolves exact known localized app names to canonical bundle IDs through the shared application-intent resolver. The macOS adapter launches known apps with `open -b` and verifies the resulting process by bundle identifier; unknown app names retain the existing name-based path. Focused regression tests are committed. Local pytest/Ruff/compileall and live macOS Debug Desktop validation remain required; this does not close Computer Use end-to-end acceptance.


## 2026-12-08 — Installed application catalog lint follow-up (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Backend unittest run passed **123 tests** and compileall completed without diagnostics. The same run reported 25 Ruff findings across application intent, macOS adapter, local refresh API and focused tests. The findings were reviewed individually rather than applying unsafe autofixes: imports were normalized; the external-observer/background-refresh broad catches remain fail-closed and now carry scoped BLE001 suppressions; ISO timestamps retain explicit terminal-Z UTC handling through a dedicated parser; UTC timestamps use the Python 3.11+ datetime.UTC constant; invalid helper output now raises TypeError; deliberately explicit intent/action guards retain their structure; and nested test contexts were combined.

Correction commits: 50a31e76861aa6c1f15b9d285bf1d7e8a877ec96, c06afe727309fdd2f6ef4b833d04863f5f1f3112, 1aca8a6e870b008377f9d3c7a1319666c7e67b55, 987bc710d6384153170164372c9b1d8dba3df9df, 947cadbc23b46e1c2b8f5e983dc74af01e3fc929, 6fc641714011ca076a3b26f5a49bd9cf838bca76, 432fd1bb1389fc9d2999c0ae19f3ba4884be8cfa, b12708a153d98e093618271a194c7194c9258563.

The 123-test and compileall evidence predates these lint corrections. Post-correction Ruff, unittest and compileall reruns are required; no post-correction PASS is claimed.


## 2026-12-08 — Installed application catalog Ruff follow-up (LOCAL REVALIDATION PENDING)

The developer reran the focused Backend checks after the previous lint cleanup. The 123-test unittest suite passed and compileall completed without diagnostics. Ruff then reported three remaining findings: one import-order issue in application_intent.py and two stale datetime.now(timezone.utc) references in macos_adapter.py after the UTC import had been normalized. Both source findings were corrected in commits f05ce95db8e9f5e73301b1480a56983f91ab0804 and 16ca31f117e61b1593b0f3a60a67e3a85edd0894. The 123-test and compileall results predate these two final edits; rerun Ruff, the focused unittest suite and compileall before recording a final PASS. No post-edit validation is claimed.


## 2026-12-09 — Final application intent import-order correction

The developer reran the focused Backend checks after the previous source update: Ruff reported one remaining I001 import-order finding in application_intent.py; the focused unittest suite passed **123 tests**, and compileall completed without diagnostics. The import block was corrected in commit 4e08907443cfd12e16ab10d1fa3af704f9059449. The 123-test and compileall evidence predates this final import-only edit. A final Ruff rerun is still required; no post-edit lint PASS is claimed.


## 2026-12-13 — Batch F schema-v2 ComfyUI Host launch transport (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The immutable Backend ComfyUI LaunchPlan now serializes into a bounded schema-v2 request for the native XPC Host. The Swift request DTO validates the exact fixed CLI argument vector, absolute runtime/data paths, loopback endpoint/port, Runtime/node/filesystem fingerprints, execution mode, package IDs and optional generated model-path config. The XPC service still returns the fail-closed unavailable response after decode; no Process is spawned and no Host capability is advertised. Next: developer-local Python/Ruff/compile checks and macOS Xcode validation, then implement the actual Trusted Local process lifecycle behind this validated request contract.

## 2026-12-13 — Batch F schema-v2 Swift test fixture compile correction (LOCAL VALIDATION PENDING)

RunnerTests now constructs the complete ComfyUIHostLaunchRequest schema-v2 DTO and includes a negative port/endpoint mismatch assertion. Python transport validation was reported passing (174 tests, Ruff, compileall and diff-check); Xcode Swift compilation failed on the stale schema-v1 initializer before this correction. Re-run the macOS test action before accepting the native wire-contract increment.


## 2026-12-13 — Batch F native XPC contract validation PASS (DEVELOPER-REPORTED)

The developer reports **TEST SUCCEEDED** for the macOS ComfyUIIsolationTests action. All listed RunnerTests and ComfyUIIsolationEvidenceTests passed, including schema-v2 launch-plan binding and the fail-closed isolation-evidence regressions. This closes the Swift transport-contract test gate only. The ComfyUI Host still rejects launch; actual Trusted Local process lifecycle, readiness/cancellation/reaping, image/video inference and production Driver readiness remain pending.


## 2026-12-13 — Batch F capability posture schema v2 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Native XPC capability reporting now distinguishes strict sandboxed launch from Trusted Local execution. The current service advertises neither capability; process lifecycle implementation and local Xcode validation remain pending.

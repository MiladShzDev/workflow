## 2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary (TARGETED BACKEND CHECKS PASS)

- Developer-reported local run from `backend/` after fast-forward pull to `175a2c286bbbc2a4e2ffec6ea051cf82a957faa2` (active macOS `.venv`).
- **PASS:** `python -m unittest tests.test_native_inference_api tests.test_ollama_inference tests.test_computer_use_text_contract tests.test_computer_use_contract -v` — 65 tests ran; all passed (`Ran 65 tests in 1.065s`, `OK`). This includes Local Ollama text-only API rejection tests, Ollama adapter tests, GGUF/runtime API regressions, and Computer Use text-boundary/policy tests.
- **PASS:** `python -m compileall agent api tests` — completed and listed all package/test directories without reported compilation errors.
- **PASS:** `git diff --check` — completed with no reported whitespace-error output.
- Evidence provenance: exact terminal output supplied by the developer in the project conversation on 2026-11-04; not independently re-executed in the documentation environment.
- Scope: targeted Backend checks only. Formatter, full Backend discovery, Flutter tests/analyzer, macOS build/TCC, live Ollama integration and end-to-end Computer Use acceptance are not covered. This is not full ADR-073 completion.
- Batch 2 source-slice status: **PASS for the listed targeted checks**. Keep `enabled=False` and `execution_enabled=False` until remaining migration and operational acceptance gates pass.

## 2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary (NOT VALIDATED)
- Commits on `main`: `b311e51c122c09b694270a909dcfb150a3959473` and `48f75c0057410b29c2d528356dcb4898c2a06381`.

- Source changes: `backend/api/native_inference.py`, `backend/agent/inference/ollama_inference.py`, `backend/tests/test_native_inference_api.py`, `backend/tests/test_ollama_inference.py`.
- API now rejects legacy `computer_use_disclosures` and media-shaped fields before request registration; Ollama adapter accepts only text prompt/model and no longer emits Base64 image content.
- Regression source verifies legacy disclosure/media request rejection and preserves text-only untrusted Computer Use response behavior.
- **Commands NOT RUN:** `python -m unittest tests.test_native_inference_api tests.test_ollama_inference tests.test_computer_use_text_contract tests.test_computer_use_contract -v`; `python -m compileall agent api tests`; formatter; `git diff --check`.
- Reason: no local developer checkout/runtime is available in this environment. GitHub source writes are not local test evidence. Treat Batch 2 as SOURCE UPDATED / LOCAL VALIDATION PENDING until the developer runs these commands and returns actual output.
- Scope limitation: this removes the Local Ollama model image-delivery path only. Capture/disclosure APIs, image payload staging, other Provider integration, screenshot capture and text Accessibility/OCR remain un-migrated. Keep `enabled=False` and `execution_enabled=False`.

## 2026-11-04 — ADR-073 Batch 1 text-boundary source scaffold validated (TARGETED BACKEND CHECKS PASS)

- Developer-reported local run from `backend/` (macOS, active `.venv`), against source including fixes through `556e15885498344c025086105f772e8b5b1b5de5`.
- **PASS:** `python -m unittest tests.test_computer_use_text_contract tests.test_computer_use_contract -v` — 24 tests ran; all 24 passed (`Ran 24 tests in 0.001s`, `OK`).
- **PASS:** `python -m compileall agent tests` — completed; all listed packages compiled without reported errors.
- **PASS:** `git diff --check` — completed with no reported whitespace errors.
- Evidence source: test/command output supplied by the developer in the project conversation on 2026-11-04. These are targeted checks only; no full backend suite, formatter, API integration, Flutter tests, macOS Accessibility/OCR acceptance or end-to-end Computer Use run is claimed.
- Batch 1 source-slice status: **PASS for the listed targeted checks**. This does not mean ADR-073 runtime migration is complete. No Accessibility/OCR adapter or `OBSERVE_UI_TEXT` execution action exists; inference API/wire schema, payload-store/MIME transport migration, API/UI allowlist alignment and removal of legacy screenshot/image/Ollama paths remain outstanding.
- Keep `enabled=False` and `execution_enabled=False` until the remaining migration and acceptance criteria are implemented and validated.
- Source fix commits: `5294630ab271e2c7a309954e49f2440d4b7e85e8` and `556e15885498344c025086105f772e8b5b1b5de5`.

## 2026-11-04 — ADR-073 Batch 1 source scaffold (NOT VALIDATED)

- Source commit on `main`: `943f12c0214432307bae1bc462893630a75e42a4`.
- Added: `backend/agent/computer_use/text_contract.py`, request/result model guards, exports, and focused regression test source.
- **Commands NOT RUN:** `python -m unittest tests.test_computer_use_text_contract tests.test_computer_use_contract -v`; `python -m compileall agent api tests`; formatter; `git diff --check`.
- Reason: no local repository checkout/developer runtime is available in this environment. GitHub merge state is not test evidence. Do not mark this batch PASS until these commands are run locally and their actual output is recorded.
- No Accessibility/OCR adapter, inference API schema migration, MIME/payload-store migration, Flutter/API allowlist reconciliation, or macOS acceptance was validated. Keep Computer Use disabled.

## 2026-11-03 — Debug macOS Computer Use TCC manifest prepared (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source inspection confirmed `MacOSPointerKeyboardAdapter` sends Apple Events to System Events through `osascript`, while selected-window capture invokes `screencapture`.
- The Debug/Profile app sandbox did not declare an Apple Events temporary exception for System Events, and the shared `Info.plist` did not contain `NSAppleEventsUsageDescription`. Added the narrowly scoped Debug/Profile exception for `com.apple.systemevents` and the user-facing usage description.
- Added `desktop/test/macos_permission_manifest_test.dart` to guard the Debug permission declaration and `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md` with build, signed-entitlement inspection, TCC and live Ollama steps.
- Commits: `d78da28329de80514052d102a7cdf9882985cd77` (Info.plist), `753e58c2999f2faab0885622060d380d499ef508` (DebugProfile entitlement), `fe293ba3d7cdc0c1e4a730af7e5083847f43e4f7` (manifest regression test), `ffa77197a12d003eb83de7c28b0e63f6de6cbf1d` (acceptance runbook).
- **NOT RUN:** Dart formatter, focused/full Flutter tests, analyzer, macOS Debug build, signed-entitlement inspection, Screen Recording/Automation/Accessibility TCC flow, and live Ollama image inference. No PASS is claimed.
- Scope boundary: `Release.entitlements` is intentionally unchanged. The System Events temporary exception is Debug/Profile-only pending the distribution decision and Release/App Store entitlement review. Computer Use feature gates remain disabled.

## 2026-11-03 — Backend compileall and diff checks passed (USER-REPORTED PASS)

- Developer-reported local macOS validation from `backend/`:
  - `python -m compileall agent api tests`: completed successfully; Python reported each package/test directory and no compilation error.
  - `git diff --check`: completed with no reported whitespace errors.
- Combined with the preceding developer-reported Backend unittest evidence in this log, the reported local checks now include focused Computer Use tests **27/27 PASS**, full Backend discovery **2,329 tests passed, zero failures/errors, 10 skipped**, compileall PASS, and diff-check PASS.
- Evidence is user-supplied terminal output and was not independently executed in this documentation environment. The supplied excerpt does not include formatter output, a macOS app build/TCC run, live Ollama image inference, or Computer Use end-to-end acceptance. These remain separate gates; Computer Use feature gates must remain disabled until operational acceptance is complete.

## 2026-11-03 — Full Backend unittest suite passed after Computer Use fixture corrections (USER-REPORTED PASS)

- Developer-reported local macOS validation from `backend/`:
  - `python -m unittest tests.test_agent_container_computer_use_composition tests.test_computer_use_approval_api -v`: **27 tests passed, zero failures/errors**.
  - `python -m unittest discover -s tests -v`: **2,329 tests passed, zero failures/errors; 10 skipped** (`OK (skipped=10)`).
- The focused run covers the two regressions reported in the prior full-suite run: lifecycle restart composition now supplies a real temporary `ComputerUseDisclosureStore`, and the cancellation-race fixture retains the registered Provider/model identity in both running and cancelled request states.
- Test-only fixture corrections: commits `05c0354c5d35af38ff22ca0edf9b62cca4053464` and `897ecc1cae15f6e7a0e1fb9ca8169ec2ce2dafb4`. Production validation and cancellation logic were not weakened or bypassed.
- Evidence is user-supplied terminal output and was not independently executed in this documentation environment. This establishes the reported Backend unittest suite result only; it does not establish `compileall`, formatter, `git diff --check`, macOS build/TCC, live Ollama, or Computer Use end-to-end acceptance.

## 2026-11-03 — Flutter analyzer and full test rerun (USER-REPORTED PASS)

- Developer-reported local macOS `flutter test` from `desktop/`: **454 tests passed, zero failures** (`00:09 +454: All tests passed!`).
- Developer-reported local macOS `flutter analyze`: **15 info-level lints, zero warnings, zero errors**. Remaining lints: interpolation in `main.dart`; `prefer_final_fields` for `_generating`; four `unnecessary_string_escapes` in `webview_bridge_service.dart`; and nine interpolation lints in `webview_bridge_service_semantic_extraction_test.dart`.
- This run verifies the current Flutter test suite for the reported checkout. It does not verify Backend tests, formatter, macOS packaging/build, or Computer Use end-to-end behavior.
- Evidence is user-supplied terminal output and was not independently executed in this documentation environment.

## 2026-11-03 — Flutter analyzer cleanup source update (LOCAL VALIDATION PENDING)

- Removed the unused `_runLocalPrompt` GGUF generation path and its write-only response/error state from `NativeInferenceScreen`; retained the model-refresh loading lifecycle and selection behavior.
- Added a `mounted` guard after asynchronous Computer Use session creation and before using the State context to open a dialog. Cleaned the reported string interpolation and flow-control style findings in `main.dart`.
- Source commits: `13d9dad29599b668deeb18e8f4d2125dfe29ced9`, `cd17c98cbcdbd047d12a2b37b6b7bf1218e7e54f`, `ef3459afd2f553796f8036b0ccb2bc29a4fa6f8d`.
- NOT RUN: `flutter analyze`, `dart format`, and Flutter tests after these edits. The previous 454/454 result predates this cleanup and is not evidence for this source revision.

## 2026-11-03 — Flutter TaskService prompt-log privacy regression locally validated (USER-REPORTED PASS)

- The TaskService rejection diagnostic no longer logs Backend-controlled `message` content, because that field may echo the user's private task prompt. Rejection logs retain only the bounded lifecycle `status` metadata.
- Developer-reported local macOS validation from `desktop/`: `flutter test test/services/task_service_test.dart` completed with **all focused tests passing**; the full `flutter test` suite completed with **454 tests passed, zero failures** (`All tests passed!`).
- The focused run exercised the privacy regression; the supplied output shows the rejected request logged only `success=false status=invalid_request`, with no prompt text.
- Evidence is user-supplied terminal output and was not independently executed in this documentation environment. This validates the Flutter test suite only; it does not establish a fresh `flutter analyze`, formatter, macOS build, Backend suite, or Computer Use product acceptance.
- Implementation commit: `34ea14b73fdf257a5c0783d3919bcb06eac9f246`. The privacy fix is validated for the reported test scope.

---

## 2026-11-03 — CU-BD-04 regression fixes (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Updated `test_native_inference_api.py` to assert GGUF request registration includes the authoritative model ID `quantized-model.gguf`.
- Updated Desktop image ingress to the locked `file_picker 12.1.2` API: `FilePicker.pickFile(type: FileType.image)`, `PlatformFile.length()`, and `readAsBytes()`. File size is checked before reading and the returned byte length is checked again.
- Source commits: `ada54b530dff86bda45c6a71aa9bbefc529c399c`, `89ff02874c2b04dd6af65c3a058c26019c2db136`.
- NOT RUN by this agent: focused Backend unittest, `python -m compileall agent api tests`, Flutter tests, `dart format`, `flutter analyze`, and `git diff --check`. No PASS is claimed.
- Run the project’s focused Backend and Flutter validation on the local macOS environment before treating this batch as verified.

---

## 2026-11-03 — CU-BD-04 approved image delivery to selected Local Ollama model (LOCAL VALIDATION PENDING)

- Added a Local Desktop-authenticated Computer Use session-admission route. It registers the exact request, conversation, prompt, Provider ID and model ID before capture; the subsequent Local Ollama request must match that same created request identity.
- Local Ollama generation now accepts up to four disclosure references (opaque disclosure ID + immutable digest). Before generation, Backend verifies every record is approved and matches the exact request/conversation/Provider/model; only PNG/JPEG disclosures are accepted, with a 10 MiB per-image and 20 MiB aggregate bound.
- The trusted disclosure service claims each approved record once, revalidates the stored payload envelope and integrity, and supplies bytes only to the selected Local Ollama adapter. Ollama receives base64 image content through its native images field; ordinary text-only calls retain the original request shape. No payload bytes are returned to Desktop or the API response.
- GGUF and remote/WebView Providers do not yet accept these attachments; unsupported request fields remain rejected. This is not a general multimodal Provider abstraction.
- Added regression source for model-bound registration, exact approved release, wrong/pending disclosure rejection, Ollama image encoding and size limits, and pre-capture session admission. No tests, compile checks, live Ollama calls or macOS TCC checks were run for this batch.
- Source commits: ad6679cfffcd66d2fc8f0047556f4687a0076742, f8199d27aeed53d102f2c0c01faba37e291b99da, 7dbd824751b14d7b4c45bcfd416a7fdd04d8f9bc, 51591a11356fdeb908b60b7724221c04eea4882b, 7e1eba7454a8af4d5c5a823e1b9acb9306a8268a, fb9d4cf1e2de2c32e67a72e6ca99f47f4765a539, e606f358e7ddfc1707227c164c86b807b1eee21f, fc54eb6c002b5db5fd351a334e3b49158664de5d, b0d57395033b1089776fcd53ca612aa0cb36da40.

---

- Source commits on main: ad6679cfffcd66d2fc8f0047556f4687a0076742, f8199d27aeed53d102f2c0c01faba37e291b99da, 7dbd824751b14d7b4c45bcfd416a7fdd04d8f9bc, 51591a11356fdeb908b60b7724221c04eea4882b, 7e1eba7454a8af4d5c5a823e1b9acb9306a8268a, fb9d4cf1e2de2c32e67a72e6ca99f47f4765a539, e606f358e7ddfc1707227c164c86b807b1eee21f, fc54eb6c002b5db5fd351a334e3b49158664de5d, b0d57395033b1089776fcd53ca612aa0cb36da40.
- Focused local validation commands (NOT RUN by this agent):
  ```bash
  cd backend
  python -m unittest tests.test_computer_use_capture_service tests.test_computer_use_disclosure_api tests.test_computer_use_disclosure_store tests.test_computer_use_discovery tests.test_macos_screen_observer tests.test_agent_container_computer_use_composition -v
  python -m unittest tests.test_native_inference_api tests.test_ollama_inference tests.test_computer_use_payload_store tests.test_computer_use_approval_api tests.test_request_state_persistence -v
  python -m compileall agent api tests
  git diff --check
  ```
- Full Backend discovery, Workspace Regression, Flutter tests, live Local Ollama multimodal generation, macOS selected-window capture/Screen Recording & Accessibility permissions, packaged-app/TCC, file import, GGUF attachments and remote Provider attachment delivery remain unvalidated or unimplemented. No PASS is claimed.
- Computer Use feature gates remain disabled. Explicit approval is required before Local Ollama receives any captured image.

---

## 2026-11-03 — CU-BD-04 selected-window capture source (LOCAL VALIDATION PENDING)

- Replaced synthetic macOS window IDs with current CoreGraphics window numbers obtained from a bounded Swift/CoreGraphics enumeration filtered by the selected application process ID. Window titles remain display metadata; capture authority is the numeric window ID.
- Added MacOSScreenObserver.capture_window_png_base64(), which invokes screencapture with the numeric -l window ID, argument-vector execution, bounded timeout/size, PNG signature validation and temporary-file cleanup. The existing full-display observation API remains available and unchanged in intent.
- Added ComputerUseCaptureService to re-discover the selected window immediately before capture, reject stale/foreign window IDs, capture only that window, validate PNG bytes and stage them in the request-scoped payload store as COMPUTER_TO_AGENT for the exact canonical Provider/model destination.
- Added authenticated Local Desktop discovery/capture routes: GET /api/v1/computer-use/capture/applications, GET /capture/windows and POST /capture/window. The capture route returns only opaque payload metadata and explicitly indicates that disclosure approval is required; it never returns image bytes. Request cancellation is rechecked after capture and newly staged bytes are removed if the request became terminal.
- Capture retries are idempotent per request/idempotency key within the process lifetime; key reuse with a different source or destination is rejected. Payload references remain bounded by the payload-store TTL.
- Added focused regression source for current-window binding, stale window rejection, PNG validation, capture idempotency, API metadata-only response, CoreGraphics window IDs and observer argument safety. No tests, compile checks or live macOS TCC checks were run for this batch.
- Scope still open: user-selected file import, Flutter/Desktop capture UI, remote Provider authoritative model registration and selected-Provider attachment delivery. The internal one-time disclosure release service is not yet connected to Provider request construction. Feature gates remain disabled.
- Source commits: 4cae3415fc09d73c6984c00b6305ce2332885087, 50421a52110727318983bc9c0caa556eb836c800, 952a10c8fa109f2e9a21a46f17eaf4db95311c7c, 46b561a5323d05dfcf0070a528b03df9386d0dc9, e1c858d67d5747b865f5e2734d97bda384b3e2c9, 3817c1cde61c1d78d30061c47552c18a640cfa72, f535ece93c43facd5cf8f4ee661df92e07d4e560.

---

- Source commits on main: 4cae3415fc09d73c6984c00b6305ce2332885087, 50421a52110727318983bc9c0caa556eb836c800, 952a10c8fa109f2e9a21a46f17eaf4db95311c7c, 46b561a5323d05dfcf0070a528b03df9386d0dc9, e1c858d67d5747b865f5e2734d97bda384b3e2c9, 3817c1cde61c1d78d30061c47552c18a640cfa72, f535ece93c43facd5cf8f4ee661df92e07d4e560.
- Focused local validation commands (NOT RUN by this agent):
  ```bash
  cd backend
  python -m unittest tests.test_computer_use_capture_service tests.test_computer_use_disclosure_api tests.test_computer_use_disclosure_store tests.test_computer_use_discovery tests.test_macos_screen_observer tests.test_agent_container_computer_use_composition -v
  python -m unittest tests.test_computer_use_payload_store tests.test_computer_use_approval_api tests.test_request_state_persistence tests.test_native_inference_api -v
  python -m compileall agent api tests
  git diff --check
  ```
- Full Backend discovery, Workspace Regression, Flutter tests, real selected-window capture, Screen Recording/Accessibility permission behavior, packaged-app/TCC and Provider attachment delivery remain unvalidated/not implemented. No PASS is claimed.
- Computer Use feature gates remain disabled. Capture is available only through explicit authenticated Local Desktop API calls and still requires a separate disclosure approval before any Provider release.

---

## 2026-11-03 — CU-BD-04 durable disclosure review and one-time release source (LOCAL VALIDATION PENDING)

- Added a dedicated ComputerUseDisclosureStore, separate from Action approval records. Disclosure records bind request, conversation, exact Provider/model, opaque payload reference, source label, MIME type, byte length, SHA-256, sensitivity and expiry into an immutable digest.
- Added authenticated Local Desktop API routes to create a disclosure review record from an already-staged trusted payload and to approve/reject it. The API checks request/conversation ownership, active Computer Use request state, persisted Provider/model identity, ingress direction and exact canonical payload destination. It returns metadata only, never payload bytes.
- Added ComputerUseDisclosureService.release(): it durably claims an approved disclosure before reading payload bytes, revalidates envelope metadata and uses read_for_provider() for exact request/Provider/model and integrity enforcement. Claiming is at-most-once; interrupted releases recover as unknown and are never replayed.
- AgentContainer now owns the disclosure store/service, cancels pending/approved disclosures on request termination, and recovers interrupted releases at Backend startup. The service is rebound to the current payload store after lifecycle restart.
- Added store, service, API and AgentContainer regression source. No tests, compile checks or live macOS capture checks were run for this batch.
- Scope boundary: this batch implements the durable approval/release boundary only. Trusted app/window/file capture and attachment delivery into the selected Provider request are still outstanding; remote Provider model identity is not yet registered. No endpoint exposes released bytes to Desktop, and all Computer Use feature gates remain disabled.
- Source commits: c40b03a461f5893be5f81ed84311e8053715aad6, 0ab4965761ccf60732e23211ce7d415b664786de, 96fea0651eb96f8ed4cc40e995313fd62ad6de64.

---

- Source commits on main: c40b03a461f5893be5f81ed84311e8053715aad6, 0ab4965761ccf60732e23211ce7d415b664786de, 96fea0651eb96f8ed4cc40e995313fd62ad6de64.
- Focused local validation commands (NOT RUN by this agent):
  ```bash
  cd backend
  python -m unittest tests.test_computer_use_disclosure_store tests.test_computer_use_disclosure_api tests.test_agent_container_computer_use_composition -v
  python -m unittest tests.test_computer_use_payload_store tests.test_computer_use_approval_api tests.test_request_state_persistence tests.test_native_inference_api -v
  python -m compileall agent api tests
  git diff --check
  ```
- Full Backend discovery, Workspace Regression, Flutter tests, macOS selected-window/file capture, packaged-app/TCC and Provider attachment delivery remain unvalidated/not implemented. No PASS is claimed.
- Computer Use feature gates remain disabled; no payload bytes are returned by the disclosure review API.

---

## 2026-11-03 — CU-BD-04 Local request destination binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source commit on main: 875a9c12cb4d0979bbcabc69afc81e52c284b484.
- Added computer_use_model_id to the Local Computer Use RequestState record. Ollama records the exact model name; GGUF records the selected managed model filename. Registration remains idempotent only for the same request/provider/prompt/model tuple.
- Proposal intake now requires both provider and model identities to match the persisted request state. A proposal cannot choose a different Provider/model by editing its request body.
- Added/updated Backend regressions in test_request_state_persistence.py, test_native_inference_api.py, and test_computer_use_approval_api.py.
- NOT RUN: focused unittest modules, python -m compileall agent api tests, git diff --check, full Backend discovery, Flutter tests, macOS capture/permission checks, and Workspace regression. No PASS is claimed.
- This closes only Local request-destination binding. Explicit source capture, disclosure approval/release and Provider attachment delivery are still outstanding; remote Provider authoritative model identity is also not yet registered. Feature gates remain disabled.

---

## 2026-11-03 — CU-BD-04 Provider-bound payload read (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Commit: `e733d5a65d2450b0fdfb044f917b6454df59abfc`.
- Added a trusted payload-store read path that requires exact request ownership, `COMPUTER_TO_AGENT` direction, and exact Provider/model destination; payload length and digest are checked before bytes are returned.
- Added tests for success with exact identity, foreign request, wrong Provider, wrong model, and egress-direction denial.
- **Not run by this agent:** local tests, compileall, full Backend suite, Workspace regression, or macOS checks. No PASS is claimed for this commit.
- Developer-local commands:
  ```bash
  cd backend
  python -m unittest tests.test_computer_use_payload_store -v
  python -m compileall agent api tests
  git diff --check
  ```
- **Status:** source committed; local validation pending. This is a foundational CU-BD-04 security slice, not stage acceptance. Capture, disclosure approval/release and Provider attachment delivery remain open. Computer Use flags remain disabled.

---
## 2026-11-03 — CU-BD-03B cross-process temp artifact recovery full local validation (USER-REPORTED PASS; PRODUCT ACCEPTANCE STILL OPEN)

- Evidence source: developer-supplied terminal output and explicit visual confirmation from the local macOS Backend environment; commands were not independently executed by this agent.
- Focused recovery/payload/transfer/AgentContainer unittest batch: **46/46 PASS**.
- `python -m compileall agent api tests`: **PASS**.
- `git diff --check`: **PASS**, no output/errors.
- Full Backend suite: **2,291 tests run, 10 skipped, zero failures/errors** (`OK (skipped=10)`).
- Nine-module Workspace Regression command (same scope listed in the Workspace Regression entry below): **61 passed, 2 subtests passed, zero failures** in 0.41s.
- Opt-in real macOS Preview smoke `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v`: **1/1 PASS** in 1.105s. Preview listed the PNG document; developer explicitly confirmed the 64×64 checkerboard rendered visibly and no import/error dialog was present.
- The logged `PermissionError: temporarily locked` traces in the focused batch were expected fault-injection paths; affected tests ended `ok`.
- **Status:** cross-process recovery focused tests, compileall, diff check, full Backend suite, Workspace Regression and real Preview dispatch + human visual confirmation are **PASS (developer-reported local evidence)** for the tested source.
- **Scope limits:** this does not establish packaged-app/TCC behavior, arbitrary target-application acceptance, or overall Computer Use product acceptance. Keep Computer Use flags `enabled=False` and `execution_enabled=False` until the remaining contract/product gates are explicitly closed.

---

## 2026-11-03 — CU-BD-03B cross-process temp artifact recovery local Backend validation (USER-REPORTED PASS; REMAINING ACCEPTANCE GATES OPEN)

- Evidence source: developer-supplied terminal output from the local macOS Backend virtual environment, executed from `backend/`. The commands were not independently executed by this agent.
- Focused command:
  ```bash
  python -m unittest \
    tests.test_computer_use_temp_artifact_root \
    tests.test_computer_use_payload_store \
    tests.test_macos_payload_transfer \
    tests.test_agent_container_computer_use_composition -v
  ```
- Result: **46/46 tests PASS**, 0 failures/errors. This includes the corrected AgentContainer restart fixture and cross-process temporary-artifact recovery regressions.
- `python -m compileall agent api tests` — **PASS**, completed without reported compilation errors.
- `git diff --check` — **PASS**, no whitespace errors reported.
- Full Backend discovery — **2,291 tests run, 10 skipped, zero failures/errors** (`OK (skipped=10)`). The exact invocation was not included in the supplied terminal excerpt; the reported result is recorded without inferring a command.
- The `PermissionError: temporarily locked` tracebacks emitted during payload-store and staged-transfer tests are expected fault-injection scenarios; each corresponding test ended `ok` and the overall focused run passed.
- **Status:** focused recovery/payload/transfer/composition tests, compileall, diff check and full Backend regression are **PASS (developer-reported local evidence)**.
- **Still open for this recovery source update:** rerun the nine-module Workspace Regression command and rerun the opt-in real Preview smoke plus human visual check against the current source. Prior Workspace and Preview evidence elsewhere in this log predates this recovery update and is not silently carried forward as current-source validation.
- This result does not establish packaged-app/TCC behavior or overall Computer Use product acceptance. Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B AgentContainer restart regression fixture correction (LOCAL REVALIDATION PENDING)

- Developer-reported local recovery helper discovery: `python -m unittest discover -s tests -p 'test_computer_use_temp_artifact_root.py' -v` passed **5/5**.
- Developer-reported focused payload/composition run: **41 tests, 1 error**. The sole error was `test_container_restarts_payload_resources_after_lifespan_shutdown`, whose `AgentContainer.__new__` fixture marked resources closed but did not provide the previously-owned payload store and transfer objects that the restart method must close before replacement.
- Corrected the test fixture to model the production invariant: closed resources exist, both close successfully, and both are closed before fresh resources replace them. Added explicit assertions for those close calls.
- Correction commit: `fb1eab35943e3d7459cc9383437671ebf0020ccb`.
- **NOT YET RUN after correction:** focused payload/composition tests, compileall, diff check, full Backend discovery, Workspace Regression and Preview smoke. The prior 41-test result remains a failed pre-correction run and is not a PASS.
- Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B cross-process temporary artifact recovery source (LOCAL VALIDATION PENDING)

- Added stable application-owned temporary roots and unique per-process run directories for both payload storage and macOS staged transfers. Each run directory holds an advisory exclusive lock; startup recovery skips active owners and removes only known regular artifact files whose filesystem modification times have passed the configured TTL.
- Symlinked roots/files, unknown filenames, future timestamps and unexpired artifacts are preserved. The staged application copy retains its full TTL after a process crash because application consumption may be asynchronous. On platforms without POSIX advisory locking, cross-process deletion is disabled fail-closed.
- Close now retains records and the ownership lock when unlink fails. AgentContainer refuses to replace prior payload indexes on lifespan restart until both resources close successfully. Added helper and integration regressions for orphan expiry, active-owner protection, the fresh-lock acquisition race, unknown/symlink preservation, startup wiring and retryable close.
- **NOT RUN for this source update:**
  - `python -m unittest tests.test_computer_use_temp_artifact_root tests.test_computer_use_payload_store tests.test_macos_payload_transfer tests.test_agent_container_computer_use_composition -v`
  - `python -m compileall agent api tests`
  - `git diff --check`
  - `python -m unittest discover -s tests -v`
  - The nine-module Workspace Regression pytest command recorded above.
  - `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` and its human Preview rendering check.
- **Status:** source and regression tests committed to `main`; local validation is pending. Do not infer PASS from source inspection or GitHub commits. Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — Workspace Regression revalidation (USER-REPORTED LOCAL PASS)

- Evidence source: developer-supplied terminal output from the local macOS Backend .venv, executed from backend/. This command was not independently executed by this agent.
- Command:
  ```bash
  python -m pytest -q \
    tests/test_workspace_manager_defaults.py \
    tests/test_project_workspace_contract.py \
    tests/test_workspace_publication.py \
    tests/test_workspace_visibility_verifier.py \
    tests/test_terminal_process_boundary.py \
    tests/test_agent_container_computer_use_composition.py \
    tests/test_computer_use_action_integration.py \
    tests/test_computer_use_adapter_hardening.py \
    tests/test_project_revision_workspace_mutation.py
  ```
- Result: **60 passed, 2 subtests passed, 0 failures** in 0.42 seconds.
- **Status:** the current-main Workspace Regression gate is **PASS (developer-reported local evidence)**.
- Scope is limited to the nine listed Workspace/process-boundary/Computer Use integration modules. This result does not establish full Computer Use product acceptance, packaged-app/TCC behavior, or cross-process orphan discovery after abrupt process termination. Computer Use flags remain enabled=False and execution_enabled=False.

---

## 2026-11-03 — CU-BD-03B request-terminal cleanup post-landing validation (USER-REPORTED LOCAL PASS)

- Evidence source: developer-supplied terminal output from the local macOS Backend `.venv`, executed from `backend/`. The commands were not independently executed by this agent.
- Focused command:
  ```bash
  python -m unittest tests.test_computer_use_request_terminal_cleanup tests.test_computer_use_payload_store tests.test_macos_payload_transfer tests.test_agent_container_computer_use_composition tests.test_request_state_persistence tests.test_request_worker_reliability -v
  ```
- Result: **55 tests PASS**, 0 failures/errors.
- Expected fault-injection output: `PermissionError: temporarily locked` was logged by the payload-store and staged-transfer expiry cleanup tests. Both tests ended `ok`; the traces exercise retained-record/retry behavior and are not test failures.
- `python -m compileall agent api tests` — **PASS**, no compilation errors reported.
- `git diff --check` — **PASS**, no whitespace errors reported.
- Full Backend regression — **2,281 tests run, 10 skipped, zero failures/errors** (`OK (skipped=10)`). The exact invocation was not included in the supplied terminal excerpt, so it is intentionally not inferred here.
- Opt-in real Preview smoke:
  ```bash
  MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v
  ```
  Result: **1/1 PASS**. The smoke output asks for human confirmation of rendered content/no import dialog; the developer's visual confirmation is recorded in the earlier Preview checkpoint.
- **Status:** request-terminal cleanup focused suite, full Backend regression (user-reported), compileall, diff check and Preview smoke = **PASS (developer-reported local evidence)**.
- **Scope limitations:** this evidence does not establish Workspace regression, cross-process orphan discovery after abrupt process crash, packaged-app/TCC behavior, or overall Computer Use product acceptance. Computer Use flags remain `enabled=False` and `execution_enabled=False`.
- Implementation commit under validation: `78bece7e9942a9bd58f22334098dece2548616b1`.

---

## 2026-11-03 — CU-BD-03B request-terminal payload cleanup landed directly on main (LOCAL VALIDATION PENDING)

- Implementation and regression tests are committed directly to `main` at `78bece7e9942a9bd58f22334098dece2548616b1`; no new branch or PR was used for this landing.
- `RequestStateManager` invokes the injected cleanup callback only after durable terminal transitions for opted-in Computer Use requests. AgentContainer binds the callback to source-payload cleanup; callback failures are logged and retried by the existing periodic sweep.
- Source payload bytes are removed at Request terminal. Staged target-application copies remain until the 300-second TTL because `open -a` does not prove asynchronous application consumption has finished. Unlink failures retain in-process records for retry; expired source payload references fail closed.
- Payload indexes and temporary roots are process-local; crash-time orphan discovery across process restarts remains outside this batch. Computer Use flags remain `enabled=False` and `execution_enabled=False`.
- Local validation of this landed revision is pending. The developer's preceding run (before this commit existed on `main`) reported 43 passing tests plus one missing-module import error; `compileall` and `git diff --check` were clean. Those results do not validate this implementation. Rerun the focused suite after pulling this commit, then full Backend discovery and the opt-in Preview smoke.
- Canonical details: `docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — CU-BD-03B live Preview dispatch smoke (USER-REPORTED AUTOMATED PASS; HUMAN VISUAL CHECK OPEN)

- Evidence source: developer-supplied terminal output from the macOS `.venv`, executed from `backend/`. This command was not independently run by this agent.
- Command: `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v`
- Result: **1/1 test PASS**, 0 failures/errors (0.294s; final result `OK`).
- The smoke confirmed that managed transfer dispatch completed with status `dispatched_unverified`, staged PNG bytes matched the fixture, and Preview reported the staged PNG in its open-document list.
- The test explicitly requests a human visual check that the 64×64 checkerboard is rendered and no import/error dialog is present. The supplied terminal output does **not** state that this visual inspection was performed. Therefore visual rendering and user-visible application acceptance remain **UNCONFIRMED**.
- Combined developer-reported automated evidence for the current CU-BD-03B focused batch: 57/57 unit/integration tests PASS plus this 1/1 live Preview dispatch smoke PASS; `compileall` and `git diff --check` also previously completed without reported errors.
- **Status:** automated Preview dispatch/document-registration smoke is **PASS (developer-reported)**; CU-BD-03B remains **PARTIALLY VALIDATED / NOT ACCEPTED** until human visual confirmation and remaining lifecycle/contract acceptance gates are closed.
- Computer Use activation flags remain unchanged: `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B focused integration validation (USER-REPORTED LOCAL PASS; LIVE APPLICATION ACCEPTANCE OPEN)

- Evidence source: developer-supplied terminal output from the macOS `.venv`, executed from `backend/`. These commands were not independently run by this agent.
- `python -m unittest tests.test_computer_use_adapter_hardening -v` — **8/8 tests PASS**, 0 failures/errors.
- `python -m unittest tests.test_computer_use_payload_import_action_integration tests.test_macos_payload_transfer tests.test_computer_use_payload_store tests.test_computer_use_approval_api tests.test_agent_container_computer_use_composition -v` — **49/49 tests PASS**, 0 failures/errors (0.108s).
- Combined focused result across the two commands: **57/57 tests PASS**.
- `python -m compileall agent api tests` — **PASS**, completed without reported compilation errors.
- `git diff --check` — **PASS**, no error output reported.
- Scope covered: adapter capability discovery with/without injected transfer; canonical approved payload-import path; exact proposal-field binding; request-scoped staging/store cleanup; payload ownership, digest, MIME, size and expiry checks; approval API auth/decision/cancellation/fencing; AgentContainer resource lifecycle and policy composition.
- **Not established by this evidence:** full Backend discovery suite, Workspace regression, live Preview/target-application import and visual confirmation, packaged-app/TCC behavior, or end-to-end user-visible effect. In particular, successful `open -a` dispatch remains unverified/unknown unless the target application's acceptance is independently observed.
- **Status:** focused CU-BD-03B source/integration tests are **PASS (developer-reported)**. CU-BD-03B remains **PARTIALLY VALIDATED / NOT ACCEPTED** pending live macOS application acceptance and any remaining lifecycle integration/acceptance gates in the bidirectional contract.
- Computer Use activation flags remain unchanged: `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — macOS payload import capability discovery hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Corrected `MacOSComputerAdapter.supports()` so `IMPORT_PAYLOAD` is advertised only when the adapter has an injected `MacOSPayloadTransfer` instance. The action remains in the implementation allowlist, but an unconfigured adapter no longer reports a capability that proposal validation and execution would reject.
- Updated the capability matrix and added regressions for both unconfigured and configured transfer dependencies.
- **NOT RUN in this environment:** `python -m unittest tests.test_computer_use_adapter_hardening -v`, `python -m compileall agent api tests`, or `git diff --check`. Run from `backend/` and record the actual local output before marking this change PASS.
- No runtime or macOS acceptance is inferred. Computer Use execution flags remain disabled (`enabled=False` and `execution_enabled=False`).

---

## 2026-11-03 — CU-BD-03B lifecycle hardening + live Preview smoke source (SOURCE UPDATED; LOCAL/macOS VALIDATION PENDING)

- Added request-scoped cleanup methods to the trusted payload store and macOS staged-transfer manager. Cleanup for one request does not remove another request's files.
- AgentContainer now exposes TTL cleanup and a shutdown method. Shutdown terminates managed child processes first, then closes the staged-transfer manager and payload store.
- FastAPI lifespan now runs a 30-second expiry sweep and closes the AgentContainer resources during shutdown. The configured payload/transfer TTL remains 300 seconds; expiration is swept on the next interval.
- Added lifecycle regression source for request isolation and container cleanup, plus opt-in `tests.test_macos_payload_transfer_real_smoke`. The macOS smoke opens a generated PNG in Preview, checks Preview's document list, and requires a human visual confirmation of rendered content/no error dialog.
- **NOT RUN in this environment:** focused tests, compileall, full Backend suite, `git diff --check`, or live Preview smoke. Do not treat the source test as live macOS evidence. Exact command: `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` from `backend/`.
- Important scope: TTL expiry is automatically swept; explicit `cleanup_request(request_id)` is exposed for request-terminal integration but is not yet wired to every RequestStateManager terminal transition. Computer Use execution flags remain disabled.
- Resource restart: AgentContainer recreates the temporary store/transfer objects on a subsequent FastAPI lifespan startup and rebinds the adapter, avoiding stale closed resources in repeated app lifespans.
- Source/test commits: d730d5294f94d097a47eea66c64697f754ed55ee, e6bf132e896bad9f9d70a8927c3258f526803ebe, fd3a00dba2684cf414276c7803f9295f8e61160b, a27f230d16d45074e96d037dba2f4493a8087a7a, 6a3234656660856bbff4fa47883ae0b2aca4122b, fc4416de14b96e45741107e81963853ad3ddcc41, fb96fbf2123842d551998d2ae7f6bbe1a039ec76, 8d0ac7fedfce13e9135b736e6fb4c6a2dd5fb884, fc42ce267550ec28ada7d074e6480b3260fa46f8, 0fe6a0ced06b3f4919b1c6131dc7998b41268daf, e7108c5cd7bc8e1dc207489ead8bdb27bc8bc42e, 31286d0b82da6b0f1844983145bde4c27a1cd515, 98ca8964683f4a8cc2cbd5f2917a672a20f9d08e, ffbde7ef959db325c73dfe21530e1f103127c4bb, c7aaec34e7aa3af060481deb4643253462e22b2c, 6d8f095a596998874a868ab406b3e22f47df00f0, f2be137124d54701ddd2cdc4aa4ca35614e2af3b, 3904e05d070d618894dbd7c7a69ce536f6364430, c092d3c4163472c69e5aa80a646fead7b1d7009e, 3a60327830802beaeb65aad01491c9382356fe1e, 3a1aed7ec81516e452ff15e6364dcdcd7a6cf4b6, ddd464acaa1c494eac360466543b09592ba1c35a, d3470d241221d8db68910836d5e0cda3d4ab7d97, 15094ff6a2df4affcc83d408aba035fa04d750ca, 9ec5c6023c856aabb4f29c123581a4e165ee94a8.

---

## 2026-11-03 — CU-BD-03B canonical Action runtime integration (SOURCE UPDATED; VALIDATION NOT RUN)

- Source changes on `main` add `ComputerUseAction.IMPORT_PAYLOAD`, exact proposal-field validation, AgentContainer composition of `ComputerUsePayloadStore` + `MacOSPayloadTransfer`, ProcessManager request-context binding, and request-scoped cancellation routing.
- Added `backend/tests/test_computer_use_payload_import_action_integration.py` to exercise the approved proposal → `ComputerUseExecutionUseCase` → canonical `ActionExecutor` → `ComputerUseEngine` → macOS adapter → managed `open -a` dispatch path. It asserts exact staged bytes, request identity propagation and an `unknown` terminal result because application acceptance is not verified.
- Added API cancellation coverage for the `import_payload` operation.
- **NOT RUN:** `python -m unittest tests.test_computer_use_payload_import_action_integration tests.test_macos_payload_transfer tests.test_computer_use_payload_store tests.test_computer_use_approval_api tests.test_agent_container_computer_use_composition -v`, `python -m compileall agent api tests`, full Backend discovery, Workspace regression and live macOS target-application import.
- No validation PASS is claimed for this integration source update. Previously reported 18 focused transfer/store tests and 2,253-test Backend suite apply to the pre-integration source only.
- API execution remains disabled (`enabled=False`); feature flags `enabled=False` and `execution_enabled=False` remain unchanged.

---

## 2026-11-03 — CU-BD-03B local Backend validation (USER-REPORTED PASS; RUNTIME INTEGRATION OPEN)

- Evidence source: developer-supplied terminal output from the macOS `.venv`, run from `backend/`. These commands were not independently executed in this documentation environment.
- `python -m unittest tests.test_macos_payload_transfer tests.test_computer_use_payload_store -v` — **18/18 tests PASS**, 0 failures/errors (0.009s). Coverage includes exact staged payload dispatch without shell, request-scoped cleanup, non-macOS rejection, MIME/destination/digest/direction validation, unknown dispatch outcome retention, payload-store isolation, quotas, permissions, MIME/signature checks, expiry and digest integrity.
- `python -m compileall agent api tests` — **PASS**, completed without reported compilation errors.
- `git diff --check` — **PASS**, no error output reported.
- `python -m unittest discover -s tests -v` — **2,253 tests passed, 9 skipped, 0 failures/errors** (11.072s; final result `OK (skipped=9)`).
- **Validation status:** focused transfer/store tests and full Backend regression suite are **PASS (developer-reported)**. Compile and diff checks are also PASS (developer-reported).
- **Scope limitation:** this evidence does not establish end-to-end invocation through the canonical ActionProtocol/approval/execution composition, nor a real target-application import/acceptance check. CU-BD-03B therefore remains **PARTIALLY VALIDATED / NOT ACCEPTED** until runtime integration and the corresponding approval-bound end-to-end checks are implemented and validated.
- Computer Use activation flags remain unchanged: `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B controlled macOS payload handoff (SOURCE UPDATED; VALIDATION NOT RUN)

- Added `backend/agent/computer_use/macos_payload_transfer.py` and `backend/tests/test_macos_payload_transfer.py`. The tests cover bounded MIME allowlisting, request-scoped payload identity, destination/digest/direction binding, private staging permissions, managed no-shell dispatch, cleanup authorization and unknown dispatch outcomes.
- **NOT RUN:** `python -m unittest tests.test_macos_payload_transfer tests.test_computer_use_payload_store -v`, `python -m compileall agent api tests`, `python -m unittest discover -s tests -v`, `git diff --check`, Workspace regression and live macOS import smoke.
- Runtime integration into canonical ActionProtocol/approval composition is still pending. No PASS or end-to-end acceptance is claimed. `enabled=False` and `execution_enabled=False` remain unchanged.

---

## 2026-11-03 — CU-BD-03A local macOS validation (PASS)

- Developer-reported local results from `backend/`:
  - `python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_input_automation tests.test_process_manager -v`: **52 tests passed** in 1.113 seconds.
  - `MYAGENT_REAL_UNICODE_INPUT=1 python -m unittest tests.test_macos_unicode_input_real_smoke -v`: **3 tests passed** in 2.443 seconds. The smoke test inserted non-Latin, combining-mark and emoji text into frontmost TextEdit; unknown and non-frontmost targets were rejected.
  - `python -m compileall agent api tests`: completed without reported errors.
  - `git diff --check`: no error output reported.
- These are developer-reported terminal results; they were not independently rerun by this agent.
- Computer Use activation flags remain unchanged (`enabled=False`, `execution_enabled=False`); validation does not authorize activation.
- Source fix commit: `3e801e50fc142edc9f57636bb25e9f4ff51e8e33`.

---

## 2026-11-03 — CU-BD-03A Swift Unicode API correction (SOURCE UPDATE; VALIDATION NOT RUN)

- Change: replaced the obsolete `CGEventKeyboardSetUnicodeString` call with `keyDown.keyboardSetUnicodeString(stringLength:unicodeString:)`; made the UTF-16 chunk buffer immutable and added a source-regression assertion.
- Local validation commands were **not run** during this update. The available execution environment is not a macOS host and could not resolve GitHub for a local checkout; therefore this entry is not a PASS result.
- Required local commands from `backend/`:
  ```bash
  python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_input_automation tests.test_process_manager -v
  MYAGENT_REAL_UNICODE_INPUT=1 python -m unittest tests.test_macos_unicode_input_real_smoke -v
  python -m compileall agent api tests
  git diff --check
  ```
- The real TextEdit smoke is the decisive check for actual Unicode insertion. CU-BD-03A remains unaccepted; Computer Use activation flags remain disabled.
- Commit: `3e801e50fc142edc9f57636bb25e9f4ff51e8e33`.

---

## 2026-11-02 — Post-fix focused validation report (PARTIAL PASS; REAL SMOKE AND FULL SUITE PENDING)

- Developer-reported command results from `backend/`:
  - Combined command `python -m unittest tests.test_macos_unicode_input tests.test_macos_computer_use_adapter tests.test_macos_input_automation tests.test_process_manager -v`: 51 tests passed, but the command ended with one import error because `tests.test_macos_unicode_input` does not exist. The real opt-in smoke module is named `tests.test_macos_unicode_input_real_smoke`; the Unicode helper's unit coverage is included in `tests.test_macos_computer_use_adapter`.
  - `python -m unittest tests.test_llama_cpp_adapter -v`: 6 passed, 1 skipped (explicit real-runtime environment not configured); the capture-limit regression now passes.
  - `python -m compileall agent api tests`: completed without reported errors.
- This output does not establish that the opt-in real TextEdit smoke or the full Backend suite passes. The earlier real smoke found Swift compiler errors; the Swift SDK compatibility fix is still awaiting execution of the correctly named smoke module.
- Next commands from `backend/`:
  ```bash
  python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_input_automation tests.test_process_manager -v
  MYAGENT_REAL_UNICODE_INPUT=1 python -m unittest tests.test_macos_unicode_input_real_smoke -v
  python -m unittest tests.test_llama_cpp_adapter -v
  python -m unittest discover -s tests -v
  python -m compileall agent api tests
  git diff --check
  ```
- Computer Use activation flags remain disabled. No full-suite, real UI-effect, or packaging acceptance is claimed.

---

## 2026-11-02 — CU-BD-03A Swift SDK compatibility and llama.cpp overflow classification (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Developer-reported local results before fixes:
  - `tests.test_process_manager`: 10/10 PASS.
  - `tests.test_macos_computer_use_adapter` + `tests.test_macos_input_automation`: 41/41 PASS.
  - `python -m compileall agent api tests`: completed without reported errors.
  - `git diff --check`: completed without reported errors.
  - Full Backend suite: 2,244 tests, 1 failure, 9 skipped. The sole failure was `test_rejects_output_larger_than_capture_limit`, which observed the timeout classification.
  - Opt-in real Unicode smoke: 2/3 PASS; frontmost TextEdit insertion failed because Swift compilation stopped on SDK API/type errors. Non-frontmost and unknown-target fail-closed checks passed.
- Fixes committed:
  - `backend/agent/computer_use/macos_unicode_input.swift`: use the non-optional `NSAppleScript.executeAndReturnError` result and check its error dictionary; pass the CoreGraphics Unicode character count as `Int`; use `CGEvent.postToPid` instead of the Swift-obsoleted C function.
  - `backend/agent/inference/llama_cpp_adapter.py`: at the generation deadline, terminate/wait and drain both reader threads before classifying the terminal result; if overflow was observed during final drain, report the capture-limit error rather than masking it as timeout.
- Source commits: `700a3c6107deafd81a3432d13e2192e7b59c5b05` (Swift SDK compatibility), `2b8abda9e885a52516b728b79af0a3c5532a62ea` (overflow classification).
- **NOT RUN after these changes:** Swift real smoke, focused llama.cpp tests, full Backend suite, PyInstaller Debug packaging. No post-fix PASS is claimed.
- Required next: rerun the focused and full commands from `backend/`, then repeat the opt-in TextEdit smoke. Keep Computer Use activation flags disabled.

---

## 2026-11-02 — ProcessManager bounded-stdin cancellation regression (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added `test_stdin_process_cancellation_terminates_child_and_cleans_registry` to `backend/tests/test_process_manager.py`.
- The child now writes a readiness marker only after it has fully consumed the bounded stdin payload. The test waits for that marker before cancelling the exact request, then asserts confirmed cancellation, non-timeout classification, worker completion and an empty active-process registry.
- Production ProcessManager behavior is unchanged. This closes a direct test-coverage gap for cancellation when `communicate(input=...)` is used by the CU-BD-03A Unicode helper; it does not prove real Swift/macOS behavior.
- **NOT RUN:** focused ProcessManager tests, compileall and the full Backend suite. No PASS is claimed.
- Required local validation from `backend/`:
  ```bash
  python -m unittest tests.test_process_manager -v
  python -m compileall agent api tests
  python -m unittest discover -s tests -v
  git diff --check
  ```
- Initial test commit: `2b09ead60f15276f372a42716b7f97436ecad984`; deterministic stdin-consumption synchronization: `56b0eba2f5b10efb2ea8aeab7c099c3fa43d2c12`. Computer Use activation flags remain disabled.

---

## 2026-11-02 — CU-BD-03A layout-independent Unicode text input (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Replaced the macOS `TYPE_TEXT` transport behind the existing approved Computer Use Action with a trusted Swift/CoreGraphics helper. The helper resolves exactly one System Events process using the approved `target_application`, requires it to be frontmost, checks the target PID is still live, preflights event-posting permission, and sends Unicode events to that exact PID.
- The text and target are sent as bounded JSON bytes over the one request-scoped `ProcessManager` child stdin. No shell, provider-authored script, process-argument payload, clipboard read/write, or extra executor/approval path is introduced.
- `ProcessManager.run` now supports optional bytes-only stdin up to 64 KiB; the default DEVNULL behavior is unchanged. Unicode helper input is separately bounded to 16 KiB UTF-8 and 8,192 UTF-16 code units; event chunks avoid splitting surrogate pairs.
- Added tests for bounded stdin, Unicode with Persian text/emoji/combining marks, malformed surrogate rejection, and cancellation reporting. These tests and the Swift helper have **NOT RUN locally**; no PASS is claimed.
- Required from `backend/` after syncing `main`:
  ```bash
  python -m unittest tests.test_process_manager tests.test_macos_computer_use_adapter tests.test_macos_input_automation -v
  python -m compileall agent api tests
  python -m unittest discover -s tests -v
  git diff --check
  ```
- Required opt-in macOS adapter smoke (open a new blank TextEdit document first):
  ```bash
  MYAGENT_REAL_UNICODE_INPUT=1 python -m unittest tests.test_macos_unicode_input_real_smoke -v
  ```
  The smoke focuses TextEdit before each case, verifies Finder/nonexistent targets fail closed, then inserts `سلام 👋 é — € £ 漢字`. Visually confirm the exact text and unchanged keyboard layout. This is a low-level adapter smoke, not approval/API execution acceptance.
- Build the Debug Desktop app through the normal project workflow to exercise PyInstaller resource inclusion. Record the build result separately.
- The helper requires the macOS Swift toolchain, System Events automation access and permission to post keyboard events. This source change does not establish TCC access for the packaged Release identity or Release packaging.
- The PyInstaller macOS package script now adds the helper source to `_internal/agent/computer_use` and checks that the resource exists. The packaging script/build has **NOT RUN** after this change. No binary/image/document/rich-data transfer is included in this sub-slice.
- `enabled=False` and `execution_enabled=False` remain unchanged. CU-BD-03A is not accepted until local tests and the live macOS check are supplied. The opt-in smoke source is `backend/tests/test_macos_unicode_input_real_smoke.py` and is skipped by default. Follow-up source/test commits: `5b56ac9f73deb6f0bfc8601c24fba1b150d696ba`, `8ae172691cb9817ce093633e658b8532ef62cee7`, `f11f996a9af9495a3c71311c6e6d7fa4132f40e9`, `48aafcb75a74516962055d14ad6954a80863454e`, `8ab3674dc8675f1fbbff8c179f9c19023106cfcb`. Opt-in real macOS smoke test commits: `883adaa1a3be070b154f7809d99f00cfb1b89988`, `7e64970c67e83e630cfc8285f733dddc81f6a4e1`, `18f4bcfeb7d4add00b0fb538b57c6b74f8554a3a`, `b798ee7fdf4c47d8a4d33577c409dacdbacd49f9`, `4ed351fbfe834654537ce6467205d43b03beff99`.

---

## 2026-11-02 — macOS input automation test contract alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Updated `backend/tests/test_macos_input_automation.py::test_click_uses_osascript_without_shell` to provide the required `target_application` proposal field and a valid mocked PID (`12345\n`) from `osascript`.
- Production adapter behavior and security checks were not weakened or changed.
- Developer-reported full Backend suite previously had 1 failure in this test (2,235 tests run; 6 skipped). The failure was consistent with the test omitting the target identity and helper PID required by the current adapter contract.
- The corrected test has **NOT YET BEEN RUN**. Run the focused macOS input test, then the full Backend suite. No PASS is claimed for this correction.
- Source commits: `7c61b1b0ddf2dcc95be0eb3d55249fd5b1fbb27b`, `e832d86844a5dc375f37efa908037ecf2ee1d547`.

---

## 2026-11-02 — Developer Mac validation evidence for CU-BD-02

**Evidence source:** test output supplied by the developer in the project conversation. The commands were executed from the `backend/` directory in the developer's macOS `.venv`.

- `python -m unittest tests.test_computer_use_payload_store -v` — **PASS, 10 tests**.
- `python -m compileall agent api tests` — **PASS**, completed without reported compilation errors.
- `python -m unittest tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v` — **PASS, 32 tests**.
- Total focused/regression tests reported: **42 passed, 0 failed**.
- Scope limitation: this does not establish full repository/Workspace regression, real application transfer, provider-boundary validation, or end-to-end macOS adapter acceptance. Keep Computer Use activation flags disabled until remaining gates are verified.

---

## 2026-11-02 — CU-BD-02 typed data envelope and request-scoped payload store (IMPLEMENTED IN SOURCE; REPOSITORY-LOCAL TESTS PASS; MACOS VALIDATION PENDING)

- Added immutable typed envelope fields for direction, opaque reference, normalized MIME, byte length, SHA-256, source, destination, request identity and sensitivity.
- Added a private temporary payload store with generated opaque references, per-request access checks, digest/length verification on read, expiry cleanup, explicit deletion, per-payload and aggregate quotas, item-count bounds, restrictive file permissions, and basic MIME/signature checks for PNG/JPEG/GIF/PDF plus UTF-8 text.
- Added focused unit tests covering immutability, invalid/path-like refs, digest integrity, request isolation, expiry, quotas, MIME mismatch, private file mode, and deletion.
- Local isolated validation in the available Linux environment: `python -m unittest discover -s tests -v` — **10/10 PASS**; `python -m compileall -q agent tests` — **PASS**. This is not the full repository regression suite and not macOS validation.
- Not integrated into the Action/Provider execution path; no new operation is exposed and Computer Use feature flags remain disabled. MIME sniffing is intentionally limited to known signatures; trusted adapter-level format validation remains required for other formats.
- Required next: run focused and Workspace regression tests from the actual Backend checkout, then validate macOS permission/lifecycle behavior on the developer's Mac before advancing CU-BD-03.

---

## 2026-11-02 — Explicit macOS input target binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- \`CLICK\`, \`TYPE_TEXT\` and \`PRESS_KEY\` proposals now require an exact \`target_application\` process name. The macOS helper resolves exactly one matching System Events application process, checks that it is frontmost, sends the event through that process object, and returns the resolved PID.
- Missing, ambiguous, non-frontmost, malformed or unconfirmed target identity fails closed before the Action is reported successful. The approved proposal digest binds the target process name.
- Result status remains \`helper_completed\`: target-process precondition/PID confirmation is not proof that the intended UI effect occurred. No hidden screenshot or OCR verification is added.
- Focused Backend tests, compileall and controlled live TextEdit verification have **NOT RUN** for this source update. Keep \`enabled=False\` and \`execution_enabled=False\` unchanged.

---

## Validation commands required on the developer's macOS checkout

Run from \`backend/\` after syncing this commit:

\`\`\`bash
python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_computer_use_verification -v
python -m compileall agent api tests
\`\`\`

Then perform a controlled live TextEdit test with \`target_application="TextEdit"\`, confirming that the process is uniquely resolved/frontmost and independently observing the resulting text in the TextEdit document. Also verify that a non-frontmost target and an unknown/ambiguous target fail without typing into Terminal. These commands and live checks are requirements only; no result is claimed here.

---

## 2026-11-02 — CU-04C live macOS Debug, managed process lifecycle and Workspace regression (USER-REPORTED LOCAL PASS; FULL ACCEPTANCE OPEN)

### Real macOS Debug / TCC observations

- Developer-reported diagnostic used `MacOSComputerAdapter(process_manager=ProcessManager())` on the local macOS Debug environment with Calculator:
  - `LAUNCH_APPLICATION`: success; post-action verification reported `status=verified`, `property=running`, actual `true`.
  - `FOCUS_APPLICATION`: success; verification reported `status=verified`, `property=frontmost`, actual `true`.
  - `READ_SCREEN`: success; `mime_type=image/png`; first reported payload size **1,865,448 bytes** with a valid PNG signature.
  - `PRESS_KEY Escape`: helper completed successfully, but verification was explicitly `helper_completed`; no independent UI effect was observed.
  - `CLOSE_APPLICATION`: success; verification reported `status=verified`, `property=closed`, actual `false`.
- Permission probes from the developer's Terminal session: `screencapture -x /tmp/myagent-cu-screen-check.png` returned code 0 with no stderr; `osascript -e 'tell application "System Events" to get name of first process'` returned code 0 and `loginwindow`.
- A subsequent real adapter `READ_SCREEN` returned `success=True`, `mime_type=image/png`, **1,756,931 bytes**, and a valid PNG signature.
- These observations establish successful Screen Capture and System Events operations in the tested Terminal/source-checkout Debug context. They do **not** establish TCC permissions for the independently launched Flutter app or packaged Release app, nor do they test a deliberately denied permission path.

### Managed cancellation and timeout

- Developer-reported one-off `/bin/sleep` ProcessManager checks:
  - Cancellation: `terminated=1`, `cancelled=True`, `active_processes=0` (**PASS**).
  - Timeout: `success=False`, `timed_out=True`, `cancelled=False`, `active_processes=0` (**PASS**).
- Regression command from `backend/`: `python -m unittest tests.test_process_manager tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v` — **39/39 PASS** (7 + 17 + 15 tests; reported runtime 3.230s).
- Coverage reported in the run includes exact managed-process cancellation/cleanup, timeout process-group termination, admission/cancellation races, duplicate/replay protection, disabled-by-default non-dispatch, timeout-to-unknown behavior and cancellation API constraints.

### Workspace regression

- Developer-reported command from `backend/`:

```bash
python -m pytest -q \
  tests/test_workspace_manager_defaults.py \
  tests/test_project_workspace_contract.py \
  tests/test_workspace_publication.py \
  tests/test_workspace_visibility_verifier.py \
  tests/test_terminal_process_boundary.py \
  tests/test_agent_container_computer_use_composition.py \
  tests/test_computer_use_action_integration.py \
  tests/test_computer_use_adapter_hardening.py \
  tests/test_project_revision_workspace_mutation.py
```

- Result: **53 tests PASS, 2 subtests PASS**, in **0.29s**; no failures were reported.

### Acceptance interpretation and remaining gates

- **PASS (user-reported):** real Debug-context application launch/focus/close state verification; adapter Screen Capture returning a valid PNG; ProcessManager cancellation and timeout cleanup; focused Workspace regression.
- **PARTIAL / OPEN:** Escape/click/type UI effects have not been independently observed. The successful Terminal probes do not prove TCC authorization for Flutter's own app identity or packaged Release. Permission-denied behavior has not been deliberately exercised.
- The tests and manual diagnostics were run by the developer locally; they were not independently executed in this documentation environment. This entry records supplied evidence, not an independent test claim.
- This evidence does not establish end-to-end API-driven OS Action execution, Release acceptance, or completion of the final security review.
- **Safety boundary unchanged:** API composition remains `enabled=False`; `execution_enabled=False` remains unchanged. No OS Action execution is enabled or accepted.

---

## 2026-11-02 — CU-04C focused Backend regression and compile validation (USER-REPORTED LOCAL PASS; MACOS RUNTIME PENDING)

- Developer supplied local terminal output from `backend/`:
  - `python -m unittest tests.test_macos_computer_use_verification -v` — **7/7 PASS**.
  - `python -m unittest tests.test_process_manager tests.test_macos_computer_use_adapter tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v` — **66/66 PASS** (7 + 28 + 16 + 15 tests respectively).
  - `python -m compileall agent api tests` — completed successfully.
- **Total:** 73/73 focused Backend tests PASS across five modules; compileall PASS. Evidence is user-reported terminal output and was not independently executed in the repository integration environment.
- Coverage includes post-action verification semantics, request-ID propagation to the exact managed helper process, ProcessManager lifecycle, macOS adapter behavior, single-Action execution use-case behavior, and authenticated proposal API/cancellation/status behavior.
- **Not established by this batch:** live macOS Debug/TCC behavior, real application launch/focus/close, real Screen Recording permission behavior, a live API-driven OS Action cancellation (the Execute use case remains disabled), or Workspace non-regression.
- **Safety boundary unchanged:** API composition remains `enabled=False`; `execution_enabled=False` is unchanged. Do not infer OS execution acceptance or enable the feature from unit tests.

---

## 2026-11-02 — macOS Computer Use cancellation and post-action verification (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source commits: 957a71b5b8232647fc6299dae30ad480e853e504 (macOS adapter verification), eab6e979d9982a9c2a240471055cd9d39f2920e8 and c7cf0cc0972bf0df8e35fd52ce53a65d6f39be5b (regression tests), 45cee41b8d0a89a57040ce61a770961e6843327b (execution contract).
- Added application-state verification metadata for launch/focus/close. Pointer/keyboard actions are explicitly limited to helper-completion acknowledgement; no implicit screen capture is used.
- Added a test exercising request-ID propagation through ComputerUseActionExecutor into ProcessManager and confirming exact request-scoped child termination.
- NOT RUN locally: focused new Backend test module, existing ProcessManager/macOS adapter/Computer Use execution/API suites, python -m compileall agent api tests, live macOS Debug cancellation/verification, and Workspace regression.
- No PASS is claimed. API composition remains enabled=False; execution_enabled=False is unchanged. OS Action execution remains disabled.
- Required local command from backend/: python -m unittest tests.test_macos_computer_use_verification -v

## 2026-11-02 — Chat Computer Use Execute/Status/Cancel UI (USER-REPORTED LOCAL VALIDATION PASS)

- Developer supplied terminal output from the `desktop` directory:
  - `flutter test test/native_inference_service_test.dart` — **27/27 PASS**.
  - `flutter test test/widgets/conversation_timeline_test.dart` — **10/10 PASS**.
  - `flutter test` — **447/447 PASS** (terminal ended with `All tests passed!`).
- The output contains expected diagnostic logging from task viewer, Workspace and bridge tests; no test failure was reported.
- This validates the Desktop service/UI integration and the full Flutter test suite on the developer's local environment. It does not validate Backend tests, live macOS OS actions, actual cancellation of a running OS helper, or end-to-end Computer Use activation.
- `enabled=False` / `execution_enabled=False` remain unchanged; Computer Use OS Action execution remains disabled.
- Evidence source: developer-provided local terminal output in the project conversation.

## 2026-11-02 — Chat Computer Use Execute/Status/Cancel UI source update (VALIDATION PENDING)

- Source commits: `b4598aa164d5808ee5779fd2eb217a0276dcff2c`, `2092235c10bea64e2e6ec14f8a4b501b2a7ef25d`, `e9dc70e875d85b0648588ca2fa5e78a09a63aa2d`, `833d0a8698217a3d7126572c5a894851b85147d7`, `4fb858def63abbfa815f9240048a1051293b3ebb`, `04461127e2cee4d60cd28c9186a89aeec9370905`.
- Added the authenticated Desktop cancellation client and connected the proposal card's Cancel action through AgentHome. Cancel is available only for an `executing` proposal and uses the existing authenticated `/api/v1/computer-use/proposals/{proposal_id}/cancel` endpoint.
- Added duplicate-submit protection, cancellation progress state, response validation and explicit unknown-outcome messaging. The UI does not equate helper termination with rollback or claim that the action had no effect.
- Added service-client and widget tests. **NOT RUN locally**; no PASS is claimed. `enabled=False` remains unchanged and OS Action execution remains disabled.

## 2026-11-02 — Packaged macOS Release bundle static inspection (USER-REPORTED; ACCEPTANCE BLOCKED)

- Developer inspected `desktop/build/macos/Build/Products/Release/desktop.app` locally. Bundle identity is `com.example.desktop`, executable `desktop`, universal app binary (`x86_64 arm64`).
- Outer app and bundled `Contents/Resources/backend/myagent-backend` both report Ad-hoc signatures with no TeamIdentifier. `codesign --verify --deep --strict --verbose=2` reported the app valid on disk and satisfying its designated requirement; this validates the current local Ad-hoc seal only, not Developer ID distribution signing or notarization.
- The packaged Backend exists as a 9.6 MiB arm64 Mach-O executable and independently passes `codesign --verify --strict`; it is not a universal binary in this inspected bundle.
- Inspected outer-app entitlements include `com.apple.security.app-sandbox=true`, `com.apple.security.get-task-allow=true`, and `com.apple.security.network.client=true`. The source `desktop/macos/Runner/Release.entitlements` currently declares app sandbox and network client only; the observed get-task-allow value is therefore a packaged-build discrepancy requiring build-setting/signing investigation.
- `desktop/macos/Runner/Info.plist` contains no camera, microphone, Apple Events, or screen-capture usage-description keys; the corresponding four lookups in the built Info.plist reported Entry Does Not Exist. This is a recorded observation, not a conclusion that all four keys are required for current features. TCC/Accessibility behavior of the packaged app and its child Backend remains untested.
- Source review confirms Release `AppDelegate.swift` launches the bundled Backend via `Process`, with a deliberately restricted child environment; Debug uses an external source-checkout Backend. Source `AppInfo.xcconfig` still sets `PRODUCT_BUNDLE_IDENTIFIER=com.example.desktop` and generic product/copyright values.
- No code, entitlement, bundle identity, feature gate, or runtime behavior was changed in this inspection. No local test/build was run as part of this entry. Evidence is developer-supplied terminal output plus static source inspection.
- **Status:** packaged Release identity/signing/privacy/child-process acceptance remains OPEN / NOT ACCEPTED. Do not infer packaged Screen Recording or Accessibility permission from the earlier Terminal/source-checkout checks. Keep `execution_enabled=False` and `enabled=False`; do not activate Computer Use or bypass inference-candidate staging.

---

## 2026-11-01 — Whisper Core ML encoder fallback candidate profile (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Implementation commit on `main`: `6d0436c197ecf22c2e77eb51241c310e584a607f`.

- Updated the macOS CMake candidate profile to keep `WHISPER_COREML=ON` and `GGML_METAL=ON`, while enabling `WHISPER_COREML_ALLOW_FALLBACK=ON`.
- The pinned whisper.cpp revision attempts to load a separate `ggml-*-encoder.mlmodelc` artifact when Core ML is compiled in. With fallback disabled, a missing encoder aborts context initialization; with fallback enabled, execution continues through the active ggml backend (Metal when available, CPU when explicitly selected).
- Candidate metadata now records the exact llama.cpp/whisper.cpp build profiles. Candidate preflight and app staging reject metadata that does not declare the expected profile, preventing a stale Core-ML-required candidate from being silently reused.
- This does not generate/package a Core ML encoder and does not claim Core ML acceleration. Model-backed Metal/CPU transcription and optional Core ML encoder loading still require local macOS validation.
- **Validation pending:** no macOS CMake configure/build, candidate preflight, packaged-app staging, codesign verification, or real transcription was run in this editing environment. No readiness flag or engine manifest was promoted.

## 2026-11-01 — Batch 2 Cancellation UI Integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Desktop now tracks the active request ID for Local Ollama/GGUF generation as well as Task API-backed provider requests. The Cancel control is disabled until the Local user turn is persisted and the request ID is available; a progress state prevents duplicate cancellation submissions.
- Local generation sends its opaque `request_id` even when Computer Use is disabled. Backend registers the request in the existing RequestStateManager, transitions it through queued/running/completed/failed/cancelled, and reuses the existing `POST /api/v1/task/{request_id}/cancel` endpoint.
- Added a request-scoped Local inference coroutine registry. Task cancellation signals the matching active handler. GGUF cancellation kills and awaits the exact `llama.cpp` child; Ollama cancellation closes the in-flight HTTP request and does not claim rollback of daemon-side computation.
- Late Local inference responses/errors are ignored in Desktop after Backend-confirmed cancellation. Cancellation is not reported as successful unless the same request ID is confirmed in cancelled state.
- Regression tests added for ordinary Local request registration, registry identity/races, Task API cancellation fan-out, Flutter request-ID propagation, TaskService cancellation response validation, and AgentHome Cancel-control enable/progress widget coverage. **Tests have NOT been run locally; no PASS is claimed.**
- Canonical Desktop lifecycle: `docs/desktop/LOCAL_INFERENCE_CANCELLATION.md`. Source implementation tip before documentation synchronization: `0006e17f06eb6304083241114334577d613962bc`. Computer Use proposal approval remains review-only and OS Action execution remains disabled.

## 2026-11-01 — CU-04D managed READ_SCREEN cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added request-scoped ProcessManager execution for `screencapture`, dedicated cancellation propagation through screen observer/adapter, and READ_SCREEN support in the authenticated proposal cancellation route.
- Added tests for managed screen-capture process invocation, cancellation result propagation and API route behavior.
- **Validation pending:** developer has not yet run these changes locally. No PASS is claimed. Real macOS Screen Recording permission and E2E behavior remain unverified; Execute API remains disabled.

## 2026-11-01 — CU-04C authenticated active-process cancellation API (USER-REPORTED LOCAL VALIDATION PASS)

- Developer pulled `main` through `99ae6eb9` and ran the isolated 11-module Backend regression batch. The default RequestStore was redirected to a fresh `TemporaryDirectory` to preserve persistent local request data.
- Modules: `test_computer_use_execution_use_case`, `test_computer_use_approval_execution_claim`, `test_computer_use_approval_store`, `test_computer_use_approval_api`, `test_macos_computer_use_adapter`, `test_agent_container_computer_use_composition`, `test_computer_use_contract`, `test_computer_use_action_integration`, `test_main_lifespan`, `test_process_manager`, `test_terminal_process_boundary`.
- **103/103 tests PASS** (`Ran 103 tests in 3.267s`; final result `OK`).
- `python -m compileall agent api tests` completed without reported errors.
- This run includes the new authenticated active-execution cancellation route semantics, rejection of unsupported READ_SCREEN cancellation, confirmed/unconfirmed cancellation responses, stale-marker prevention and naturally-exited-process handling.
- **Evidence classification:** terminal output supplied by the developer; not independently executed in the repository-editing environment.
- **Scope:** focused Backend regression only. No full Backend suite, Flutter validation, real macOS Accessibility/OS Action scenario, READ_SCREEN observer cancellation or packaged product acceptance was run.
- **Safety boundary unchanged:** Execute API remains composed with `enabled=False`; OS Action execution remains disabled. CU-04C remains partial/not accepted.

## 2026-11-01 — CU-04C authenticated active-process cancellation API (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a Local Desktop bearer-authenticated `POST /api/v1/computer-use/proposals/{proposal_id}/cancel` route for proposals already in `executing` state. The route verifies conversation/request ownership, Computer Use opt-in and the durable admission fence.
- Cancellation is restricted to managed macOS helper actions (launch/focus/click/type/press-key); READ_SCREEN and other actions are explicitly unsupported.
- Confirmed process-group termination is reported separately from unconfirmed cancellation. The public outcome remains `unknown` because termination cannot prove no side effect occurred before the process stopped.
- ProcessManager no longer records cancellation tombstones when no child process is tracked. Added route and process-manager tests.
- **Validation pending:** these changes have not yet been run locally. No PASS is claimed. Execute API remains `enabled=False`; OS Action execution remains disabled.

## 2026-11-01 — CU-04C request-scoped macOS process cancellation regression (USER-REPORTED LOCAL VALIDATION PASS)

- Developer pulled `main` through `6b444000f5a5add6c19543d9991b8d2395154ef1` and ran an isolated 11-module Backend regression batch with the default RequestStore redirected to a fresh `TemporaryDirectory`.
- Modules: `test_computer_use_execution_use_case`, `test_computer_use_approval_execution_claim`, `test_computer_use_approval_store`, `test_computer_use_approval_api`, `test_macos_computer_use_adapter`, `test_agent_container_computer_use_composition`, `test_computer_use_contract`, `test_computer_use_action_integration`, `test_main_lifespan`, `test_process_manager`, `test_terminal_process_boundary`.
- **98/98 tests PASS** (`Ran 98 tests in 3.244s`; final result `OK`).
- `python -m compileall agent api tests` completed without reported errors.
- New regression coverage includes ProcessManager-backed macOS pointer/keyboard helper execution, confirmed cancellation reporting, and request-ID context propagation/cleanup across canonical Action dispatch.
- **Evidence classification:** terminal output supplied by the developer; not independently executed in the repository-editing environment.
- **Scope:** focused Backend regression only. No full Backend suite, Flutter validation, real macOS Accessibility/OS Action scenario, active post-admission API cancellation, READ_SCREEN observer cancellation or packaged product acceptance was run.
- **Safety boundary unchanged:** Execute API remains composed with `enabled=False`; OS Action execution remains disabled. CU-04C remains partial/not accepted.

## 2026-11-01 — CU-04C request-scoped macOS process cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Propagated the canonical parent request ID through `ActionRequest` and scoped it around `ComputerUseActionExecutor` dispatch, restoring the previous ProcessManager context in `finally`.
- MacOSComputerAdapter delegates cancellation to the injected ProcessManager. Pointer/keyboard AppleScript and application helper processes now use the managed process boundary when configured; RUN_PROCESS retains the existing Workspace-rooted TerminalProcessBoundary.
- ProcessManager cancellation count now reflects child process groups observed terminated after waiting. A cancellation request with no tracked process does not claim successful termination.
- Added regression tests for request-ID propagation/context cleanup, adapter cancellation reporting, and managed/cancelled pointer-keyboard helper execution. **These new tests have not yet been run locally; no PASS is claimed.**
- **Explicit limitation:** this does not wire a post-admission cancellation API route to `ComputerUseEngine.cancel`, and READ_SCREEN observer cancellation remains open. Process termination cannot prove no side effect occurred; uncertain outcomes remain `unknown` and non-replayable.
- API execution remains `enabled=False`; OS Action execution remains disabled. Awaiting developer-run local tests and compileall.

## 2026-11-01 — CU-04C admission-race and restart-recovery regression (USER-REPORTED LOCAL VALIDATION PASS)

- Developer pulled `main` through commit `33ffc9f76b6f75502edb2afbbec59e7a23565233` and ran the focused isolated Backend suite from `backend/`.
- Modules: `test_computer_use_execution_use_case`, `test_computer_use_approval_execution_claim`, `test_computer_use_approval_store`, `test_computer_use_approval_api`, `test_macos_computer_use_adapter`, `test_agent_container_computer_use_composition`, `test_computer_use_contract`, `test_computer_use_action_integration`, and `test_main_lifespan`.
- **84/84 tests PASS** (`Ran 84 tests in 2.177s`; final result `OK`).
- `python -m compileall agent api tests` completed without reported errors.
- Test execution patched only the default RequestStore path to a fresh `TemporaryDirectory`. Existing `backend/data/requests` data was not used as the isolated test store or intentionally modified by this runner.
- Coverage added in this batch: cancellation winning before execution admission; execution admission winning a concurrent cancellation race; admission-fence persistence failure producing `unknown` without dispatch; restart recovery of admitted request/proposal without replay; and distinct fail-closed admission rejection reasons.
- **Evidence classification:** output was supplied directly by the developer in this project conversation; it was not independently executed in the repository-editing environment.
- **Scope:** focused Backend regression validation only. It does not validate the full Backend suite, Flutter integration, enabled Execute API composition, real macOS OS Action execution, adapter-level cancellation, post-action verification, packaged Release behavior or product acceptance.
- **Safety boundary unchanged:** API execution remains `enabled=False`; OS Action execution remains disabled. CU-04C remains partial/not accepted.

## 2026-11-01 — Batch B Local request identity and Execute DTO (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added atomic/idempotent Local Computer Use request registration in RequestStateManager and wired both Local Ollama and GGUF inference endpoints to require exact ConversationStore request ownership before registering the request with `computer_use_enabled=true`.
- Request creation now shares the admission lock and rejects duplicate request IDs; initial created requests may be cancelled.
- Added Backend regression tests in `test_request_state_persistence.py`, `test_native_inference_api.py` and `test_computer_use_approval_api.py`.
- Added `execution_enabled=false` to the Backend Execute response to satisfy Flutter's existing strict DTO validation.
- **Validation:** no local tests, compileall, Flutter tests/analyzer, build, or OS acceptance were run in this environment. No PASS is claimed. GitHub Actions is not a substitute for required local validation.
- **Safety:** Execute API remains composed with `enabled=False`; OS Action execution remains disabled.

## 2026-11-01 — Computer Use contract and ADR reconciliation (DOCUMENTATION ONLY; NOT A TEST RUN)

- Reconciled the Chat integration contract, CU-04C approval/runtime contracts, ADR-069/070/071, cross-platform architecture, Desktop approval UI contract and Current Phase against the audited source.
- Corrected stale claims about missing AgentContainer wiring and missing Execute/Status routes. Clarified that authenticated routes exist but API composition passes enabled=False; OS Action execution remains disabled.
- Distinguished target cross-platform capabilities from implemented macOS capabilities; no Windows adapter or unsupported Phase 17 actions are represented as implemented.
- No source code, runtime policy, feature gate, tests or OS behavior changed. No local test, formatter, analyzer, build or macOS E2E was run. No PASS is claimed.
- Historical entries remain historical evidence and were not rewritten.

## 2026-11-01 — Computer Use repository audit (DOCUMENTATION RECONCILIATION; NOT A TEST RUN)

- Performed a static comparison of current `main` Source, Computer Use test inventory, and current/historical documentation. Full findings: `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md`.
- Corrected current documentation to state that AgentContainer constructs the typed one-Action execution use case and authenticated Execute/Status routes exist.
- The API composition still passes `enabled=False`; no OS Action execution was enabled or validated by this documentation batch.
- This entry records no test command and claims no test PASS. No Backend/Flutter test, formatter, analyzer, build, or real macOS E2E was run as part of this documentation-only batch.
- Historical test reports remain attributed to their original dates and authors; they were not rerun or rewritten.

## 2026-11-01 — CU-04C typed single-Action use case and coordinator (USER-REPORTED LOCAL VALIDATION PASS)

- Developer ran from `backend/`:
  `python -m unittest tests.test_computer_use_execution_use_case tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_store tests.test_computer_use_action_integration -v`
- **36/36 tests PASS** (`Ran 36 tests in 2.059s`; final result `OK`). This includes the 12 direct use-case tests, approval execution-claim tests, approval-store tests and canonical Computer Use Action integration tests.
- `python -m compileall agent api tests` completed without reported errors.
- **Evidence classification:** output was supplied directly by the developer in this project conversation; it was not independently executed in the repository-editing environment.
- **Result:** direct Backend validation for the bounded CU-04C use-case/coordinator slice is USER-REPORTED PASS. This does not validate an API execute/status endpoint, AgentContainer wiring, Flutter integration, macOS OS Action execution, cancellation atomicity, full Backend suite or end-to-end product behavior.
- **Safety boundary unchanged:** use case remains disabled by default and uncomposed; no execute/status endpoint exists; OS Action execution remains disabled. The RequestStateManager cancellation/admission race remains an explicit blocker to enabling execution.

## 2026-10-31 — CU-04C typed single-Action use case and coordinator (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added immutable typed execution request/result/status DTOs in `backend/agent/computer_use/execution_models.py`.
- Added bounded active-plus-pending thread dispatch capacity in `execution_coordinator.py`. Timed-out work retains its capacity slot until the worker thread actually exits.
- Added `execution_use_case.py`: proposal identity/digest verification, digest recomputation, parent request/conversation ownership and cancellation checks, request-level `computer_use_enabled` opt-in, one-time approval claim, server-side reconstruction of one `ActionRequest(name="computer_use")`, canonical ActionExecutor dispatch, and execution-ID-fenced terminal result persistence.
- Added `backend/tests/test_computer_use_execution_use_case.py` for disabled-by-default behavior, successful one-Action dispatch through the real ActionExecutor/ComputerUseActionExecutor boundary, replay rejection, identity mismatch, persisted digest tampering, parent cancellation before/after claim, timeout/orphan-slot handling and conservative unknown outcomes.
- Safety boundary: use case defaults disabled, is not wired into AgentContainer or FastAPI, and no execute/status endpoint exists. No OS Action execution has been enabled.
- The existing RequestStateManager has no atomic cancellation/admission primitive. A post-claim pre-dispatch recheck narrows but does not eliminate the cancellation race; this remains an explicit blocker to enabling execution.
- **Validation:** tests and compile checks have NOT been run in the developer's local environment. GitHub Actions, if triggered, are not acceptance evidence. No PASS is claimed.
- **Next local command:** from `backend/`, run `python -m unittest tests.test_computer_use_execution_use_case -v`, then the approval claim/store and Computer Use Action integration regression modules, followed by `python -m compileall agent api tests`.

## 2026-10-31 — CU-04B Local Desktop authentication validation (USER-REPORTED PASS)

- Backend focused authentication/API validation: **54/54 tests PASS** and related Computer Use/Action regression suite: **14/14 tests PASS** (developer-reported).
- `python -m compileall agent api`: completed without reported errors.
- Flutter `flutter test test/services/local_backend_auth_test.dart`: **2/2 tests PASS**.
- macOS Debug app build: reported successful.
- Manual Debug integration: unauthenticated `GET /api/v1/computer-use/auth-check` returned HTTP 401 with `LOCAL_CLIENT_UNAUTHORIZED` and `WWW-Authenticate: Bearer`; the Flutter-owned authenticated readiness request returned HTTP 200. Health, provider definitions, conversation reads and conversation creation/message requests also returned HTTP 200.
- `flutter analyze`: **35 issues** remained, including existing unused-member diagnostics; this is not an analyzer-clean result.
- A non-blocking `Failed to foreground app; open returned 1` message was observed. It did not prevent the reported build or authenticated requests.
- Debug Backend startup must preserve both `MYAGENT_APP_BUNDLE_PATH` (the built Debug app bundle path) and `MYAGENT_LOCAL_CLIENT_TOKEN` (the shared 256-bit credential) in the Backend process environment. The bundle-path variable is not an authentication secret and must not be conflated with the token.
- **Evidence classification:** all results above were supplied by the developer; they were not independently executed in this repository-editing environment.
- **Scope:** this closes local validation of the CU-04B authentication boundary only. It does not validate the full proposal→approval→execution lifecycle, packaged Release credential flow, or real OS Action execution. No OS execution endpoint is present or enabled. The approval JSON store remains single-process only; same-user process compromise is outside this token boundary.
- **Result:** CU-04B authentication source and the reported local Debug integration are validated; broader Computer Use execution remains disabled and out of scope.


## 2026-10-31 — CU-04A local validation (USER-REPORTED PASS)

- Focused approval/store/API/macOS/lifespan suite: `tests.test_computer_use_approval_store`, `tests.test_computer_use_approval_execution_claim`, `tests.test_computer_use_approval_api`, `tests.test_macos_computer_use_adapter`, `tests.test_main_lifespan` — **52/52 tests PASS**.
- Computer Use/Action regression suite: `tests.test_computer_use_contract`, `tests.test_computer_use_execution_orchestration`, `tests.test_action_executor_contract` — **14/14 tests PASS**.
- `python -m compileall agent api` — completed without reported errors.
- **Result:** 66 focused Backend tests PASS; compileall PASS, based on developer-provided local terminal output. This validates the CU-04A state-only claim/recovery implementation and its focused regression boundaries. It does not validate OS execution, real macOS input/observation, caller authentication, or the full Backend suite.
- **Safety boundary unchanged:** no execution endpoint was added; OS Action execution remains disabled.

## 2026-10-31 — CU-04A single-use approval claim state machine (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added `ComputerUseApprovalStore.claim_for_execution`: only an unexpired `approved` proposal can transition to `executing` after exact digest and request/conversation/provider/model identity checks. The store returns an internal execution token while omitting it from public records.
- Added `finish_execution` with claim-token fencing, terminal outcomes (`succeeded`, `failed`, `unknown`), same-result idempotency and conflicting-result rejection.
- Approved records now expire before claim. Startup recovery marks interrupted `executing` records `unknown` and never replays them. The JSON store remains explicitly single-process; multi-worker/multi-process deployment is unsupported.
- Added focused execution-claim tests and extended the application lifespan test to assert startup recovery.
- **Safety boundary:** no execute endpoint or OS adapter call was added. Local caller/session authentication, trusted runtime integration, observation/verification and end-to-end execution remain open. OS Action execution remains disabled.
- **Validation:** NOT RUN in this repository-editing environment. Run from `backend/`: `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter tests.test_main_lifespan -v`; then `python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v`; then `python -m compileall agent api`. No PASS is claimed.

## 2026-10-31 — CU-03 cancellation-bound approval invalidation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added `ComputerUseApprovalStore.cancel_unconsumed_for_request(request_id)`: under the store lock it marks matching, unexpired `pending_approval` and unconsumed `approved` records as `cancelled`; rejected, expired and unrelated records remain unchanged. Repeated calls are idempotent.
- Wired task cancellation, cancelled-task status polling and startup reconciliation to invalidate unconsumed proposals. This covers Task API-backed Chat; Local Ollama/GGUF generation cancellation remains outside this slice. The decision API also checks the owning persisted request state and refuses late approval after cancellation.
- Added local test source for store scoping/idempotency/invalid identity, task-cancel API integration, startup reconciliation, late-approval rejection, and late-proposal admission rejection, and cancellation racing durable proposal persistence.
- **Validation:** NOT RUN in this repository-editing environment. Required local rerun from `backend/`: `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter -v`; `python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v`; `python -m unittest tests.test_request_worker tests.test_request_state_persistence tests.test_conversation_terminal_persistence tests.test_api_task_request_identity tests.test_api_task_recovery -v`; and `python -m compileall agent api`. No PASS is claimed. OS Action execution remains disabled.

## 2026-10-31 — CU-03 Backend and Desktop local validation update (USER-REPORTED)

- **Backend focused command:** `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter -v` — **37 tests PASS** after pulling the HTTP status correction. In particular, `test_disabled_computer_use_cannot_create_proposal` now passes.
- **Backend regression command:** `python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v` — **14 tests PASS** (reported in the immediately preceding local run; this command was not repeated in the latest pasted output).
- **Backend compile:** `python -m compileall agent api` — completed without reported errors after the pull.
- **Desktop focused widget test:** `flutter test test/widgets/conversation_timeline_test.dart` — **5 tests PASS**.
- **Desktop missing test path:** `flutter test test/services/native_inference_service_test.dart` — NOT RUN because the referenced file does not exist. Flutter reported a load error; this is not an assertion failure. Do not create a duplicate test file until the current test inventory and equivalent coverage are inspected.
- **Previously reported Desktop broader checks:** full `flutter test` — 432 tests PASS; `flutter analyze` — 61 issues (2 warnings and remaining info-level diagnostics) in the earlier supplied output. These were not rerun in this update.
- **Status:** CU-03 Backend focused validation PASS (37/37); Desktop timeline focused validation PASS (5/5); compileall PASS; native inference service test command BLOCKED by missing test file. This does not close CU-03 overall or the manual macOS acceptance gate. No OS Action execution was exercised or enabled. Evidence is developer-reported and was not independently executed here.

## 2026-10-31 — CU-03 proposal admission HTTP status correction (LOCAL REVALIDATION PENDING)

- Developer-reported local command: `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter -v` — 37 tests ran; 36 passed and `test_disabled_computer_use_cannot_create_proposal` failed because the disabled-mode response was HTTP 201 while the existing test contract expected HTTP 200.
- Source inspection confirmed the route-level `status_code=201` was applied to every return path, including fail-closed non-admission outcomes. The route now returns HTTP 201 only after a proposal is stored; non-admission outcomes retain HTTP 200. The existing test already asserts that no proposal is persisted.
- Developer-reported regression suite `tests.test_computer_use_contract`, `tests.test_computer_use_execution_orchestration`, and `tests.test_action_executor_contract`: 14 tests PASS. `python -m compileall agent api` completed without reported errors.
- **Status:** source correction committed; rerun the focused 37-test command locally. No post-fix PASS is claimed. Flutter results are recorded separately from the developer's supplied Flutter output. OS Action execution remains disabled.

## 2026-10-31 — CU-03 proposal validation hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Proposal admission now passes through strict `ActionProtocol.normalize_many_strict` and a side-effect-free `ComputerUseEngine.validate_proposal_request` boundary.
- The macOS adapter validates the exact parameter keys and value bounds for click coordinates, text input, key allowlist, application names and read-screen requests before a proposal can be stored. The existing execution path is unchanged; proposal-only validation is a separate adapter hook.
- Destructive classification is trusted by the Backend (`close_application` is classified destructive and remains denied by the current policy); it is no longer accepted from model output. No arbitrary process/shell proposal is accepted by the current policy.
- Added macOS proposal-validation regression tests. Backend/Flutter tests, formatters, analyzers and manual macOS validation remain NOT RUN. No PASS is claimed.

- **Additional tests:** `backend/tests/test_macos_computer_use_adapter.py` now covers proposal-only validation for coordinate bounds, exact parameter keys, text length, application control characters and read-screen parameters.
- **Updated Backend commands:** `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_api tests.test_macos_computer_use_adapter -v`; then the previously listed Computer Use/Action regression suite.
- **Status:** source updated on `main`; local test/format/analyzer commands remain NOT RUN. No PASS is claimed.

## 2026-10-31 — CU-03 Backend approval lifecycle and Local Chat review UI (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- **Detailed contracts:** `docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md` and `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`.
- **Backend source:** durable approval store, versioned digest, API create/list/approve/reject, ActionProtocol canonicalization, policy/capability validation, expiry persistence, idempotency and conversation-bound decisions.
- **Desktop source:** Local Ollama/GGUF structured proposal submission, request identity persistence, durable proposal reload, and per-Action Approve/Reject card. Provider/WebView path remains unimplemented.
- **Tests added:** `backend/tests/test_computer_use_approval_store.py`, `backend/tests/test_computer_use_approval_api.py`, `desktop/test/widgets/conversation_timeline_test.dart`.
- **Backend commands (run from backend/):** `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_approval_api -v`; `python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v`; `python -m compileall agent api`.
- **Flutter commands (run from desktop/):** `dart format lib/main.dart lib/services/native_inference_service.dart lib/services/task_service.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`; `flutter test test/widgets/conversation_timeline_test.dart`; `flutter test test/services/native_inference_service_test.dart`; `flutter analyze`.
- **Manual macOS check:** enable Computer Use for a Local Ollama/GGUF turn that returns the documented JSON proposal shape; verify exactly one pending card appears, approve/reject it, reopen the conversation and verify the persisted decision. Verify that no OS interaction occurs after either decision.
- **Result:** all commands and manual checks NOT RUN in this environment. Status SOURCE UPDATED / LOCAL VALIDATION PENDING; no PASS claimed.
- **Open gates:** provider/WebView proposal extraction, adapter-specific parameter validation, stronger caller/session authorization, cancellation/reconciliation, and execution-time approval consumption. OS Action execution remains disabled.

## 2026-10-31 — CU-03 approval lifecycle backend foundation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a durable, atomic JSON-backed per-Action approval store with versioned SHA-256 binding over request/conversation/provider/model/action/parameters/timeout/destructive flag.
- Added proposal create/list and explicit approve/reject API routes. Proposal creation is tied to a request already present in the specified conversation, requires `computer_use_enabled=true`, and validates the action against the configured Computer Use policy and adapter capability before persisting it.
- Added idempotent proposal creation by request-scoped idempotency key, idempotent same-decision retries, conflicting-decision rejection, digest mismatch rejection, expiry, and persistence across Backend restart.
- Exposed side-effect-free `ComputerUseEngine.validate_request()` and reused it from execution so proposal admission and execution share policy/capability validation.
- **Safety boundary:** CU-03 approval records a decision only. No execute endpoint was added; approved records do not trigger OS interaction. Provider-output proposal extraction, parameter-specific adapter validation, Flutter proposal cards/decision UI, execution-time approval consumption, and full identity/authentication hardening remain outstanding before CU-03 can be accepted or OS Action execution enabled.
- Added focused approval-store unit tests. Tests were not run in this environment; developer must run the local commands recorded below. No PASS is claimed.

- **Source changes:** `backend/agent/computer_use/approval_store.py`, `backend/api/computer_use_approvals.py`, `backend/agent/computer_use/engine.py`, `backend/main.py`, and `backend/tests/test_computer_use_approval_store.py`.
- **Commands:** NOT RUN here. Developer local commands: `cd backend && python -m unittest tests.test_computer_use_approval_store -v`; then `python -m unittest tests.test_computer_use_contract tests.test_computer_use_execution_orchestration tests.test_action_executor_contract -v`; then `python -m compileall agent api`.
- **Result:** SOURCE UPDATED; LOCAL VALIDATION PENDING. No test PASS is claimed.
- **Known remaining gaps:** provider proposal extraction, adapter parameter-specific validation, Flutter review UI, execution-time approval gate, and local API security/identity review. OS Action execution remains disabled.

## 2026-10-31 — CU-02 GGUF Chat E2E (USER-REPORTED PASS)

- Selected model: `dolphin3-ollama.gguf` from the managed model store.
- Developer ran the macOS Debug app with the local Backend and reported the following Chat-path requests: conversation creation/message persistence returned HTTP 200; `POST /api/v1/native-inference/gguf/generate` returned HTTP 200; the assistant message append returned HTTP 200.
- Developer then queried `GET /api/v1/native-inference/status`; returned `runtime.verified_for_generation=true` and `runtime.ready_for_generation=true`.
- Developer confirmed the exact response `CU02_GGUF_E2E_OK` appeared in the Chat UI and remained present after reopening the conversation.
- **Result:** real model-backed GGUF Chat generation, UI display, and conversation persistence are USER-REPORTED PASS. This is manual end-to-end evidence supplied in the project conversation; it was not independently executed in this documentation environment.
- **Boundary:** this result covers text generation and Chat persistence only. No proposal parsing, approval lifecycle, OS Action execution, or Workspace execution was exercised or enabled. Keep OS Action execution disabled.
- Local checkout at time of evidence: branch `main`, HEAD `7511273886c8bc4f280c134288f0bc635dc1b253`, tracking `origin/main`. Working tree also contained modified request-state test fixtures and untracked `backend/data/conversations/` and `backend/data/providers.json`; these runtime/test data files were left untouched and excluded from documentation changes.

## 2026-10-31 — CU-02 Local model envelope verification and GGUF identity audit

- Confirmed the GGUF adapter returns `model_id = model.name` and the absolute `model_path`; the API envelope uses `Path(model_path).name`.
- Confirmed Flutter validates GGUF `computer_use.model_id` against the selected path basename (`split(Platform.pathSeparator).last`). These values match for the supported local path representation; no production mismatch was present, so no runtime behavior change was required.
- Added Backend API regression coverage for Ollama and GGUF version-1 envelopes, provider/conversation/request correlation, strict boolean validation, required/bounded identities, disabled-mode metadata rejection, GGUF basename identity, and fail-closed runtime verification.
- Computer Use output remains explicitly untrusted: `proposal_available=false` and `execution_enabled=false`. No semantic proposal parsing, approval, Action execution, or OS interaction is enabled by CU-02.
- Validation evidence supplied by the developer on 2026-10-31: Flutter focused NativeInferenceService tests 23/23 PASS; full Flutter suite 430/430 PASS; Backend native inference suite 27/27 PASS; request identity/persistence suite 12/12 PASS. `flutter analyze` reported 34 info/warning issues and no errors in the supplied output.
- These test results predate the newly added Backend CU-02 regression cases and therefore do not validate those additions. Re-run the focused Backend module after this commit. GGUF/Ollama model-backed E2E and verified bundled-runtime generation remain NOT RUN; GGUF still fails closed unless bundled runtime verification succeeds.
- Source baseline: `94d884835f04f41169699d4fd0e0bed799de9f3b`. New test source and documentation are committed separately; no test execution is claimed for the new revision.

## 2026-10-31 — CU-01 Flutter validation update (USER-REPORTED RESULTS)

- Focused widget test: flutter test test/screens/agent_home_provider_selector_test.dart — PASS, 8 tests (+8: All tests passed!).
- Flutter analyzer: completed with 34 issues, all reported as warnings/info; no analyzer errors were shown in the supplied output. Existing items include unused declarations/locals, deprecated APIs, and async BuildContext lint notices.
- Full Flutter suite: flutter test — PASS, +430: All tests passed!
- Earlier CU-01 focused Backend validation remains: 12 tests PASS (tests.test_api_task_request_identity, tests.test_request_state_persistence).
- These are developer-reported local results; they were not executed in the documentation/remote environment.
- Note: Flutter printed “Upgrading analysis_options.yaml to exclude build and platform directories.” Inspect local git status/diff to determine whether the tool changed analysis_options.yaml.
- This closes the reported Flutter test compile failure. It does not prove the full Computer Use approval/runtime/device execution lifecycle, which remains outside CU-01.
- CU-01 Flutter test gate: focused AgentHome widget test and full Flutter test suite now PASS; analyzer has 34 non-error issues.

## 2026-10-31 — AgentHome Computer Use constructor test repair (VALIDATION PENDING)

- Scope: `desktop/test/screens/agent_home_provider_selector_test.dart` only.
- Fix: supplied `computerUseEnabled: false` and `onComputerUseChanged: (_) {}` to all four `AgentHome` test constructions, matching the required constructor contract while keeping the toggle disabled in fixtures.
- Source commit: `2857d4fa0ac0aa16de4a72313adb55b2a8dff581`.
- NOT RUN after fix: `dart format test/screens/agent_home_provider_selector_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze`; full `flutter test`; Workspace Computer Use regression tests/device smoke test.
- Result: source-level compile error addressed in the test fixtures; runtime/test validation is pending. No PASS is claimed.
- Required local commands from `desktop/`: `dart format test/screens/agent_home_provider_selector_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze`; `flutter test`.

## 2026-10-31 — Computer Use Chat contract baseline (DOCUMENTATION ONLY)

- Files: `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`, ADR-069, system architecture, project context and current roadmap.
- Validation command: NOT RUN (documentation-only baseline; no local checkout/runtime test environment available in this session).
- Result: source/documentation write commits were accepted by GitHub on `main`; this is not a runtime or test PASS.
- Tests: NOT RUN.
- Status: CU-00 documentation baseline recorded; source audit PARTIAL; implementation NOT STARTED; local validation NOT RUN.
- Next: complete source/test inventory, then provide focused local test commands for CU-01 based on verified test modules.

## 2026-10-31 — Chat history immediate deletion refresh (VALIDATION PENDING)

- Scope: `desktop/lib/main.dart` conversation history loading and deletion state update.
- Root cause: `TaskService.getConversations()` returns a fixed-length list. The current loader assigned it directly to `conversations`; after the DELETE request succeeded, `conversations.removeWhere` could throw before `setDialogState` removed the row from the visible dialog.
- Fix: copy the loaded result with `List<Map<String, dynamic>>.of(loaded, growable: true)` before storing it in page state.
- Source commit: `191ad57ea516b1d687f520d664fe9575cdbf2a5d`.
- NOT RUN locally: `dart format lib/main.dart`; `flutter test test/services/task_service_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze`; manual macOS test deleting a non-active chat and confirming the row disappears without closing Chat history. Status: SOURCE UPDATED / VALIDATION PENDING. No PASS is claimed.

## 2026-10-31 — Chat deletion fixed-length list exception (VALIDATION PENDING)

- Developer-provided macOS Flutter stack trace identified `conversations.removeWhere` in `openConversationPicker` as the failing operation. `TaskService.getConversations()` returns `toList(growable: false)`, and the UI had stored that fixed-length list directly.
- Updated the UI state assignment to create a growable `List<Map<String, dynamic>>.of(loaded)` before deletion can mutate it. This fixes the reported exception after the API deletion path.
- Source commit: `9f2147cdbade70c975b4dce311878712b79748dd`.
- NOT RUN locally: `dart format lib/main.dart`; `flutter test test/services/task_service_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze`; manual macOS deletion flow. Status: SOURCE UPDATED / VALIDATION PENDING. No PASS is claimed.

## 2026-10-31 — Chat history conversation deletion (VALIDATION PENDING)

- Scope: `desktop/lib/main.dart`, `desktop/lib/services/task_service.dart`, and `desktop/test/services/task_service_test.dart`.
- Added the per-chat delete action and confirmation dialog. The list updates only after the backend returns a successful deletion; active-chat deletion is disabled during a running response and otherwise starts a fresh chat after removal.
- Reused the existing `DELETE /api/v1/conversations/{conversation_id}` backend route and ConversationStore deletion behavior.
- Added tests for successful DELETE method/path, rejecting empty IDs without a request, and API not-found failure.
- Commits: UI `b7509e33e44842f608a77d3d1e7dcdc7a1bb7873`; TaskService `15208791aeeb599c97114055e443640fa6829762`; tests `871c4a8ac59ad9cf9dd65f7b542638d47e8a3194`.
- NOT RUN locally: `dart format lib/main.dart lib/services/task_service.dart test/services/task_service_test.dart`; `flutter test test/services/task_service_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze`; manual macOS visual verification. Status: SOURCE UPDATED / VALIDATION PENDING. No PASS is claimed.

## 2026-10-31 — Chat scrollbar gutter (VALIDATION PENDING)

- Added a 26 px right-side content gutter inside the chat ListView so right-aligned user messages do not overlap the scrollbar; the scrollable viewport now extends to the conversation panel's inner edge.
- Added a widget regression test for the ListView padding and user-message right boundary.
- Source commit: `d4a1c34f3baf28b10a8564abf2084724756fa054`; test commit: `3270b7d75915bb350ef1d38476c9528d74e04472`.
- NOT RUN locally: `dart format lib/widgets/conversation_timeline.dart test/screens/agent_home_provider_selector_test.dart`, `flutter test test/screens/agent_home_provider_selector_test.dart`, `flutter analyze`, and desktop visual verification. Status: SOURCE UPDATED / VALIDATION PENDING. No PASS is claimed.

## 2026-10-31 — Dots-only assistant response loading (VALIDATION PENDING)

- Updated the inline assistant loader to show only three animated accent-blue dots. The surrounding card/bubble, border, glow, padding, and circular progress ring are removed.
- Regression assertions verify the loader is present in active and empty transcripts and that no `CircularProgressIndicator` is rendered.
- Source commit: `36c774b8e0c221c0397c561ae1807288574fe509`; test commit: `9cebe99487d9a72e6ae7569351349ef0e1ff1808`.
- NOT RUN locally: `dart format lib/widgets/conversation_timeline.dart test/screens/agent_home_provider_selector_test.dart`, `flutter test test/screens/agent_home_provider_selector_test.dart`, `flutter analyze`, and macOS desktop visual verification. Status: SOURCE UPDATED / VALIDATION PENDING. No PASS is claimed.

## 2026-10-31 — Chat bubble sender-label removal (VALIDATION PENDING)

- Removed the `You` and `MyAgent` captions from conversation bubbles; bubble alignment, visual treatment, message text, and role handling remain unchanged.
- Added a widget regression test checking that user and assistant message bodies render and the two sender labels do not.
- Source commit: `9c128394dc9184d7f20ccdb3c5ff0259d54b8d9c`; test commit: `e872ef973bee4482991a2aed099ef38af7d7aca2`.
- NOT RUN locally: `dart format`, `flutter test test/screens/agent_home_provider_selector_test.dart`, `flutter analyze`, and desktop visual verification. Status: SOURCE UPDATED / VALIDATION PENDING. No PASS is claimed.

## 2026-10-31 — Composer bounds focused widget test (DEVELOPER-REPORTED PASS)

- Scope: `desktop/test/screens/agent_home_provider_selector_test.dart`.
- Developer ran `flutter test test/screens/agent_home_provider_selector_test.dart` from `desktop/`; reported result: `+4: All tests passed!` (4 tests, 0 failures).
- The test source correction uses `tester.getRect(...).bottom` instead of the unsupported `tester.getBottom()`; source commit: `df49598e7f8fec960621548f9e11c843b51dcb58`.
- Evidence is the developer-provided local terminal output; it was not independently executed in this environment. This is a focused widget-test PASS only, not full Flutter suite, analyzer, macOS build, or visual QA acceptance.

## 2026-10-31 — Composer bounds test compile repair (LOCAL VALIDATION PENDING)

- Scope: `desktop/test/screens/agent_home_provider_selector_test.dart`.
- Replaced the unsupported `tester.getBottom(...)` call with `tester.getRect(...).bottom`; the existing threshold assertion (`> 740)) is preserved.
- Source update commit: `df49598e7f8fec960621548f9e11c843b51dcb58`.
- Command to run locally: `flutter test test/screens/agent_home_provider_selector_test.dart` (from `desktop/`).
- Result in this environment: NOT RUN. The repository connector does not execute the developer's local Flutter SDK. Status: SOURCE FIXED / LOCAL VALIDATION PENDING; no PASS is claimed.

## 2026-10-31 — Animated welcome-to-chat transition (VALIDATION PENDING)

- Scope: `desktop/lib/main.dart`, `desktop/lib/widgets/conversation_timeline.dart`, and `desktop/test/screens/agent_home_provider_selector_test.dart`.
- Added widget coverage for the centered welcome state, transition to an active conversation, and composer placement near the bottom of the viewport.
- Source commits: `f453a4b62ee7a4d63943d0186bc54fd9a674f6a8`, `b92368cae943274abcfb55aa7101bbd20f3c7987`, `3653aab3ba079ffdbe68e8b4722836543275b737`, `ab4e33114b16dbbf9ad8513dd2608b79b483d2e5`, `7c3d0884e74adbefc4add0d476f82f6f11153aab`, `bcc2ad4b576e48736922561d52a36dd94d7044d0`; test commit: `540e27278575d242d5eb8ac3d468dc66afe39d83`.
- Commands NOT RUN in this environment: `dart format lib/main.dart lib/widgets/conversation_timeline.dart test/screens/agent_home_provider_selector_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; `flutter analyze`; full `flutter test`; `flutter build macos --debug`.
- Manual wide/narrow desktop visual verification NOT RUN. No PASS is claimed; status remains SOURCE UPDATED / LOCAL VALIDATION PENDING.

## 2026-10-31 — Model selector placement and padding refinement (VALIDATION PENDING)

- Updated `desktop/lib/main.dart`: selector is beside Computer Use in the left control cluster, separated by 8 logical pixels; Voice and Send remain at the right. The cluster wraps at narrow widths.
- Trigger padding is `EdgeInsets.all(4)` and the label/chevron gap is 4 logical pixels. Border remains absent.
- Updated focused widget assertions to verify the trigger padding and its position relative to Computer Use.
- Commits: source `d7e6cdc06d020851c941a4cdebcfebc300e5e242`; test `ef0c76245f6606816bf7ab448035ce02b83ff481`.
- NOT RUN after this update: `dart format`, focused/full Flutter tests, `flutter analyze`, macOS Debug build, or manual visual QA. No PASS is claimed.

## 2026-10-31 — Chat composer syntax repair (SOURCE REPAIRED; VALIDATION PENDING)

- Developer-reported `flutter test test/screens/agent_home_provider_selector_test.dart` failed at compilation with unmatched braces/parentheses, a stray `;,` token, and cascading widget-constructor diagnostics in `desktop/lib/main.dart`.
- Rebuilt the malformed composer subtree. The selector trigger has no border and is laid out 8 logical pixels before the Voice icon; provider selection callback is preserved.
- Repair commit: `5b978b515e77592c8e85d2c92ab7411cd756f855`.
- NOT RUN after repair: `dart format`, focused widget test, full Flutter tests, `flutter analyze`, macOS Debug build, or manual visual QA. The previous test run is a confirmed compile failure; no post-repair PASS is claimed.

## 2026-10-31 — Borderless model selector aligned with trailing icon controls (SOURCE UPDATED; VALIDATION PENDING)

- Removed the outline from the model-selector trigger while retaining its sidebar-tinted fill and accent text/icon.
- Moved the selector from the left toggle cluster to the trailing control group, directly before the Voice icon with an 8 px gap in wide and compact layouts. The flexible spacer now sits before the selector rather than between the selector and right-side icons.
- Provider IDs, selection callback, popup menu styling, and routing are unchanged. Regression assertions check the trigger has no border and selector-to-Voice spacing is 8 px.
- Commits: source `eca9427d78d45ad2bc3e68368220d5ef0a859c25`, compact alignment `13f9d0621328d97f0fd5611a060ce61954cdae50`, regression test `7214372d4d8502f749f602e39d8e02c1cffd7396`.
- Local Dart formatting, focused/full Flutter tests, analyzer, macOS build, and manual visual verification remain pending.

## 2026-10-31 — Chat model selector sidebar color alignment

- Updated the selector label, selected menu item, popup outline, and chevron to use the shared sidebar accent token MyAgentTokens.primaryBright (#3DB1EA).
- Matched the selector trigger fill to MyAgentTokens.primary at 22% opacity and its outline to primaryBright at 80% opacity, matching the sidebar active-button treatment.
- Added widget assertions for the label/icon token, fill, and border. Provider selection/routing unchanged.
- NOT RUN: dart format; focused/full Flutter tests; flutter analyze; flutter build macos --debug; manual desktop visual QA. Status: SOURCE UPDATED / VALIDATION PENDING; no PASS is claimed.

## 2026-10-31 — Chat model selector visual refinement

- Scope: desktop/lib/main.dart, desktop/test/screens/agent_home_provider_selector_test.dart, and Desktop visual acceptance documentation.
- Source changes: adjacent model label/chevron, neon turquoise selected label, rounded narrow portrait popup menu. Provider IDs and callback routing are unchanged.
- Regression assertions added for selected label color, popup width/height constraints, and rounded shape.
- Commands NOT RUN in this environment: dart format lib/main.dart test/screens/agent_home_provider_selector_test.dart; flutter test test/screens/agent_home_provider_selector_test.dart; flutter analyze; flutter test; flutter build macos --debug.
- Manual desktop visual QA NOT RUN. Status: SOURCE UPDATED / VALIDATION PENDING; no PASS is claimed.

## 2026-10-31 — Chat model label provider-suffix regression (SOURCE UPDATED; VALIDATION PENDING)

- Developer-reported `flutter analyze`: no errors; 32 warnings/info diagnostics remain, including unused locals/elements and deprecation/style infos in existing files.
- Developer-reported `flutter test test/screens/agent_home_provider_selector_test.dart`: failed because the visible selector item still displayed `dolphin3-ollama`. This is a confirmed regression, not a passing test.
- Updated `desktop/lib/main.dart` to strip hyphenated provider/library suffixes (including `-ollama` and `-ollama-library`) in addition to the existing metadata forms; the existing test asserts the intended visible labels.
- Fix commit: `d70929713ea62b5c454d7658ccb33cbddbca167e`.
- NOT RUN after this fix: Dart formatting, focused widget test, full Flutter tests, analyzer, macOS build, or visual verification. Status remains SOURCE UPDATED / LOCAL VALIDATION PENDING; no PASS is claimed.


## 2026-10-31 — Correct Discovery card Stop/Resume controls (VALIDATION PENDING)

- Fixed the actual Discovery model-card action (not only the expanded detail panel): hovering Stop now shows the backend-reported percentage; stopped/interrupted/failed tasks show a Resume icon and tooltip with the last reported percentage.
- Source commit: `fb7491459de6cad3cc23cb3b301b518d1a22a506`.
- NOT RUN locally: `dart format`, focused Flutter widget tests, `flutter analyze`, full Flutter tests, macOS build, and interactive visual QA. No validation PASS is claimed.

## 2026-10-31 — Discovery package Stop/Resume UI feedback (VALIDATION PENDING)

- Source update: `desktop/lib/screens/native_inference_screen.dart` exposes the reported percentage on hover over Stop and labels cancelled/interrupted/failed package tasks Resume rather than Download.
- Updated the Local AI Setup lifecycle contract and changelog.
- NOT RUN locally: `dart format`, focused Flutter widget tests, `flutter analyze`, full Flutter tests, macOS build, and interactive visual QA. No validation PASS is claimed.
- Source commits: `36021078460c65fe6186122bb44e0dac758c495e`, `064399a31c04e187bd02c80285874682f1160036`.

## 2026-10-31 — Large GGUF package size boundary (SOURCE UPDATED; VALIDATION PENDING)

- Updated `backend/agent/inference/model_package_downloader.py`: per-file maximum is now 64 GiB, aligned with the existing 64 GiB aggregate package cap. Previously valid GGUF artifacts larger than 8 GiB were rejected as `INVALID_PACKAGE_SIZE`.
- Updated `backend/tests/test_hugging_face_model_package_download.py` to accept a file just above 8 GiB and reject a file above 64 GiB.
- Preserved reviewed size equality, streaming byte limits, SHA-256 verification, resume checks, GGUF parsing, and safe publication.
- NOT RUN in this environment: focused Python unittest, backend full suite, `compileall`, `git diff --check`, or a real Hugging Face large-file download/resume. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-31 — Center Discovery loading state

- Updated `desktop/lib/screens/native_inference_screen.dart` so Discovery Models displays a centered page-level loader during catalog searches and device-match recommendation loading.
- Empty state remains available after the request settles and the filtered result set is empty. Pagination uses the same request loading lifecycle.
- Source commits: `87bbba4cf272988243bbd98aafc2edab27b99a1c`, `29622474b380c45b40a529becc6e700f33342e30`.
- NOT RUN locally: `dart format`, focused Flutter tests, `flutter analyze`, full Flutter tests, macOS Debug build, and visual QA. Status: SOURCE UPDATED / VALIDATION PENDING.

## 2026-10-30 — Discovery specialty neon pill styling

- Source and regression tests are synchronized directly on `main`; specialty colors use the twelve approved accents and Discovery labels use dark rounded neon pills with a matching outline and restrained glow.
- Main synchronization commit: `321d6033dbb14036d8a8f905572b4175d12969ee`.
- Regression test source updated for specialty-to-palette mapping and pill surface/border colors.
- Local validation commands NOT RUN: Dart formatting, focused Flutter test, Flutter analyzer, full Flutter tests, macOS Debug build, and visual verification.
- Status: SOURCE UPDATED / VALIDATION PENDING. This entry is not a validation PASS.

## 2026-10-30 — Isolate invalid persisted package journals (VALIDATION PENDING)

- Recovery catches `ModelPackageDownloadError` for an individual persisted task journal and continues scanning. Invalid journals are retained unchanged and excluded from restored task history; strict metadata validation is not weakened.
- Regression test: `test_recovery_skips_invalid_size_journal_and_continues_scanning`, covering `size_bytes=0` alongside a valid journal.
- Source commits: backend `6ca94ae2f9b7a7d3824c5cd6e2e94ffd2702f531`; test `f10feb047282779c8e57fe8c8013493bd476d7ac`.
- NOT RUN here: focused recovery/downloader tests, full backend unittest discovery, compileall, diff check, and live Hugging Face package download. No PASS is claimed.
- Status: SOURCE UPDATED / LOCAL VALIDATION PENDING.
---

## 2026-10-30 — Unified Discovery model filters (VALIDATION PENDING)

- Replaced the adjacent Recommend toolbar button with a single filter menu: Device match, Popular, Most downloaded, and model specialty categories, plus All models.
- Device match calls the existing device-aware recommendation service. Popular sorts by Likes; Most downloaded sorts by Downloads. Specialty filtering uses the canonical task-label resolver. These local sort/filter operations apply to the currently loaded catalog page or device-match result set.
- Added unit coverage for specialty filtering and both sort orders, including preserving source-list order/content.
- Source commits: helper `ab17380772d1f10b8c6f581eb9144edb2ff40d7c`; screen `8537b0785c06debc3b604bc6d0c12e6a617d6982`; tests `22c6b1d58383946976bd6aab3a207dfaf75d3064`.
- NOT RUN: Dart formatting, focused Flutter tests, `flutter analyze`, full Flutter tests, and macOS visual verification. No validation PASS is claimed.
- Status: SOURCE UPDATED / LOCAL VALIDATION PENDING.
---

## 2026-10-30 — Bright compact Discovery task chips (VALIDATION PENDING)

- Reduced task-chip internal padding from 9×5 to 4×2 logical pixels.
- Replaced the darkened gradient stop with two bright accent-to-white tints; task text remains vivid and hue-matched. Unknown-task fallback is lighter.
- Regression tests assert bright gradient luminance, text contrast ordering, semantic accents, and the neutral fallback.
- Source commits: presentation model `d860ffd19f88aa0d6a175a92dd1cdd27908ff7c9`; card UI `c94fbebafcd88a26e64ed0c860ef37a0a925204f`; tests `15845fa2b51d9ab57027cc411bbd68011ad61fea`.
- NOT RUN: Dart formatting, focused Flutter tests, `flutter analyze`, and macOS visual verification. No validation PASS is claimed.
- Status: SOURCE UPDATED / LOCAL VALIDATION PENDING.
---

## 2026-10-30 — Full backend unittest discovery (DEVELOPER-REPORTED PASS)

- Developer ran the full backend unittest discovery suite from `backend/`.
- Result: **2,110 tests passed; 6 skipped; 0 failures** (`Ran 2110 tests in 10.223s`, `OK (skipped=6)`).
- The output was supplied by the developer and was not independently executed in this environment. Skipped tests are not counted as passes.
- This confirms the complete discovered backend unittest suite for the tested local checkout; it does not establish Flutter/Desktop validation, macOS build success, live provider behavior beyond test coverage, or end-to-end model download/generation acceptance.
- Detailed evidence: `docs/history/VALIDATION_BACKEND_FULL_2026-10-30.md`.

---

## 2026-10-30 — Ollama README description boundary fix (DEVELOPER-REPORTED PASS)

- Source change: `_OllamaModelImage.handle_starttag` exits README capture before collecting the next top-level `h1`/`h2` heading. Nested `h3` headings remain part of README capture.
- Regression target: `tests.test_model_catalog.ModelCatalogParsingTests.test_ollama_model_metadata_parser_reads_readme_and_split_size_text`.
- Source commit: `57bf5a4ea760a3b6ddf3ed4798bc3564689ab918`.
- Developer-reported local validation: `python -m unittest tests.test_model_catalog -v` — 35 tests passed; `python -m compileall -q agent/inference tests` — completed without errors; `git diff --check HEAD~5..HEAD` — completed without errors.
- Evidence is the developer-supplied terminal output; it was not independently executed in this environment. This validates the focused model-catalog suite and the listed static checks, not the full backend/desktop application or live provider/UI behavior.
- Status: FOCUSED BACKEND VALIDATION PASS (DEVELOPER-REPORTED); broader project acceptance remains separate.


- Source change: `_OllamaModelImage.handle_starttag` exits README capture before collecting the next top-level `h1`/`h2` heading. Nested `h3` headings remain part of README capture.
- Regression target: `tests.test_model_catalog.ModelCatalogParsingTests.test_ollama_model_metadata_parser_reads_readme_and_split_size_text`.
- Source commit: `57bf5a4ea760a3b6ddf3ed4798bc3564689ab918`.
- NOT RUN here: `cd backend && python -m unittest tests.test_model_catalog -v`; `python -m compileall -q agent/inference tests`; `git diff --check`. These must be run on the developer's local checkout.
- Status: SOURCE UPDATED / VALIDATION PENDING. No test PASS is claimed.

---

## 2026-10-30 — Discovery card task, popularity and publisher metadata (VALIDATION PENDING)

- Changed Backend catalog records to expose task labels and explicit publisher trust tiers. Hugging Face download/Like values use upstream API counters; Ollama counters are parsed from the official public model page when published.
- Changed Flutter Discovery cards to show the task label instead of the provider/library name, include download and Like counters, and show a gold verified icon only for allowlisted publishers/model families. Unknown task/counter values are not fabricated.
- Added regression test source for task classification, compact counters, publisher allowlist behavior, and Ollama page counter extraction.
- NOT RUN in this environment: cd backend && python -m unittest tests.test_model_catalog -v; python -m compileall -q agent/inference tests; git diff --check; cd desktop && dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/models/model_catalog_presentation.dart; flutter test test/models/model_catalog_presentation_test.dart; flutter analyze; full Flutter tests; macOS debug build; live catalog/UI verification. A local checkout attempt (git clone https://github.com/MiladShzDev/workflow.git) failed because this environment could not resolve github.com; GitHub source writes are not local test evidence.
- Source commits are recorded in docs/history/CHANGELOG.md. Status: SOURCE UPDATED / VALIDATION PENDING; not accepted as tested.

---

## 2026-10-30 — Hugging Face expand parameter correction (VALIDATION PENDING)

- Evidence from developer-run `curl`: the basic public models endpoint returned HTTP 200; the catalog request with `expand=sha,cardData,...` returned HTTP 400 and explicitly rejected the comma-joined first value at `expand[0]`.
- Updated backend to pass `expand` as a list so HTTPX emits repeated query parameters; updated the regression assertion to require the list of individual properties.
- NOT RUN here: `cd backend && python -m unittest tests.test_model_catalog -v`, `python -m compileall -q agent/inference tests`, `git diff --check`, live repeated-parameter curl, and running-app verification. Status: SOURCE UPDATED / VALIDATION PENDING; no PASS is claimed.

## 2026-10-30 — Discovery metadata extraction correction (VALIDATION PENDING)

- Added regression source for official Ollama search host, README-section description extraction, split HTML-node size parsing, Hugging Face explicit field expansion, missing-revision resolution, and pinned GGUF tree-size fallback.
- Added Flutter card fallback to `recommended_artifact.size_bytes` and provider-specific `size_label` display.
- NOT RUN: `cd backend && python -m unittest tests.test_model_catalog -v`; `python -m compileall -q agent/inference tests`; `git diff --check`; Flutter `dart format`, `flutter analyze`, and tests; macOS packaging/build; live requests against both providers; UI verification in a running app.
- Latest source/test commits: backend `3323d34b7721a8395cc3c2e95774d7f02fd849ad`, Flutter `a306deb6e241a8a7bc2a85e7f685f3c1d5ab3030`, tests `1c9c616bf0378466412fecff3695d7c6fcbfa3d9`. No validation PASS is claimed. Existing running debug backend processes must be restarted; release app must be rebuilt/reinstalled to consume the packaged backend source. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Discovery model display metadata enrichment (VALIDATION PENDING)

- Added backend regression source for Hugging Face model-card descriptions, pinned-revision aggregate GGUF size, Ollama model-page descriptions, and human-readable size parsing.
- Validation commands NOT RUN in this environment: `cd backend && python -m unittest tests.test_model_catalog -v`; `python -m compileall -q agent/inference tests`; `git diff --check`; Flutter `dart format`, `flutter analyze`, and relevant tests; desktop visual verification for both provider selections.
- Source commits: `51636b3f3851c9b3c640a9a9a8ff087ac97a9e69`, `103d87da3a51ef0fab41ac26faaa2232cf9ec4ef`, `6ed3a3a3121e39271ffdf3d065d77a7989d8fed9`, `e7ee2174be4157a5824ed72038cf7a2cc22689fc`, `80bfdbb882006d826717e3c2152aac4980217ae0`.
- No PASS is claimed. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Expand Discovery model imagery and cyberpunk fallback (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery now checks the publisher's `cardData.thumbnail` first, then reads the public model README and extracts the first declared HTML image, Open Graph image, or Markdown image (including relative paths).
- Ollama model pages now support model-scoped `img`, `og:image`, and `twitter:image` declarations, while preserving the exact model asset-path restriction.
- Discovery cards without a working upstream image now render a custom neural-core/circuit cyberpunk illustration with deterministic per-model accent variation instead of a large initial. This artwork is a fallback, not represented as publisher artwork.
- Regression coverage added for model-card HTML metadata and relative image paths; thumbnail-search tests isolate the README enrichment request.
- Local Python tests, Dart formatting, Flutter analyzer/tests, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.
- Source commits on `main`: backend extraction `76608f821f5408a965e5beee5035b9e4905d93f8`, parser hardening `9f82baeaab03a8bb3741495a4ffb23860938f863`, tests `08e9aa3f94fac30c6f44ab829b411f87d8d79c9d`, Discovery artwork `84fba1188ced8a8ea5dae917f2a5da2acf3918c4`.

---

## 2026-10-30 — Display real model catalog thumbnails (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery now passes through a model card's documented `thumbnail` metadata as `thumbnail_url`, accepting HTTPS URLs only.
- Ollama Discovery now reads each result's public model page with bounded concurrency and extracts only images hosted under that model's own `/assets/library/{model}/` path. Missing or unavailable upstream images are omitted; they are not replaced with a shared fake model image.
- Desktop cards render upstream thumbnails when available. The no-image/error fallback is now a model-specific monogram instead of the same cyberpunk illustration for every card.
- Added regression tests for valid/invalid Hugging Face thumbnail URLs, model-scoped Ollama image extraction, and image enrichment.
- Local Python tests/compileall, Dart formatting, Flutter analyzer/tests, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.
- Implementation commits on `main`: backend `b9e82c1c38d64a375155297a12350133c48dd426`, desktop `851113499881f53c20890ad55c59f291814ad349`, regression tests `c179f617be9aeb18698286bab5b9ebfaa2dff29d`.

---

## 2026-10-30 — Keep Discovery pagination controls fixed and icon-only (SOURCE UPDATED; VALIDATION PENDING)

- Reserved a stable results viewport sized for the eight-card page at the active responsive column count. The centered page-navigation loader occupies that viewport, keeping the pagination controls at the same vertical position rather than moving directly below the loader.
- Previous/Next controls are always rendered in Discovery mode, including when there are no results, and use chevron icons only. Their enabled state follows the current page and next-page availability; the page number remains visible.
- Source code commit on `main`: `6d59b83289e02efeefc12ba5a272ad3e5c6edd0b`.
- Local Dart formatting, Flutter tests/analyzer, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Discovery pagination loading feedback (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a centered progress indicator in the Discovery results area while navigating to another catalog page. The Search button always retains its magnifying-glass icon and has no loading spinner; other independent detail/download indicators are unchanged.
- Source commit: `28e5e6ac109c3f5304cffc75adc19b77b525ad0a`.
- Not run for this change: `dart format`, focused/full `flutter test`, `flutter analyze`, and desktop visual verification. Status: SOURCE UPDATED / VALIDATION PENDING; not accepted.

---

## 2026-10-30 — Hugging Face and Ollama Discovery pagination (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Replaced Hugging Face offset-only discovery with the upstream Link/rel="next" cursor contract. Backend validates the next-link host/path before extracting the opaque cursor; Flutter stores cursors by visited page so Previous/Next navigation is stable.
- Updated Ollama search to request its 1-based upstream page and continue across the 20-model boundary when the UI's 8-card page plus look-ahead item spans two upstream pages.
- Added backend regression coverage for Hugging Face next-cursor extraction/validation, API cursor forwarding, Ollama upstream page selection, and cross-boundary continuation. Updated the Flutter service test for cursor requests and response metadata.
- Source commit on `main`: `d1c62e62b8eb2a06d3c1172ef43f1cce4b8fe939`.
- Not run in this environment: Python unittest suites, compileall, Dart format, flutter analyze, flutter test, live Hugging Face/Ollama pagination, and macOS Debug build. A local git clone attempt could not resolve github.com; this is an environment limitation, not a passing validation result. Status: SOURCE UPDATED / VALIDATION PENDING; not accepted.

---

## 2026-10-30 — Discovery recommendations consolidated into filter (SOURCE REVIEW; LOCAL VALIDATION PENDING)

- Removed the separate recommendations grid. The recommendation icon now toggles a recommendation-only view in the existing Discovery model grid; search actions follow the active mode and recommendations load on demand.
- Source commit: `a8d58074ae1abef519099a3cc2e10804c342bd96`.
- No local `dart format`, `flutter analyze`, `flutter test`, or desktop visual verification was run for this change. Validation remains PENDING.

---

## 2026-10-30 — Discovery toolbar button size correction (SOURCE REVIEW; LOCAL VALIDATION PENDING)

- Reduced both icon-only toolbar buttons to 44×44 while retaining the search field at 52 px high. Button callbacks, loading indicators, and tooltips are unchanged.
- Source commit: `f1f6c0dc5438f66ccec4cab429369ac04b259e21`.
- `dart format`, `flutter analyze`, `flutter test`, and desktop visual verification have not been run for this change. Validation remains PENDING.

---

## 2026-10-30 — Discovery filter interaction polish (SOURCE REVIEW; LOCAL VALIDATION PENDING)

- Removed the filter trigger's visible container/border and configured its hover/pressed overlay to transparent. Simplified the popup options to text-only rows; the active option uses the primary text color and stronger weight instead of radio controls.
- Source commit: `f53f169814ae7a11eac4197c2e6647f8e545f4b5`.
- `dart format`, `flutter analyze`, `flutter test`, and visual verification have not been run here. Local validation remains pending.

---

## 2026-10-30 — Compact Discovery library filter (SOURCE REVIEW; LOCAL VALIDATION PENDING)

- Repository source inspection confirmed the previous `DropdownButtonFormField` selector and the existing provider-switch search flow.
- Updated `desktop/lib/screens/native_inference_screen.dart` to use a compact filter icon with the active library name and a narrow two-item vertical popup. The selected provider is indicated in the popup; switching providers retains the existing stale-state reset, pagination reset, and conditional search behavior.
- Source commit: `bed11c27ebcefd85ad3635011cec8ba667c93e32`.
- Validation not run in this environment: `dart format`, `flutter analyze`, `flutter test`, and macOS visual verification. Developer-local validation is required; status is **PENDING**, not PASS.

---

## 2026-10-30 — Developer-reported backend Python validation

- Targeted Hugging Face package downloader and recovery suites: **6 tests passed**. Coverage shown includes revision-scoped storage, duplicate/oversized metadata rejection, path traversal and invalid hash rejection, symlinked model-store rejection, interrupted-task recovery with partial-byte retention, and symlinked journal rejection.
- `python -m compileall -q api agent/inference tests`: completed successfully; no compile errors were reported.
- Full backend discovery: **2083 tests passed; 6 skipped** (`Ran 2083 tests in 9.933s`, `OK (skipped=6)`). Skipped tests are not counted as passes.
- Results are developer-provided from the local backend virtual environment and were not independently reproduced here. These results strengthen backend unit/contract and syntax-validation evidence but do not establish live Hugging Face network transfer, process-restart integration beyond the tested recovery fixtures, or actual model loading/generation in the desktop app. Native Inference / Phase 25.7 remains **PARTIAL / NOT ACCEPTED**.

---

## 2026-10-30 — Developer-reported formatting, analyzer, Flutter tests, and macOS Debug build

- `dart format lib test`: 81 files checked; 78 files formatted.
- `dart format --output=none --set-exit-if-changed lib test`: 81 files checked; 0 changed. Formatting check passed.
- `flutter analyze`: 63 info-level diagnostics, with no errors or warnings. Analyzer completed but is not info-free.
- `flutter test`: 407 tests passed (`00:09 +407: All tests passed!`).
- `flutter build macos --debug`: succeeded; artifact reported at `build/macos/Build/Products/Debug/desktop.app`.
- Results are developer-provided local evidence and were not independently reproduced here. This does not establish real package recovery or real in-app generation. Native Inference / Phase 25.7 remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Developer-reported full Flutter test pass and analyzer without errors

- Developer ran `flutter analyze` from `desktop/`: completed with **14 info-level diagnostics**, no `error` or `warning` diagnostics. The remaining findings are style-only: `use_null_aware_elements` at `native_inference_screen.dart:1633`; four `unnecessary_string_escapes` findings in `webview_bridge_service.dart`; and nine `prefer_interpolation_to_compose_strings` findings in `webview_bridge_service_semantic_extraction_test.dart`.
- Developer ran `flutter test`: **407 tests passed**, final output `00:08 +407: All tests passed!`.
- These are developer-provided results and are recorded as such; they were not independently executed in this environment. The output does not include `dart format --output=none --set-exit-if-changed lib test` or `flutter build macos --debug`.
- No claim is made for macOS build, live model download/resume/restart integration, or real in-app generation. Overall Native Inference / Phase 25.7 remains **PARTIAL / NOT ACCEPTED** pending those acceptance gates.

---

## 2026-10-30 — Follow-up analyzer retest evidence and cleanup (RETEST REQUIRED)

- Developer ran `flutter analyze` after pulling `f96ffa09...`; report: 31 diagnostics, no `error` entries, one `unused_element` warning for `_selectCatalogArtifact`, and remaining infos including style/deprecation notices.
- Removed the unused helper, updated dropdowns to `initialValue`, simplified interpolation/null handling, added braces to the backend identity guard, and migrated deprecated MethodChannel test mocks to `TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler`.
- Source commits: `1a06bc308d435eb4a79ef5b7e4765f02e8ce85a2`, `19be81338f5016973b2b6c96c576c4546f37ea5c`, `10091411e8604785267ddb1cc376e7fd88c44358`, `6d9f38979da5c9deb6bf61e971bed240f7b9f163`.
- No post-cleanup format/analyzer/test output is available. Existing 31-diagnostic evidence is pre-cleanup and cannot be treated as validation of current HEAD. Flutter tests and macOS build remain unverified. Status: PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Developer-reported Flutter analyzer findings and source correction (RETEST REQUIRED)

- Developer supplied `flutter analyze` output for the pre-fix checkout: 70 issues, including parser errors beginning around `native_inference_screen.dart:1758`, unresolved package lifecycle methods/painter references, and additional info/warning diagnostics.
- Root cause confirmed in the repository source: the `build()` method's `_pageContent(...)` invocation and enclosing widget tree had been truncated before the package task methods. Restored the missing required arguments and widget/class boundary in commit `d36a2087e1425491976b00b27dc3b8a0bb8c8d54`.
- This is a source-level correction only. The analyzer output was collected before the fix; no post-fix formatter, analyzer, Flutter tests, backend tests, or macOS build result has been supplied or executed here.
- Required developer retest from `desktop/`: `dart format --output=none --set-exit-if-changed lib test`, `flutter analyze`, then `flutter test`. Capture the complete new output. Status: PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Hugging Face package download UI and inventory (SOURCE UPDATED; VALIDATION NOT RUN)

- Implemented desktop package-task start/status/cancel calls, aggregate progress ring, Stop action, and Download/Resume action for the complete pinned GGUF file set.
- Implemented atomic package completion metadata and inventory discovery restricted to completed package directories. Partial artifacts are not inventory entries; completed downloads remain `ready=false`, `model_loaded=false`, and `generation_enabled=false`.
- Added download hardening: symlink rejection for resume manifest/completion marker, mandatory known file sizes, 64 GiB aggregate cap, corrupt partial cleanup, and progress update for already verified files.
- Commits: `ff029e123fe80a8a81ea3f226dc18a036b00aed5`, `fbeabe3dad5920ca1a6db70d49f5143f71c73b27`, `68e1f4ea8bf33c07fb21087c60399fa620b3f4b4`, `4b1ba0116b9243e0102abf41f61e2553e4629e0d`.
- Not run: Python tests, Flutter format/analyze/tests, macOS build, API integration tests, live Hugging Face multi-file transfer, cancellation/resume test, and backend-restart recovery test.
- Outstanding: task state is in-memory; after restart the user must re-submit the same pinned package to resume retained bytes. GGUF parsing/preparation and Ready registration are not implemented. Status: PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Hugging Face discovery action state and selection clarity (SOURCE UPDATED; VALIDATION PENDING)

- Replaced the misleading `Review & download` card label with `View GGUF files`; model cards now show a spinner only for the repository whose details are loading.
- Prevented an older asynchronous model-detail response from overwriting the currently selected repository's detail/error state.
- Replaced the per-file icon-only action with `Select file`. Selecting a file populates the existing verified-download form; it does not bypass pinned metadata review, SHA-256 checks, explicit consent, or managed-storage readiness.
- Source commits: `5e3836dbb2c66fa46f186daf959619d92abf4d39`, `c96d03f1895f78ef54fbda45b04ff9541b1bf60a`.
- Flutter format, tests, analyzer, macOS build, and a real Hugging Face download have not been run here. Status remains FIX COMMITTED / VALIDATION PENDING.

---

## 2026-10-29 — Flutter analyzer follow-up: model discovery action (SOURCE FIXED; LOCAL REVALIDATION PENDING)

- Developer-reported `flutter analyze` output identified one compile/analyzer error: `tooltip` is not a supported named parameter for `TextButton.icon` at `native_inference_screen.dart:880`.
- Removed that argument and simplified the image error-builder underscore parameters in commit `4fdde4a90ca333d49ef941cd6c1c5b480d5939c9`.
- The supplied analyzer output also contains info-level lints across the screen, backend supervisor, WebView bridge, and tests. These unrelated findings were not mass-edited in this focused fix.
- No analyzer, formatter, Flutter tests, or macOS build were run by the assistant. Re-run `flutter analyze` locally to verify the error is gone and capture the remaining diagnostics. Status: FIX COMMITTED / VALIDATION PENDING.

---

## 2026-10-29 — Discovery catalog defaults and pagination (VALIDATION PENDING)

- Added a default initial catalog query, editable provider-specific search, and backend offset pagination with 8 visible models per page.
- Both providers request one extra model to determine whether Next should be enabled.
- No tests, analyzer, or macOS build were run by the implementation agent after this change.
- Validate live catalog connectivity for both providers, pagination beyond the first page, and searches for known model IDs. Check errors are visible when upstream catalogs are unavailable.

---

## 2026-10-29 — Local AI backdrop and back navigation (VALIDATION PENDING)

- Replaced the Local AI-specific turquoise gradient with the shared `MyAgentBackdrop` used by the main app.
- Added a visible “Back to MyAgent” control at the top of the content area using route pop navigation.
- Not validated locally after this change; run Dart format, targeted Flutter tests, analyzer, and macOS Debug build. Visual contrast on the shared dark backdrop must be checked in the running app.

---

## 2026-10-29 — Reference-matching UI refinement pass (VALIDATION PENDING)

- Code changes on `main`: responsive two-column system/runtime facts, compact storage actions, reference-aligned teal gradient, smaller mint engine cards, and a local neon illustration fallback for model cards without provider thumbnails.
- Visual intent was checked against the four supplied screenshots. No rendered app screenshot was available to verify pixel-level parity after this change.
- Not run after this pass: `dart format`, `flutter test`, `flutter analyze`, `flutter build macos --debug`. The previous user-reported run had 23 service tests passing and a successful Debug build before this pass; those results do not validate these latest UI changes.
- Known remaining visual gap: the exact cyberpunk source artwork from the reference is not bundled; a procedural fallback is used instead. Status remains PARTIAL / NOT ACCEPTED.

## 2026-10-29 — Hardware & Model Tuning controls (VALIDATION PENDING)

- Fifth rail destination now exposes the hardware tuning view. Local prompt was moved into Downloaded Models so it remains reachable without consuming the hardware-settings dot.
- API supports validated `threads` (1–64), `gpu_layers` (0–999), and `context_size` (512–32768), forwarded to llama.cpp CLI flags. Desktop service sends those values; tests added for the request payload and backend flag/range behavior.
- Not run here: Python unittest, Flutter tests, Dart formatting, Flutter analyzer, macOS Debug build, and rendered screenshot comparison. UI settings are currently in-memory only. CPU percentage is an approximate mapping to logical processor threads, not an enforced process CPU quota. GPU support and layer offload require runtime/device validation. Engine/driver installation remains unavailable in this build.

## 2026-10-29 — Discovery card actions connected (VALIDATION PENDING)

- Wired Ollama Discovery cards to the existing confirmation-gated local pull action. Hugging Face artifact selection reveals the existing review, digest, consent, progress and cancellation workflow without requiring a separate legacy top-level section.
- Static source inspection only: the two edited Dart files have balanced delimiter counts; this is not a Dart parse or compile test. Local Flutter tests, analyzer, formatting and macOS rendering remain unverified.
- Exact reference artwork is not bundled yet, so model cards may still display metadata thumbnails or the generic fallback. Do not mark visual acceptance PASS before capturing and comparing the app at the reference viewport.

## 2026-10-29 — Reference-driven Local AI Setup layout (VALIDATION PENDING)

- Source updated on `main` to show distinct System & Inference Engines, Model Storage, Discovery Models, Downloaded Models, and local prompt views behind a five-dot navigation rail. Provider selector moved into the Discovery heading; engine cards are now responsive cards rather than a vertical list.
- Reference inspection confirms the supplied screenshots show four views with the same teal-to-dark-green background, inactive pale circular nav markers, a cyan active marker, dark headings, mint translucent cards, and large model image regions. The fifth marker is assigned to the existing local prompt feature as an implementation inference.
- Not run by the assistant: Dart formatting, Flutter tests, Flutter analyzer, macOS Debug build, and rendered screenshot comparison. Model artwork is still not bundled; image fallback remains in use where metadata has no thumbnail. Therefore visual fidelity is unverified and acceptance remains blocked.
- Required local commands are listed in the handoff response; do not mark this entry PASS until outputs and matching-viewport screenshots are reviewed.

## 2026-10-29 — Local AI Setup visual redesign pass (VALIDATION PENDING)

- Source changes: teal/green gradient screen, light mint model-card surfaces, image slot with metadata-backed HTTPS thumbnails/fallback, dark typography, and contrast updates for device/storage status rows; bundled engine cards were aligned with the new visual palette.
- Automated/local validation was not run by the assistant. No PASS is claimed for Dart formatting, Flutter tests/analyzer, macOS Debug build, or visual comparison against the four supplied screenshots.
- Required local validation commands:
  - `cd ~/Documents/Develop/myagent/desktop && dart format --output=none --set-exit-if-changed lib/screens/native_inference_screen.dart lib/screens/bundled_inference_engines_section.dart`
  - `cd ~/Documents/Develop/myagent/desktop && flutter test test/native_inference_service_test.dart`
  - `cd ~/Documents/Develop/myagent/desktop && flutter analyze`
  - `cd ~/Documents/Develop/myagent/desktop && flutter build macos --debug`
- Visual acceptance is still pending. Exact cyberpunk artwork parity requires adding the approved reference artwork as a tracked asset or providing actual thumbnail URLs from trusted model metadata; the fallback is intentionally not presented as the reference artwork.

---

## 2026-10-29 — Model cards/pagination and managed storage path editor (SOURCE UPDATED; VALIDATION PENDING)

- Added a responsive reusable grid card for managed GGUF inventory, local Ollama installed models, Hugging Face/Ollama discovery results, and advisory recommendations.
- Added page-size enforcement at 20 cards, next/previous controls, and page reset when search results or provider selection changes. Compatibility uses explicit metadata only; absent metadata is shown as Unknown and does not receive a green compatibility border.
- Added an Edit storage location dialog and `NativeInferenceService.updateManagedStoragePath`, using the backend's existing `POST /api/v1/native-inference/storage/path` contract. The service rejects non-absolute paths before network access and checks `files_moved=false` in successful responses.
- Added focused Dart service tests for the storage-path update request/response and invalid relative path.
- Static source inspection only. Tests, analyzer, formatting, backend validation, `git diff --check`, and macOS Debug build have NOT been run by the assistant. The repository connection provides source editing, not the developer's local Flutter/macOS runtime. Contract remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Local AI setup three-section UI grouping (SOURCE UPDATED; VALIDATION PENDING)

- Updated `desktop/lib/screens/native_inference_screen.dart` so the screen's three top-level content sections are `System & Inference Engines`, `Model Storage`, and `Models`.
- Moved runtime status, device information, and the bundled-engine inventory under System & Inference Engines; grouped managed storage under Model Storage; grouped discovery, model acquisition, and local generation controls under Models.
- Removed the former top-level Readiness, This device, Backend connection, and Setup status section wrappers. The old controls remain nested within the three required sections; this change is a structural UI refactor, not proof that all card-grid, pagination, compatibility, or lifecycle requirements in the contract are complete.
- Static source check: fetched the committed file from GitHub and confirmed each required top-level section wrapper occurs once. This is not a Dart parser or Flutter test.
- Validation NOT RUN in this environment: `flutter test test/native_inference_service_test.dart`, `flutter analyze`, `git diff --check`, and Debug macOS build. Do not infer a PASS from the source inspection. Three-section contract remains PARTIAL / NOT ACCEPTED pending local validation and remaining contract requirements.

---

## 2026-10-29 — Debug Desktop real GGUF generation (DEVELOPER-REPORTED PASS)

- Evidence: developer supplied a screenshot of the actual MyAgent Debug Desktop `Try a local model` screen.
- Selected model: `dolphin3-ollama.gguf` (UI displayed 4.6 GB).
- Submitted prompt: `Reply with exactly: MYAGENT_DESKTOP_OK`.
- Observed `Model response`: exactly `MYAGENT_DESKTOP_OK`.
- Combined with previously recorded local results (7/7 focused GGUF tests, compileall and `git diff --check` without reported errors, real API response `MYAGENT_NATIVE_OK`, and status `verified_for_generation=true` / `ready_for_generation=true`), this verifies the tested macOS Debug Desktop local-model generation path.
- Evidence is developer-supplied, not independently executed by the assistant. No Release build or release testing was performed. This is Native Inference smoke-test acceptance only; broader Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-29 — Real GGUF API generation and status readiness (DEVELOPER-REPORTED PASS; DESKTOP UI PENDING)

- Developer ran `POST /api/v1/native-inference/gguf/generate` against the running local backend with `dolphin3-ollama.gguf`; response was `status=completed`, `model_loaded=true`, and `response=MYAGENT_NATIVE_OK`.
- Immediately afterward, `GET /api/v1/native-inference/status` returned HTTP-success JSON with `runtime.supported=true`, `runtime.verified_for_generation=true`, and `runtime.ready_for_generation=true`; `signature_verified=true`, `artifact_digest_verified=true`, and `runtime_acquisition_enabled=false`.
- The same-process sequence confirms that successful non-empty generation updates the readiness flag and the status endpoint reports it correctly. The earlier false values were observed before a successful generation in that backend process; no source change was required for this discrepancy.
- Remaining validation: real generation from the Flutter Debug Desktop UI. Phase 25.7 remains OPEN / NOT ACCEPTED until the in-app path is demonstrated.

---

## 2026-10-29 — Real GGUF API generation after stdout cleanup (DEVELOPER-REPORTED PASS; UI PENDING)

- `python -m unittest tests.test_gguf_inference -v`: 7 tests passed.
- `python -m compileall -q api agent/inference tests`: completed without reported errors.
- `git diff --check`: completed without reported errors.
- Real POST to `/api/v1/native-inference/gguf/generate`: HTTP 200; JSON reported `status=completed`, `generation_enabled=true`, `model_loaded=true`, and `response=MYAGENT_NATIVE_OK`.
- These are developer-provided local results, not independently executed in the assistant environment. The API path is verified by the supplied evidence. Still required: GET `/api/v1/native-inference/status` and generation from the actual Debug Desktop UI. Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-29 — GGUF API generation and output parser (PARTIAL EVIDENCE; PARSER RETEST PENDING)

- Developer-reported command: `python -m unittest tests.test_gguf_inference -v`; result: 5 tests passed on the revision before the output-parser change.
- Developer-reported commands `python -m compileall -q api agent/inference tests` and `git diff --check` completed without reported errors on that earlier revision.
- Developer-reported real API request to `/api/v1/native-inference/gguf/generate`: HTTP 200, `status=completed`, `generation_enabled=true`, `model_loaded=true`; response included `MYAGENT_NATIVE_OK` but also CLI banner, echoed prompt, timing statistics and exit text.
- Added response extraction and two regression tests to address that output pollution. Those changes have not yet been locally validated; no PASS is claimed for the new parser revision. App/UI and status endpoint verification remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-29 — Direct bundled llama-cli smoke test; adapter compatibility fix (PARTIAL EVIDENCE)

- Developer-reported command used the bundled Debug executable and `dolphin3-ollama.gguf`, with `--model`, `--prompt`, `--n-predict 16`, `--no-display-prompt`, `--simple-io`, and stdin redirected from `/dev/null`.
- Observed output contained `MYAGENT_NATIVE_OK`; CLI exit code was `0`. The CLI identified build `b11669-620d2225c`.
- Negative compatibility evidence: adding `--no-conversation` yielded `error: invalid argument: --no-conversation`, exit code `1`.
- Source fix on main removes `--no-conversation` and preserves `stdin=asyncio.subprocess.DEVNULL`; test now asserts the unsupported flag is absent. Commits: `17e39fa9510b5598848c07f6b23c14aca5f4f1b0`, `0d0f9e8df6b66dda1608be9fed8bafe0e9ce3125`.
- Not yet validated: focused Python unit test after the latest change, API generation request after pulling it, and app/UI generation. This is partial CLI evidence only; Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-29 — GGUF CLI interactive-stdin hang (SOURCE UPDATED; VALIDATION PENDING)

- Evidence supplied from local macOS: the real-model HTTP request timed out after 300 seconds with no response. Sampling the child process showed its main thread waiting in cli_context::run -> ui::user_turn::read_input -> console::readline -> std::getline -> getchar.
- Source fix: GGUFInferenceService now adds --no-conversation and stdin=asyncio.subprocess.DEVNULL; focused regression assertions were added.
- Commits: source 737a3da28a31d2ee00cdc29d7aa89b3bbe555662; tests a01a23d15aa6576b5a0527ea66ba597fe7c31d70.
- Required local validation (not yet run / no PASS claimed): cd backend && python -m unittest tests.test_gguf_inference -v; then python -m compileall -q api agent/inference tests; then git diff --check. After those pass, retry a real request through the Debug app's bundled runtime and inspect /api/v1/native-inference/status for generation verification. Keep Phase 25.7 OPEN until non-empty real-model output is observed.

---
## 2026-10-29 — Local GGUF import temporary-suffix correction (VALIDATION PENDING)

- Source change: `backend/agent/inference/local_model_importer.py` now creates temporary files ending in `.partial.gguf`, matching the parser's required `.gguf` final suffix while retaining the temporary marker.
- Regression source: `backend/tests/test_native_inference_storage_api.py` asserts the parser receives a path ending in `.partial.gguf`.
- Validation status: **NOT RUN by the assistant**; this environment does not contain the project checkout or its backend virtual environment. Required developer-local commands:
  - `cd backend && python -m unittest tests.test_native_inference_storage_api -v`
  - `python -m compileall -q api agent/inference tests`
  - `git diff --check`
- No PASS is claimed. After these checks pass, retry the local GGUF import once. Import success alone does not establish real model generation; Phase 25.7 remains **OPEN / NOT ACCEPTED**.

---

## 2026-10-29 — Batch A: developer diff review (TRIAGE COMPLETED; LOCAL DATA PRESERVED)

- Reviewed the developer-supplied local diffs. Three files under `backend/data/requests/` show persisted request records transitioned to `failed` with reason `Execution interrupted by process restart`; because these are runtime-state files and no test-fixture ownership was established, do not commit or reset them as part of Batch A.
- The 18 untracked files under `backend/data/conversations/` are local conversation records. Their contents were not inspected or uploaded; preserve them as local user/runtime data and keep them out of commits.
- `desktop/analysis_options.yaml` adds exclusions for `build/**` and `macos/**`. Do not retain this change merely to suppress diagnostics; the supplied analyzer output had 19 info-level findings, and no evidence established that these exclusions are needed. It remains local pending the developer's intent.
- `desktop/pubspec.yaml` on remote `main` already declares `flutter_html`, `html`, `markdown`, and `url_launcher`; the local lockfile additions and `url_launcher_macos` generated registrant entry are consistent with resolving/registering declared dependencies. They are generated/local dependency state and should be regenerated/validated with Flutter tooling rather than hand-edited or selectively committed without checking the full local diff.
- No user working-tree files were reset, overwritten, or committed. Batch A's review/triage is complete, but local dependency regeneration and validation remain developer-side tasks. The previously reported 20 focused Flutter tests and 19 analyzer infos remain developer-reported evidence; no backend tests, macOS build, or real-model inference were run. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Batch A: focused validation and working-tree triage (PARTIAL; local diff review pending)

- Developer-reported on checkout `e86cf64c8c5775ba34dae0ad7880537d0c9b0af9`: `flutter test test/native_inference_service_test.dart` completed with `00:01 +20: All tests passed!`. The current `main` source tree is based on that code commit; the newer `629378237ec62e5d661d96f919889ebce5fd4ad8` commit only records validation documentation.
- Developer-reported `flutter analyze` completed with 19 info-level diagnostics and no errors shown in the supplied output. Analysis is not clean; style/deprecation infos remain.
- Developer-reported `git diff --check HEAD~4..HEAD` emitted no output. This is recorded as reported evidence for that range, not as an independently executed check.
- The reported working tree contains local modifications to `backend/data/requests/request-state-persistence-failure-cancel.json`, `backend/data/requests/request-state-persistence-failure-response.json`, `backend/data/requests/request-transition-test.json`, `desktop/analysis_options.yaml`, `desktop/macos/Flutter/GeneratedPluginRegistrant.swift`, and `desktop/pubspec.lock`, plus untracked `backend/data/conversations/`. Their local diffs are not visible through the remote repository view. They were not reset, overwritten, or included in this documentation commit; the untracked data is to be preserved pending review.
- Batch A is **PARTIAL**, not PASS: the local dirty diffs still need review from the developer checkout before deciding whether any changes are test artifacts, generated files, dependency updates, or intentional edits. No backend test suite, macOS build, or real-model generation evidence was supplied. Phase 25.7 remains **OPEN / NOT ACCEPTED**.

## 2026-10-28 — Developer-reported Flutter validation on prior main revision (EVIDENCE RECORDED; LATEST COMMIT RETEST REQUIRED)

- Developer reported `flutter test test/native_inference_service_test.dart` passed with `00:01 +20: All tests passed!` after pulling `51aac67a`.
- Developer-reported `flutter analyze` completed with 19 info-level issues, including interpolation/style suggestions, flow-control braces, string escapes, deprecated mock-handler usage, and string composition preferences. Analyzer is not clean; this output does not itself establish a compile failure.
- The attempted `cd desktop` failed because the shell was already in the `desktop` directory; the subsequent relative Flutter commands ran from that existing directory.
- No visible output was provided for `git diff --check HEAD~4..HEAD`, so its result is not recorded as passed.
- This evidence is for the checkout at `51aac67a`, not the later runtime-warning fix `e86cf64c8c5775ba34dae0ad7880537d0c9b0af9`. Retest the latest `main` before attributing validation to that commit. macOS real-model generation was not demonstrated. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Correct Local AI Setup runtime warning (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Fixed the Setup status warning so it no longer says the bundled runtime is unverified after integrity verification has succeeded. Before a successful non-empty generation, the warning now distinguishes “Runtime integrity verified; generation not yet proven” from “Bundled runtime not yet verified”.
- The prompt gate remains based on the backend's `runtime.supported` integrity-verification signal; the readiness label remains based on `runtime.ready_for_generation`. Runtime acquisition stays controlled by the backend response and fail-closed policy.
- Validation in this environment: repository source/contract inspection only. Flutter tests, analyzer, backend tests, macOS build, and real-model generation were not run. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Fix first-generation UI gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Local AI Setup now derives bundled-runtime integrity and generation readiness from backend status instead of hardcoding both as false. The first prompt is enabled after integrity verification, while successful non-empty generation remains a separate readiness signal; this removes the circular gate that otherwise prevents the first generation attempt.
- After a successful prompt, Desktop refreshes backend status so the readiness label reflects the backend's recorded generation verification. Device engine status now reflects integrity verification rather than requiring a prior generation.
- Source commits: `d7c3589b2e739ee4f30048770d88ea641fc7f353`, `a8a3a71e2d8786d281f00f1993162c3bc177dc99`. Flutter tests/analyzer and target-macOS inference have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

Validation evidence: source inspection only. Required local commands: `flutter test test/native_inference_service_test.dart`, `flutter analyze`, and `git diff --check HEAD~1..HEAD`; then exercise the first real prompt on target macOS. No PASS is claimed by this source update.

## 2026-10-28 — Fix first-generation UI gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Local AI Setup now derives bundled-runtime integrity and generation readiness from the backend status contract instead of hardcoding both as false.
- The first prompt is enabled when the bundled runtime has passed integrity verification; successful non-empty generation remains a separate readiness signal, avoiding the circular gate where the first generation could never be attempted.
- Runtime acquisition visibility follows the backend status payload. Source commit: `d7c3589b2e739ee4f30048770d88ea641fc7f353`.
- Flutter tests/analyzer and target-macOS inference have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

Validation evidence: source inspection only. Required local commands: `flutter test test/native_inference_service_test.dart`, `flutter analyze`, and `git diff --check HEAD~1..HEAD`; then exercise the first real prompt on target macOS. No PASS is claimed by this source update.

## 2026-10-28 — Download task retention race fix (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Fixed bounded-history pruning so the task that has just transitioned to a terminal state is protected from immediate eviction. This avoids losing the task ID from status history when the retention limit is reached.
- Added a regression test simulating a newly completed task at the retention boundary.
- Local backend tests, compileall, Flutter tests/analyzer and `git diff --check` have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Desktop download progress and Stop control (VALIDATION PENDING)

- Desktop service adds start/status/cancel calls for the backend Hugging Face task API. The screen polls backend byte counts and shows progress only when the backend supplies a valid total; otherwise it uses indeterminate progress. Stop requests real backend cancellation.
- Added Flutter service tests for task start, progress status and cancellation.
- Not run locally by the assistant: Flutter focused tests/analyzer, backend manager/API tests, compileall and diff check. Validate the UI/backend contract after pulling the commit.
- Cancellation and task records are process-local; process-restart recovery is not implemented. The legacy synchronous endpoint remains for compatibility.
- Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Cancellable Hugging Face download task API (VALIDATION PENDING)

- Source changes add `backend/agent/inference/hugging_face_download_tasks.py`, downloader byte-progress callbacks, and `POST/GET/DELETE /api/v1/native-inference/hugging-face/download-tasks` lifecycle endpoints (plus task-specific GET/DELETE).
- New tests cover manager progress snapshots, completion, cancellation, duplicate active task rejection, a two-task concurrency bound, API start/list/get/cancel behavior, and missing-task 404 handling.
- Not run locally by the assistant: backend unit tests, API regression suite, compileall, Flutter tests/analyzer and diff check. Do not mark this batch PASS until local evidence is supplied.
- The manager is process-local/in-memory; backend restart recovery is not implemented. Existing synchronous download endpoint remains unchanged in intent. Flutter progress ring and Stop action are not wired in this batch.
- Phase 25.7 remains OPEN / NOT ACCEPTED; no real-model inference is established.

## 2026-10-28 — Local GGUF import focused validation (DEVELOPER-REPORTED PASS; ANALYZER WARNINGS REMAIN)

- After commit `ba841eae03229471394818e233fdd3fd9e20e34d`, developer-reported command `python -m unittest tests.test_native_inference_storage_api tests.test_native_inference_api tests.test_model_artifact_downloader -v`: **42 tests passed** in 1.057 seconds, `OK`.
- Developer-reported `python -m compileall -q api agent/inference tests` returned to the shell prompt without a reported error.
- Developer-reported `flutter test test/native_inference_service_test.dart`: **18 tests passed**.
- Developer-reported `git diff --check HEAD~1..HEAD`: no output, indicating no whitespace errors in that checked commit range.
- `flutter analyze`: the prior `FilePicker.platform` error is gone, but analysis reports **28 issues** (10 `dead_code` warnings and 18 infos, including style/deprecation items). Attribution to the current batch versus existing code has not been established; analyzer is not clean.
- Evidence is reported by the developer, not independently executed by the assistant. These focused checks do not prove full-suite health, macOS app integration, import of a real GGUF through the UI, or successful real-model inference. Local import remains implementation-complete only for the current slice; broader lifecycle acceptance remains pending.
- Phase 25.7 remains **OPEN / NOT ACCEPTED** until real inference with a real model is demonstrated in-app.

## 2026-10-28 — Local GGUF import validation report and correction (VALIDATION PENDING)

- Developer-reported backend command: `python -m unittest tests.test_native_inference_storage_api tests.test_native_inference_api tests.test_model_artifact_downloader -v`; result: **42 tests passed** in 0.967 seconds, `OK`.
- Developer-reported `python -m compileall -q api agent/inference tests` returned to the shell prompt without a reported error.
- Developer-reported `flutter test test/native_inference_service_test.dart` passed **18 tests**.
- `flutter analyze` failed with one error at `desktop/lib/screens/native_inference_screen.dart:147`: `FilePicker.platform` is not defined by the installed `file_picker: ^12.1.2` API. The source has been corrected to use `FilePicker.pickFile()`; rerun analyzer and tests against the correction before considering this slice validated.
- `git diff --check HEAD~2..HEAD` reported trailing whitespace on line 3 of `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`; the whitespace was removed in the correction. Re-run the diff check.
- Analyzer also reported pre-existing-looking dead-code warnings and infos in other locations; attribution to this batch is not yet established. Do not treat the analyzer as clean until rerun and comparison.
- This is developer-reported evidence, not assistant-executed validation. Local GGUF import and UI integration remain **VALIDATION PENDING**. Phase 25.7 remains **OPEN / NOT ACCEPTED** because real inference with a real model has not been demonstrated in-app.

## 2026-10-28 — Canonical path assertion correction (VALIDATION PENDING)

- Developer-reported rerun after the storage-path guard fix: 36 tests ran; 35 passed. The remaining failure was an assertion expecting the uncanonicalized `/var/...` input, while the API returned the effective canonical `/private/var/...` path.
- Updated the test to compare with `Path.resolve()` for both the response and persisted storage status. This changes the test expectation, not production path-security checks.
- Post-correction test rerun remains pending. No validation PASS is claimed; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Storage-path and native-inference focused validation (PASS)

- Developer-reported command: `python -m unittest tests.test_native_inference_api tests.test_native_inference_storage_api tests.test_managed_inference_storage -v`.
- Result: **36 tests passed** in 0.876 seconds; no failures or errors. This includes the macOS canonical storage-path regression.
- Developer also ran `python -m compileall -q api agent/inference tests` and `git diff --check`; both returned to the shell prompt without reported errors.
- Scope is limited to these focused backend tests and static checks. This does not establish full-suite status, Flutter/UI integration, downloadable model lifecycle completion, or real model inference/generation in the app.
- Phase 25.7 remains **OPEN / NOT ACCEPTED** until real inference with a real model is demonstrated in-app.


## 2026-10-28 — Local GGUF import slice (VALIDATION PENDING)

- Source commit: `2fe375dec54bde272ba9f12934512b6ca45f1a49`.
- Source changes add streamed local GGUF import, safe temporary-file cleanup, bounded upload size, GGUF metadata inspection before publication, no-overwrite publication, and Flutter file-picker integration.
- Regression test sources were added in `backend/tests/test_native_inference_storage_api.py` and `desktop/test/native_inference_service_test.dart`.
- No local test command has been executed by the assistant in this environment. Backend tests, `compileall`, Flutter test/analyzer, and macOS UI integration remain pending. Status: **NOT VALIDATED**.
- Phase 25.7 remains **OPEN / NOT ACCEPTED**.

## 2026-10-29 — Ollama public catalog endpoint adjustment (VALIDATION PENDING)

- Developer-provided local evidence: `https://ollama.com/search?q=llama` returned HTTP 403 in both curl and httpx; `https://registry.ollama.com/search?q=llama` returned HTTP 200 and an HTML page titled `llama · Ollama` (75,122 bytes).
- Updated the public catalog fetch endpoint and added a regression assertion for the configured URL.
- The implementation agent has not run the backend tests or verified the API response after the change. Run `python -m unittest tests.test_model_catalog tests.test_native_inference_api -v`, then query `/api/v1/native-inference/ollama/catalog/search?q=llama&limit=8&offset=0` and verify non-empty model results and page offsets.
- Status: SOURCE UPDATED / VALIDATION PENDING; not accepted yet.


## 2026-10-29 — Ollama public catalog API validation (focused PASS)

- Developer-reported command: `python -m unittest tests.test_model_catalog tests.test_native_inference_api -v`; result: **35 tests passed** in 0.997 seconds, `OK`.
- Developer-reported live API request to `/api/v1/native-inference/ollama/catalog/search?q=llama&limit=8&offset=0` returned HTTP 200 and eight model entries.
- The same query with `offset=8` returned HTTP 200 and a second set of eight entries, with no overlap between the two displayed pages.
- Both responses preserve `download_started=false` and `generation_enabled=false`; discovery did not initiate downloads or enable generation.
- This validates the focused catalog tests and the reported local API search/pagination behavior only. It does not establish full-suite status, Flutter/UI integration, real model download, or real in-app inference. Phase 25.7 remains **OPEN / NOT ACCEPTED**.


## 2026-10-29 — Ollama public catalog API validation (focused PASS)

- Developer-reported command: `python -m unittest tests.test_model_catalog tests.test_native_inference_api -v`; result: **35 tests passed** in 0.997 seconds, `OK`.
- Developer-reported live API request to `/api/v1/native-inference/ollama/catalog/search?q=llama&limit=8&offset=0` returned HTTP 200 and eight model entries.
- The same query with `offset=8` returned HTTP 200 and a second set of eight entries, with no overlap between the two displayed pages.
- Both responses preserve `download_started=false` and `generation_enabled=false`; discovery did not initiate downloads or enable generation.
- This validates the focused catalog tests and the reported local API search/pagination behavior only. It does not establish full-suite status, Flutter/UI integration, real model download, or real in-app inference. Phase 25.7 remains **OPEN / NOT ACCEPTED**.


## 2026-10-29 — Model download UI feedback fixes (PENDING)

- Source inspection found Hugging Face discovery cards intentionally exposed only an info icon, while actual downloads require opening details, selecting a downloadable GGUF file, reviewing pinned metadata, and explicitly consenting in the download form. The card action is now explicitly labeled `Review & download`; the safe review flow is unchanged.
- Ollama pull errors/success were rendered in the separate installed-model section, away from the discovery button. Feedback and an in-progress indicator are now also rendered inline with discovery results.
- No local Flutter test/analyze/build command or real Ollama pull was executed as part of this source update. Required validation remains pending.
\n\n## 2026-10-30 — Hugging Face resumable package acquisition (BACKEND SOURCE UPDATED; UI/VALIDATION PENDING)\n\n- Added a revision-scoped package downloader that stores files under a deterministic per-model directory, validates each filename/digest/optional size, retains `.myagent.partial` bytes after cancellation, resumes with HTTP Range, rejects invalid `Content-Range`, re-hashes the completed file, and publishes without overwriting an existing destination.\n- Added a bounded in-process package task manager and API endpoints to start/retry a reviewed file set, list/get task state, and cancel the active task. One accepted package request represents explicit consent for the complete file list at the pinned revision; each file is re-reviewed by the backend and its SHA-256 is compared before task creation.\n- Added focused contract tests for revision-specific storage paths, symlinked roots, traversal and metadata validation. These tests have NOT been executed in a local backend environment.\n- Important remaining gaps: task history itself is process-local (partial file bytes and the pinned package manifest persist, but task IDs/state do not survive process restart); Flutter Discovery cards are not yet wired to the package endpoints; Downloaded Models inventory/preparation/Ready lifecycle is not yet integrated. No model is marked Ready by this code.\n- Local Python tests, API tests, Flutter tests/analyzer, formatting, macOS build, and real multi-file/resume/cancel/restart tests were not run. Status remains PARTIAL / NOT ACCEPTED.\n\n- Required local commands: `cd backend && python -m unittest tests.test_hugging_face_model_package_download -v`; add/run package API tests; `python -m compileall -q api agent/inference tests`; `git diff --check`; then Flutter service/UI tests, `dart format`, `flutter analyze`, and `flutter build macos --debug`.\n- Acceptance additionally requires a real multi-file HF repository test: stop mid-file, retry from the saved offset, restart backend and retry, reject changed revision/digest, confirm no partial appears in inventory, and verify preparation/Ready behavior.\n

## 2026-10-30 — Hugging Face package validation/recovery source update (VALIDATION PENDING)

- Source changes add GGUF metadata inspection before package completion-marker publication, validated metadata in managed inventory, and an atomic per-package task journal with backend-restart recovery.
- Added backend/tests/test_hugging_face_model_package_recovery.py covering interrupted-task restoration, preserved byte progress, and symlinked journal rejection.
- No local command was executed for this revision. Therefore there is no PASS evidence. Required local commands from backend/: python -m unittest tests.test_hugging_face_model_package_download tests.test_hugging_face_model_package_recovery -v; python -m compileall -q api agent/inference tests; and git diff --check. Then run the relevant API tests and full Flutter format/analyze/test/macOS build suite.
- Required integration evidence: download a real multi-file pinned HF GGUF package; stop during a file; restart backend; confirm task restores as interrupted and retry resumes without re-downloading prior bytes; confirm invalid GGUF metadata prevents completion marker/inventory publication; confirm valid GGUF appears with metadata but remains not Ready until runtime verification and real generation gates pass.
- Status: NOT RUN / VALIDATION PENDING. Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED.


- Follow-up source hardening validates persisted journal size and schema, immutable model identity, each file's path/digest/size, progress counters, symlink boundaries, and the configured storage root. These checks have not been executed locally; they do not change the validation status above.


## 2026-10-30 — Native Inference token-reference analyzer correction (VALIDATION PENDING)

- Developer-reported `flutter analyze` output identified invalid `const MyAgentTokens.<token>` expressions in `desktop/lib/screens/native_inference_screen.dart`. `MyAgentTokens` exposes static const color values; the values are not constructors and must not be prefixed with `const`.
- Replaced the 10 invalid `const MyAgentTokens.` prefixes with valid static-member references. Source commit: `b7aa2a0e5e8a9796e28a05755ad913f7b9e3baf2`.
- The assistant could not run Flutter/Dart locally. Re-run `flutter analyze` from `desktop/`; analyzer status remains **PENDING** until developer-run output confirms the correction. Unrelated info-level diagnostics from the supplied output were not changed.


## 2026-10-30 — Discovery provider dropdown (VALIDATION PENDING)

- Replaced the two visible provider buttons in the Discovery Models heading with a labeled Model library dropdown showing the current Hugging Face or Ollama Library selection.
- Provider change still resets discovery pagination/results/details and triggers a search for the selected source when the current query is eligible; no backend/provider semantics were changed.
- Source commit: 52a35179ea3f96ea64978cf69c02560304d4c650. UX documentation commit: bff87c6915dd1288ce3664fa23ba1e7718990bce.
- Flutter format/analyze/tests and manual desktop visual verification have not been run. Status: SOURCE UPDATED; VALIDATION PENDING.


## 2026-10-30 — Local AI Setup top header refinement (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Moved the active title for all five Local AI Setup destinations into the top header row, horizontally aligned with the back control. The Discovery provider selector remains on the right side of the same row.
- Replaced the text-labeled Back to MyAgent button with an icon-only back button and retained an accessibility tooltip.
- Removed the duplicate in-content heading for System & Inference Engines while preserving its section content.
- Dart formatting, Flutter analyze/tests, and macOS visual verification have not been run here; local validation remains pending.


## 2026-10-30 — Local AI Setup sidebar styling (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Matched the Local AI Setup navigation rail to the home AgentSidebar dimensions and button treatment: 76 px rail, 42 px circular controls, matching vertical spacing, selected/unselected colors, and active glow.
- Added distinct topic-appropriate icons for all five destinations; retained semantic labels, tooltips, and existing selection behavior.
- Dart formatting, Flutter analyze/tests, and visual verification have not been run in this environment. Local validation remains pending.


## 2026-10-30 — Local AI Setup sidebar icon and centering refinement (VALIDATION PENDING)

- Updated the Local AI Setup navigation rail: Discovery Models uses `Icons.travel_explore_rounded`, Downloaded Models uses `Icons.inventory_2_rounded`; removed the top `M` mark and divider; centered the five navigation controls vertically. Existing dimensions, selected/inactive styling, tooltips/semantics and index-based navigation were retained.
- Source commits: `1d96485f2810d83825cd7e7d71d658b2aa08cfd8` (icon/header change), `875abcd8a199b9e927fd6b095da6d1621d2ea630` (centering correction).
- Validation not run in this environment: `dart format`, `flutter analyze`, Flutter tests, macOS build and screenshot/visual comparison. Status: PENDING; no PASS is claimed.


## 2026-10-30 — Sidebar icon reference correction (VALIDATION PENDING)

- Discovery Models now renders a magnifying glass with a small sparkle overlay (`Icons.search_rounded` + `Icons.auto_awesome_rounded`). Downloaded Models now uses `Icons.download_for_offline_rounded` to match the supplied circular download-arrow reference.
- Source commit: `3744cf7457fc1e89cad70f81410fe1e4d7bca6e8`.
- `dart format`, `flutter analyze`, Flutter tests, macOS build and visual verification were not run in this environment. Status: PENDING.


## 2026-10-30 — Compact inference-engine inventory (VALIDATION PENDING)

- Removed the nested horizontal `SingleChildScrollView` around bundled inference engines and replaced it with a responsive `GridView.builder` using `shrinkWrap: true` and `NeverScrollableScrollPhysics`. Cards wrap within the available width instead of forcing horizontal scrolling.
- Reduced card dimensions/content density: 116 px grid extent, maximum 260 px cross-axis extent, 10 px padding, 32 px title strip and smaller purpose/status text. Inventory validation and readiness semantics remain unchanged.
- Source commits: `de2f0c07925cfc46ec5b2cd3066cc035c76bead7`, `661d1ce6cfcb84381be0eb999a6e80529abfe13a`.
- Not run here: `dart format`, `flutter analyze`, Flutter tests, macOS build and visual verification. Status: PENDING.


## 2026-10-30 — Inference-engine card content and status clarity (VALIDATION PENDING)

- Restored more usable card height (190 px) and increased max grid width (320 px). Cards now surface manifest purpose, version, acceleration backends, signature/digest state, runtime smoke-test state and any engine-specific note.
- Status is derived from the actual manifest lifecycle: current engines show `NOT PACKAGED`, rather than the ambiguous blanket `NOT VERIFIED`. No integrity, smoke-test or Ready state is fabricated. The manifest currently declares `package_status=not_packaged`, null artifact digests and false signature/digest/smoke-test/ready flags for the listed engines.
- Source commit: `4d2c7d69864fad4fee04fa45cfec08906b6e6a55`.
- Not run here: `dart format`, `flutter analyze`, Flutter tests, macOS build and visual verification. Status: PENDING.


## 2026-10-30 — Compact Discovery Models search toolbar (VALIDATION PENDING)

- Search field width is now 25% of the available toolbar width. Search catalog and Recommend for this device are icon-only outlined buttons in the same row, with tooltips for accessible names. Existing callbacks, loading/disabled states and Enter-to-search behavior are preserved.
- Source commit: `15e917999061b7abcee429b0ea6112e932608626`.
- Not run here: `dart format`, `flutter analyze`, Flutter tests, macOS build and visual verification. Status: PENDING.


## 2026-10-30 — Discovery search field height alignment (VALIDATION PENDING)

- Search input now has an explicit 40 px height to match the adjacent 40×40 Search and Recommend icon buttons. Text is vertically centered; width remains 25% of available toolbar width.
- Source commit: `12a2471ac2f7108dcbb290dde3ceb48bd1737d73`.
- Not run here: `dart format`, `flutter analyze`, Flutter tests, macOS build and visual verification. Status: PENDING.


## 2026-10-30 — Discovery search control height correction (VALIDATION PENDING)

- Restored vertical input padding (10 px) and set the search field to 44 px outer height to avoid the overly thin appearance. Search and recommendation icon controls now have matching 44×44 px bounds. Width remains 25%.
- Source commit: `f0122bfd33c66a761fbfc450e023eec5f23419e6`.
- Not run: `dart format`, `flutter analyze`, Flutter tests, macOS build and visual verification. Status: PENDING.

## 2026-10-30 — Discovery search controls increased to 52 px (VALIDATION PENDING)

- Source change sets the search field outer height and both adjacent icon buttons to 52 px; vertical input padding is 14 px and search width remains 25%.
- Source commit: `914ba99af32712fb348a1971e4bb2fa599853375`.
- Not run: `dart format`, `flutter analyze`, Flutter tests, desktop build and visual verification. Status: PENDING.

## 2026-10-30 — Discovery model cards glass treatment (VALIDATION PENDING)

- Updated `desktop/lib/screens/native_inference_screen.dart` so the normal Discovery grid and recommendation-filter grid opt into translucent layered card surfaces with a 14 px `BackdropFilter` blur and a subtle highlight gradient. Downloaded Models uses the default non-glassy style.
- Preserved model card content, provider actions, compatibility-state colors, image fallback, and pagination behavior.
- Not run in this environment: `dart format`, `flutter analyze`, Flutter tests, macOS Debug build, and in-app visual comparison. Status: SOURCE UPDATED; VALIDATION PENDING. No PASS is claimed.

## 2026-10-30 — Downloaded Models glass card treatment (VALIDATION PENDING)

- Updated the `_downloadedModelsSection` grid call in `desktop/lib/screens/native_inference_screen.dart` to opt into the same shared glass treatment as Discovery Models (translucent surface, layered gradient, subtle highlight and 14 px backdrop blur).
- Inventory content, selection behavior, compatibility indicators and pagination are unchanged.
- Not run here: `dart format`, `flutter analyze`, Flutter tests, macOS Debug build and in-app visual comparison. Status: SOURCE UPDATED; VALIDATION PENDING. No PASS is claimed.



## 2026-10-30 — Discovery task label solid-color refinement (VALIDATION PENDING)

- Updated task-label presentation to use a fully opaque darkened task-color fill, near-white same-hue text, rounded corners and compact padding. Removed the chip border and translucent fill.
- Added focused color/contrast assertions for opaque fill and bright text. Task classification and model-card behavior are unchanged.
- Not run here: `dart format`, focused Flutter test, `flutter analyze`, full Flutter tests, macOS build or in-app visual verification. Status: SOURCE UPDATED; VALIDATION PENDING. No PASS is claimed.

## 2026-10-30 — Discovery task labels: compact jelly treatment (VALIDATION PENDING)

- Removed the expanding layout constraint so each task label wraps its text rather than filling the card width; added compact all-side padding.
- Updated semantic accents to more vivid hues and added an opaque two-stop gradient with restrained colored shadow for a jelly-like appearance. Reduced text whitening to preserve the label's hue. No border was added.
- Updated color/gradient regression assertions. Not run here: `dart format`, focused Flutter test, `flutter analyze`, full Flutter tests, macOS build or in-app visual verification. Status: SOURCE UPDATED; VALIDATION PENDING. No PASS is claimed.


## 2026-10-30 — Discovery GGUF aggregate size (VALIDATION PENDING)

- Updated the Hugging Face Hub tree summary to sum the byte sizes of all GGUF entries at the pinned revision. Updated the detail-manifest fallback to sum all valid GGUF file sizes as well.
- Changed the backend size caption to `Total size` and adjusted the tree-summary regression test to expect 6,000 bytes for two GGUF artifacts sized 2,000 and 4,000 bytes.
- Not run here: focused backend unit tests, full backend suite, Flutter tests/analyzer, or desktop visual verification. Status: SOURCE UPDATED; VALIDATION PENDING. No PASS is claimed.


## 2026-10-31 — Discovery card device compatibility status (VALIDATION PENDING)

- Replaced unknown compatibility display with Compatible / Not compatible and green/red styling. Device-match recommendations reuse backend artifact-fit flags; catalog cards use host OS and reported RAM with the available artifact size.
- Source commit: `4499608dfef2e534726bfaa65603a8ce178a8527`.
- NOT RUN locally: `dart format`, focused Flutter tests, `flutter analyze`, full Flutter tests, macOS build, and live UI verification. No PASS is claimed.


## 2026-10-31 — Neutral model card border and neon compatibility label (VALIDATION PENDING)

- Model card border no longer changes with compatibility. The status icon was removed; Compatible / Not compatible text uses stronger neon green/red with glow styling.
- Source commit: `980c0c5dabe6980fa9af188ab2805d7b92ded69d`.
- NOT RUN locally: Dart formatting, Flutter tests, analyzer, and visual QA.


## 2026-10-31 — Three-level model compatibility estimate (VALIDATION PENDING)

- Added amber Difficult to run status when estimated model memory exceeds the normal usable-RAM budget but remains within 1.5× physical RAM; storage failure and estimates beyond that ceiling remain Not compatible.
- CPU core count / processor identity and accelerator / Metal availability are recognized as performance signals, but are not treated as additional memory. No chip-specific throughput benchmark is currently available.
- Source file: `desktop/lib/screens/native_inference_screen.dart`.
- NOT RUN locally: Dart format, focused Flutter tests, `flutter analyze`, full Flutter tests, macOS build, and live UI verification. No PASS is claimed.


## 2026-10-31 — Settings hub navigation (VALIDATION PENDING)

- Added a dedicated Settings hub as the sidebar Settings destination. It contains Providers, Local AI Setup, and Workspace Location entries in a centered portrait card, each with an icon and navigation action.
- Added a dedicated Workspace Location screen backed by the existing WorkspaceService read/pick/save methods. Removed the former workspace and local-AI shortcuts from the Providers AppBar.
- Source commits: Settings route `03e6f4f5923538cb6dae57e2d70285032cc4582f`; hub and workspace page `4f8102c4f595c527446a71b7648663d8cc995a66`; ProviderPanel cleanup `e1688a7d078670f783558188dd9aaeb7f4ce84b5`.
- NOT RUN locally: `dart format`, focused Flutter tests, `flutter analyze`, full Flutter tests, macOS build, and live visual/navigation QA. No PASS is claimed.


## 2026-10-31 — Remove home header connection controls (VALIDATION PENDING)

- Source commit: `c13372eda7eb23b95248ce26428df58664d66e57`; widget-test commit: `25e810c86b5ddae8c31dd7030ea33ff3d479e569`.
- Structural source review confirms the MYAGENT brand remains in the header, while Connected/Offline text, the refresh icon/button, the unused connection state/check method, and its HTTP import are removed. The focused widget test checks these UI conditions.
- NOT RUN locally: `dart format`, `flutter test test/screens/agent_home_provider_selector_test.dart`, `flutter analyze`, full Flutter tests, macOS build, and live visual verification. No PASS is claimed.
- Required local commands from `desktop/`: `dart format lib/main.dart test/screens/agent_home_provider_selector_test.dart`; `flutter test test/screens/agent_home_provider_selector_test.dart`; then `flutter analyze` and the relevant desktop build/visual check.

## 2026-10-31 — CU-01 Chat Composer and Backend request-intent wiring (SOURCE UPDATED; VALIDATION NOT RUN)

- Added controlled Composer state and explicit `computer_use_enabled` request payload; Local inference remains outside this batch.
- Added strict Backend boolean validation, exactly-one-selected-provider enforcement, RequestState persistence, and deferred TaskRunner propagation.
- Added/updated focused tests for API validation/propagation, state persistence/default false, and Flutter request payload/default false.
- Source commits: `23b067ff9c05fc674fbabde8779f21a8476ef2e9`, `df5f98c31e9091646a8f221d6a2e275945d9bd1b`, `1f0a57093fef914576a402b7402434914eec6c35`, `2341dab6445b64a898639da041158c14c5736f63`, `b2f226278f933f5f69cda0f17ff213844501a39e`, `b1c58f824d18afbee9d98b26cda6852c47766435`, `fa73d95ba32843f28b1a4890e6838f8181bec095`, `1af590883ff0c06e6fc087afcdec5b50f47f3a96`, `f6d4b9703abb5f9ecd642af95df8278155f83ee5`, `557f29f1f1a0284853cbeb97ebb35f2898d50fff`, `223c9e36903e06b14d9996d43acfcd44a8d94582`.
- **NOT RUN:** Python focused tests/full suite, Dart format, focused Flutter tests/full suite, Flutter analyze, macOS build/manual Chat flow, and Workspace Computer Use regression/device checks. This environment could not clone the repository for local execution; no test result is inferred from source updates.
- Workspace execution files were not changed in this batch. Regression-free behavior remains UNVERIFIED until local Workspace tests are run.
- Required local commands: from `backend/`, `python -m unittest tests.test_api_task_request_identity tests.test_request_state_persistence -v`; from `desktop/`, `dart format lib/main.dart lib/services/task_service.dart test/services/task_service_test.dart test/services/task_service_input_contract_test.dart`, `flutter test test/services/task_service_test.dart test/services/task_service_input_contract_test.dart`, then `flutter analyze` and the full `flutter test` suite. Also run the existing Computer Use Workspace-focused backend tests and the macOS Workspace smoke test where supported.


## 2026-10-31 — CU-02 local inference envelope Backend validation (USER-REPORTED PASS)

- Developer-reported command from `backend/`: `python -m unittest tests.test_native_inference_api -v`.
- Result: **33 tests passed**, `Ran 33 tests in 1.052s`, `OK`.
- The run includes all six `LocalComputerUseEnvelopeApiTests`: Ollama correlated untrusted envelope, GGUF model identity/basename contract, strict boolean validation, required bounded identity fields, rejection of identity metadata when disabled, and fail-closed GGUF behavior before generation when the bundled runtime is unverified.
- This validates the Backend API/unit-test surface only. It does not establish model-backed Ollama/GGUF end-to-end generation, verified bundled GGUF runtime readiness, proposal generation, approval, OS execution, or Workspace non-regression.
- Evidence source: developer-provided terminal output in the project conversation. Not executed in this environment.
- **Status:** CU-02 Backend focused API tests PASS (USER-REPORTED); model-backed E2E and OS execution NOT RUN.


## 2026-11-01 — CU-04C atomic admission, AgentContainer composition and authenticated API (SOURCE UPDATED; VALIDATION PENDING)

- RequestStateManager now serializes cancellation against the durable approval claim. It persists a per-request execution-admitted fence while holding the shared lock; cancellation is rejected after admission.
- ComputerUseExecutionUseCase requires an explicit admission callback; AgentContainer provides the canonical composition with ActionExecutor, RequestStateManager, bounded coordinator, and conversation ownership lookup.
- Added authenticated POST /api/v1/computer-use/proposals/{proposal_id}/execute and GET /api/v1/computer-use/proposals/{proposal_id}/execution routes. The API composition explicitly sets enabled=False, so no OS Action can be dispatched through these routes.
- Updated direct use-case tests for the required admission callback. The race test now models cancellation winning before the claim and expects the approval to remain unconsumed.
- Source commits: caecfe606433c382fe7d374368c5fdb5df69c2d9; b464b51a915b46183feac3640d7707ff214c3657; cc3106ba97e1d7a178aef76e9d810206866e5c83; d644543ad6c478c6704b2d46b8dd361ac63fc64f; 1b9a142d7dd217d9cd10cca05006aad19b5a6e8b; 319b4224a09d9bb52379d639d326337f0a667ae5.
- NOT RUN: Backend focused/full tests, compileall, Flutter tests/analyzer, macOS build/manual UI, cooperative OS cancellation, macOS permissions, and Workspace regression. No PASS is claimed.
- Known limitation: after execution admission is persisted, RequestStateManager refuses cancellation rather than interrupting an in-flight OS call. A safe cooperative cancellation protocol and explicit UI state are still required. The approval JSON store remains single-process only.


## 2026-11-01 — cancel/admission tests and Flutter execution client (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added three RequestStateManager tests covering cancellation winning before admission, admission winning before cancellation, and admission-fence persistence failure.
- Added authenticated Flutter methods for execute request and execution-status retrieval. The client enforces the disabled execution contract and does not automatically retry.
- Source commits: `da69a8a70d37d3a1f49694e5b102a03475efc803`, `645dc075622161c1e011a3be95ca77a2c2b82f0a`, `50ffc5725c1ec2b15d4aa96dc0774b16277dd48d`.
- NOT RUN: Backend race tests, broader Backend suite, compileall, Flutter tests/analyzer, macOS Debug/Release build, real Accessibility and Screen Recording permission checks, real click/type/read-screen/cancel tests, and Workspace regression.
- Result: SOURCE UPDATED; VALIDATION PENDING. This is not a PASS. The Flutter changes are service-layer only; conversation UI state/action integration remains open. Execution remains disabled.

## 2026-11-01 — CU-04C cancellation/admission and Desktop auth regression validation (USER-REPORTED PASS)

- Developer-reported Backend command from `backend/`: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v`.
- Result: **18 tests PASS** (`Ran 18 tests`, `OK`). This includes cancel-before-admission, admission-before-cancel with durable fence, and fail-closed behavior when fence persistence fails.
- Developer-reported `python -m compileall agent api tests`: completed without compile errors.
- Developer-reported focused Flutter command from `desktop/`: `flutter test test/backend_supervisor_test.dart`.
- Result: **3/3 tests PASS** (`00:01 +3: All tests passed!`). Coverage verifies the authenticated healthy Debug backend path, no-start behavior when no healthy external backend exists, and fail-closed behavior when the native local-client auth provider is unavailable.
- The test fix is committed on `main`: `d2320fc631aa1451207a7d6b152011b5a0c48999`. The file was fetched again from `main` after commit and its content SHA was verified as `b9796df8e4b4c8c3e8449bd30e6134be8f78ac4e`.
- Evidence is supplied by the developer in the project conversation; it was not independently executed in this environment.
- **Status:** cancellation/admission focused Backend tests PASS (USER-REPORTED); Python compileall PASS (USER-REPORTED); focused BackendSupervisor Flutter tests PASS (USER-REPORTED). Full Flutter suite remains FAIL/PENDING REPAIR based on the earlier supplied run (3 BackendSupervisor test failures); that run predates this test fix and must be rerun. Flutter analyzer findings remain unresolved. macOS Debug/Release build and controlled OS-interaction acceptance remain NOT RUN.
- **Safety boundary:** Computer Use execution remains disabled. These results validate admission/authentication boundaries and test harness behavior only; they do not validate actual OS Action dispatch, cooperative in-flight cancellation, Accessibility/Screen Recording permissions, or Workspace non-regression.

## 2026-11-01 — Batch C composition and policy alignment (LOCAL VALIDATION NOT RUN)

- Source changes: AgentContainer injects ProcessManager and WorkspaceManager into MacOSComputerAdapter; Chat policy allowlist excludes destructive CLOSE_APPLICATION and policy-disabled RUN_PROCESS.
- Added tests: `backend/tests/test_agent_container_computer_use_composition.py` (adapter dependency identity, fail-closed policy and explicit safe allowlist).
- Command: NOT RUN in this environment. No local Backend test, compileall, Flutter test/analyzer or macOS acceptance is claimed.
- Status: SOURCE UPDATED / LOCAL VALIDATION PENDING. API execution remains disabled (`enabled=False`).
- Relevant source commits: `603a91755d1b9df6e217cc2dd67a282ecaf8a118`, `8d0e29152973ee4d0ee1b24648feabb67b38ba3a`. Documentation commits are recorded in the root context and changelog.


## 2026-11-01 — CU focused approval and local inference regression validation (USER-REPORTED PASS)

- Developer-reported commands executed locally from `backend/`:
  - `python -m unittest tests.test_computer_use_approval_api -v`
  - `python -m unittest tests.test_native_inference_api.LocalComputerUseEnvelopeApiTests -v`
- Results: approval API **13/13 PASS** and `LocalComputerUseEnvelopeApiTests` **6/6 PASS**; **19/19 focused tests passed**. Both unittest runs ended with `OK`.
- Coverage includes cancellation/proposal races, cancelled-request late-action prevention, trusted-policy denial, authentication and opt-in identity checks, request registration, strict local inference envelope validation, GGUF identity compatibility/fail-closed behavior, and correlated Ollama envelopes.
- Test-fixture commits on `main`: `caf28671e5ebf96b58ad87fe5939f4589d6f9885` and `9feb551221dd9fa29c8a08a175ad52cb728a57a3`. Production security and execution boundaries were not weakened.
- Evidence source: developer-provided terminal output; not independently executed in this environment.
- Scope: focused Backend regression validation only. Full Backend suite, compileall, model-backed E2E, OS Action execution, Flutter/macOS acceptance, and Workspace non-regression are not established. Computer Use OS execution remains disabled; CU-04C remains PARTIAL / NOT ACCEPTED.


## 2026-11-01 — Computer Use / Native Inference integrated regression batch (USER-REPORTED PASS)

- Developer-reported command executed locally from `backend/`:
  ```bash
  python -m unittest \
    tests.test_agent_container_computer_use_composition \
    tests.test_computer_use_contract \
    tests.test_macos_computer_use_adapter \
    tests.test_computer_use_execution_use_case \
    tests.test_computer_use_approval_api \
    tests.test_native_inference_api \
    tests.test_request_state_persistence -v
  ```
- Result: **98/98 tests PASS**, completed in **2.946s**, unittest result `OK`.
- Coverage spans composition/policy, Computer Use contracts, macOS adapter boundaries and proposal validation, execution use-case cancellation/replay/dispatch behavior, approval API, Native Inference API (including local request registration and GGUF/Ollama gates), and request-state persistence.
- This is a focused integrated Computer Use / Native Inference regression batch, not the entire Backend test suite or product acceptance. It does not establish real OS Action execution, macOS permission acceptance, Flutter/macOS release validation, or Workspace non-regression. Computer Use OS execution remains disabled; CU-04C remains PARTIAL / NOT ACCEPTED.
- Evidence source: developer-provided terminal output; not independently executed in this environment.


## 2026-11-01 — Isolated Request Lifecycle / TaskRunner regression batch (USER-REPORTED PASS)

- Developer-reported local validation from `backend/`: an inline Python `unittest` runner executed five modules with `RequestStore.__init__` patched to use a fresh `TemporaryDirectory` for the default `data/requests` path. The isolated store prevented collisions with persistent developer request data; no existing `data/` files were cleaned or reset.
- Modules: `tests.test_task_runner_project_execution_composition`, `tests.test_request_lifecycle`, `tests.test_request_state_response_contract`, `tests.test_request_worker`, and `tests.test_request_worker_reliability`.
- Result: **49/49 tests PASS**, elapsed **1.432s**, unittest result `OK`.
- Coverage includes deferred admission identity/reuse/cancellation, async TaskRunner admission, request state transitions and response contracts, persistence-failure atomicity, worker concurrency limits, queued/running cancellation, timeout cleanup, duplicate submission rejection, and terminal-state race handling. Expected error/timeout log records were emitted by tests that deliberately exercise those failure paths; all corresponding tests passed.
- The preceding developer-reported `python -m compileall agent api` completed without errors.
- The deferred identity regression assertion was aligned with the intended lifecycle: after initial admission, the request remains `queued`, not `created`. Test-only commit: `9a7dc756aae6212bdcf38c0362b1555e3c660152`.
- Evidence source: developer-provided terminal output; not independently executed in this environment.
- Scope: focused Backend lifecycle validation only. This is not a full Backend suite or product acceptance pass. Full Backend, Flutter/macOS acceptance, and remaining end-to-end gates are not established by this batch.


## 2026-11-01 — Integrated Computer Use / Native Inference / Request Lifecycle regression batch (USER-REPORTED PASS)

- Developer-reported local validation from `backend/`: one integrated `unittest` run covering 12 modules, with `RequestStore.__init__` patched so the default `data/requests` path used a fresh `TemporaryDirectory`. Existing persistent request records were not cleared or modified by the test runner.
- Modules: `tests.test_agent_container_computer_use_composition`, `tests.test_computer_use_contract`, `tests.test_macos_computer_use_adapter`, `tests.test_computer_use_execution_use_case`, `tests.test_computer_use_approval_api`, `tests.test_native_inference_api`, `tests.test_request_state_persistence`, `tests.test_task_runner_project_execution_composition`, `tests.test_request_lifecycle`, `tests.test_request_state_response_contract`, `tests.test_request_worker`, and `tests.test_request_worker_reliability`.
- Result: **147/147 tests PASS**, elapsed **4.445s**, unittest result `OK`.
- The earlier run of this same batch had one failure because the persistence test attempted to cancel a request still in `created`. Test-only commit `36f53fdd1ca6637e1cda8ca37320d92fa447a470` now advances that fixture to `queued` before cancellation, matching the lifecycle contract; the rerun passed.
- Developer-reported `python -m compileall agent api` completed without errors.
- Expected error/timeout/rejection log output was emitted by tests intentionally exercising those failure paths; all corresponding tests passed.
- Evidence source: developer-provided terminal output; not independently executed in this environment.
- Scope: integrated focused Backend regression validation across the 12 named modules. This is not the full Backend suite or product acceptance. Flutter/macOS acceptance, model-backed E2E, Workspace non-regression, and other remaining gates are not established. Computer Use OS execution remains disabled; CU-04C remains PARTIAL / NOT ACCEPTED.


## 2026-11-01 — Batch 1 Flutter Execution UI integration validation (USER-REPORTED PASS)

- Developer-reported local commands executed from `desktop/`:
  - `flutter test test/native_inference_service_test.dart`
  - `flutter test test/widgets/conversation_timeline_test.dart`
  - `flutter analyze`
- Results: NativeInferenceService tests **25/25 PASS**; ConversationTimeline widget tests **7/7 PASS**. The earlier widget assertion failure was caused by an outdated expected UI message; the assertion was updated in commit `34a7fa232a7480ea526edb8453a530030ce8c27a`, and the developer-reported rerun passed.
- Analyzer result: **34 existing info/warning findings; no error-severity findings were reported**. The two `use_build_context_synchronously` infos in `desktop/lib/main.dart` were verified against base commit `1ed3ed8f6aaf7fa3e82444e6af878496721573c5` and predate Batch 1. Remaining findings are in pre-existing Native Inference, Settings, TaskService, WebView bridge, and WebView test code; they are not included in Batch 1 scope. The Batch 1 interpolation finding previously reported in `main.dart` was corrected in `34a7fa232a7480ea526edb8453a530030ce8c27a`.
- Evidence source: developer-provided terminal output; tests/analyzer were not independently executed in this environment.
- Scope: focused Flutter service and ConversationTimeline tests plus analyzer. This does not establish the full Flutter test suite, macOS Debug/Release build, real Accessibility/Screen Recording permission checks, actual OS Action execution, cancellation UI integration, or Workspace non-regression.
- **Status:** Batch 1 focused Flutter tests PASS (USER-REPORTED); analyzer has 34 non-error findings, with no Batch 1-specific analyzer finding identified. Batch 1 source integration is validated within its focused scope. Computer Use execution remains disabled; no Backend/feature-gate activation is implied.


## 2026-11-01 — Batch 2 Local Request Cancellation / Cancellation UI validation (USER-REPORTED PASS)

- Developer-reported local Backend commands executed from `backend/`:
  ```bash
  python -m unittest \
    tests.test_local_inference_cancellation \
    tests.test_task_api_cancellation \
    tests.test_native_inference_api -v
  python -m compileall agent api tests
  ```
- Result: **41/41 Backend tests PASS** (`Ran 41 tests in 0.755s`, unittest `OK`); `compileall` completed without reported errors.
- Developer-reported local Flutter commands executed from `desktop/`:
  ```bash
  flutter test test/native_inference_service_test.dart
  flutter test test/services/task_service_test.dart
  flutter test test/widgets/agent_home_cancellation_test.dart
  flutter analyze
  ```
- Results: NativeInferenceService **26/26 PASS**; TaskService **35/35 PASS**; AgentHome cancellation widget **2/2 PASS**; **63/63 focused Flutter tests PASS**.
- Analyzer result: **34 findings** (warnings/info; no error-severity finding shown). Output includes two `use_build_context_synchronously` infos in `lib/main.dart`, unused local/declaration warnings in `lib/screens/native_inference_screen.dart`, deprecation and style infos, and a `use_null_aware_elements` info in `lib/services/task_service.dart`. Findings are recorded as outstanding; this run does not establish a clean analyzer result or prove every finding predates Batch 2.
- Evidence source: developer-provided terminal output; commands were not independently executed in this environment.
- **Batch 2 focused local validation: PASS for the three named Flutter test targets, three named Backend test modules, and Backend compileall.** Analyzer follow-up remains open. This does not establish the full Backend/Flutter suites, macOS Debug/Release acceptance, real Ollama daemon cancellation semantics, process-level GGUF acceptance on-device, OS Action execution, or Workspace non-regression. Computer Use OS execution remains disabled.
- Source branch HEAD at documentation sync: `d8f625512ed62b4ec2d40bfff554d3a52256aa71`.


## 2026-11-01 — Flutter analyzer follow-up source cleanup (REVALIDATION PENDING)

- Following the developer-reported `flutter analyze` result of 34 warning/info findings, a bounded source cleanup was committed on `main`:
  - Replaced the two async dialog BuildContext guards in `desktop/lib/main.dart` with `context.mounted`.
  - Removed the unused `recommendationFitsStorage` local and the unreferenced `_localPromptSection` method from `native_inference_screen.dart`.
  - Migrated deprecated `MaterialStatePropertyAll` and `Color.withOpacity` usages in Native Inference / Settings UI to `WidgetStatePropertyAll` and `withValues(alpha: ...)`.
  - Replaced the TaskService conditional map entry with Dart null-aware entry syntax.
  - Removed an unnecessary interpolation brace around `sizeLabel`.
- Source commit tip: `074bef4207c997264d02e4846df016c366d9e598`.
- **NOT RUN after these source changes:** `dart format`, focused Flutter tests, full Flutter tests, `flutter analyze`, macOS Debug/Release builds. No post-cleanup analyzer count or test PASS is claimed.
- The previously supplied 34-finding analyzer output is historical evidence only. Remaining WebView bridge string-escape and test-style diagnostics have not been changed in this cleanup.
- Full Backend/Flutter suites, actual Ollama/GGUF cancellation on macOS, and Workspace regression remain open. This environment has no Flutter/Dart executable and cannot resolve GitHub from its shell; local macOS validation must be run on the developer machine.


## 2026-11-01 — GGUF cancellation process-cleanup regression added (NOT RUN)

- Added two deterministic tests to `backend/tests/test_gguf_inference.py`:
  - cancellation kills the tracked child and awaits `communicate()` cleanup;
  - `ProcessLookupError` from a child that has already exited is tolerated while cleanup is still awaited.
- Test commit: `7d228c63d0fffbc9c1f42058434282cc5b93017c`.
- These tests were added after the developer-reported 41-test Batch 2 Backend run and have **not** been run. No result is claimed.
- Required next local command from `backend/`: `python -m unittest tests.test_gguf_inference -v`, followed by the full Backend suite.
- Real GGUF cancellation on macOS still requires an actual bundled llama.cpp process and model; mocked process tests are not device acceptance.


## 2026-11-01 — Request lifecycle regression cleanup (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Isolated RequestStateManager-backed unit tests from the developer's persistent `backend/data/requests` store by giving each affected test case a fresh temporary RequestStore.
- Aligned assertions with current source contracts: generic task intake is persisted as `queued` before deferred NLU begins; Computer Use admission after parent cancellation returns the explicit `parent_request_cancelled` rejection reason.
- Closed the ProcessManager spawn/registration race by holding the process registry lock across child creation and registration. Added deterministic concurrent cancellation coverage. Replaced the obsolete expectation that cancelling an ID with no tracked child leaves a tombstone; that behavior remains intentionally unsupported to avoid stale cancellation markers.
- **Validation: NOT RUN in the repository-editing environment.** Run focused Backend lifecycle/ProcessManager tests, the full Backend suite and `python -m compileall agent api tests` locally. No PASS is claimed.
- The macOS Release error is a separate explicit prerequisite: Xcode Release requires a reviewed candidate at `build/macos-arm64-inference-artifacts/candidate/candidate-build-metadata.json`. Generate and preflight it with the documented InferenceEngines candidate scripts before Release; do not bypass the fail-closed staging gate or mark Native Inference ready without candidate evidence.



## 2026-11-02 — macOS Whisper Core ML fallback candidate: local build, preflight and real transcription (USER-REPORTED PASS)

- Developer-reported local build used the macOS 27.2 candidate lock on Apple Silicon (Apple M4; macOS 27.0; Xcode 27.2 / Build 27B52; SDK 27.2), with CMake 3.31.6, Ninja 1.12.1, Python 3.14.6 and LLVM 19.1.7. Pinned llama.cpp and whisper.cpp sources built successfully: llama.cpp **408/408** Ninja steps and whisper.cpp **143/143** Ninja steps. The three candidate executables were produced as arm64 binaries. Build output explicitly stated **BUILD CANDIDATES CREATED (NOT ACCEPTED)**.
- Developer-reported preflight command, with both artifact and candidate roots explicitly set:
  `MYAGENT_ENGINE_ARTIFACT_ROOT="$PWD/build/macos-arm64-inference-artifacts-whisper-coreml-fallback" MYAGENT_ENGINE_CANDIDATE_ROOT="$PWD/build/macos-arm64-inference-artifacts-whisper-coreml-fallback/candidate" bash desktop/macos/InferenceEngines/scripts/verify-cmake-candidates.sh`
- Preflight result: **PASS** — metadata and SHA-256 for 3 artifacts; arm64 and dynamic-linkage audit for `llama-cli`, `llama-gguf`, and `whisper-cli`; `llama-cli --help` and `whisper-cli --help` startup checks. Script output: **CANDIDATE PREFLIGHT PASS (NOT ENGINE ACCEPTANCE)**.
- Developer-reported model-backed transcription command used the candidate `whisper-cli`, `ggml-tiny.bin`, and pinned whisper.cpp sample `jfk.wav`, with 4 threads and English transcription. Result: **PASS**; the 11.0-second sample was transcribed as: “And so, my fellow Americans, ask not what your country can do for you, ask what you can do for your country.” Reported total inference time: **587.47 ms**.
- Runtime evidence identified **Apple M4 / Metal**; the log reports the Metal backend selected for the Whisper GPU device and initializes ggml Metal. The separately supplied `ggml-tiny-encoder.mlmodelc` Core ML model **failed to load**. Processing nevertheless continued and produced the transcription, demonstrating the configured ggml fallback path. **Core ML acceleration is NOT validated**; this run must not be described as a Core ML success.
- Evidence source: developer-supplied local terminal output; commands were not independently executed in this repository-editing environment.
- Scope: candidate build, preflight, CLI startup and one model-backed Whisper transcription on the developer's Apple M4. This does **not** establish llama.cpp model-backed generation, packaged-app staging, final app signature verification, Developer ID signing, notarization, full product acceptance, or readiness. No app bundle or readiness manifest was changed; all readiness flags remain false.
- A shell environment override issue was diagnosed during preflight: `MYAGENT_ENGINE_CANDIDATE_ROOT` takes precedence over the artifact root when selecting the candidate directory. Explicitly setting both variables to the same fresh artifact root resolved the mismatch; no source-code change was required.


## 2026-11-02 — llama.cpp Dolphin GGUF model-backed generation with Metal (USER-REPORTED PASS)

- Developer-reported model: `~/.myagent/models/dolphin3-ollama.gguf`; GGUF v3 header, 292 tensors, 77 metadata entries, 4.58 GiB; runtime identifies quantization as `Q4_K - Medium`. The model file remains in the user's model store and is not copied into the candidate or app bundle.
- Developer-reported candidate invocation used the pinned candidate `llama-cli` with prompt generation, `-n 64`, `-c 512`, `-ngl 99`, `-t 4`, and `--verbose`. The model loaded and generated a non-empty answer. The earlier interactive run also accepted a second `hello` prompt and returned a response.
- Reported throughput: approximately **19.9–20.2 generated tokens/s**; prompt processing approximately **73–89 tokens/s** across the supplied runs. The verbose run stopped at its configured 64-token generation limit; this is not a quality or long-context evaluation.
- Developer-supplied verbose log excerpt confirms Metal execution infrastructure was initialized and used: KV-cache layers 19–31 report `dev = MTL0`; an `MTL0` KV buffer of 64 MiB and Metal compute buffer of 116.51 MiB were allocated; CPU compute buffer was 32.52 MiB; multiple Metal kernels (including Q4_K matrix-vector and flash-attention kernels) were compiled and loaded. This is positive evidence of the Metal backend and Metal kernels participating in the run.
- **Evidence limitation:** the supplied excerpt does not include llama.cpp's summary line reporting the exact number of model weight layers offloaded to GPU. KV-cache placement is not the same as weight-layer offload. Therefore this record confirms model-backed generation and active Metal compute, but does not claim that all model layers were offloaded. Exact offload count can be captured from the beginning of the verbose log if needed.
- Evidence source: developer-supplied local terminal output and filtered verbose log; commands were not independently executed in this repository-editing environment.
- Scope: one small-context Dolphin text-generation smoke test on the Apple M4 candidate. This is not full model quality/performance validation, Qwen NVFP4 compatibility validation, packaged-app staging, final signature verification, Developer ID signing, notarization, or full product acceptance. Candidate remains **NOT ACCEPTED** and all readiness flags remain false.


### Supplemental GPU-offload evidence — 2026-11-02 (USER-REPORTED)

- Follow-up extraction from the same developer-supplied verbose Dolphin smoke log provides the explicit llama.cpp weight-layer offload summary: `offloading 31 repeating layers to GPU`, `offloading output layer to GPU`, and `offloaded 33/33 layers to GPU` (the log contains this summary twice).
- The corresponding later allocation lines report `CPU_Mapped model buffer size = 281.82 MiB` and `MTL0_Mapped model buffer size = 4403.50 MiB`. Earlier lines in the same run also report MTL0 KV/compute buffers and compiled/loaded Metal kernels.
- This closes the prior evidence gap: for this Dolphin run, llama.cpp explicitly reports all 33 model layers offloaded to GPU, with the model buffer mapped to MTL0. The statement is scoped to this exact model, candidate binary, host, and run; it does not imply all runtime allocations reside on GPU or that other models/formats are supported.
- Evidence remains developer-reported terminal output; not independently executed here. Candidate remains NOT ACCEPTED pending the remaining packaging, signing, notarization, and broader acceptance gates.


## 2026-11-02 — Batch 3 Execution Result & Observation source update (LOCAL VALIDATION PENDING)

- Source commits on `main`: `b0eef5163da0820708bfdd5d861705c4405538cf` (durable result payload/API contract), `1daec73e336581a4331770067a51a9894065c828` (Approval Store result-data tests), and `5ef99609bd51ade3b0391cdd45541c64058befff` (Desktop result/PNG observation rendering).
- Changed scope: `backend/agent/computer_use/approval_store.py`, `backend/agent/computer_use/execution_models.py`, `backend/agent/computer_use/execution_use_case.py`, `backend/api/computer_use_approvals.py`, `backend/tests/test_computer_use_approval_store.py`, and `desktop/lib/widgets/conversation_timeline.dart`.
- The durable result payload is a JSON object bounded to 9 MiB, persisted only with successful Action results, compared during idempotent terminal writes, and returned by authenticated Execute/Status endpoints. The Desktop card renders structured fields and PNG READ_SCREEN data.
- **NOT RUN in this editing environment:** Python unit tests, compileall, Flutter tests, dart format, flutter analyze, macOS permissions/capture, and Workspace regression. No PASS is claimed.
- Developer should pull `main` and run the commands supplied with this update. Report exact output before the source is considered validated. Execute API remains disabled (`enabled=False`).


## 2026-11-02 — Batch 3 first local regression report (USER-REPORTED FAIL; FIX COMMITTED)

- Developer ran the three focused Backend modules after pulling Batch 3. Result: **46 passed, 1 failed, 1 errored** across 48 tests. `python -m compileall agent api tests` completed without reported errors.
- Two compatibility regressions were identified:
  - The Execute API assumed every execution-use-case result object exposes the newly added `execution_id` and `result_data`; a legacy/simple test double did not.
  - The execution-use-case test still asserted the old contract that execution IDs and result payloads are not returned, which conflicts with the Batch 3 result/observation contract.
- Fix: API response construction now reads the additive fields with `getattr(..., None)` for compatible result objects. The use-case regression test now asserts the execution ID and successful result data are returned and durably persisted.
- Evidence source: developer-provided terminal output. The fix is source-updated but has not yet been re-run locally; no post-fix PASS is claimed.
- `execution_enabled=False` remains unchanged. Batch 3 remains LOCAL REVALIDATION PENDING / NOT ACCEPTED.


## 2026-11-02 — Batch 3 focused Backend regression revalidation (USER-REPORTED PASS)

- Developer pulled the compatibility fix through commit `6b4bcbde98435f338b01fb17754236b4b3215f96` and reran from `backend/`:
  `python -m unittest tests.test_computer_use_approval_store tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`
- Result: **48/48 tests PASS** (`Ran 48 tests in 2.168s`; final result `OK`). This includes the durable result-data persistence/size-bound tests, execution result propagation and persistence assertions, and the Execute API compatibility test.
- `python -m compileall agent api tests` completed without reported errors.
- Evidence source: developer-provided terminal output in the project conversation; not independently executed in the repository-editing environment.
- Scope: focused Backend regression only. Flutter formatting/tests/analyzer, full Backend suite, real macOS Screen Recording/Accessibility behavior, Workspace non-regression and packaged-product acceptance remain unvalidated. Batch 3 is **Backend focused validation PASS; overall Batch 3 NOT ACCEPTED pending remaining gates**.
- Safety boundary unchanged: Execute API remains composed with `enabled=False`; OS Action execution remains disabled.


## 2026-11-02 — Batch 3 Desktop focused validation (USER-REPORTED; analyzer findings recorded)

- Developer ran `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart`; formatter reported that the file was reformatted (1 file changed). Because the command reports a formatting difference, this is not yet a clean format-check PASS for the committed source.
- Developer ran `flutter test test/widgets/conversation_timeline_test.dart`; result: **all focused widget tests passed** (`+7: All tests passed!`).
- Developer ran `flutter analyze`; result: **17 issues**: 4 warnings and 13 infos. Three warnings are in pre-existing `native_inference_screen.dart` declarations; one warning was a redundant non-null assertion in `conversation_timeline.dart`. The infos are existing unnecessary string escapes and string-concatenation style findings in `webview_bridge_service.dart` and its semantic-extraction tests.
- Follow-up source fix committed: removed the redundant `!` from the already-guarded observation byte value in `conversation_timeline.dart` (commit `24d29be148d0ed08f84a2146be90a72b648c0123`). This is not yet locally revalidated.
- Evidence source: developer-provided terminal output. Flutter test pass is accepted for the focused test only. Formatter clean status and post-fix analyzer result remain pending. No claim that `flutter analyze` is clean.
- Backend focused validation remains 48/48 PASS as recorded above. Overall Batch 3 remains **NOT ACCEPTED** pending post-fix Desktop checks, full-suite/regression gates, and macOS/product acceptance.
- `execution_enabled=False` remains unchanged.


## 2026-11-02 — Batch 3 Desktop post-fix revalidation (USER-REPORTED)

- Developer pulled `main` through commit `6c18836aee261836a4b90ffd5ea6c2c2ac344472` and reran the focused Desktop checks.
- `flutter test test/widgets/conversation_timeline_test.dart`: **all 7 tests passed**.
- `flutter analyze`: **16 issues remain** (3 warnings and 13 infos). The warning in `conversation_timeline.dart` for the redundant non-null assertion is gone. The 3 remaining warnings are unused declarations in `lib/screens/native_inference_screen.dart`; the 13 infos are style findings in `webview_bridge_service.dart` and `webview_bridge_service_semantic_extraction_test.dart`.
- `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart` again reported `Formatted ... (1 changed)`. Therefore a clean format-check PASS is **not** established; the formatter modified the file on this run. Re-run the check once more after formatting and report its exit/result.
- Evidence source: developer-provided terminal output. No claim that the analyzer is clean. Focused Backend remains 48/48 PASS; focused Flutter widget test is 7/7 PASS. Overall Batch 3 remains **NOT ACCEPTED** pending clean format verification, broader Backend/Flutter regression suites, macOS permission/OS integration checks, Workspace non-regression, and packaged-product acceptance.
- Safety boundary unchanged: `execution_enabled=False` and OS Action execution remain disabled.


## 2026-11-02 — Batch 3 Desktop format verification (USER-REPORTED PASS)

- Developer reran `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart` after applying the formatter; result: `Formatted 1 file (0 changed)`.
- The focused Desktop formatting gate for `conversation_timeline.dart` is now **PASS**. Combined with the previously reported focused widget test result (7/7 PASS), the timeline change passes its focused formatting and widget-test checks.
- `flutter analyze` still reports 16 pre-existing issues (3 warnings and 13 infos) as recorded in the immediately preceding entry; this is not an analyzer-clean result.
- Evidence source: developer-provided terminal output. Overall Batch 3 remains **NOT ACCEPTED** pending full Backend and Flutter regression suites, macOS Screen Recording/Accessibility integration checks, Workspace non-regression, and packaged-product acceptance.
- Safety boundary unchanged: `execution_enabled=False` and OS Action execution remain disabled.


## 2026-11-02 — Batch 3 full Backend regression validation (USER-REPORTED PASS)

- Developer ran `python -m compileall agent api tests` from `backend/`; no compilation errors were reported.
- Developer ran `python -m unittest discover -s tests -v` from `backend/`.
- Result: **2,212 tests passed, 6 skipped, 0 failures/errors** (`Ran 2212 tests in 12.178s`; final result `OK (skipped=6)`).
- Evidence source: developer-provided terminal output. The supplied output includes the final unittest summary and representative Workspace publication tests; the full suite is reported by the developer as completed.
- Backend full-suite regression gate is **PASS**. This supersedes the earlier focused-only Backend status; it does not establish the remaining Desktop/macOS/product acceptance gates.
- Overall Batch 3 remains **NOT ACCEPTED** pending full Flutter regression validation, macOS Screen Recording/Accessibility integration checks, Workspace non-regression/product acceptance review, and packaged-product acceptance.
- Safety boundary unchanged: `execution_enabled=False` and OS Action execution remain disabled.


## 2026-11-02 — Batch 3 full Flutter regression validation (USER-REPORTED PASS)

- Developer clarified that the full `flutter test` run completed successfully and all tests passed; the previously pasted excerpt was only the tail of a long log. The leading `TASK REJECTED: success=false` line was part of the test output and did not indicate a failing test run.
- The visible terminal tail ends with `00:11 +443: All tests passed!`; full-run outcome is **443/443 tests PASS**, with no test failures reported by the developer.
- Workspace service contract tests shown in the excerpt also passed, including normalization of valid entries and fail-closed handling of malformed entries.
- Evidence source: developer clarification plus terminal output excerpt. This establishes the full Flutter test-suite gate as **PASS**; it does not by itself establish runtime/manual macOS permission tests or packaged-product acceptance.
- Backend full suite remains 2,212 passed / 6 skipped / 0 failures. Desktop focused timeline formatting and 7 widget tests also pass. Overall Batch 3 remains **NOT ACCEPTED** pending macOS Screen Recording/Accessibility integration checks, final Workspace non-regression/product review, and packaged-product acceptance.
- Safety boundary unchanged: `execution_enabled=False` and OS Action execution remain disabled.


## 2026-11-02 — Batch 3 macOS Screen Observation and Accessibility preliminary smoke (USER-REPORTED PASS / PARTIAL)

- Developer ran the real Backend adapter path from the macOS source checkout using `MacOSComputerAdapter(process_manager=ProcessManager())` and `ComputerUseAction.READ_SCREEN` with a 15-second timeout.
- Result: **SCREEN_OBSERVATION_OK**. The adapter returned `mime_type=image/png`; strict Base64 decoding succeeded; the payload began with the PNG signature; decoded image size was **1,870,858 bytes**. This is real host evidence that the invoking Backend process could capture a screen image during this run (not merely a mocked observer test).
- Developer also ran `osascript -e 'tell application "System Events" to tell process "Finder" to get count of windows'`; it returned `0` without a reported permission error. This is preliminary evidence that the invoking Terminal/osascript context could query System Events, but Finder had no windows; it does **not** yet prove reading a real window's UI elements or the packaged MyAgent app's Accessibility authorization.
- Scope limitations: this validates source-checkout/Terminal execution only. It does not establish TCC authorization for the signed packaged MyAgent app or its bundled Backend child, nor end-to-end observation rendering in the packaged product. No UI interaction was performed.
- Next macOS gate: open a Finder window manually and query its window names and UI element count through System Events; then repeat READ_SCREEN from the packaged Release app after checking its Screen Recording authorization. Keep all OS input actions disabled during these checks.
- Evidence source: developer-provided terminal output in the project conversation; not independently executed by CI or this editing environment.
- Overall Batch 3 remains **NOT ACCEPTED** pending real Accessibility interaction-free UI inspection, packaged-app TCC checks, Workspace/product review, and packaged-product acceptance.
- Safety boundary unchanged: `execution_enabled=False` and OS Action execution remain disabled.


## 2026-11-02 — Batch 3 macOS Accessibility Finder UI inspection (USER-REPORTED PASS; TERMINAL CONTEXT)

- Developer opened a real Finder window with AppleScript; Finder returned window ID `1289`.
- Developer then queried the Finder process through System Events, retrieving the window name and UI-element count. Actual output: `Milad’s MacBook Air, 6`.
- This confirms that the invoking Terminal/osascript context could enumerate a real Finder window and read its UI-element count without an Accessibility permission error. The earlier `NO_FINDER_WINDOWS` result was an empty-window condition, not a permission denial.
- Combined with the previously recorded real READ_SCREEN result (`image/png`, valid PNG signature, 1,870,858 decoded bytes), source-checkout/Terminal Screen Observation and interaction-free Finder Accessibility inspection have both been demonstrated on the developer's macOS host.
- Evidence source: developer-supplied terminal output in the project conversation; not independently executed in this editing environment.
- Scope limitation: this does **not** establish Screen Recording or Accessibility authorization for the signed packaged MyAgent Release app or its bundled Backend child, nor packaged-app end-to-end observation/rendering. No click, typing, or other OS input action was performed.
- Next gate: inspect and validate the packaged Release app's bundle identity, signing/entitlements, TCC authorization and Backend-child process identity; then perform read-only screen observation from the packaged app. Workspace/product review and packaged-product acceptance remain open.
- Overall Batch 3 remains **NOT ACCEPTED**. Safety boundary unchanged: `execution_enabled=False`, `enabled=False`, and OS Action execution remain disabled.

## 2026-11-02 — Batch 3 Desktop observation payload hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a pre-decode Base64 length bound, an 8 MiB decoded-image bound and PNG-signature validation before Flutter receives screen-observation bytes.
- Added widget tests for malformed PNG payloads and oversized Base64 observations.
- Commits: `0aadb2e11f5055bfd08a6e9888a21e363ed22c39` (widget hardening), `02aea293df23446b6508ce5ea2e2a052fe2e82ee` (regression tests).
- **NOT RUN:** `flutter test test/widgets/conversation_timeline_test.dart`, `dart format --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart`, full Flutter suite and `flutter analyze`.
- **Status:** source updated on `main`; local validation pending. No PASS is claimed. Backend/API execution remains disabled.



## 2026-11-02 — llama.cpp capture-limit test fixture stabilization (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Developer-reported Backend full-suite result: 2,235 tests run, 1 failure, 6 skipped. The sole failure was `test_rejects_output_larger_than_capture_limit`; it received the generation-timeout error instead of the expected capture-limit error.
- Inspection found the test fixture kept its child process alive for 10 seconds after writing output beyond the configured 64-byte test limit. This made the assertion sensitive to output-reader scheduling.
- Updated only the test fixture to emit oversized stdout and exit. The existing adapter's reader-join and overflow checks remain unchanged; production timeout and capture-limit behavior were not modified.
- Source commit: `30dfb0e9997316809f2cb9016b7b6aab46b49b2f`.
- NOT RUN: focused llama.cpp adapter tests and the full Backend suite after this change. No PASS is claimed.


## 2026-11-02 — llama.cpp capture-limit regression and Backend full-suite validation (USER-REPORTED PASS)

- After stabilizing the oversized-output test fixture, developer ran `python -m unittest discover -s tests -v` from `backend/`.
- Exact reported summary: `Ran 2235 tests in 10.991s` and `OK (skipped=6)`. This establishes **2,235 tests passed, 6 skipped, 0 failures/errors** for the reported full Backend suite.
- The previously failing `test_rejects_output_larger_than_capture_limit` is included in the full discovery run; its pass is implied by the complete suite's zero-failure result. A separate focused-module run was not supplied and is not recorded as independently run.
- Evidence source: developer-provided terminal summary. Not independently executed in this editing environment; no CI result is used as acceptance evidence.
- Status: **Backend full-suite regression gate PASS** for this run. Other project acceptance gates remain independent and are not changed by this result.


## 2026-11-03 — CU-BD-03B capability-matrix regression expectation corrected (LOCAL REVALIDATION PENDING)

- Developer-supplied full Backend run reported 2,266 tests, 1 failure and 10 skipped. The sole failure was `test_supported_capabilities_are_reported_deterministically`: the macOS adapter correctly advertises the newly implemented `ComputerUseAction.IMPORT_PAYLOAD`, while the test's expected supported-capability set still reflected the pre-CU-BD-03B matrix.
- Test-only correction: added `ComputerUseAction.IMPORT_PAYLOAD` to `MacOSAdapterCapabilityMatrixTests.SUPPORTED`. No production capability or activation behavior was changed.
- Source commit: `75d02ac42179835d20a3b3656ce7ed09478a9523`.
- **NOT YET VALIDATED after the correction.** Required local commands from `backend/`: `python -m unittest tests.test_computer_use_adapter_hardening -v`, then `python -m unittest discover -s tests -v`; also run `python -m compileall agent api tests` and `git diff --check`. The previously reported 2,266-test run remains a FAIL for the pre-fix revision and must not be relabeled PASS.
- The prior developer-reported 32 focused lifecycle/integration tests and Preview document-registration smoke remain separate evidence; the Preview smoke still requires human visual confirmation of rendering/no error dialog. Computer Use activation flags remain disabled.


## 2026-11-03 — CU-BD-03B macOS Preview visual acceptance follow-up (USER-REPORTED PASS)

- Developer confirmed that the real Preview window opened and visibly rendered the red-and-blue checkerboard PNG fixture.
- This closes the human visual-rendering confirmation that was explicitly pending in the earlier Preview smoke entry. Combined evidence for the real macOS smoke: the automated test passed **1/1** (0.294s), the managed staged bytes matched the fixture, Preview registered the PNG as an open document, and the developer visually saw the checkerboard image.
- The developer also reported the focused Backend validation batch passed **57/57** tests (8 adapter-hardening tests plus 49 payload-import/transfer/store/approval/composition integration tests); `python -m compileall agent api tests` and `git diff --check` completed without reported errors. These are developer-supplied local results, not independently executed here.
- The Preview smoke and visual confirmation establish this tested PNG-to-Preview path only. They do not establish all CU-BD-03B acceptance gates, request-terminal payload cleanup integration, full Backend regression after the capability-matrix fixture correction, broader Workspace non-regression, or other application/file formats.
- **Status:** Preview real-app smoke = PASS (user-reported); CU-BD-03B overall = PARTIAL / NOT ACCEPTED pending remaining contract and regression gates. Computer Use flags remain `enabled=False` and `execution_enabled=False`.

## 2026-11-03 — CU-BD-03B Preview visual confirmation (USER-REPORTED PASS)

- Developer confirmed that the real Preview window opened and visibly rendered the red-and-blue checkerboard PNG. The confirmation answers the smoke test's requested human check; the user reported no import/error dialog.
- This closes the visual-confirmation sub-gate for the previously run Preview smoke only. The smoke result remains developer-reported: **1/1 PASS** (0.294s), staged bytes matched the fixture, and Preview listed the PNG document.
- This evidence predates the request-terminal cleanup source batch below and must not be treated as validation of that new branch.

## 2026-11-03 — CU-BD-03B request-terminal cleanup wiring (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source branch: `codex/cu-bd-03b-terminal-payload-cleanup`. Changes add an optional RequestStateManager terminal callback for opted-in Computer Use requests; it runs after durable completion/failure/cancellation/recovery transitions. AgentContainer binds it to source-payload cleanup.
- Staged application copies are intentionally retained until the existing 300-second TTL because `open -a` completion does not prove the target application has finished reading the file. The existing 30-second expiry sweep removes them after expiry. Source payload bytes are cleaned at request terminal. Staged application copies remain until TTL because app consumption is asynchronous and unverified.
- Failed unlink operations retain their in-memory records for retry. Expired source payload references fail closed while cleanup is pending. Cleanup callback failures are logged, queued for in-process retry, and do not change the durable Request state; the existing 30-second expiry sweep retries them.
- Regression source added/extended for terminal `set_response`, `update_status`, `cancel`, interrupted-request recovery, callback failure, AgentContainer composition, request isolation, failed unlink retry, periodic terminal-cleanup retry, and expired payload/transfer cleanup retry.
- **NOT RUN on this branch:** from `backend/`, run `python -m unittest tests.test_computer_use_request_terminal_cleanup tests.test_computer_use_payload_store tests.test_macos_payload_transfer tests.test_agent_container_computer_use_composition tests.test_request_state_persistence tests.test_request_worker_reliability -v`; then `python -m compileall agent api tests`, `git diff --check`, and `python -m unittest discover -s tests -v`. Rerun `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` to confirm the live app path against this branch.
- Process-restart limitation: payload records and temporary roots are process-local/in-memory. A crash before callback/shutdown can leave orphaned temporary files that a new process cannot enumerate from the lost store index; cross-process orphan discovery is outside this batch.
- Evidence status: source and regression tests committed to the feature branch; no local validation PASS is claimed. Computer Use flags remain disabled.

- Source commit references:
  - RequestStateManager terminal callback/retry: `e2b27537144bb226509eb452448e50fc1cf188c4`
  - AgentContainer callback composition/periodic sweep: `846efed05d2e634d4e0c73fc25943a7940de658b`
  - Trusted payload-store cleanup retry/fail-closed expiry: `50eae588d24ef5a9d7f80868321d38ce0d75ed6c`
  - macOS staged-transfer cleanup retry/TTL: `48f97aa73e7942593fcc06442d5cbdbc84d3c52f`
  - Lifecycle tests: `e9fe5e8fadfcd6335ff8906e50111473766f70e4`
  - AgentContainer composition tests: `29ceec9bf7482658e9dd9bdf003f53cac24cb508`
  - Payload-store cleanup tests: `c5707125a6bd664643c8028193ca177db5b2f178`
  - macOS transfer cleanup tests: `58da1e4cf4d296e95f86971b0fa28e4341bbebd5`


## 2026-11-03 — CU-BD-03B terminal-cleanup pre-landing validation attempt (USER-REPORTED PARTIAL; NOT A BATCH PASS)

- Before the terminal-cleanup source was landed on `main`, the developer ran the requested focused command from `backend/`: `python -m unittest tests.test_computer_use_request_terminal_cleanup tests.test_computer_use_payload_store tests.test_macos_payload_transfer tests.test_agent_container_computer_use_composition tests.test_request_state_persistence tests.test_request_worker_reliability -v`.
- Result: **43 tests passed; 1 test-module import error**. Python reported `ModuleNotFoundError: No module named 'tests.test_computer_use_request_terminal_cleanup'`; the lifecycle test file was not yet present in the developer's then-current `main` checkout. This is not a production assertion failure and does not validate the new lifecycle implementation.
- `python -m compileall agent api tests`: completed without reported compilation errors. `git diff --check`: no output/errors.
- Status: **PARTIAL / NOT ACCEPTED**. Rerun the focused command after pulling the direct-to-`main` source commit; then run full Backend discovery and the opt-in Preview smoke. Do not count the 43 passing tests as validation of the newly landed terminal-cleanup code.
- Evidence source: developer-supplied terminal output; not independently executed by this agent.


## 2026-11-03 — CU-BD-03B request-terminal cleanup source landed on main (VALIDATION PENDING)

- Direct-to-`main` implementation commit: `78bece7e9942a9bd58f22334098dece2548616b1`.
- Scope: RequestStateManager terminal callback and retry; AgentContainer source-payload cleanup binding; retryable payload-store and staged-transfer unlink cleanup; fail-closed expired-source access; lifecycle/composition regressions; contract/context/changelog synchronization.
- No local validation has been reported for this exact commit. The earlier developer run was against the pre-landing checkout and had 43 passing tests plus one import error because the new lifecycle test module was absent. `compileall` completed and `git diff --check` was clean, but neither validates the new behavior.
- Required local validation from `backend/` after pulling `main`: focused lifecycle/payload/transfer/composition/request-state/request-worker tests; `python -m compileall agent api tests`; `git diff --check`; `python -m unittest discover -s tests -v`; and the opt-in Preview smoke. Keep Computer Use flags disabled until acceptance gates pass.


## 2026-11-03 — CU-BD-04 Desktop Chat ingress integration (SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING)

- Added an authenticated Flutter ingress client for request session creation, application/window discovery, selected-window capture, disclosure creation and explicit approval/rejection.
- Local Ollama Chat now creates the same request-bound session before capture, requires the user to select an application and window, presents capture metadata and requires a separate explicit approval before passing only `disclosure_id` + `digest` to the Ollama inference endpoint.
- Flutter never receives image bytes. Reject/cancel stops before inference. GGUF remains blocked for image ingress; WebView/remote Providers and file-picker import remain unsupported.
- Added focused Flutter service tests for request/model binding, discovery query scope, capture metadata, disclosure approval and Ollama reference forwarding.
- Validation NOT RUN: Flutter tests/analyze/format, Backend focused tests, macOS Screen Recording/Accessibility permission flow, and real Local Ollama image inference remain user-machine gates. Feature gates remain disabled.
- Source commit: `3f384988e3b700ad804da72e51985eec32150841`; follow-up test/docs commit pending.


## 2026-11-03 — CU-BD-04 user-selected image-file ingress (SOURCE IMPLEMENTED / LOCAL VALIDATION PENDING)

- Added an authenticated raw-byte upload endpoint for user-selected PNG/JPEG images. The endpoint streams with an 8 MiB hard limit, validates filename/path safety, MIME/extension and magic bytes, binds the staged opaque payload to the active request and exact provider/model, and returns metadata only.
- Desktop file picker is explicit and accepts one PNG/JPEG up to 8 MiB. It uses the same disclosure review and explicit approval step as selected-window capture.
- Added Backend API and Flutter service regression tests for accepted image bytes, MIME/signature mismatch, identity binding, authentication and client-side size/type bounds.
- Validation NOT RUN: focused Backend tests, Flutter tests, formatter/analyzer, macOS file-picker integration and real Ollama image inference remain pending. Feature gates remain disabled.
- Source commit: `f3e66c34efb5605148a85ec5ae13984b75a7b21f`; test/docs commit pending.


## CU-BD-04 destination fail-closed UI guard (2026-11-03)

- Chat now refuses Computer Use sends to non-local Providers and Local GGUF before clearing the composer or creating a request. The UI explicitly states that inbound image ingress is currently limited to Local Ollama.
- This prevents the Computer Use toggle from silently proceeding without the requested observation data on unsupported destinations.
- Source change is committed; tests/analyzer remain NOT RUN.


## 2026-11-03 — CU-BD-04 local validation feedback fixes

- Fixed invalid Python syntax in `test_computer_use_disclosure_api.py`: the request-registration patch is now started as a patcher and its mock is asserted separately, rather than using an invalid `as` clause inside a tuple.
- Fixed the Flutter malformed-disclosure test to assert the synchronous `ArgumentError` with a synchronous matcher; validation occurs before a Future is returned.
- User reported the original failures under Python 3.14.6 and Flutter test. These fixes are committed; the focused suites must be rerun locally to establish the next validation result. No pass is claimed.

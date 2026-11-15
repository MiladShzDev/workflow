## 2026-11-15 — ADR-080 CU-A postcondition capture unexpected-exception hardening (SOURCE + TEST COMMITTED; VALIDATION PENDING)

- Task postcondition capture now converts unexpected ordinary adapter/native-observer exceptions into `unverified/task_postcondition_capture_unavailable`, with an empty evidence map.
- Unexpected ordinary persistence exceptions now become `unverified/task_postcondition_evidence_persistence_failed`, also with an empty evidence map.
- The macOS adapter similarly fails closed for unexpected ordinary exceptions at the native helper boundary.
- Added regressions for unexpected adapter and Evidence Store exceptions. Source commits: `2081345bcd56df2f728051f325dc7e287333ea8a`, `24910545bcd39382e69ca220a26c7f8b2cee2a44`; test commit: `f0a858b0adae50ab2389a17104ef190080dbef35`.
- The prior 47-test focused PASS predates this change. Local validation pending. CU-A remains PARTIAL; CU-B remains BLOCKED; no E2E until the final ADR-080 gate.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store read serialization validation

- Developer-reported local validation from `backend/`: focused four-module pytest suite **47 passed, 14 subtests passed in 0.32s**; targeted `compileall` for the Evidence Store and postcondition capture modules completed without reported errors.
- This run includes the concurrent reader/publication regression: a read waits while a multi-record batch publication is paused, then observes the completed record after publication proceeds.
- Source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Evidence is developer-reported; no assistant-side local execution or exact local checkout SHA is claimed. Focused validation only. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred to final acceptance.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store reader serialization (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

- Evidence Store reads now use the same inter-process lock as batch writes and startup recovery, preventing readers from observing an in-progress multi-record publication/recovery state.
- Added a threaded regression that pauses the first record publication and verifies a concurrent read waits until the complete batch is published.
- Source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Local validation is pending; the prior 46-test PASS predates this change. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred to the final acceptance gate.

---

## 2026-11-15 — ADR-080 CU-A evidence batch rollback recovery validation

- Developer-reported local validation from `backend/`: the focused four-module pytest suite passed **46 tests and 14 subtests in 0.24s**; `python -m compileall -q agent/computer_use/task_completion_evidence_store.py agent/computer_use/task_postcondition_evidence_capture.py` completed without reported errors.
- This run includes the rollback-failure recovery regression added after the earlier 45-test run. The test covers retaining the durable journal when immediate rollback cannot remove a published record, then recovering on Store initialization.
- Source/test commits: `3e09db30062cc2c783a929f576e990ebe73ed287` and `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- Evidence is developer-reported; no assistant-side local execution or exact local checkout SHA is claimed. Focused validation only. CU-A remains PARTIAL; CU-B remains BLOCKED; ADR-080 E2E remains deferred to the final CU-A–CU-H acceptance gate.

---

## 2026-11-15 — ADR-080 CU-A Task evidence batch persistence

- Implemented bounded batch persistence for Task postcondition Evidence. The Store prevalidates and stages all records before publishing, checks capacity/idempotency under one lock, uses a durable transaction marker for startup rollback after interrupted batches, removes abandoned staging files, and rolls back records published by the current call when publication fails. Single-record API compatibility is retained.
- Task capture now persists the complete postcondition set in one batch and fails closed without returning partial evidence references.
- Added focused regression coverage for idempotent batch retry and mid-publication storage failure. Local test execution remains pending.
- This does not close live macOS/TCC process-attribution acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred to the final CU-A–CU-H acceptance gate.

---

## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding

- Corrected Task completion evidence capture to use the trusted read-only Swift Accessibility helper instead of the osascript / System Events process query. The helper requires Accessibility trust, resolves the exact bundle ID, reads the AX application role, and for application_focused cross-checks NSWorkspace.frontmostApplication with the target application's AX focused window. It does not activate or focus the target.
- Capture now emits a versioned schema_version=1 observation and binds PID and launchDate-derived process-instance identity, re-resolves the bundle ID after observation, and fails closed if the process instance changes. The independent Task verifier requires the exact process-instance field in the persisted evidence.
- The public evidence provenance remains macos.accessibility / ui.accessibility, now aligned with the actual capture mechanism. Operation-level System Events paths are unchanged.
- Source commits: Swift helper a6da902751c849a812267c8c412552dc6436ec1e, Python observer 3a80209b97a8d287f6da51c607f61b519980c6bf, adapter d1bb727f36f0b23781d1d313e69396a176504890 and strict validation 1c233de5fd6ff2a5196072292c117e7c89e5def1, evidence capture/verifier b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80 and 17d504c4ea7ee65be6d66fbb57aedb5297831799; regression commits are recorded in the Validation Log.
- Local validation pending: focused Backend pytest modules, Swift helper type-check and compileall must be run on the developer Mac. No test/build PASS is claimed. Live helper TCC responsible-process attribution and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.
## 2026-11-15 — CU-A Desktop validation update

- Local developer report: `flutter test test/services/task_service_test.dart` passed **36 tests**; `flutter test test/native_inference_service_test.dart` passed **53 tests**.
- Dart format modified the five target files on the initial invocation; a subsequent format invocation reported **0 changed**. The test runs preceded the final formatter pass, and no post-format test rerun is claimed.
- Focused unit/regression evidence only; no live macOS/TCC/E2E acceptance. CU-A PARTIAL; CU-B BLOCKED.

## 2026-11-15 — CU-A Desktop terminal prompt cleanup follow-up

- Fixed the cancellation/terminal-state race for Local Computer Use parent Requests. After cancellation is not confirmed, the Desktop checks the exact Backend Request status and removes the retained prompt only when that same Request is confirmed terminal. Unavailable/live/mismatched state retains the prompt.
- Source commit: `abb54002d8f920d03b9800a2eefa511211401c0e`; regression test commit: `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`. Local validation pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop local cancellation cleanup fence (SOURCE COMMITTED; VALIDATION PENDING)

- Found four Local Computer Use failure/rejection paths that cancel the parent Task while leaving its retained prompt entry in the Desktop registry. These paths could consume bounded capacity even after Backend cancellation succeeded.
- Added `_cancelTaskAndReleaseComputerUsePrompt`: it removes only the exact Request prompt and only when `TaskService.cancelTask` confirms cancellation. If Backend cancellation fails, the context is retained; Operation-level cancellation remains separate and does not clear the parent Session prompt.
- Updated the four local admission/disclosure failure paths to use this helper. The explicit user cancellation path retains its existing confirmed-cancellation cleanup.
- Source commit: `600e3930effc0a43252dc28274ca9fb3662975d3`.
- The previously reported 53-test Flutter PASS predates this follow-up source change. Re-run focused Flutter tests and the clean Dart formatter check after formatting. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop prompt-registry capacity fence: focused Flutter validation (DEVELOPER-REPORTED PASS)

- Developer ran from `desktop/`: `flutter test test/native_inference_service_test.dart` → **53 tests passed** (`00:01 +53: All tests passed!`).
- Developer then ran `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. The formatter reported that all three files were formatted/changed (`Formatted 3 files (3 changed)`). Because the command modified files, this is **not yet a clean format-check PASS**; rerun the same command after formatting and confirm it reports zero changed files.
- Evidence is developer-reported from the local macOS checkout; no assistant-side execution or checkout SHA is claimed. Flutter focused test PASS is recorded; formatter clean-check remains pending.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop active Session prompt-capacity fence (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Replaced FIFO eviction in `ComputerUseRequestPromptRegistry` with fail-closed capacity admission. A full 32-entry registry refuses a new prompt while preserving every existing active Request context; updating an existing Request remains allowed.
- Both Local and API Provider entry points check capacity before persisting/starting the new Task. The user receives a clear message to finish or cancel an active Session before starting another.
- Regression coverage now proves capacity rejection does not evict active prompts, a slot becomes reusable after exact Request cleanup, existing-entry refresh remains supported, and invalid bounds/context are rejected.
- Source commits: `79e06ffcdbf504d8655490f0b0f47903e5a9cff3`, `f115236cae28f3f7230da474268c5a8b8d114840`; test commit: `32825c7ff757065e036310e649904ea97b0c8bca`.
- **Local validation pending:** from `desktop/`, run `flutter test test/native_inference_service_test.dart`, then `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. No PASS is claimed. This is a Desktop context-retention reliability fix only; Backend lifecycle authority is unchanged. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop Request-context lifecycle bound (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop now bounds original Computer Use prompt retention across both Local and API Provider paths using a shared 32-entry registry.
- Confirmed parent Task cancellation removes the exact retained prompt; Operation-level cancellation preserves Session context for reconciliation/continuation.
- Added three focused registry regressions. Local Flutter test and formatter checks are pending; no PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Source/test commits: `0342c650eae0ed37399484db7595b4675e5daa67`, `3d7fedcb38ca0e745df457edb55bbf0c91602cf3`, `4f5d4ad203cd4e93d027cff2d65db387a796a093`, `8335cd7ba55de7b90bd3ebf237a7ce04184a3402`.

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer ran the seven-file focused Backend suite from `backend/`: **71 passed, 12 subtests passed in 0.62s**.
- The Request/Session immutable binding fence is focused-test validated. Full CU-A acceptance, live macOS/TCC and end-to-end evidence remain outstanding; CU-A stays PARTIAL and CU-B stays BLOCKED.

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Task completion finalization now revalidates all immutable Request/Session admission bindings before and after local evidence capture. SessionStore repeats the validation under the Request completion guard and persistence lock before committing SessionCompleted.
- Regression coverage includes Conversation, Provider, Model and Provider fingerprint drift, plus drift between preparation and final commit.
- Source commits: 980727c187605d8a46215ee979e6fc1526da82d5, f095976f552f579cc80acf2710787ebc3a8a387f; tests: 5b408e182c850eae26f6346225dfa4cf8ba64975.
- Local validation pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — macOS Accessibility title-only regression retest (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer reran validation after syncing the fixture correction on `main`.
- From `backend/`, `pytest -q tests/test_macos_accessibility_observer.py` — **17 passed, 1 skipped in 0.05s**.
- From `backend/`, `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` returned to the shell without reported errors.
- This confirms the corrected title-only regression fixture and the Swift observer's static type-check at the developer's local checkout. The exact local checkout SHA was not included in the supplied output.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused observer tests and Swift type-check only. No live VS Code observation was repeated, so useful editor-text extraction remains unproven. No full Backend suite, packaged macOS/TCC attribution, or Desktop/macOS E2E acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Accessibility title-only regression fixture correction (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Follow-up commit on `main`: `fafccdc4b3125d499ab9e35b36a6786320c1c34c`.
- Corrected the regression fixture to encode two actual newline-separated window-title lines (`"myagent\nmyagent"`) rather than a literal backslash-n sequence. The prior fixture accidentally supplied a non-title string to the production classifier, so the test did not model the real Swift JSON output.
- Production observer logic and Swift helper are unchanged; the title-only fail-closed behavior remains the intended contract.
- Developer-reported pre-correction result: 1 failed, 16 passed, 1 skipped. Retest on the synchronized local checkout is pending; no PASS is claimed.
- Required local commands from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py` and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — VS Code/Electron title-only Accessibility result regression (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- Backend observation parsing now checks whether a `complete` AX result contains text beyond the focused-window title. If the only captured strings repeat the window title and the remaining elements are unlabeled native chrome, the result becomes `unsupported` with empty text/elements; window and process identity remain available for diagnosis.
- Added a focused regression using the observed `myagent` / unlabeled-button shape, plus a source guard preventing any `AXUIElementSetAttributeValue` or `AXManualAccessibility` write/enable path.
- The change does not enable Electron accessibility, activate/focus VS Code, or alter app settings. Electron's documented manual accessibility switch is a state mutation and remains out of scope.
- **Local validation required from `backend/`:** `pytest -q tests/test_macos_accessibility_observer.py`; `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. The assistant did not execute these commands. Live VS Code re-observation is also pending.
- This correction prevents a title-only result from being mislabeled as complete; it does not make VS Code expose its editor tree. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 macOS Runner test-target compile correction (LOCAL RETEST PENDING)

- The attached `xcodebuild test` log failed before XCTest execution because three legacy `RunnerTests.swift` methods referenced `DevelopmentBackendLocator`, which is absent from the tracked repository and unused by current production startup.
- Removed those orphaned tests without changing production behavior. The short-form `OperationVisualCaptureTaskRegistry.values/removeAll` diagnostic is not present in the attached full log and is not reproduced by current `AppDelegate.swift` call sites; it remains unverified pending an exact diagnostic/location.
- Corrective source/docs commit is recorded in the repository. Local Xcode retest, Debug Runner launch and live TCC attribution remain pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 macOS Runner Swift compile correction (LOCAL RETEST PENDING)

- Developer-reported `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` failed during Swift module emission: calling the `@MainActor` registry's initializer from AppDelegate's synchronous stored-property initializer is not allowed.
- Corrective source commit: `39ccbfe3821d41d11b2a6f60490eca660ac66ac3`. The registry type is no longer globally actor-isolated; its only call sites remain inside the Runner's explicit `Task { @MainActor ... }` capture/cancellation handlers and the main-actor XCTest. This keeps access serialized on the main actor while allowing AppDelegate property initialization.
- **Not yet validated:** macOS Runner XCTest/build after the correction, Debug Runner launch, and live TCC attribution. Do not treat the prior failed build as a test result or claim a Swift PASS.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local formatter changes and all runtime artifacts.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation hardening

- Source commit: `c7b1a2721a0323e34cb491e37e98f3a9b7b9bd28`; regression-test refinement: `21b45f99c4e7067fba646ae87e18108800df59e0`.
- The macOS Runner now retains an Operation's visual-capture task reservation after cancellation is requested. The reservation is released only by the capture Task's completion defer, after any awaited ScreenCaptureKit call unwinds.
- The Swift XCTest now awaits the cancelled Task and verifies the reservation remains present before Task exit and is released by its defer afterward.
- Local macOS Runner XCTest, Debug Runner compilation/launch and live TCC attribution remain pending. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Latest developer-reported Flutter test result remains **47 passed** at checkout `1c18c528d30c556f5a761c3316b10a17e59d8454`; it predates these native commits and does not validate Swift Runner code.

---

## Latest ADR-080 implementation checkpoint — 2026-11-14

- Backend completion-endpoint regression and full Backend suite were developer-validated at `ca618128e7eed3e8c611794236d420c579ea6e77`: **3,083 passed, 11 skipped, 522 subtests passed**.
- Desktop native inference Flutter tests were developer-validated at `1c18c528d30c556f5a761c3316b10a17e59d8454`: **47 passed**. The subsequent formatter reported two files changed locally; those local edits must be preserved and reconciled, not overwritten.
- Latest native source batch on `main`: macOS Runner capture cancellation retains the exact Operation reservation until the native Task exits; a Swift XCTest regression was added. Local XCTest and Debug Runner validation are pending.
- Overall ADR-080 remains **CU-A PARTIAL / CU-B BLOCKED**. Backend/Flutter unit-test success does not establish live macOS TCC attribution or Desktop E2E.
- See [Current Phase](docs/roadmap/CURRENT_PHASE.md), [Implementation State](docs/implementation/IMPLEMENTATION_STATE.md), [macOS TCC Acceptance](docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md), [Validation Log](docs/history/VALIDATION_LOG.md) and [Changelog](docs/history/CHANGELOG.md).

---

## 2026-11-14 — Latest validated ADR-080 checkpoint

- **Checkout:** `ca618128e7eed3e8c611794236d420c579ea6e77` on `main`.
- **Backend validation (developer-reported, local Mac):** focused completion-endpoint regression **1 passed**; `backend/tests/test_computer_use_approval_api.py` **48 passed, 2 subtests passed**; full `pytest -q backend/tests` **3,083 passed, 11 skipped, 522 subtests passed, zero failures**.
- The latest change corrected a stale API regression test to model a valid awaiting Request and exact Session, and to assert fail-closed behavior when Backend postcondition Evidence is unavailable. No production code changed in that correction.
- **Scope boundary:** this is Backend test-suite evidence, not live macOS/TCC, packaged-app attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED until CU-A acceptance.
- Canonical detail: [Implementation state](docs/implementation/IMPLEMENTATION_STATE.md), [Current phase](docs/roadmap/CURRENT_PHASE.md), [Validation log](docs/history/VALIDATION_LOG.md), [Changelog](docs/history/CHANGELOG.md).

---

## 2026-11-14 — ADR-080 CU-A terminal Request reconciliation regression correction (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected `reconcile_terminal_operation_session`: terminal parent Requests, cancelled Sessions, and elapsed Session deadlines durably reconcile an Operation fence without constructing or persisting Provider feedback. Strict digest/evidence requirements remain enforced for resumable feedback.
- Regression: `test_rejected_request_waits_for_unknown_operation_reconciliation` verifies the `Reconciled` event has no feedback before the parent rejection is applied.
- **Exact developer-confirmed local checkout:** `968e0c2f52adfd2fbc81bc621a4e3018218f5ed6` on `main`; the developer supplied successful fetch, fast-forward merge, and `git rev-parse HEAD` output.
- **Focused command:** `pytest -q backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py`.
- **Focused result:** **56 passed in 0.59s**.
- **Full Backend command:** `pytest -q backend/tests`.
- **Full Backend result:** **3,079 passed, 11 skipped, 522 subtests passed in 17.55s**; zero failures.
- Evidence provenance: exact checkout SHA, commands, and terminal output supplied by the developer from the local Mac. The assistant did not execute these tests.
- **Regression correction batch: PASS** for the four focused modules and complete Backend pytest suite at this exact checkout. This does not establish live macOS/TCC behavior, packaged-app attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---
---

## 2026-11-14 — ADR-080 CU-A durable verified Operation feedback handoff (FOCUSED LOCAL REGRESSION VALIDATION PASS; DEVELOPER-REPORTED)

- Added a bounded, versioned, digest-bound feedback projection for terminal Operations. It carries exact Session/Request/Conversation/Provider/Model/Operation identity, including Provider and policy fingerprints, independently verified Action outcomes, verified success/failure conditions and opaque evidence references only.
- Wired the projection into durable `OperationVerified` / `Reconciled` Session events and validates it during event replay. Legacy events without the optional feedback field remain readable.
- Added focused unit and terminal-verification integration regressions. No raw UI text, screenshots, prompts, Provider output or evidence contents are included.
- Provider adapter delivery and generic replanning remain unimplemented. No Tool dispatch or execution capability is enabled.
- **Focused validation (developer-reported, local Mac):** exact checkout `2713b4f10f2d1a6579aa7166250dc0a819fe423d` on `main`; the developer confirmed this SHA with `git rev-parse HEAD` after fast-forward synchronization. Command: `pytest -q backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py` — **44 passed in 0.48s**.
- Evidence provenance: terminal output and checkout SHA supplied by the developer; the assistant did not execute the tests. This is focused regression evidence for these three modules only. `backend/tests/test_computer_use_task_session_lifecycle.py` and the full `pytest -q backend/tests` suite were not run for this validation. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A Desktop Operation/Task lifecycle separation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop no longer sends the reject-only `POST /computer-use/sessions/{request_id}/complete` assertion after an Operation approval rejection, a legacy Action proposal rejection, an Operation terminal outcome, an Action failure, invalid model output, or Provider inference/transport failure. These outcomes are not trusted parent Task completion.
- The client completion assertion is now called only for an explicit model completion signal. Its response remains non-authoritative: only Backend `success=true, status=completed` can clear the retained Task prompt/context. A typed `ComputerUseSessionCompletionTrigger` policy makes the permitted trigger explicit and testable.
- Regression added to `desktop/test/native_inference_service_test.dart`; Desktop call sites updated in `desktop/lib/main.dart`.
- Source commits: `0d190a704e29ee01614766a1678ecebaa9a46d34`, `dea4f3d1f43b667105b108c704854d206f7ec9d2`, `547f51ecc07e62f04df5d5e5ac2bce9bf3d264e4`, `ce207a49f46fedc2a69acb419a2db61bd8477236`, `39d52bc2c5b20edf34824867ff0b9772f32d8013`, `2c113238d61f9739ec3ddddc7708f1b22ae15c50`.
- **Validation pending:** developer must run from `desktop/`: `flutter test test/native_inference_service_test.dart`; then `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. No local test or formatter PASS is claimed.
- **Acceptance boundary:** this is a Desktop lifecycle call-site correction only. It does not implement generic Provider feedback/replanning, prove Backend Task finalization on live macOS/TCC, or establish Desktop/macOS E2E. CU-A remains PARTIAL; CU-B remains BLOCKED until CU-A acceptance.

---

## 2026-11-14 — ADR-080 CU-B-03 Provider Tool Capability Negotiation (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Added `backend/agent/computer_use/provider_tool_capabilities.py`: immutable trusted adapter capability profile bound to exact Provider ID, Model ID and Provider fingerprint; strict parsing of untrusted Provider capability declarations; deterministic negotiation against both the trusted adapter upper bound and the closed Tool Schema Registry.
- Provider claims can only narrow the trusted tool set. Unknown tools are classified unsupported; per-Tool schema version mismatches are not advertised; trusted profile/registry disagreement fails closed. A destination mismatch is rejected.
- Generic Provider task-specialty `CapabilityProfile` and the existing local `TrustedCapabilityRegistry` are not treated as Provider Tool execution authority. Negotiated output is a read-only advertisement result and exposes no dispatch, execute or authorize operation.
- Added `backend/tests/test_provider_tool_capabilities.py` for intersection, provider-forged/unknown capabilities, omitted tools, schema mismatch, empty registry/profile, exact destination binding and constructor/parser hardening.
- Source/test commits: `b70ef98494969836990f6743a7e995f356c19b8a`, `3ccb43a5bf12aa2ff8e0abc44a48e801b4168946`.
- **Validation (developer-reported, local Mac):** checkout `59d83f4c69f4a2a679db726dfbf2c8931a23884b`; `git rev-parse HEAD` and `git rev-parse origin/main` matched. Command: `pytest -q backend/tests/test_provider_tool_capabilities.py backend/tests/test_provider_tool_registry.py backend/tests/test_provider_tool_contract.py` — **38 passed, 60 subtests passed in 0.11s**. The assistant did not execute the tests. This is focused regression evidence only; the full Backend suite and live macOS/TCC/Provider/dispatch/E2E were not run. Provider adapters, live Provider handshake, Tool dispatch, OS/Workspace execution and E2E are not included. CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-B-02 trusted Provider Tool Schema Registry (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Added `backend/agent/computer_use/provider_tool_registry.py`: immutable trusted Tool definitions, closed registry construction, deterministic Tool enumeration, exact Tool-name resolution, bounded strict JSON-schema subset validation, and defensive Provider-facing schema projections.
- Registry definitions can only be supplied by trusted Backend composition. Unregistered Tool names fail closed. The default registry is empty; no contract Tool is advertised or enabled until its complete schema is explicitly reviewed and registered.
- Added `backend/tests/test_provider_tool_registry.py` covering closed registration, malformed/duplicate definitions, schema/type/bounds enforcement, unknown properties, defensive copies and the non-execution boundary.
- Source/test commit chain: `e41ebc57bba270b195ea24c7a5d9044f4a1510a1`, `b208dd840631d4e588386d02732754b80e0b1d7f`, `e94723ed6edb13ef8d84b04f504d014364888ad8`, `49ab032619a210e733fe64c2424102b0f5d92e1e`, `6abb428c2abc9c3b4d47863cb69bae41e6b3ddd4`, `872f01bb6a010475aec95090d843ec046eaadcc1`, `be502ad160b5f9f558a08bf70a9e9e95330aafe2`, `b9cc838a2a2402a613dfae61cdd5b56ad9ef67ed`.
- No Capability Negotiation, Provider adapter, Tool dispatch, OS execution, Workspace access, Action catalogue expansion or production Tool enablement is included. Capability profile evidence is not treated as execution authorization.
- **Validation (developer-reported, local Mac):** exact checkout `aad78d626621f5c853193541644db710c104d26f`; immediately before validation, `git rev-parse HEAD` and `git rev-parse origin/main` both returned this SHA. Command: `pytest -q backend/tests/test_provider_tool_registry.py` — **13 passed, 15 subtests passed in 0.09s**. The assistant did not execute the tests. This is focused Registry regression evidence only; the full Backend suite, live macOS/TCC, Provider adapter/dispatch and end-to-end acceptance were not run. CU-A remains PARTIAL; CU-B remains BLOCKED pending subsequent interface batches and acceptance.

---

## 2026-11-14 — ADR-080 CU-A durable Provider interaction correlation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `active_provider_interaction_id` to newly created Session snapshots and bound ProviderInteractionStarted/Completed plus ToolCallAdmitted/Completed/Rejected events to the exact active iteration and Provider interaction. A single Provider interaction may be active per iteration; interaction completion is rejected while a Tool Call remains active; an iteration cannot complete while either remains active.
- Existing Session snapshots and event ledgers without the new optional field retain legacy replay compatibility. Legacy Tool Call event payloads remain readable only on those legacy snapshots; new snapshots require explicit iteration and Provider-interaction correlation.
- Source: `backend/agent/computer_use/session_domain.py`. Tests: `backend/tests/test_session_provider_interaction_correlation.py` plus updated Tool Call lifecycle coverage in `backend/tests/test_computer_use_session_store.py`.
- Source commit chain: `1c355764ec785f45cc1dcdda52650d789ed9d924`, `96c1897a2f55a654718971b9ef56cfbb37198fe5`, `0796634c48250f3bd79c68f724888b95983a49c5`; test commits: `acbd0ebf4f387567b6f4d9ad256a00fe24c3f4ae`, `a7fa33493144718f95bb36b62b05fb9ff0bcce3c`, `7419d801f52364f515cb0fe077223e10e1180ab8`.
- Focused local validation command (repository root): `pytest -q backend/tests/test_session_provider_interaction_correlation.py backend/tests/test_computer_use_session_store.py`.
- No Provider adapter, Tool registry, capability negotiation, dispatch, OS execution or Workspace access is added. ProviderToolCall/Result envelope validation remains a separate primitive.
- **Validation (developer-reported, local Mac):** checkout `1b69ae772be8904e37626f1ee0cfe324d1ce0710`; command `pytest -q backend/tests/test_session_provider_interaction_correlation.py backend/tests/test_computer_use_session_store.py`; result **24 passed in 0.20s**. Assistant did not execute the tests. This validates the focused Session/Provider Interaction correlation scope only; no full Backend suite or live macOS/TCC/Desktop E2E claim. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 CU-B Provider Tool envelope primitives (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Added versioned immutable Provider Tool Call/Result envelopes with exact field validation, opaque identity correlation, bounded canonical JSON, typed result statuses and explicit non-replayable unknown-outcome semantics.
- Source: `backend/agent/computer_use/provider_tool_contract.py`; tests: `backend/tests/test_provider_tool_contract.py`.
- Developer-confirmed local Mac checkout: `f6c558a2092c4a08150a5140b9c1e565a70112e3` on `main`.
- Focused command: `pytest -q backend/tests/test_provider_tool_contract.py` — **11 passed, 30 subtests passed in 0.08s**.
- Evidence provenance: developer-reported terminal output; the assistant did not execute the tests. Full Backend suite not run for this batch.
- **Focused envelope regression: PASS.** No Tool registry, capability negotiation, Provider interaction persistence, dispatch, OS execution or Workspace access is added. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A active Task rejection transition (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Explicit parent Task rejection is now allowed from `running` and `awaiting_computer_use`; `rejected` is terminal. The regression covers both active states and terminal callback invocation. Operation-level approval rejection remains operation-scoped; uncertain native Operations remain fenced.
- Exact developer-confirmed local checkout: `c84f1c092ce86a9b303749e13bc3185a1c822e0a` on `main`.
- Focused Computer Use/Request State suite: **131 passed, 9 subtests passed in 1.41s**.
- Full `pytest -q backend/tests`: **3,027 passed, 11 skipped, 462 subtests passed in 16.36s**, zero failures.
- Evidence is developer-reported local Mac terminal output; the assistant did not execute the tests. Full commands and provenance are recorded in `docs/history/VALIDATION_LOG.md`.
- **Backend regression batch: PASS.** This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A parent Request terminal approval invalidation (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- The terminal Request cleanup path invalidates unconsumed legacy approval proposals and Operations in `awaiting_user_approval` or `approved` before Session terminal reconciliation. Operations in `executing`, `unknown` or other dispatched/uncertain states remain fenced and are not cancelled or replayed.
- Approval cleanup failure defers Session terminal reconciliation for retry. Late approval-store registration replays terminal cleanup for Requests already terminal during startup recovery.
- Exact developer-confirmed local checkout: `c32b0aa6db33c50976b92c383e91ab380e0f60b4` on `main`. Immediately before validation, the developer confirmed `git rev-parse HEAD` and `git rev-parse origin/main` both returned this SHA.
- Focused command:
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- Focused result: **122 passed, 7 subtests passed in 1.32s**.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **3,026 passed, 11 skipped, 460 subtests passed in 16.13s**; zero failures.
- Evidence provenance: developer-supplied local Mac terminal output. The assistant did not execute these tests. Local uncommitted Desktop edits and Backend/data runtime artifacts were present but were not included in the reported test commands; they were preserved.
- **Approval-invalidation Backend regression batch: PASS** at the exact checkout above. This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

- Wired the durable Computer Use approval store into AgentContainer terminal lifecycle. When a Computer Use parent Request becomes terminal, unconsumed legacy proposals and Operations in `awaiting_user_approval` or `approved` are invalidated before terminal Session reconciliation.
- The cleanup path deliberately leaves `executing`, `unknown` and other dispatched/uncertain Operation states untouched. Their native side-effect reconciliation fence remains authoritative; no cancellation path claims rollback or replays an Action.
- If durable approval cleanup fails, Session terminal reconciliation is deferred and the existing RequestStateManager terminal-cleanup retry path retries the callback. Registering the approval store also replays terminal callbacks after AgentContainer's earlier startup recovery, so already-terminal Requests cannot retain stale pending approvals.
- Regression coverage: approval-store cancellation affects only pending/approved Operations; AgentContainer invokes both legacy and Operation approval cleanup before Session reconciliation; cleanup failure prevents Session terminalization; late store registration retries durable terminal cleanup.
- Source/test commits: `8d6fe39d7bd8d1d1bf4005fa3b2bfd4ee8a1c87f`, `5fdf57fc466222fbac87c8641dff81148120b592`, `cd552153fc333c0b733a4c65b702f593f0d67110`, `d762fc5ee67e9461b61f58aa69a6862344d4b3c6`, `e7dbcedb6f4a220821d71ab43ad55eddf511d30f`, `60faebd357e167d965dceea0b207b174b7332577`.
- Focused local validation (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py
  ```
- If focused validation passes, run `pytest -q backend/tests`.
- **Validation:** not yet run on the developer Mac; no PASS is claimed. Live macOS/TCC and Desktop E2E remain separate gates. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 Request rejection terminal outcome (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

در چرخه‌ی durable Task Session، Request والد با status=`rejected` به `SessionRejected` نگاشت می‌شود و با `SessionFailed` اشتباه گرفته نمی‌شود. رد یک Operation از مسیر `ApprovalDecided(decision=rejected)` فقط همان Operation را می‌بندد و Session را برای replanning در وضعیت `ACTIVE` نگه می‌دارد. اگر Operation در حال اجرا یا دارای outcome نامعلوم باشد، Session تا reconciliation مستقل در `RECONCILIATION_REQUIRED` باقی می‌ماند.

توسعه‌دهنده خروجی تست محلی را گزارش کرده است: تست‌های متمرکز **۴۹ passed در ۰٫۵۵ ثانیه** و کل Backend **۳٬۰۲۲ passed، ۱۱ skipped و ۴۶۰ subtests در ۱۶٫۶۳ ثانیه**، بدون failure. توسعه‌دهنده سپس با اجرای `git rev-parse HEAD` تأیید کرد checkout تست‌شده دقیقاً `222bf328cef1487a983531319b0b55eb0aa9bdfa` روی `main` بوده است. این PASS فقط Backend regression این batch را پوشش می‌دهد؛ live macOS/TCC و Desktop/macOS E2E همچنان اعتبارسنجی نشده‌اند. CU-A همچنان PARTIAL و CU-B همچنان BLOCKED است. جزئیات در `docs/history/VALIDATION_LOG.md` ثبت شده است.

## 2026-11-14 — ADR-080 macOS Focus and Request terminal-cleanup regression correction validated

The developer confirmed local checkout `94c1a20d3ace853d06c24c667f494a683b0f5b31` on `main`. Focused regressions for macOS application-process binding, macOS Computer Use verification and Request terminal cleanup passed **32 tests and 4 subtests**. The full Backend suite passed **3,019 tests, 460 subtests**, with **11 skipped** and zero failures (16.02s). The results are developer-reported local Mac output; provenance and exact commands are in `docs/history/VALIDATION_LOG.md`.

This validates the correction slice and full Backend pytest suite at the stated checkout only. Live macOS/TCC, packaged-app responsible-process attribution and Desktop/macOS E2E remain unvalidated. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 macOS Focus and Request completion regression correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Fixed the macOS Focus AppleScript process identity NameError using the established `name` identity property; unique process and PID-stability safeguards remain intact.
- Aligned the Request cleanup test with the required trusted Task completion callbacks and added explicit fail-closed coverage when no finalizer is configured.
- Source/test commits: `c3190069580e79b4998f6fcac0a2fdb76163a60f`, `e53cc38bf1f27baf5fed78ccdd6ff793f1961598`.
- Local validation is pending. Run the focused three-module regression command recorded in `docs/history/VALIDATION_LOG.md`, then the full Backend suite. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native Task evidence capture and preterminal completion finalizer (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

Backend now captures each declared Task postcondition through the trusted local `MacOSComputerAdapter.capture_task_postcondition` path and persists the observation with exact Request/Session/Conversation/Task/Manifest binding. The independent Task verifier checks exact coverage, source identity, observation schema, positive PID and freshness. The immutable attestation also binds the exact Session revision at verification; any intervening Session mutation makes the attestation stale and prevents completion. TaskCompletionFinalizer persists the verified result before SessionStore's dedicated CAS `SessionCompleted` event.

RequestWorker offloads observation capture and Task verification to a worker thread. RequestStateManager prepares evidence outside the cancellation/admission lock so cancellation can win during native observation, then commits the Session event under that lock before persisting the parent Request as completed. SessionStore uses the same atomic Request guard and rejects inactive Requests or in-flight execution admission. Startup Request recovery retries commit-only from an already persisted attestation before failing an interrupted active Request; it never performs fresh OS capture during recovery. If capture or verification fails, the parent Request does not become completed. The client completion endpoint remains reject-only and cannot assert success.

This is source implementation plus regression tests only.

Latest local validation attempt on checkout `2eb8ad663010b2468f670fddeb51a16ccde3ad81` reported 3 failures, 80 passes and 14 subtests across the focused ADR-080 modules. Corrections now fail closed on a missing/invalid Session revision and explicitly downgrade RequestWorker completion when Task evidence preparation fails. Source/test commits: `48f13fb86d06b127c51f174bb4118d41e6ece863`, `fa00fba38cb20960364984070fb89351a723ad1a`, `2dc661f8a1753ece4f4a8806afdb6088b2fbb790`, `cb61f2c5a98277767cd45b8395c564eb109ce0ee`. Corrected code has not yet been validated on the developer Mac; do not treat the prior 2,982-test full-backend PASS as validation of these later changes.

Latest lifecycle hardening: RequestStateManager performs capture/verification outside its cancellation lock and commits SessionCompleted under the same lock as parent Request completion; startup recovery replays only persisted attestations. SessionCompleted event replay now reloads the immutable attestation and verifies its exact Session revision, Manifest coverage, payload and digest-bound idempotency key. The attestation ledger is bounded to 10,000 records. Latest source/test SHAs include `092d7821835c1549a1b4962cbd4c2e188c18aeb5`, `520a4505c1c486a6b380ab4ee5415fc9e0d6c085`, `e668201d4ce484c954674f34ff1b5eb0af7064a`, `da34262d2d9240c03a021de813d83205500d5db1`, `08f87502d7e4f1036371a38f0075f2e02c50d200`, `1865fb6d6fc7442a43143102aa406b7ad3628b88`, `9c4bea06669de4799009f1406d4fb8af23097447`, `bc1dae5139298a6fb19e8d0a6d21bb76cb74db28`, `7b2a09345f76d76a7c31c0a950bc439998cadde4`, `1eb802fd015f37747cc1c1d8b50b3f438f6eb6cf` and `acd30af557fce0ba92572aa1bf750321885c7518`, `cac64607d54a0f33c5e121881f310583f70816a4`. Local Mac validation is pending; live macOS/TCC responsible-process attribution, cryptographic source authenticity and Desktop/macOS E2E are not claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. Contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`. Implementation and exact test commands: `docs/implementation/IMPLEMENTATION_STATE.md`, `docs/roadmap/CURRENT_PHASE.md` and `docs/history/VALIDATION_LOG.md`.

Latest relevant source/test commits: `2370cb4482791cc319a576a8eb49ac955d1574dd`, `c6364544630bc40dcfd73aaaf196a84576a9e033`, `a61449112488691995dce1f23cca657d497e76e9`, `5530099b8f4b9a1c1349236ffd89c73001c7ab58`, `70c609f772cf08c1ad6847d0041a7f49f1bb1e3b`, `c36216b5f27894d9ebaa4585da5df32ec2e358c5`, `2a4c7b92490b68f702215321203cdb2ac63ba963`, `8550a11bef823440d3143137137d3d2abd8eea42`, `fbbb87b70854ec6f3ae5550dda1e23f4c89f0a5a`, `0c0be507083e2d0f1170d5ce28f169b04a1f3c67`, `752beefcd5d476638e406c37ebb72653bb9f03b6`, `1e7cf2e58a4b8d8202764136cb88d933613dc806`, `34477e7f01b5f3ba0f73b325340b32b1268fe35d`, `9927cefc98b9dcf136d4093bb169008353466023`, `bdd4542d38ce4aaedc5ae42621780c7779e45d78`, `a373a8fd85b2cf0d3da262b2e1e6813c9de59dd8`, `9c30d191f003ec49a8482da24284ffcc35a829b3`, `f6dfddf046c883d09bfa5bf21ed8c39b43438e5a`, `881075e51f8bee192628468d49957797cd58168b`, `fba5b955c190d91b80a15ed9242373787623c383` and `3e7a9b8f7d2199ccae51218dceff059dbd6258ab`., `092d7821835c1549a1b4962cbd4c2e188c18aeb5`, `520a4505c1c486a6b380ab4ee5415fc9e0d6c085`, `e668201d4ce484c954674f34ff1b5eb0af7064a4`, `da34262d2d9240c03a021de813d83205500d5db1`, `08f87502d7e4f1036371a38f0075f2e02c50d200`, `93a80627507dbf6d8dac588855225e14c621c1d4`, `9c4bea06669de4799009f1406d4fb8af23097447`, `fba5b955c190d91b80a15ed9242373787623c383`, `9c30d191f003ec49a8482da24284ffcc35a829b3`, `f6dfddf046c883d09bfa5bf21ed8c39b43438e5a`, `881075e51f8bee192628468d49957797cd58168b`, `50cf7111a3b984f50a05a17abb920a8b65457763`, `1865fb6d6fc7442a43143102aa406b7ad3628b88`, `76d1706c54001dacdcf9c72c3cef206b62156f52`, `0b35790e66831f8918365895dfb6a7a1257fb626`, `2f45c9732013fc58378768a1e100b66c611763a5`, `2eb790bf3d904ce2cc9cdf6dbaa8388e02dd63c1`.

---

---

## 2026-11-14 — ADR-080 Task evidence store composition and Backend completion path (BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

AgentContainer now composes the durable Task evidence store beside the Computer Use Session store under the shared runtime data root. The composition regression, Task evidence capture/verifier/finalizer and Request completion guards are included in the developer-confirmed full Backend suite at checkout `c84f1c092ce86a9b303749e13bc3185a1c822e0a`: **3,027 passed, 11 skipped, 462 subtests**, zero failures. The evidence is developer-reported local Mac output; the assistant did not execute the tests. Live macOS/TCC evidence capture, source authenticity and Desktop/macOS E2E remain separate unvalidated acceptance gates. `SessionCompleted` remains fail-closed unless the persisted Backend attestation path succeeds. CU-A remains PARTIAL and CU-B BLOCKED. See `docs/history/VALIDATION_LOG.md` and `docs/implementation/IMPLEMENTATION_STATE.md`.

Original correction commit: `8841a6566f832d18c0672ae49992afc704780bf7`.

---
---

## 2026-11-14 — ADR-080 CU-A immutable Task Postcondition Manifest (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added a versioned Backend canonicalizer for Task postconditions. The manifest binds the normalized original Task text SHA-256 to a closed, bounded set of user-declared application state postconditions (application_running, application_focused). Backend—not the caller or Provider—assigns the verifier (macos.operation_state.v1) and evidence source (macos.accessibility).
- Task API accepts optional computer_use_postconditions; unsupported fields, condition kinds, duplicate entries and invalid targets fail closed before Request creation. Omitted criteria persist as verification_status=unverifiable; they cannot complete a Session.
- RequestState and durable Session snapshot/event ledger persist the manifest. Session validation recomputes its canonical digest, and Request-to-Session idempotent create/recovery rejects manifest drift. Local Desktop disclosure-created Sessions bind the Request's manifest (or a correctly Task-digested unverifiable manifest for legacy local registrations).
- Added regression coverage for canonical manifest persistence, unsupported condition rejection, absent criteria fail-closed status and immutable Request/Session binding. No Task-level verifier or completion attestation is claimed in this increment.
- Durable Session validation remains backward-compatible with pre-Manifest snapshots and event ledgers; legacy Sessions remain readable/recoverable but do not gain completion eligibility. New Request/Session idempotency rejects a changed Manifest.
- SessionCompleted now rejects evidence-reference-only payloads. The transition stays closed until a Backend-owned Task verifier/finalizer can provide and persist a trusted completion attestation.
- Follow-up source/test commits: af9423b4e8dc3e4c080d303f9e588f719aa03388, dd9c9257c3bccd532b1e96e8acbac83ac43be07d, d340de8eae4f03ef553a167e34b0afa032ed3e95, a13d3989f096497634ee0178a8a724e338c48a02, e910a1731fc36930d63644ba6e35a130c0938035, ba730fc369aa65c71b58fe97ebf43e6cc936e4ad.
- Source commits: 8a5ffb22e55be12f4d54d2624ab145611733a789, 55cba4ae63166367308e019ba849d6607838eda8, f3aa06763cd7a8b89d4d9629ad1bb9c60dda487a, 9827fdaf9b017a4ad193664077aa4200e75a84ab, b3bbc7260257be12f703feb29f6f221817133782, 3ffdbd506001ebfc152f3be2afcf7a2a68e8b6bb, 4b7018e9ed6c65edf7689a775ca82b6c80ea9537, 472db700a280bdc6852f8f8f65938cc6fa22c857, 14b7df786ab9fabf5e3f6419e40e72057d2077f9.
- **Validation:** pending local execution; no PASS is claimed. Required focused command: pytest -q backend/tests/test_task_runner_computer_use_session_admission.py backend/tests/test_computer_use_session_store.py backend/tests/test_computer_use_approval_api.py backend/tests/test_computer_use_operation_terminal_verification.py. If focused tests pass, run pytest -q backend/tests.
- **Status:** Manifest admission/persistence is source-implemented; CU-A remains PARTIAL and CU-B remains BLOCKED. Independent Task postcondition verification, durable completion attestation, dedicated non-success terminal transitions and Desktop/macOS E2E remain open. Preserve local Desktop changes and backend/data / data/ runtime artifacts.

---
## 2026-11-14 — ADR-080 Desktop trusted-completion boundary validated

Desktop regression suite now passes on exact local checkout `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`: **46 passed**. The initial 45-pass/1-failure run exposed a missing explicit `local-only` phrase in the local Operation target prompt; commit `d832e2c143008c7e9e3406a1faa4994f5f2f61e9` now limits target resolution to fresh local AX evidence and rejects remote or inferred UI state. Dart format gate: 3 files, 0 changed. Developer-reported Backend results: focused **71 passed, 8 subtests**; full suite **2,959 passed, 11 skipped, 451 subtests** (Backend test checkout SHA not supplied). Local Desktop source/test edits and Backend/data runtime artifacts remain uncommitted and preserved. CU-A remains PARTIAL; CU-B remains BLOCKED. Backend-owned completion attestation, independent Task postcondition verification, distinct cancellation/rejection/failure terminal paths and Desktop/macOS E2E remain open. Exact validation provenance: `docs/history/VALIDATION_LOG.md`.

---


## 2026-11-14 — ADR-080 CU-A immutable Request/Session recovery identity fence validated

The durable RequestState and Session must retain and match the complete admission identity before terminal reconciliation. The Backend now checks Request ID, Conversation ID, Provider ID, Computer Use Provider ID, Model ID, Provider fingerprint and Computer Use opt-in; read-only Operation recovery additionally checks Session Request ID and current policy fingerprint. Mismatches fail closed before verifier invocation or Session mutation.

Developer-confirmed checkout: `43e0d6cf8374b4bc819451879121d2718c13d54d`. Focused regression suite: **134 passed, 11 subtests passed**. Full `pytest -q backend/tests`: **2,959 passed, 11 skipped, 451 subtests passed**. Exact commands, commit provenance and acceptance limits are recorded in `docs/history/VALIDATION_LOG.md`. This is Backend regression evidence only—not live macOS/TCC or Desktop E2E acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. Existing local `backend/data/` and `data/` artifacts were preserved.

Source/test commits: 2323f6ed258e3ca894f54feb3af16f47c12118e8, 30aa17edd8500518e1a2018175c5a2506eaf54c2, f2d81391ab2104cdb86d5fb2c2402b22a7f1d3f6, aad9cdd00c410cb634ac2a26202b5ba96d46cc03, 623c5bedcfcbfc0df4c04903954bce5cc5cc26bb, 43e0d6cf8374b4bc819451879121d2718c13d54d. The following documentation-only synchronization is not tested.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal recovery and Session reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Extended the existing Operation terminal verifier to resume read-only verification from durable unknown/verifying states only when all Actions are independently succeeded with bound durable Evidence and the Operation carries the expected recovery marker.
- Recovery is bound to the exact Request, Conversation, Provider, Model and durable Session active Operation. It remains available after the volatile Request Operation scope is released, whether the parent Request is still awaiting Computer Use or already terminal; a conflicting non-null scope binding is rejected.
- The existing Operation verifier still checks the complete canonical success-condition set. No native Action is dispatched or replayed.
- Added CAS/idempotent Session reconciliation after Operation terminal persistence. OperationVerified / Reconciled releases the active Operation; terminal parent Request cancellation/failure/expiry is then applied. A completed Request without Session completion Evidence fails closed.
Restart recovery now preserves terminal-verification eligibility only when every Action is already independently succeeded with durable Evidence; interrupted Actions remain unknown and fenced. Recovery can also retry after verifier unavailability and after a crash between Operation terminal commit and Session event append. Read-only reconciliation may continue after Operation deadline; no new Action is authorized.
- Regression tests cover terminal Request recovery, verifier retry, Session identity mismatch, Operation failure feedback, cross-store crash repair, deadline-safe read-only verification and terminal Request reconciliation after Session feedback resumes.
- Source/test commits: d5f9df742f40f89f63648ca3ed87d2d8a97cbb73, dd7afc6fa8de7bcb71c301dcbb81c4189cc77eb2, c4c4337f500f14b7fa61c7f8685692319c5f8e22, b7936a2baf8178ae98e15215a0f1d1041f3d1253, 9e4d0612164d446282c37772fcce7e2ca1f84ccc, f7ea26873ce22fcebacf559891b9e368234c2b60, f6d5867cc8b63fa8a59024cc1fa2f781824271f7, 06270959b733ec4e5f2f3249e41fe418275e0438, 7cd78e3e441b82bb7275a927b4610cbc3a2f90ea, 339b5f06dc117b511b05c13f0aac332fe79f7681, 13e79e8ab44d4cbb3163779f1a262b4e076b7508, d3fc299e4c1ff5993cc7f17f56423661d76fe79d, 2c7a1efb249ddc2fa14f971d79b5d9f2b118bcd6, 091fcd143130e9d7d0f0f87d8638ae95f750ba17, aff3cdfe914a547bd4c63f512555634aa5ae94fd, cb21d2d1d3a9a5aac5d3b0eb5c0cd2f067a877d2, 750fdadc7e4d179f6ce8dcf145332d4b8ad0ac09, ac7807b8b52863ee4c2e4f595105f3023b386b70.
- Developer-reported local validation on exact checkout `0ff03dce9b5206be18b155bc399b255073fe5d68`: focused Computer Use regressions **129 passed, 11 subtests passed in 1.20s**; full `pytest -q backend/tests` **2,954 passed, 11 skipped, 451 subtests passed in 17.86s**; zero failures. Exact commands, provenance and acceptance boundary: `docs/history/VALIDATION_LOG.md`.
- This recovery slice is validated; CU-A remains PARTIAL and CU-B remains blocked. Documentation-only synchronization is not tested.

## 2026-11-13 — ADR-080 CU-A Action-level unknown outcome reconciliation VALIDATED

- Developer-reported focused validation: **68 passed, 6 subtests passed in 0.80s** across Action execution, Operation API, Operation Store and startup recovery.
- Developer-reported full Backend suite: **2,945 passed, 11 skipped, 451 subtests passed in 16.65s**, zero failures.
- Regression correction commit: `97fb00e4a93fcfa672e6132bd88ffe0e7aa89762`. A terminal Action outcome cannot be changed to a conflicting result; matching outcome/Evidence replay is idempotent.
- Scope validated: durable single-use dispatch marker, read-only Launch/Focus Action reconciliation, durable Action Evidence, Store CAS and authenticated local reconciliation route. No Action is replayed during reconciliation.
- Operation-level goal verification and Session finalization remain open. CU-A is PARTIAL; CU-B remains blocked. Exact commands and evidence provenance: `docs/history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 CU-A Action-level unknown outcome reconciliation (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added a durable single-use dispatch_started_at marker before Action dispatch; an existing marker prevents replay and marker persistence failure prevents dispatch.
- Added independent read-only reconciliation for LAUNCH_APPLICATION / FOCUS_APPLICATION only, using the trusted existing verifier and durable Action Evidence. Restart recovery preserves the marker; Action outcomes are resolved with Operation/Action digest and ownership CAS.
- Added authenticated local endpoint POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/reconcile.
- A reconciled Action does not complete its Operation or Session. Operation-level goal verification and Session transition out of RECONCILIATION_REQUIRED remain open. Other Action types and unknowns without a dispatch marker remain fail-closed.
- Source commits: 252cdfb135d3445bdc18bf1f6ff0e7ec8fdfa9be, 2a5b4ddc7d2d20c5d3c536deb889d7c789c8af45, 425f9d99f89204bdb0fe0272c5328247897279e8; regression tests: 6c8f5627d6544d52f2f5d6b3861280152897e3d9, 762b4990efb13fc446519636d19b2849e03fbdf4, 49d3e51678d7ca12827db52977ae9bea4020361b, e62109ce8fc0febb7f4ce8845675a3a25bc64aca.
- Local validation is pending; CU-A remains PARTIAL and CU-B remains blocked.

## 2026-11-13 — ADR-080 CU-A lifecycle regression correction validation PASS (DEVELOPER-REPORTED)

- Developer reran `pytest -q backend/tests/test_agent_container_computer_use_composition.py`: **17 passed, 5 subtests passed in 0.22s**.
- Developer reran `pytest -q backend/tests`: **2,936 passed, 11 skipped, 451 subtests passed in 18.92s**, zero failures.
- This supersedes the prior 2,934 passed / 1 failed result. Evidence is the developer's terminal output; the assistant did not execute local tests. The exact local checkout SHA was not included.
- The lifecycle callback correction is now regression-tested and the Backend suite is green. CU-A remains PARTIAL: independent reconciliation of unknown native Operation outcomes and full end-to-end lifecycle acceptance are still open. CU-B has not started.

## 2026-11-13 — ADR-080 CU-A lifecycle callback regression correction (SOURCE TESTS COMMITTED; REVALIDATION PENDING)

- Developer validation: focused lifecycle command passed (52 tests, 23 subtests). Full Backend suite reported 2,934 passed, 1 failed, 11 skipped, 451 subtests; the sole failure was an outdated assertion that expected direct payload cleanup as the Request terminal callback.
- Updated the composition assertion to expect the Session-reconciling AgentContainer wrapper and added a regression test verifying wrapper delegation to payload cleanup.
- Commits: `50c1093e039ca15d227a971e4079f8f409065b64`, `cae5bf9c75680c9e8485465a39b747adf95f6ba1`.
- Re-run the composition test and full Backend suite after updating local `main`. No post-fix PASS is claimed.

## 2026-11-13 — ADR-080 CU-A Request/Session lifecycle reconciliation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Request terminal callbacks now reconcile the durable Task Session with its parent Request and are replayed for existing terminal Computer Use Requests during startup.
- Cancellation of an idle Session is durably recorded as `SessionCancellationRequested` followed by `SessionCancelled`. If a native Operation is executing or already has an unknown outcome, the Session is fenced in `RECONCILIATION_REQUIRED`; its active Operation is retained and never replayed or falsely marked terminal.
- Request completion alone is not treated as proof that the Computer Use Task completed. Without trusted Session completion Evidence, the Session fails closed. An executing Operation remains under independent reconciliation even if its Request becomes terminal.
- AgentContainer now runs Session interruption recovery before Request recovery, then retries reconciliation for already-terminal Requests. Request terminal callbacks run Session reconciliation and payload cleanup outside the Request admission lock.
- Regression tests cover cancellation idempotency, missing completion Evidence, in-flight Operation fencing, restart recovery preservation and startup callback retry.
- Source commits: `ba940082bcd8ec545d59cec0218ca5897dc99e0f`, `80dd4fdc684152ac534747e64e460b916082214f`, `6abea6eb8c6cd8b6367f8994875deb92e4f9993b`, `475e765b20b8fbb8fed128a46a557486205d604e`, `9327f967d3c9d03458cd85c92ff5cca50498941e`, `7e97ba7489167cdecf62298ea0db30b1932bbf09`.
- Regression test commits: `2da0870ffe3b94cf3f371fb840b6c0739c3669bc`, `a1b7cff61ca0c8b021c48bca37ec86816757ae7f`, `3de1380566ef67caefcf1505e8999ad6c9cb4223`.
- Local validation for this new batch is pending. CU-A remains PARTIAL; independent reconciliation of unknown native outcomes and full end-to-end lifecycle acceptance remain open. CU-B has not started.

## 2026-11-13 — ADR-080 CU-A absolute Request deadline source committed (LOCAL VALIDATION PENDING)

- Compatibility follow-ups `bf0828e245dc7f8800b7a5024b5d27600b75b956` and `36ae7b8c87be4bce39f047344084192ed9402010` preserve the non-Computer-Use TaskRunner call contract by scoping the deadline timeout argument to Computer Use Tasks.

- RequestState now persists a Backend-owned absolute UTC deadline at Task Request creation for Computer Use, derived from configured RequestWorker timeout.
- Deferred execution reuses the persisted deadline; RequestWorker accounts for semaphore queue wait and Provider execution using the remaining wall-clock budget. Invalid or expired deadline fails closed before engine dispatch. Non-Computer-Use timeout behavior is unchanged.
- Source commits: `2aa4416a4fe2cb5b5e50292e2ea123dc607ac90b`, `d685c1227d6a06991b7b2ad0d44651430e209567`, `387e48f2c03bb02877f8683651eec96e8b729d1d`, plus finite-duration hardening.
- Tests: `3034dec8ee1c94f3db7a940db3f26677d6cc8438`, `95ae703581e40ae7bd955aa855014b756ded30a5`.
- Focused validation is pending. CU-A remains partial: Task-level durable Session creation/correlation, cancellation/terminal reconciliation and restart recovery remain open.

## 2026-11-13 — ADR-080 CU-A Task identity binding validation PASS (DEVELOPER-REPORTED)

- Validated local checkout: `3d23c9d72`, fast-forwarded from `89edccb70`.
- Focused: `pytest -q backend/tests/test_api_task_request_identity.py backend/tests/test_request_state_persistence.py` — **28 passed, 23 subtests passed in 0.39s**.
- Full Backend: `pytest -q backend/tests` — **2,921 passed, 11 skipped, 448 subtests passed in 15.62s**.
- This validates Task API identity binding, RequestState persistence and the full Backend pytest suite at the reported checkout. It does not establish Desktop/macOS E2E or live native OS/TCC behavior.
- The two regressions at `89edccb70` were fixed by `09a4b58068f71d16cd46c29f89b944ff820a672e`: safe Provider type comparison and preserving the old TaskRunner call signature when Computer Use is disabled.
- CU-A remains PARTIAL: durable Task-level Session creation, absolute Request deadline (including queue wait), cancellation/terminal reconciliation and restart recovery remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-13 — CU-A Task admission focused test correction (RETEST PENDING)

- Developer's first focused run after the Task identity-binding commits reported 2 failures, 26 passes and 23 subtests: an unhashable Provider test double triggered a TypeError; non-Computer-Use requests received unexpected optional identity kwargs.
- Fix: `09a4b58068f71d16cd46c29f89b944ff820a672e` uses safe tuple membership and sends identity kwargs only when Computer Use is enabled.
- Rerun the two focused modules, then the full Backend suite if green. No post-fix PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 CU-A Task admission identity binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Task API now requires an existing Conversation and one enabled API/Local Provider with one unambiguous configured model for Task-level Computer Use. Backend resolves the model and provider fingerprint from trusted ProviderRegistry configuration; WebView providers are rejected.
- RequestState persists the Conversation ID, Provider ID, exact Model ID and Provider fingerprint. TaskRunner preserves and checks the binding through deferred execution.
- Source commits: `594a14cfbe53e1a6af483640f376684cb9cd2d06`, `518e135779c20c7cbc47ca88877f9b1142b46644`, `fe6c1968b5d84cfb0b35e5dab70645c56a97a2b6`, `8ac927a35b7a8d81e0c98f10dc77aa8dd3186cc0`. Tests: `d2bdf6cdb3000f32ab6874a0196db94f5918a82a`, `487f70e0a7a874ed5f03b6cb9a82455686df8238`.
- Local validation is pending. This does not yet create or manage durable Task-level Sessions; CU-A remains PARTIAL.
- Next: absolute Request deadline (including queue wait), durable Session creation, cancellation/terminal reconciliation and restart recovery.
- Exact test commands and validation boundaries: `docs/history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 Computer Use regression validation update

- Developer-reported fast-forward to `10cca4032`, followed by focused Computer Use validation: **26 passed in 2.20s**.
- Developer-reported full Backend validation: `pytest -q backend/tests` — **2,918 passed, 11 skipped, 448 subtests passed in 16.09s**, zero failures.
- Exact commands, source/test commit references and acceptance boundaries: `docs/history/VALIDATION_LOG.md`.
- This is full Backend test-suite PASS for the reported checkout; it is not ADR-080 CU-A acceptance. Durable Task API/TaskRunner Session lifecycle integration and remaining batches remain open.

## 2026-11-13 — ADR-080 CU-A Session Store focused validation

- Test correction commit: `fe05249394adadfa18cb824d217214772b6fec11`; developer-reported local run of `pytest -q backend/tests/test_computer_use_session_store.py` returned **14 passed in 0.12s** after fast-forward to `fe0524939`.
- Session domain/state machine and durable snapshot/event store/recovery source are present; they are not yet wired into Task API/TaskRunner. CU-A remains partial.
- Next: implement trusted Task/Request/Conversation/Provider/Model Session binding and lifecycle integration. Full Backend, Desktop/macOS and E2E acceptance remain open.

# Current Computer Use Architecture Authority — 2026-11-13

- **Current architecture decision:** ADR-080 — Task-Level Computer Use Session and Unified Provider Tool Contract.
- **Only normative Computer Use contract:** `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.
- **Comprehensive architecture and real implementation inventory:** `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`.
- ADR-076 and ADR-079 are retained as historical decisions; their applicable controls are consolidated into ADR-080 and the canonical contract.
- Task-level durable Session orchestration and the unified Provider Tool Interface are approved architecture targets, not implemented runtime capabilities.
- Existing `POST /api/v1/computer-use/sessions` is Request-bound bootstrap/ingress only; it is not the Task-level Session Orchestrator.
- Default durable Operation catalogue remains Launch/Focus only. Candidate Actions do not imply production availability.
- Runtime implementation status and validation evidence remain in the specialized documents linked above.



## 2026-11-13 — ADR-079 Batch 2 Local Ollama Vision final image-egress revalidation

- Source commit `08dfb483dc2b967d2f68e4d6922775a544041af2` adds Local Ollama Operation/request/deadline/consent/evidence validation before visual evidence access and a mandatory final revalidation callback after model Vision-capability discovery, immediately before the image-bearing generation request. Image inference without the callback fails closed.
- Test-only correction commit: `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`.
- Developer-reported local validation on exact checkout `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`: `pytest -q backend/tests/test_native_inference_api.py` — **45 passed, 18 subtests**; `pytest -q backend/tests/test_ollama_inference.py` — **7 passed, 3 subtests**.
- Focused Backend PASS only. Live Ollama image delivery, macOS Screen Recording TCC/capture, remote API image disclosure, Desktop/macOS E2E and overall ADR-079 acceptance remain open. ADR-079 remains in progress; no production Action is enabled.
- Exact commands, provenance and acceptance boundaries: `docs/history/VALIDATION_LOG.md`. Preserve all local `backend/data/` runtime artifacts. This documentation-only synchronization is not tested.

## 2026-11-13 — ADR-079 API Vision deadline and cancellation fences (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Source implementation commits: `3c2e38e780b528d776475879b71c8a941e3595ca` adds fail-closed Operation deadline validation, RequestState revalidation before evidence access and immediately before remote image disclosure, and durable Operation identity/status/deadline revalidation before the typed API Vision adapter. Test commit: `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1` adds expired-deadline, cancellation-race and exact-destination success regressions.
- The earlier active-RequestState guard remains in force: only `awaiting_computer_use` requests bound to the exact Operation/provider/model may proceed. Invalid or expired Operation deadlines are rejected before Provider lookup or evidence access. Cancellation or a changed/terminal Operation detected during preparation is rejected before image egress.
- Developer-run command from repository root: `pytest -q backend/tests/test_computer_use_operation_api.py`.
- Result supplied by the developer: **20 passed, 6 subtests passed in 0.49s**; zero failures.
- Evidence provenance: terminal output and `git status --short --branch` were supplied by the developer. The branch reported `main...origin/main` with no ahead/behind marker; the output did not include `git rev-parse HEAD`, so the exact local checkout SHA at test time is not independently proven. Remote `main` was verified at `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1`.
- Acceptance boundary: PASS for the named Backend API test module only. This does not establish full Backend/Desktop regression, live API image delivery/privacy, Local-model vision delivery, live Debug macOS/TCC attribution, native UI effects or end-to-end observe/act/verify acceptance. ADR-079 remains in progress; no production Action is enabled by this increment.
- No `backend/data/` files were changed. Preserve the developer's local runtime artifacts.
---

## 2026-11-12 — ProcessManager cancellation tombstone capacity bounded and focused validation recorded

- Source commit: `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1`.
- ProcessManager cancellation tombstones now have a 4,096-entry per-manager cap with existing TTL expiry. Unexpired tombstones are never evicted to make room; active request IDs reserve capacity; capacity rejection fails closed. No process-wide execution gate was introduced.
- Developer-reported local validation on the exact source checkout: `pytest -q backend/tests/test_process_manager.py` — **19 passed in 1.28s**; `pytest -q backend/tests/test_request_worker.py backend/tests/test_request_state_persistence.py` — **28 passed in 1.54s**.
- The 47 tests cover the named focused Backend modules only. They do not establish live Quartz/CGEvent effects, macOS TCC attribution, live cancellation/deadline, packaged-app behavior, Desktop/macOS E2E or overall ADR-076 Batch 7 acceptance. Batch 7 remains incomplete; the default durable Action catalogue remains Launch/Focus only.
- Exact commands, source scope and evidence provenance: `docs/history/VALIDATION_LOG.md`. Current lifecycle semantics: `docs/protocols/REQUEST_LIFECYCLE.md`.
- Documentation-only synchronization; this docs commit is not tested. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 candidate Action descriptor contracts (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Source commit: `40d0b63d0cc4367bab2956f9ce30560b7d2bf753`.
- Added Backend-owned candidate descriptor contracts and intent guards for semantic `CLICK`, Tab-only `PRESS_KEY`, and bounded `TYPE_TEXT`; Desktop Runner now maps these interaction types to canonical effects/postconditions.
- These are candidate contracts only. The production default durable Action catalogue remains closed to these three Actions; Launch/Focus remain the only enabled entries. No capability was enabled by metadata alone.
- Developer-run command from repository root: `pytest -q backend/tests/test_computer_use_action_descriptor_builder.py backend/tests/test_computer_use_action_descriptor_catalogue.py backend/tests/test_computer_use_operation_action_admission.py`.
- Result: **45 passed, 27 subtests passed in 0.22s**. Exact evidence and boundaries: `docs/history/VALIDATION_LOG.md`.
- This is focused Backend validation only. It does not prove live Quartz/CGEvent effects, TCC attribution, live cancellation/deadline behavior, packaged-app behavior or Desktop/macOS E2E. Batch 7 remains incomplete.
- Evidence was supplied by the developer from the local Mac. No formatter, analyzer, compile, build or additional validation was run. Preserve all local `backend/data/` artifacts.

---

## 2026-11-12 — ADR-076 Batch 7 Desktop interaction orchestration (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Validated source checkout: `941af91b8e88fb0af905e3669a4f532befb06ace` on `main`. The developer fetched and fast-forward checked out this exact HEAD before running the focused Flutter tests.
- Developer-run command from `desktop/`: `flutter test test/native_inference_service_test.dart test/services/computer_use_operation_runner_test.dart`.
- Result: **60 tests passed**; Flutter reported `All tests passed!`.
- Covered Desktop scope: bounded semantic target-resolution prompt construction and strict response parsing; AX observation sanitization; Local-provider/model identity binding; Operation Runner support for semantic CLICK, Tab-only PRESS_KEY and sole-action TYPE_TEXT; target/action parameter binding against Backend admission receipts; fail-closed behavior for malformed, changed or mismatched target data.
- Evidence provenance: command and terminal output were supplied by the developer from the local Mac. The assistant did not execute tests. No test duration was included in the supplied output.
- Acceptance boundary: this is focused Desktop unit-test evidence only. The Backend durable Action catalogue remains closed to CLICK, PRESS_KEY and TYPE_TEXT (Launch/Focus remain the only enabled entries); therefore this Desktop integration seam does not itself make those Actions executable. Live Quartz/CGEvent effects, macOS TCC attribution, live cancellation/deadline, packaged-app behavior and full Desktop/macOS E2E remain unvalidated. Batch 7 remains incomplete.
- No formatter, analyzer, compile, build, smoke test or additional validation was run. This evidence does not imply full-suite acceptance. Preserve all local `backend/data/` artifacts.

---

## 2026-11-11 — ADR-076 Batch 7 observation freshness fixture regression validated

- Developer-confirmed checkout: `aed10774ec2d7b452f13fe397c06dba400b12d97`.
- From `backend/`, `pytest -q tests/test_computer_use_adapter_hardening.py tests/test_macos_computer_use_adapter.py` — **64 passed, 3 subtests passed in 0.11s**.
- The test fixture now uses a current UTC observation timestamp; the Production 30-second freshness guard was not changed. Detailed evidence and limits: `docs/history/VALIDATION_LOG.md`.
- This is focused validation of two Backend modules only. Live Quartz/CGEvent, TCC attribution, cancellation/deadline, Desktop/macOS E2E and full Batch 7 acceptance remain open. The default durable Action catalogue remains closed to new Actions.

---

## 2026-11-11 — ADR-076 Batch 7 focused validation update

- Developer-reported local validation for the semantic checkbox CLICK / Tab focus verifier increment: **104 passed, 1 skipped, 7 subtests passed** across six focused Backend modules. The tested local checkout SHA was not included in the terminal output; do not infer it from the remote branch.
- The implementation narrows semantic CLICK to a checkbox with independently verified state change and PRESS_KEY to Tab with independently verified focus movement. Other click/key variants remain unavailable; the default durable Action catalogue remains closed.
- Live Quartz/CGEvent UI effects, TCC attribution, cancellation/deadline and Desktop/macOS E2E remain unvalidated. Batch 7 remains incomplete. Details: ADR-076, `docs/roadmap/CURRENT_PHASE.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-12 — Batch 7 first native TYPE_TEXT primitive committed; integration pending

- Source commit `196c0e59449f8115e6c069b99aec5ae23f7d53ec` extends the existing Swift/Quartz native helper with a semantic Unicode text event mode and adds bounded Python adapter support. The helper revalidates process instance, window, element identity, focused/editable state, secure subrole, label/placeholder markers, and input bounds; it emits only a dispatch-unverified receipt.
- Follow-up `aca162bab52a9c55c111a91b2f2b317a1885104e` adds a trusted approved-text resolver seam and rejects missing/mismatching approved-text bindings before dispatch. The production resolver is not composed yet.
- This is a low-level primitive only: it is not connected to Durable Operation/ActionExecutor, no Action catalogue is enabled, and no independent CLICK/PRESS_KEY/TYPE_TEXT verifier exists. Batch 7 remains incomplete and local validation is pending. No tests/formatter/analyzer/compile/build/smoke validation was run. Preserve `backend/data/`.

## 2026-11-12 — ADR-076 Batch 7 scope accepted; TYPE_TEXT included with sensitive-field prohibition

- Product Owner explicitly approved Batch 7 scope covering CLICK, PRESS_KEY and TYPE_TEXT, integrated with Operation-bound AX/visual target resolution, native macOS input, independent outcome verification, cancellation/unknown-outcome handling and live macOS/TCC E2E.
- TYPE_TEXT is restricted to exact, bounded, non-sensitive text explicitly visible in and digest-bound to the immutable approved Operation. Secure or ambiguous fields and credentials/secrets/OTP/recovery/payment/security-sensitive values are prohibited even when proposed; fail closed. No clipboard/pasteboard or fallback injection.
- Each Action remains unavailable unless its complete trusted target, intent, policy/capability, native adapter, cancellation and independent verifier contracts are implemented. TCC is independent; visual evidence remains local-only; uncertain dispatch is non-replayable.
- Batch 7 scope and acceptance criteria are recorded in Amendment D to ADR-076. Source implementation has NOT started. This documentation-only scope update ran no tests or validation. Preserve backend/data/.

## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Source and direct/regression test implementation is committed on `main`: `88a248d252ce9366f16dcd7178b2b178dbff56e6` and hardening follow-up `e636babb4d8192730db8a0b7403769b8ecd01abe`; scope was recorded in `928cbe67843a4bfc63014f53f22a8edb188d9f99`.
- Backend catalogue metadata now declares trusted prior-Action dependencies. Durable Operation admission checks those prerequisites atomically: when Launch is in the approved Action scope, Focus requires a previously succeeded, independently verified Launch ledger entry with evidence. Focus-only Operations remain supported.
- Compound launch-and-focus intent is recognized only when the latest User turn explicitly requests both actions for the same application; launch-only intent does not imply Focus.
- The existing Desktop runner remains the sequential coordinator. No new Action type, API route, approval surface, mutable Operation scope, retry/replan, native-input/TCC capability or `backend/data/` change was introduced.
- Developer-reported local focused validation on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`: Backend **131 passed, 48 subtests passed**; Flutter **32 tests passed**. Exact commands and acceptance boundaries are recorded in `docs/history/VALIDATION_LOG.md`.
- Status: Batch 6 source, tests and focused local validation complete. This is not full-suite, live macOS/TCC, native-dispatch or end-to-end Computer Use acceptance; those remain Batch 7 gates. Preserve `backend/data/`.
## 2026-11-11 — ADR-076 Batch 4 Native Input focused local validation PASS (DEVELOPER-REPORTED)

- Source/test baseline: `4b7cefb947d4bb8b02e634d4e7dc9bdfc3261e29` on `main`.
- Developer-reported local Swift validation: `swiftc -typecheck backend/agent/computer_use/macos_native_input.swift` completed with no diagnostics.
- Developer-reported focused Python validation: `pytest -q backend/tests/test_computer_use_macos_native_input.py` — **14 passed**. This includes the added visual-click-to-resolved-PID regression.
- The helper remains disconnected from the Action catalogue and product execution path; no Action expansion or `TYPE_TEXT`. Actual macOS TCC attribution and real UI dispatch remain Batch 7 E2E gates.
- Exact evidence and boundaries: `docs/history/VALIDATION_LOG.md`. Preserve `backend/data/`.

---


## 2026-11-11 — ADR-076 Batch 4 Native Input scope accepted (SOURCE NOT STARTED)

- Repository audit found the existing `macos_unicode_input.swift` is a legacy TYPE_TEXT helper and the current pointer/keyboard adapter uses AppleScript/System Events for click/key; neither is the new durable Operation native-input API.
- Batch 4 will add a separate constrained Swift/Quartz helper and typed Python adapter for semantic click, visual click and a bounded non-destructive key allowlist.
- Batch 3 Operation target revalidation and ProcessManager request cancellation/timeout are mandatory dependencies.
- `TYPE_TEXT`, Action catalogue changes, product/API/Desktop wiring and direct Action execution are excluded. Batch 5 owns catalogue integration after policy/verifier readiness.
- Scope and acceptance criteria are recorded in ADR-076. Source implementation has not started.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution focused local validation PASS (DEVELOPER-REPORTED)

- Local developer checkout confirmed at source commit `3f3974625d018f0e18b3ee7151091d3e9f7ed4d9`.
- Five focused Backend suites passed: Operation Target Resolution 5, Observation Snapshot Registry 19, Visual Evidence Store 7, Operation Action Execution 9, Operation Terminal Verification 8.
- Combined result: **48/48 tests PASS**; exact commands and validation boundaries are recorded in `docs/history/VALIDATION_LOG.md`.
- This is focused Batch 3 local test validation, not full ADR-076 or native macOS/TCC/E2E acceptance. Batch 4 native input integration and Batch 5 Action catalogue integration remain open.
- Preserve all local `backend/data/` runtime files; no such files were modified.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution source implemented; local validation pending

- Batch 3 scope and acceptance criteria are recorded in ADR-076: Operation-bound semantic AX targets and image-relative visual targets.
- Added backend/agent/computer_use/operation_target_resolution.py with exact Operation digest/request/conversation/Provider/model binding, application-scope checks, deterministic semantic/visual binding references, and revalidation against current trusted Operation/RequestState.
- AX target binding now rejects source observations older than 30 seconds or more than 2 seconds in the future, even if registered moments ago. Existing registry monotonic TTL and exact AX identity requirements remain.
- Visual Evidence metadata now exposes only exact-owner metadata, including validated PNG dimensions; image bytes remain inaccessible through the metadata method and local-only.
- Added backend/tests/test_computer_use_operation_target_resolution.py for semantic/visual binding, stale/foreign/tampered inputs, coordinate bounds and live revalidation.
- Batch 3 does not add Actions or dispatch native input. Image-relative pixel to Quartz coordinate conversion and native live-window verification are Batch 4 responsibilities; Action catalogue consumption is Batch 5.
- **Validation NOT RUN:** no tests, formatter, analyzer, compile, build or macOS/TCC checks have been executed for Batch 3. Run only essential local tests after all Batch source/test edits are complete, one command at a time, per ADR-076 Amendment C.
- Preserve backend/data/; no files there were changed.

---

## 2026-11-12 — Computer Use contract authority and implementation workflow

- **Only open normative Computer Use contract:** ADR-076, in `docs/03_ARCHITECTURE_DECISIONS.md`. Other Computer Use contract documents have been closed/retired or are historical explanatory/acceptance records; none may independently define runtime behavior.
- ADR-076 Amendment C is the controlling Batch workflow: complete every code and direct/regression test-source change in the whole Batch before running tests; run no tests/format/analyze/compile/build commands during coding; after implementation, run only essential local tests on the developer's Mac, one step at a time. The developer executes each command and returns its output before the next step is issued.
- Batch 2 source and direct/regression test changes are implemented. Developer-reported focused local validation passed: 40/40 Backend tests and 35/35 Flutter tests (75/75 total) on checkout `f4c46f7d3166ac2d9004d595fb61b41c7aa65926`. Live macOS ScreenCaptureKit/TCC and end-to-end acceptance remain open; these are not inferred from unit/widget tests.
- Security invariants remain unchanged: Backend authority, one approval per immutable Operation, per-Action validation/admission/fencing, request-scoped controls, no process-wide Execution Gate, local-only Visual Evidence, no automatic replay of unknown side effects, and preservation of `backend/data/`.

---

## 2026-11-11 — Native GGUF local inference smoke acceptance (MACOS DEBUG; DEVELOPER-REPORTED PASS)

- On Apple M4 / macOS arm64, the bundled llama.cpp executable passed its bundle verifier and generated text from `dolphin3-ollama.gguf` both through standalone CLI and direct Backend API.
- Direct `POST /api/v1/native-inference/gguf/generate` returned HTTP 200 with `status=completed`, `model_loaded=true`, and a non-empty response. The subsequent status reported `verified_for_generation=true` and `ready_for_generation=true`.
- This closes only the tested Debug-bundle GGUF runtime/API smoke slice. Automated suites, full Desktop UI E2E, Release distribution signing/notarization, Windows, all-engine support and overall Native Inference / Phase 25.7 acceptance remain open.
- Evidence, exact model/runtime identity, observed device and limitations: `docs/history/VALIDATION_LOG.md`. Runtime packaging contract: `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`.

---

## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (SOURCE IMPLEMENTED; FOCUSED LOCAL TEST VALIDATION PASS; LIVE macOS/TCC AND E2E OPEN)

- Implemented the Backend-bound AX + local Visual Capture flow on `main`.
- Visual Capture consent is a separate default-off Desktop checkbox. Backend binds it to the exact Operation identity and original proposal digest and recalculates the canonical Operation digest. Provider's `local_capture_allowed` remains request metadata only.
- The macOS Runner performs one ScreenCaptureKit capture only when its own Screen Recording TCC is granted, the approved application is frontmost, and exactly one visible window exists. The exact native window ID is retained with the local evidence metadata. No prompt, disk persistence, audio, cursor, continuous stream or whole-display fallback occurs in the capture call.
- Backend runs AX and Visual results as independent modality lifecycles. Image bytes are held only in a separate bounded memory store (4 MiB/image, 4,194,304 pixels, 16 MiB aggregate, 64 entries, one-shot per Operation, max 30 seconds); they are excluded from Provider context, chat history, Action results, telemetry and logs.
- Request cancellation cancels request-owned ProcessManager helpers and clears AX/visual evidence; deadline expiry rejects the observation and clears evidence. AX failure and Visual failure never trigger cross-modality fallback.
- Added focused Backend and Flutter tests for consent binding, lifecycle, ownership/limits, API transport, runner order and native method-channel validation.
## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime (FOCUSED LOCAL TEST VALIDATION PASS; DEVELOPER-REPORTED)

- **Validated checkout:** `f4c46f7d3166ac2d9004d595fb61b41c7aa65926` (the developer confirmed this HEAD before running the focused suites; both test commands ran in that checkout).
- **Backend command** (from `backend/`):
  ```bash
  python -m unittest \
    tests.test_computer_use_visual_evidence_store \
    tests.test_computer_use_dual_observation_runtime \
    tests.test_computer_use_operation_store \
    tests.test_computer_use_operation_api \
    tests.test_task_api_cancellation \
    -v
  ```
  **40 tests PASS**, 0 failures/errors; reported runtime `0.090s`, final result `OK`.
- **Flutter command** (from `desktop/`):
  ```bash
  flutter test \
    test/computer_use_operation_service_test.dart \
    test/services/computer_use_operation_runner_test.dart \
    test/services/macos_visual_capture_service_test.dart \
    test/widgets/conversation_timeline_test.dart
  ```
  **35 tests PASS**; Flutter output: `+35: All tests passed!`.
- **Combined focused result:** **75/75 tests PASS** across the five Backend modules and four Flutter suites. The initial Backend invocation used `backend.tests.*` while already inside `backend/` and failed module import; the corrected `tests.*` invocation above ran the actual tests successfully.
- **Coverage represented:** bounded/in-memory Visual Evidence storage and PNG validation; independent AX/visual modality lifecycle, deadline and cancellation; Backend-bound explicit consent/digest checks; API result isolation and image-byte non-disclosure; cancellation cleanup; Desktop consent/runner/transport/native-channel contract and timeline regressions.
- **Evidence provenance:** commands and outputs were supplied by the developer from the local Mac terminal. The assistant did not execute these local tests.
- **Acceptance boundary:** focused local test validation PASS only. No full Backend/Flutter suite, formatter, analyzer, compile/build, live ScreenCaptureKit capture, actual responsible-client Screen Recording TCC attribution, or end-to-end Computer Use run is evidenced here. **Live macOS/TCC and E2E acceptance remain OPEN.**
- **Safety:** no `backend/data/` artifacts were cleaned, reset, staged or modified by this documentation update; no runtime source or test source was changed.
- Preserve `backend/data/`; no Action catalogue expansion or global Execution Gate was introduced.

---
---

## 2026-11-12 — ADR-076 implementation governance and Desktop runner correction

- ADR-076 Amendment B is the controlling implementation workflow: finish all code and direct/regression tests for a bounded Batch before requesting its primary local validation; do not repeat the full suite after every small edit.
- Validation failures trigger focused correction and reruns of the failing tests plus necessary regressions. PASS requires developer-provided local evidence.
- Implementation proceeds directly on main with latest-SHA compare-and-swap publication; no Worktrees; preserve backend/data/.
- The process-wide Computer Use Execution Gate remains fully removed. Per-request controls, one Operation approval and Backend authority remain mandatory.
- Desktop Operation runner correction commit: a7aad8722a0fc348fed73e42fb95dba8d96033aa. Invalid admission responses before Execute no longer imply that an Action side effect may have occurred; a regression test was added.
- **Developer-reported focused local validation PASS:** four Flutter suites passed **70/70 tests** on checkout HEAD `5ab37f64f3555e4203ba5ae2d026b1a17d58e754`; analyzer reported 27 info notices and zero errors/warnings; `git diff --check` completed without errors. Formatting was applied to five Desktop files before testing. Native macOS/TCC and end-to-end acceptance remain open.
- Do not infer the scope of ADR-076 Batches 2–7 from their numbering; establish scope and acceptance criteria from repository evidence before implementation.

---

## 2026-11-10 — ADR-076 Desktop Action lifecycle orchestration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Source implementation commit: `ffaacc9a055292985c05818dbe8a02daf14e0b41`.
- The Desktop Operation proposal/card/single-approval surface is integrated. The prior focused parser, timeline and Operation transport validation is developer-reported at **62/62 tests** on source baseline `313b9ac7b9da62713bd3506cbf3361970e54ba3d`.
- After one explicit Operation approval, Desktop reads only the Backend-canonical envelope and runs the currently catalogued one-target launch/focus sequence. Launch precedes focus when both Actions are in scope.
- Each Action is durably admitted with a stable Operation-scoped idempotency key, then executed using the Backend-issued Action ID. The next Action is submitted only after verified success. Independent Operation finalization runs after all constituent Actions succeed.
- A Continue control is available only for an approved Operation with no Action claim, or an executing Operation whose ledger is a verified-success prefix. Admitted/unknown Actions are never automatically replayed. Continue does not create another approval; there are no per-Action approval controls.
- Unsupported Action types, multiple targets, workspace paths, content bindings and visual capture are rejected by this Desktop runner. Backend remains authoritative for descriptor construction, policy/intent validation, request fences, dispatch, evidence and final verification.
- Added runner and widget regressions for sequencing, fail-stop, ambiguous outcomes, safe resume, idempotent replay and unresolved Action presentation.
- **Local validation pending:** the new runner, integration and widget changes have not yet been formatted, tested or analyzed locally. No PASS is claimed for this source slice. Native macOS/TCC and end-to-end acceptance remain open.
- **Safety:** no Backend source, Action catalogue, `backend/data/`, process-wide Execution Gate, native input or screenshot path was changed or introduced.

---
# Current Desktop Operation Lifecycle Status — 2026-11-10

The ADR-076 Desktop Operation transport was developer-validated locally on source baseline `b2eb69e7199f56bf505dce32eb1f5b8a6d3572d4` (8/8 focused tests; targeted analyzer clean). The approval UI was subsequently developer-validated at 62/62 focused tests on `313b9ac7b9da62713bd3506cbf3361970e54ba3d`. The newer Action lifecycle runner is source implemented but local validation is pending. Native macOS/TCC and end-to-end acceptance remain open. See `docs/00_PROJECT_CONTEXT.md`, ADR-076 in `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`.

The process-wide Execution Gate is fully removed and MUST NOT be reintroduced, including as default-off, opt-in, environment-flagged or feature-flagged behavior. Backend remains authoritative for Operation lifecycle and trusted execution decisions.

---

## Current implementation note — Computer Use execution gate (2026-11-11)

The process-wide `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` gate has been removed from Computer Use runtime composition. Remaining `enabled=False` injection points are explicit per-use-case construction overrides used for isolated unit testing; they are not a global environment gate. Ordinary request-scoped enablement, approval, identity, admission, cancellation, timeout, adapter and evidence validation remain in force. See ADR-078 Amendment F and the latest entry in `docs/history/VALIDATION_LOG.md`.

# 2026-11-11 — Computer Use process-wide execution gate removed (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Product-owner explicitly approved removing the process-wide `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` gate for all Computer Use capabilities.
- Backend Chat Action execution, durable Operation Action execution and terminal verification now compose enabled by default. The environment/platform opt-in module was removed; no replacement global gate or one-shot permit is introduced.
- Ordinary per-request Computer Use enablement, proposal and explicit approval lifecycle, Action/Operation validation, request identity, cancellation, timeout, trusted adapter/TCC behavior, and evidence validation remain.
- The former one-shot inventory validation permit proposal is withdrawn. Live Product Chat inventory acceptance remains pending local validation and an actual canonical Product Chat run.
- Source changes are committed; no local tests have been run by the documentation agent. Preserve `backend/data/`.

---

# 2026-11-11 — Product Chat inventory validation design proposal (NO RUNTIME CHANGE)

- Audited the canonical Product Chat path. `observe_running_applications` already has explicit global User-intent matching/canonicalization, ordinary proposal and approval, target-free adapter execution, public schema-v1 projection, request-bound TrustedCapabilityRegistry evidence and strict result validation. Existing API tests also cover managed cancellation and the default-off execution boundary.
- The separate local Running Applications Diagnostic is not Product Evidence and does not exercise the Chat request/approval/evidence path.
- Recorded a proposed one-shot, in-memory, short-lived local Desktop permit in `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md`. It is scoped to one already-approved `observe_running_applications` proposal and would consume through the existing execution use case only. It does not set or bypass the global execution gate.
- **Approval status:** proposal only; NOT ACCEPTED. No runtime source changes, new endpoint, UI control, environment variable, or alternate execution path have been made. Explicit security/architecture approval is required before implementation.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off, `RUN_PROCESS` disabled, and preserve all local `backend/data/` artifacts.

---

# 2026-11-11 — Product Chat running-app inventory gate-off hardening (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Audited the canonical product flow for `observe_running_applications`: proposal intent binding/canonicalization, explicit approval, execution-use-case gate, macOS adapter projection to public schema v1, and request-bound TrustedCapabilityRegistry evidence are already implemented. This does not mean live product-path acceptance has occurred.
- Fixed a lifecycle omission in `backend/api/computer_use_approvals.py`: added `observe_running_applications` to the managed proposal-cancellation allowlist. It remains subject to current executing state, request/conversation identity and admission checks, then delegates to the existing engine cancellation boundary.
- Added API regressions proving managed cancellation is supported and that a target-free inventory proposal can be approved with the process gate off but cannot execute: expected `disabled / execution_disabled`, durable status remains `approved`, and ActionExecutor is not invoked.
- Added ADR-078 Amendment D and synchronized the running-application discovery contract / Current Phase / validation log / changelog.
- Local tests have not been run by the documentation agent; validation remains pending. No independent live product invocation, gate bypass, alternate route, new environment override, Action/Operation catalogue expansion, TCC change, or diagnostic-to-Product-Evidence bridge was added.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off, keep `RUN_PROCESS` disabled, and preserve all local `backend/data/` artifacts.

---

# 2026-11-11 — Running Applications Diagnostic live acceptance (DEVELOPER-REPORTED)

- **Live macOS observation:** developer-reported diagnostic result at `2026-11-11T03:13:17+00:00`: `Status: complete`; 34 primary/user-facing applications, 24 background applications, 4 helper processes, and 6 window titles.
- **Validation evidence:** Backend focused suites 77/77 PASS; `python -m compileall -q agent api core tests`, `/usr/bin/swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`, and `git diff --check` completed without reported errors. Desktop diagnostic Flutter test 4/4 PASS. Dart formatting was applied to the three diagnostic service/screen/test files and the subsequent `dart format --output=none --set-exit-if-changed` reported 3 files, 0 changed.
- **Flutter analyzer:** 17 info-level lint notices remain in unrelated native inference / WebView bridge source and tests; no analyzer error was reported. These notices are not represented as a clean analyzer result.
- **Evidence provenance:** all commands and the live diagnostic were run by the developer on the local Mac; the documentation agent did not execute local tests or inspect the live process inventory.
- **Interpretation / limits:** `Status: complete` and the reported category counts support successful completion of this diagnostic run. The supplied report does not include per-process records, AX error counts, truncation reasons, TCC responsible-process attribution, or repeat-run stability; none of those are inferred.
- **Scope:** diagnostic inventory separation only. Product Computer Use action E2E, macOS TCC acceptance, and any broader ADR-073 / ADR-075 acceptance remain separate gates. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off, keep `RUN_PROCESS` disabled, and preserve all local `backend/data/` artifacts.

---

## 2026-11-11 — Fix running-applications Swift observer compilation and regression assertion (SOURCE UPDATED / LOCAL RETEST PENDING)

- Developer-reported validation on the preceding main revision: 76/77 focused Backend tests passed; one source-inspection assertion expected serialized snake_case response keys inside the Swift discovery block, although those keys are emitted by the shared response encoder. Swift type-check also exposed a missing closing brace at the end of the discovery branch, an optional Bundle ID passed to a non-optional cleaner, and a resulting scope collision for the second `deadline`.
- Closed the discovery branch, made the already-validated Bundle ID unwrap explicit at the record-construction boundary, and aligned the regression test with the actual Swift local identifiers while asserting both non-user-facing categories branch before any AX application query.
- `backend/data/`, diagnostic/public schema, Product Computer Use projection, TCC, Action catalogue and Execution Gate are unchanged.
- Local Backend rerun and Swift type-check remain pending; no PASS is claimed.

## 2026-11-11 — Separate user-facing apps from background/helper processes (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Implementation commit: `27071d69946bc362991da3fc5f5fefebd6f50446`.

- The diagnostic now classifies macOS processes into user-facing regular applications, accessory background applications and prohibited helper processes; WebKit subprocess bundle IDs and Dart .snapshot workers are explicitly treated as helpers.
- Internal helper/local response schema bumped to v3 with separate applications, background_applications, and helper_processes collections and category counts. Records are grouped by Bundle ID where available; no PID or executable path is returned.
- AX window enumeration is performed only for user-facing applications. Helper/background AX absence or failure does not truncate the main application inventory. The canonical Product Computer Use Action remains projected to public schema v1 and consumes only user-facing applications.
- Updated Backend validation, Desktop validation/UI, focused regression fixtures, ADR-078 Amendment C and diagnostic contract. No Execution Gate, TCC, Action catalogue, Product Evidence, Provider boundary or backend/data/ changes.
- Source has been committed; local Backend/Swift/Flutter validation and a fresh live macOS diagnostic remain pending. Product Chat E2E remains open.

---

## 2026-11-11 — Per-application Accessibility diagnostic status (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Developer-reported live diagnostic: 43 applications, 4 window titles, `status=truncated`; aggregate causes included inaccessible AX window metadata and incomplete application identity.
- Added internal helper / local diagnostic schema v2 with per-application `accessibility_status`: `available`, `no_windows`, `hidden`, `windows_unavailable`, or `identity_unavailable`. Identity-incomplete entries retain a safe app name and nullable bundle ID.
- Backend observer/service and Desktop client/UI validate and display the status; the diagnostic digest includes the new fields. The canonical Product Computer Use Action is explicitly projected to its existing public schema and excludes diagnostic statuses and process identifiers.
- No raw AX errors, retry, activation/input, screenshot/OCR/System Events/CoreGraphics fallback, Provider egress, persistence, Product Evidence expansion, Action catalogue, Execution Gate, TCC or `backend/data/` changes.
- Focused regression tests added; local execution, formatting, analysis and a fresh live diagnostic are pending. Product Chat E2E remains open.

---

## 2026-11-11 — Running-application diagnostic truncation observability (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Live developer report: 36 applications, 3 window titles, `status=truncated`. The previous helper emitted only the status and did not identify the cause; the count ceilings (100 applications / 100 titles) were not reached by the returned payload.
- Source audit identified the helper's truncation branches: global deadline, application/window count ceilings, missing application identity, non-`noValue` AXWindows errors, and the 60 KiB JSON ceiling. The live result alone cannot distinguish which branch fired.
- Added a closed, bounded `truncation_reasons` vocabulary to the Swift helper, strict Python/Backend validation and diagnostic digest, and Desktop display labels. AX messaging timeouts now use the remaining global deadline before each relevant AX query.
- No screenshots, OCR, AppleScript/System Events, CoreGraphics fallback, app activation/input, provider egress, persistence, Product Evidence, Action catalogue, Execution Gate, or `backend/data/` changes.
- New focused tests are authored but not yet locally run. Live re-run is required to establish the actual cause on this Mac.

## 2026-11-10 — ADR-078 Amendment A diagnostic source implemented (VALIDATION PENDING)

- Added dedicated Backend service/route for local-only running-application diagnostic and registered it in FastAPI.
- Added Desktop service and Settings screen. User starts it explicitly; results remain view-memory-only and are labelled diagnostic-only.
- Added focused Backend/Flutter tests, not yet run locally.
- Execution Gate remains default-off; no Action/Operation catalogue changes, Provider egress, inventory persistence or `backend/data/` changes.
- Local tests, Flutter analysis/format, live macOS inventory and helper-process TCC attribution remain pending. Product Chat E2E remains open.

---

## 2026-11-10 — ADR-078 Amendment A accepted (diagnostic implementation pending)

- Accepted a dedicated local-Desktop-authenticated read-only inventory diagnostic contract: `POST /api/v1/computer-use/diagnostics/running-applications`.
- The diagnostic is not a Computer Use Action and must not invoke the execution use case/engine, approval or Operation stores, or TrustedCapabilityRegistry.
- Fixed scope: empty request, Backend-owned maximum 10-second timeout, generated diagnostic ID, one concurrent request, cooldown, bounded text-only response and diagnostic-only SHA-256 checksum.
- No Provider egress, inventory persistence or inventory-bearing logs. Execution Gate remains default-off; Product Chat E2E remains open.
- Architecture/docs only in this step. API, service, Desktop UI and tests are not yet implemented. See the diagnostic contract and ADR-078 Amendment A.

---

## 2026-11-10 — ADR-078 global AX inventory local validation (BACKEND PASS; LIVE ACCEPTANCE OPEN)

- Tested Backend checkout: `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`; developer-reported adapter tests **52/52 PASS**, full Backend suite **2,666 tests, 0 failures, 11 skipped**.
- `python -m compileall -q .` and `git show --check --oneline HEAD` completed without reported errors; Swift helper type-checks **3/3 PASS**.
- Desktop Accessibility focused tests **9/9 PASS**; Flutter analyzer reports **17 info-level lints**. Debug Runner launched and exposed VM Service; a foreground warning remains unresolved.
- In-app Runner permissions: Accessibility Granted; Screen Recording Granted; Automation confirmed (System Events responded).
- Live `observe_running_applications` output/evidence and ADR-073 E2E remain open. Execution Gate stays default-off; preserve `backend/data/`.
- Safe-validation review found no supported independent product-path invocation while the process gate is default-off. Direct helper execution would not traverse Backend request/approval/evidence binding and is diagnostic only. Do not bypass the gate; a narrowly scoped approved validation design is required.

---

## 2026-11-10 — Backend global AX application inventory batch (HISTORICAL STATUS; SUPERSEDED BY LOCAL VALIDATION PASS)

- Base: `main` at `84fde709333a843c586d9477186f6bd1f2c3aa76`.
- Added ADR-078 and the `observe_running_applications` target-free read-only action for explicit global running-app/window-title requests.
- Legacy model output `observe_ui_text(application_id=...)` is canonicalized only for a matching global User intent; the model-selected app ID is discarded. Existing app-specific observation intent binding remains unchanged.
- macOS discovery uses the existing trusted Swift helper process, NSWorkspace and AXUIElement; it does not use AppleScript, CoreGraphics, screenshots, activation or input dispatch. Results are bounded and request/evidence bound.
- Added intent, API, adapter, evidence-validation, and Swift-helper wrapper regression tests. At the time of this entry, local test execution was pending; the subsequent developer-reported PASS evidence is recorded in the latest entry above and `docs/history/VALIDATION_LOG.md`.
- Execution Gate remains default-off. Operation Action catalogue remains unchanged. Live macOS TCC responsible-process and ADR-073 E2E acceptance remain open. Preserve `backend/data/`.

---

## 2026-11-10 — B1B Backend suite PASS; next gate is local macOS/TCC acceptance

- Tested source commit: `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported command from `backend/`: `python -m unittest discover -s tests -v` — **2,649 tests, 0 failures, 11 skipped, 12.605 seconds**.
- The canonical Operation mapping-order test now fixes the generated Operation ID within the test; production random ID generation and digest binding are unchanged.
- B1B authenticated Operation Action lifecycle API is implemented and the full Backend suite is PASS. This does not establish macOS/TCC or live OS-action acceptance.
- Next: Batch 2H / ADR-073 local Debug acceptance using `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`. Verify actual MyAgent Runner responsible-process attribution, explicit Accessibility and System Events Automation behavior, harmless approved app controls, text-only observation, and approval/rejection/cancellation/timeout/fail-closed behavior.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; preserve local `backend/data/`; no screenshot fallback or Provider media disclosure.

---

## 2026-11-10 — Full Backend suite PASS; platform acceptance remains open

- Current `main` HEAD: `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported local full Backend discovery: `python -m unittest discover -s tests -v` from `backend/` — **2,649 tests, 0 failures, 11 skipped, 12.605 seconds**.
- The only failure in the preceding full-suite run was a test-isolation issue: two independently generated Operation IDs were compared while validating canonical mapping order. The test now fixes the generated ID within the test; production identity generation and digest binding are unchanged.
- Full Backend unit-test validation is PASS. Formatter, packaged macOS/TCC and live OS action acceptance remain open. Execution Gate stays default-off; preserve `backend/data/`.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Added local-Desktop-authenticated routes for constituent Action admission, execution and Operation terminal verification:
  - `POST /api/v1/computer-use/operations/{operation_id}/actions`
  - `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/execute`
  - `POST /api/v1/computer-use/operations/{operation_id}/finalize`
- Admission accepts only the Action name and parameters plus the exact Operation/request/approval identity and idempotency key. The API constructs the fixed Backend-owned Computer Use Action envelope (30-second timeout; non-destructive flags false); the trusted descriptor builder and atomic RequestStateManager admission coordinator remain authoritative.
- Execution consumes only the durable admitted Action ID and exact identity tuple through the existing OperationActionExecutionUseCase. Finalization delegates to the independent OperationTerminalVerificationUseCase.
- The process execution gate is checked before Action admission/execution; a disabled gate creates no durable Action claim. Every route inherits the router's local Desktop bearer authentication. No Provider-facing route or caller-supplied descriptor/attestation was added.
- Scope remains exactly `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; no Action allowlist expansion, OS input dispatch, TCC change or `backend/data/` modification.
- Added `backend/tests/test_computer_use_operation_api.py` for fixed Action envelope construction, gate-off admission, exact identity handoff, finalization handoff and local-client authentication.
- **Developer-reported local validation:** at tested source commit `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`, the Operation API suite passed **7/7**. Related regression suites passed **99/99** on immediate predecessor `f64467d28c27489d1c9567c7e805e63c624d434b`; those 99 tests were not run on the API commit itself. On `15cde220`, `python -m compileall -q agent core tests` completed without reported errors and root `git diff 965187bd3834cecb51b5f85fc914beffd1ddc2ed..HEAD --check` was clean.
- Full Backend suite, formatter, packaged macOS/TCC acceptance and live OS action acceptance remain unreported. This is focused validation only; no end-to-end product acceptance is implied. Preserve local `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-10 — Operation Terminal Verification and Atomic Finalization (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Implementation commit: `5b326d5b8f94b4f4608145ea04bd18787af94a23` on `main`.

- B1B post-fix developer-reported local validation at commit 965187bd3834cecb51b5f85fc914beffd1ddc2ed: OperationEvidenceStore 5/5 PASS; integration selection 74/74 PASS; five earlier Action execution/admission failures rerun individually 5/5 PASS (included in the 74). This is 79 distinct tests / 84 executions. Exact shell command strings were not supplied; full suite, compileall, formatter and diff-check were not reported.
- Added an internal terminal-verification service that revalidates every durable Action evidence record, atomically enters verifying to block further Action admission, and independently verifies the exact approved Operation success conditions using read-only local application-state evidence.
- Operation-scope evidence is persisted before terminal state. Verified success and verified failure are atomically persisted; verifier/persistence/cancellation uncertainty becomes unknown. Request scope is released only after durable terminal persistence, with the short terminal write serialized against request cancellation.
- Current verifier scope: one approved application target; application_running and application_focused only. Internal AgentContainer factory defaults disabled.
- No HTTP route, Provider surface, Action allowlist expansion, OS input dispatch, execution-gate enablement or backend/data/ change.
- Developer-reported local validation: terminal verification 9/9, Action admission 7/7 and AgentContainer composition 15/15 passed at `9bbe087f8e4e0502b2e6ec0d914f60cf901f6ac3`; compileall completed without reported errors. After pulling `f64467d28c27489d1c9567c7e805e63c624d434b`, Operation store passed 16/16 and diff-check was clean. The intervening commit changed only the test fixture and documentation whitespace. Full Backend, formatter and live macOS/TCC acceptance remain open. Status: FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN.
- Next source-backed gap: authenticated local-Desktop API integration for Action admission/execution and Operation finalization. Existing trusted builder, admission coordinator, executor and terminal verifier are internal only. Keep execution default-off, preserve local-client authentication and the two-Action allowlist, and add no Provider-facing route.
- Contract: docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md; evidence: docs/backend/COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md; handoff: docs/implementation/IMPLEMENTATION_STATE.md.

---

## 2026-11-09 — B1B failure-path corrections (SOURCE UPDATED; LOCAL RETEST PENDING)

- Corrected the Operation Action executor's evidence-reader invocation to honor the trusted reader's keyword-only `request_id` and `content_ref` contract. Previously the positional call raised `TypeError`, which was caught as an evidence-persistence failure and incorrectly downgraded verified success/failure outcomes to `unknown`.
- Corrected Request Fence persistence-failure handling in the admission coordinator: unwrap the nested durable ledger `entry` returned by the RequestStateManager claim callback before reading `action_id` and `action_digest`; transition that exact durable Action claim to `unknown`.
- Existing focused tests already exercise both contracts: the execution fixture exposes a keyword-only `read_evidence`, and the admission failure test asserts Operation and Action ledger statuses become `unknown`. Test expectations were not weakened or changed.
- Developer-reported pre-fix local validation: Evidence Store 5/5 passed; integration selection 69/74 passed with five failures; all five failures reproduced individually. Source review identified the two implementation defects above.
- **Post-fix local validation: PENDING.** No local test, compile, formatter, runtime, diff-check or macOS/OS action was run by the assistant. Do not claim a post-fix PASS until the developer runs the focused and integration suites.
- Execution Gate remains default-off. No HTTP route, capability expansion, OS dispatch or `backend/data/` change.

---

## 2026-11-09 — B1B Durable Operation Evidence Store (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

- Batch: B1B-DURABLE-OPERATION-EVIDENCE-01; base main HEAD a0ef32b9bfef91d7a2087e1591e3c32da210a4b9.
- Added OperationEvidenceStore with immutable Operation-scoped records, exact Operation/request/conversation/Action/digest bindings, bounded evidence bytes, atomic durable writes and read-time SHA-256 verification. The Operation Action executor now persists independently verified evidence before recording a verified terminal Action outcome; the ledger stores an opaque evidence ID. Evidence persistence uncertainty produces unknown.
- Added focused tests and synchronized ADR-077, Operation protocol and Backend lifecycle/evidence contracts.
- Source hardening follow-ups preserve action name, approved-parameter digest, postcondition match and dispatch timestamp in durable Action evidence; global storage is bounded and symlinked roots/records are rejected.
- Final production-source hardening commit: 4e239293d97534bfb53cafb347ba3b776c3c8fb2. Final focused-test source commit: d5459b529b861190718a0087281631469f8f8b68. Project context sync commit immediately preceding this root update: 2bed5ead3725e24de4b825d367fdb2e09ea34dd9.
- Validation: tests, compile, formatter, runtime, diff-check and OS execution NOT RUN under the standing no-validation instruction. No PASS claimed.
- No HTTP route, Operation finalizer, OS action, execution-gate change or backend/data/ modification. Gate remains default-off.
- Next: implement Operation Terminal Verification Service and atomic finalization only after the durable evidence path is validated.

**Follow-up commits:** `a5e005c7821c2ba5997d5b9a5f909ec9cb7e5b9f` moves terminal ledger replay ahead of active-fence validation so completed/failed/unknown Action retries are read-only and never redispatch; `254d26ad2f333cf7da5e555db9139e5a9424429c` adds its regression case. The Operation protocol and Backend execution lifecycle contracts now document this replay rule. Validation remains NOT RUN.

## 2026-11-09 — B1B trusted Operation Action executor and independent outcome verification (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch:** B1B-OPERATION-ACTION-EXECUTION-01  
**Commits:** `1133cb87142ea830b6b9d6ef632bddfe5d29c031`, `3e174a50ab0a784e256d67bdd00deb2ed740d63a`, `22bf8df5df72d51d6bb7b5aa72214d3bc0b00894`, `794db213edec98ea302463d44ede7ceb08c26139`, `9006852fb6c8c11d3487eb785c7ae1cceac199e7`; focused tests: `2fd6e48301691c8173e172ef39d89066d1ab984f`, `207a3f509908be3a246af0653f4e4925b0c94479`, `0fa7d72eb435bae45f9ad968c35baff6269089d8`, `fa3c03915b04bc2cd478c0adbeb9df05b2822678`, `fd28e3a110aa3cdd77aa366afc9c4e8e0204fa99`.

- Added internal `OperationActionExecutionUseCase`; it revalidates the durable Operation, exact request Action fence and trusted descriptor before dispatching one Action through ActionExecutor and ComputerUseEngine.
- macOS adapter independently captures fresh read-only application-state evidence for launch/focus. `ActionOutcomeVerificationService` checks request/action/target/parameter digest, trusted capability registration, evidence provenance, completeness, digest and freshness.
- The Action ledger outcome is durably written before releasing the exact request fence. An unexpected executor exception or persistence/release uncertainty retains the fence. A verified Action success does not finalize the parent Operation.
- Added execution, verifier and AgentContainer composition regression tests. **Tests/compile/formatter/runtime/diff-check NOT RUN** under the standing no-validation instruction; no PASS is claimed.
- No HTTP route or OS dispatch was invoked. Container factory defaults disabled; explicit local macOS opt-in remains required. Operation-level terminal attestation and HTTP admission/execution routes remain open. `backend/data/` untouched.

**Status:** B1B PARTIAL — SOURCE UPDATED / LOCAL VALIDATION PENDING.

---

## 2026-11-09 — B1B atomic Operation Action admission coordinator (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-ATOMIC-ACTION-ADMISSION-01  
**Base:** `main` / `087e05cedd85330ad6fcf64a1cdfb57ae2e8f233`  
**Source commits:**
- `0138980a149e327a58e50b640c682e042625baa5` — internal admission coordinator.
- `ed51f0254e86139838a54615dba3eb704febdd6c` — permit the next sequential Action while the Operation remains `executing`.
- `9dd7ca6ec3eff29dcc2f1d1503ff8505d2300a23` — terminal idempotent replay does not acquire a new request fence.
- `8b58199bbbad21658b8e50b8c6acceed472fb5c1`, `7980458e48ced35b6525958e13f39699b256e4f0`, `b9d01622811957a75f49a7f06045f521252fbfaa` — focused regression tests.

**Files added:**
- `backend/agent/computer_use/operation_action_admission.py`
- `backend/tests/test_computer_use_operation_action_admission.py`

**Files modified:**
- `backend/agent/computer_use/action_descriptor_builder.py`
- `backend/agent/core/request_state.py`
- `backend/tests/test_computer_use_action_descriptor_builder.py`
- `backend/tests/test_request_state_persistence.py`

**Implemented boundary:** the internal coordinator strictly canonicalizes the incoming Action through ActionProtocol, loads the durable Operation, verifies approval/request/conversation identity, derives the descriptor using the trusted builder, and persists the Action ledger claim inside `RequestStateManager.run_if_operation_action_active`. The manager persists the matching Operation/Action fence under the same lock that serializes request cancellation. A request-fence persistence failure converts the already-durable Action claim to `unknown`; it is never returned as executable work. A terminal idempotent replay is read-only and does not reacquire a fence. The builder now permits an approved Operation or an `executing` Operation for a subsequent Action; the durable ledger still enforces that the preceding Action has a verified `succeeded` outcome.

**Deliberate non-exposure:** no HTTP endpoint was added. The admitted Action fence must remain held until a trusted executor produces an independently verified terminal outcome and releases the exact Action token. Exposing a route before that consumer exists would create a durable in-flight claim with no safe completion path. The next integration slice is the trusted executor/outcome-verifier consumer; only after it can reliably close or mark unknown each claim should the authenticated HTTP admission route be exposed.

**Validation:** NOT RUN. The project handoff's standing instruction continues to prohibit running the local test suite in this stage; no compile, formatter, runtime or diff-check command was executed. No PASS/FAIL claim is made. Source and test files were inspected through repository reads only.  
**Status:** B1B PARTIAL — ATOMIC ADMISSION SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP admission endpoint, executor/outcome-verifier integration, trusted terminal Operation attestation orchestration and race/API validation remain open. Execution Gate unchanged/default-off; denied Action types remain denied; `backend/data/` untouched.

---

## 2026-11-09 — B1B trusted Action descriptor builder (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-TRUSTED-DESCRIPTOR-BUILDER-01  
**Base:** `main` / `68e156f4895ac5ff51f35c6f9ad91a864e65f9a5`  
**Source commits:** `1ea70eb50c7f6d99ab4657f58aec5d13c6d34baf` (builder); `ab8b007b5f82ad7114edb54071c7d2d68f5c997c` (tests).  
**Files added:**
- `backend/agent/computer_use/action_descriptor_builder.py`
- `backend/tests/test_computer_use_action_descriptor_builder.py`

**Implemented boundary:** the internal builder accepts canonical `ActionRequest` output and trusted Backend Operation/request context. It re-normalizes through `ActionProtocol.normalize_many_strict`; accepts only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; checks approved Operation status, Operation digest, current effective policy fingerprint, effective policy/adapter action allowlist, request/conversation/provider/model identity, active Computer Use request state, existing explicit latest-user-intent guard, exact approved action/effect/application target scope and the exact canonical postcondition identifier. Descriptor target references are deterministic opaque hashes bound to Operation ID, Action type and the exact approved application name. Content binding is null for these two Actions; preconditions and postconditions are Backend-derived.

**Fail-closed limits:** unknown/unmapped Actions, Provider-injected descriptor metadata, extra nested parameters, missing canonical success condition, policy drift, identity mismatch, unapproved Operation and intent/scope mismatch are rejected. This builder does not persist the Action, acquire the RequestStateManager admission fence, expose an HTTP endpoint, dispatch OS input or produce a postcondition attestation. The caller must obtain the Operation record from the trusted store, resolve the conversation identity from Backend state, and later serialize builder + durable admission under the existing request cancellation/admission lock. Existing execution gate remains unchanged/default-off; `RUN_PROCESS`, `CLOSE_APPLICATION` and `READ_SCREEN` remain unavailable.

**Validation:** NOT RUN under the standing user instruction. No test, compile, formatter, runtime or diff-check command was executed; no PASS claim. Static source review only.  
**Status:** B1B PARTIAL — BUILDER SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP Action admission, request-scope admission-fence integration, executor/outcome integration and end-to-end/race validation remain open.

---

## 2026-11-09 — B1B v1 Action descriptor catalogue (LIMITED METADATA SLICE)

**Batch / task:** B1B-DESCRIPTOR-CATALOGUE-01  
**Scope:** introduce a closed, versioned Backend-owned semantic catalogue for only the two Action types with existing explicit latest-user-intent guards and a trusted local application-state post-action receipt. This is not the descriptor builder or Action admission endpoint.  
**Dependencies:** Operation Contract v1; `ComputerUseAction`; `proposal_matches_launch_intent` / `proposal_matches_focus_intent`; existing `application_running` / `application_focused` postcondition identifiers and trusted macOS application-state receipt.  
**Base:** `main` / `e38c7dd7f32a71b0a44f22b9ae31836940117a8a`; Project Rules SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.  

**Files added:**
- `backend/agent/computer_use/action_descriptor_catalogue.py`
- `backend/tests/test_computer_use_action_descriptor_catalogue.py`

**Catalogue version:** `myagent.computer-use-action-descriptor.v1`.  
**Supported metadata entries:**
- `LAUNCH_APPLICATION` → `application.launch`; exact `application` parameter; explicit launch-intent guard; `application_running`; trusted macOS application-state receipt.
- `FOCUS_APPLICATION` → `application.focus`; exact `application` parameter; explicit focus-intent guard; `application_focused`; trusted macOS application-state receipt.

**Fail-closed behavior:** unknown or unreviewed Actions return no catalogue entry. `RUN_PROCESS`, `CLOSE_APPLICATION` and legacy image-valued `READ_SCREEN` have explicit deny entries. The resolver accepts only exact parameter shape and a bounded normalized application target. Provider-supplied effect, target binding, preconditions, postconditions or verifier metadata are neither accepted nor copied.

**Security/semantic limitation:** this catalogue returns immutable metadata only. It does not validate the registered latest User turn, effective ComputerUsePolicy, adapter support, Operation digest/scope, target freshness, request admission fence or approval state; it does not create a trusted target binding and cannot be used to admit or dispatch an Action. It does not solve Operation success-condition matching. No HTTP/API route, executor behavior, policy, storage, approval or execution gate changed. All other Action types remain unmapped until their trusted target/content and independent verifier semantics are established.

**Acceptance criteria for this slice:** closed two-entry mapping; exact parameter-key and target validation; Provider metadata injection rejected; explicit deny and unknown Action fail-closed; immutable metadata. Focused regression tests added but NOT RUN under standing user instruction.  
**Validation:** NOT RUN; source inspection only; no PASS claim.  
**Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Descriptor builder, authenticated HTTP Action admission, Operation executor/verifier integration and request-scope terminal release remain open. Execution Gate default-off; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied; `backend/data/` untouched.

## 2026-11-09 — B1B trusted Action descriptor readiness audit (DESIGN INPUT REQUIRED)

**Batch / task:** B1B-DESCRIPTOR-GATE-01  
**Scope:** source-grounded readiness review for the shared Backend-owned Action descriptor builder; no runtime/API change.  
**Dependencies:** B1A canonical Operation envelope/store; B1B effective ComputerUseEngine policy fingerprint, durable Action ledger, RequestStateManager admission fence and terminal-success attestation; Operation Contract v1; ActionProtocol; existing Computer Use proposal admission path.  
**Base:** `main` / `41ec061435871f9fcea1d1d8706af3f52bb8e898`; Project Rules SHA `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.  

**Inspected implementation:**
- `backend/api/computer_use_approvals.py`: Operation creation derives request/conversation/provider/model identity from Backend state and bounds Action types by the effective engine allowlist. Legacy per-Action admission separately normalizes through `ActionProtocol.normalize_many_strict`, applies action-specific latest-user-intent checks, validates request-owned payload/AX bindings, and calls `ComputerUseEngine.validate_proposal_request`.
- `backend/agent/computer_use/models.py` and `engine.py`: `ComputerUsePolicy` validates action membership, timeout and destructive flags; engine adds trusted adapter support and proposal validation. No canonical effect/target/content/postcondition descriptor is emitted here.
- `backend/agent/computer_use/observation_snapshot_registry.py`: provides request-owned expiring observation and target bindings; CLICK/TYPE_TEXT have specific binding checks in the legacy API. These checks are not yet shared with Operation admission.
- `backend/agent/computer_use/approval_store.py`: `admit_operation_action` deliberately accepts a prevalidated descriptor with exact fields `action_type/effect/target_binding_ref/content_binding_ref/parameters/preconditions/postconditions`, then enforces approved scope, path/content constraints, count/deadline, sequencing and idempotency. It cannot establish that descriptor semantics are true.
- `backend/agent/computer_use/operation_models.py`: proposal scope currently accepts bounded strings for allowed effects and action types; it does not define a canonical Action-to-effect taxonomy or verifier mapping.

**Readiness finding:** the trusted primitives exist in separate modules, but there is no source-backed canonical mapping for (1) each supported Action to its effect label, (2) target identity/reference rules for targetless, application-targeted and AX-element-targeted Actions, (3) content binding resolution for exact versus constrained content, and (4) deterministic preconditions/postconditions plus the independent verifier that can establish them. Existing per-Action intent guards are action-specific and cannot be generalized by treating Provider-supplied effect/target/content/postcondition claims as trusted. Therefore the shared builder and authenticated Action-admission endpoint are intentionally NOT implemented in this task; accepting a guessed descriptor would make the ledger's scope checks syntactic rather than semantic.

**Required design inputs before implementation:**
1. Define a closed, versioned Action descriptor catalogue for the currently supported ComputerUseAction values, including explicit deny entries for `RUN_PROCESS`, `CLOSE_APPLICATION` and legacy image-valued `READ_SCREEN`.
2. For each catalogue entry, specify canonical effect, allowed parameter schema, authoritative target source/reference, whether a fresh AX binding is mandatory, content-binding resolution, preconditions, postconditions and the exact trusted verifier/evidence source.
3. Define how Operation envelope `allowed_effects`, `application_targets`, `allowed_paths`, `content_bindings` and `success_conditions` are compared against those canonical values; no Provider-authored descriptor field may satisfy the comparison by itself.
4. Define fail-closed behavior for Action types whose postconditions cannot currently be independently verified; do not admit them merely because the adapter supports dispatch.

**Acceptance criteria for the next implementation slice:** a single Backend service accepts only canonical ActionProtocol output plus trusted request/Operation context; resolves current policy fingerprint and adapter support; applies the existing explicit intent guards; resolves request-owned fresh target/content references; derives all descriptor fields from closed Backend mappings; proves the descriptor is inside the approved Operation envelope; and returns a typed internal descriptor only. Tests must cover Provider tampering, unsupported/unmapped Action, stale/foreign target, out-of-scope effect/path/content, policy drift and missing verifier mapping. Only after that service exists may an authenticated HTTP admission endpoint call it and persist the result through the existing admission fence.

**Validation:** no tests, compile, or runtime commands run (standing user instruction). Repository source/contract inspection only; no PASS claim.  
**Files changed in this audit:** documentation only — implementation state, B1 runtime specification, changelog, validation log and root project context.  
**Status:** B1B remains PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Trusted descriptor builder and HTTP Action admission remain NOT IMPLEMENTED; no runtime behavior or execution capability changed. Execution Gate remains default-off; `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied; `backend/data/` untouched.

## 2026-11-09 — B1A Operation-ID path validation hardening

- Added early opaque-ID validation at the shared Operation record lookup boundary and a focused regression test for malformed IDs on the approval-decision path.
- Source updated on main; tests NOT RUN by instruction. B1A remains SOURCE UPDATED — VALIDATION PENDING; B1B has not started.
- Scope excludes API/action admission, OS dispatch, screenshots and Provider media. Do not change execution policy or backend/data/.

---

## Computer Use Batch 1A handoff

- B1A source update is recorded in [IMPLEMENTATION_STATE.md](docs/implementation/IMPLEMENTATION_STATE.md), commit `8da64e15d4d3f645aa009292b4e6df9b84c44c83`.
- Added canonical Operation envelope + digest, isolated durable Operation records under the existing approval-store root, exact identity-bound approval, expiry and startup recovery-to-unknown.
- Focused tests added; tests NOT RUN by instruction. Status: SOURCE UPDATED — VALIDATION PENDING. B1B is next after B1A review/commit.
- Execution Gate remains under existing policy; no OS input, screenshot capture or Provider media disclosure was enabled.

---

## Computer Use Batch 1 handoff

- Source-grounded Operation Runtime spec: [BATCH_1_OPERATION_RUNTIME_SPEC.md](docs/implementation/BATCH_1_OPERATION_RUNTIME_SPEC.md).
- Current status and next step: [IMPLEMENTATION_STATE.md](docs/implementation/IMPLEMENTATION_STATE.md).
- B1A is committed on `main` (source updated; local validation not run). B1B — Backend API + request admission — is next after B1A review/validation authorization. Re-fetch Rules and `main` HEAD before continuing.

---

## 2026-11-09 — Computer Use implementation continuity control

- Durable handoff and batch status: [Computer Use Implementation State](docs/implementation/IMPLEMENTATION_STATE.md).
- Before continuing Computer Use work, re-fetch Project Rules and `main` HEAD, read that state record, then reconcile it with current contracts, source and local validation evidence. Work directly on `main`; never infer completion from file presence.
- Current repository-recorded position: Batch 1 is in progress (B1A source committed; validation pending; B1B–B1D pending); Batch 2 in progress (2A source updated, local validation pending; 2B pending); Batches 3–7 not started. Execution Gate remains default-off; Provider media disclosure remains prohibited.

---

## 2026-11-09 — Permissions layout widget-test correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- Fixed the widget regression harness to restore Flutter's debug platform override before test binding invariant checks. The initial developer-reported run failed on this harness invariant; the focused permission-service suite passed 9 tests. Retest of the corrected widget test is pending.

---

## 2026-11-09 — Computer Use Permissions layout correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- Fixed the short-window permissions-page overflow by making the page vertically scrollable; added a widget regression test for a constrained desktop viewport.
- This is UI-only. TCC grants remain separate from Operation consent; no screenshot capture or Provider media path is enabled. Local post-fix validation is pending.

---

## 2026-11-09 — Computer Use Batch 2A: Screen Recording TCC bridge (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added passive Screen Recording status inspection in the actual MyAgent Runner process and an explicit user-triggered macOS permission request in Settings.
- The OS grant is separate from per-Operation visual consent. No screenshot capture, media transport or Provider image disclosure is enabled. Batch 2 remains IN PROGRESS pending ScreenCaptureKit/evidence implementation and local macOS Debug acceptance.

---

## 2026-11-09 — Computer Use Batch 1: Operation-level authorization and versioned contracts (ACCEPTED DESIGN; RUNTIME NOT STARTED)

- ADR-076 accepts one approval per bounded `ComputerUseOperation`; necessary in-scope Actions run without repeated task-approval prompts. New independent goals and material changes to target, workspace, path, content, effects or risk require a new Operation approval.
- Added [Operation Contract v1](docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md) and [Observation/Target/Visual Consent Contract v1](docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md). They define canonical approval envelopes, Action admission, lifecycle, trust, failure recovery, compatibility and TCC boundaries.
- AX remains preferred. Local screenshot capture is future opt-in only with explicit Operation consent and Screen Recording TCC. Remote Provider visual disclosure remains prohibited by ADR-073; v1 authorizes no image/media transport to any Provider.
- This is accepted architecture/contracts only. Existing per-Action runtime approvals remain until implementation is complete and locally validated. Execution Gate remains default-off; no new runtime capability is enabled.

---

## 2026-11-09 — Computer Use Batch 0 execution-gate containment (FOCUSED LOCAL VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

- Reconciled the conflicting gate decisions: ADR-073's accepted default-off requirement controls; the later ADR-075 gate-removal amendment is superseded for execution gating only.
- Backend execution is disabled by default on every platform. Controlled local developer opt-in is possible only on macOS with the exact process environment value `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true` set before Backend startup; Provider/API input cannot change it.
- `ComputerUseExecutionUseCase` now defaults to disabled and API capability reporting reflects the composed process gate. TCC, intent/identity checks, Action policy, approval, target revalidation and outcome verification remain independent. `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied.
- Developer-reported local evidence after pull to `2c5c41d6f5badeda556d9d177ad4dc4c47e13e60`: 70 focused tests OK; `compileall` and `git diff --check` clean with the opt-in unset.
- Direct macOS process-gate probe passed (developer-reported): unset is disabled, exact lowercase `true` enables only on macOS, and noncanonical values fail closed. TCC attribution, real UI dispatch and ADR-073 E2E acceptance remain open; no product-level execution acceptance is claimed.

---

## 2026-11-09 — Computer Use operation-level approval design (DESIGN ONLY)

- Refined the redesign proposal: user approval is granted once per bounded, independently meaningful ComputerUseOperation, not once per low-level Action and not once for the entire session.
- Example: creating one Python file and writing its approved source is one Operation; all necessary in-scope UI Actions proceed without repeated task-approval prompts.
- The immutable approval envelope binds goal, targets, workspace/path scope, permitted effects/actions, write content or constraints, limits and expected postconditions. A new independent goal or material scope/effect expansion requires a new approval. Per-Action validation and live target checks remain mandatory but do not prompt again within the approved envelope.
- Clarification, cancellation, policy denial, unknown outcome recovery and macOS TCC prompts remain distinct from routine repeated task approval. No implementation or runtime approval behavior changed; design remains unaccepted pending formal ADR review.

---

## 2026-11-09 — Computer Use dual-modality redesign proposal (DESIGN ONLY)

- Added [Computer Use Architecture Redesign Proposal](docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md), covering Accessibility + consented Screenshot observation, semantic/visual target resolution, native CGEvent input, expanded Action contracts, bounded session orchestration and one Human-in-the-Loop approval per bounded Operation.
- This is a proposed design, not an accepted ADR or implementation authorization. ADR-073 remains authoritative: no screenshot/image evidence may be sent to a Provider until a formal architecture decision is accepted.
- The proposal originally recorded the conflict between ADR-073's default-off requirement and the macOS platform-default composition. Batch 0 has now restored the default-off gate with strict local-only macOS opt-in; local validation is pending.
- Implementation batches 0–7 and acceptance criteria are defined in the linked proposal. No local runtime validation is claimed.

---

## 2026-11-09 — OBSERVE_UI_TEXT approval-focus correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the system-frontmost requirement from read-only OBSERVE_UI_TEXT. The helper now reads the exact target application's own unique AXFocusedWindow while MyAgent may own foreground focus for the explicit approval interaction; it does not activate the target.
- Process uniqueness, window membership/identity and post-traversal focused-window revalidation remain mandatory. CLICK/TYPE_TEXT retain frontmost checks and immediate request-bound target revalidation; approval and execution gates are unchanged.
- Regression coverage and the specialized observation contract/runbook were updated. Local Backend/Swift validation and live macOS background-target smoke remain pending; no PASS is claimed.

---

## 2026-11-09 — Remove global Computer Use execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` environment-variable requirement. Computer Use execution is enabled by default on macOS; non-macOS platforms remain unsupported by the native macOS adapter.
- `ComputerUseExecutionUseCase` now defaults to enabled when constructed without an explicit override. The API composition no longer depends on an environment flag.
- This removes the global feature-off switch only. macOS TCC permissions, per-action approval, immutable proposal digest, request/provider/model identity, intent binding, ActionProtocol, ActionValidator, live UI target revalidation and outcome handling remain in force.
- Updated regression tests to assert macOS default-on behavior and that environment values cannot silently turn execution off. Local tests, compileall and live macOS TextEdit E2E remain pending; no PASS is claimed.

---

## 2026-11-09 — Computer Use adapter regression fixture correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- Four legacy macOS adapter tests lacked request-owned observation binding metadata and failed at the intended production fail-closed guard before exercising their helper-specific assertions.
- Updated only the test fixtures to inject trusted text-target metadata at the adapter/input boundary. Production binding, live revalidation, native helper behavior, approval boundaries and execution gates are unchanged.
- Required local focused retest and validation commands are recorded in docs/history/VALIDATION_LOG.md. No PASS is claimed. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.

---

## 2026-11-09 — Computer Use launch idempotency and focused text-target binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Backend approval persistence now rejects a second active/completed `launch_application` proposal for the same request; a retry remains possible only after a definitive rejected/expired/cancelled/failed terminal proposal. This prevents the model from reopening the same app repeatedly within one request.
- Accessibility target binding still prefers a unique `AXIdentifier`. For `TYPE_TEXT` only, a complete request-owned observation may bind a unique focused/editable `AXTextField`/`AXTextArea` by its exact focused-window AX tree path when macOS exposes no AXIdentifier.
- The same process instance, focused window, element path, role, label, focus and editability are revalidated immediately before dispatch, including in the native Unicode helper. `CLICK` remains AXIdentifier-only; ambiguous/stale targets fail closed.
- Each action remains a separate approval. No approval bypass, arbitrary shortcut, shell execution or execution-gate change was introduced. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.
- Focused Backend regression tests were added for path binding/revalidation and duplicate launch suppression. Local Backend validation and live macOS TextEdit E2E acceptance are pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-09 — Deterministic compound Chat continuation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Fixed the Desktop continuation path for supported compound launch-and-interact requests: after the launch Action reaches a durable succeeded/unverified terminal result, Flutter creates the next observe_ui_text proposal directly for the exact supported application bundle ID instead of asking the model to reinterpret the original request and potentially repeat launch_application.
- Launch-only requests now close their Computer Use session after the single launch result instead of being re-sent to the model. Unsupported app mappings or observation-proposal failures also close the session fail-closed; no duplicate launch is attempted.
- The observation remains a separate proposal with its own immutable digest and explicit user approval. Backend request-intent validation, observation provenance, element binding, ActionProtocol/ActionExecutor and execution gates remain authoritative.
- After a successful observation, the next model turn receives a stage-specific continuation instruction to use only request-owned observation evidence and the exact requested interaction. Unverified actions are never replayed; they require a fresh read-only observation.
- Added Flutter unit coverage for Persian compound-intent detection, supported application mapping and continuation instructions.
- Local formatter, focused Flutter tests, full Flutter suite, analyzer and macOS Debug E2E validation are pending. MYAGENT_COMPUTER_USE_EXECUTION_ENABLED remains unset.

---
## 2026-11-09 — Local Chat canonical Computer Use prompt contract (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Centralized the Desktop Local Chat Computer Use output instructions as a testable service constant; replaced the unconstrained action placeholder with an explicit canonical action vocabulary and schemas.
- The prompt now forbids open_application, requires launch_application with application, then observe_ui_text with trusted application_id, and requires request-owned observation bindings before type_text / click. Backend validation remains authoritative.
- Added Flutter contract regression tests, including the complete click target_application schema. Local formatter/test/analyzer validation remains pending; no PASS is claimed. MYAGENT_COMPUTER_USE_EXECUTION_ENABLED remains unset.
- Source commits: 42901f65a2c58258b8c4dfc5ee8952c36f6a039f, 3b2f2c5f31482ba406723b656d9ab112eea45e49, 27e8aaf5ce349c3e2806fc54bde1fbcafd5d3646.

---

## 2026-11-09 — Computer Use execution-status projection correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Developer-reported full Backend run at `a12f0bfc0c243566d4f3486c12d41ce39f1a797e`: 2,548 tests, 1 error, 11 skipped. The remaining error exposed a mismatch between the test and the deliberate public-store contract: general proposal records hide `execution_id`.
- Added a dedicated execution-status projection for the authenticated status endpoint. General `get()` and `finish_execution()` results continue to omit the opaque execution claim ID. Store and API regression tests cover the boundary.
- Current source tip on `main`: `5b7cc9caa938024ec67a4e1dc4ac547199635c3b`. Re-run focused and full Backend validation locally before considering this correction complete. Preserve `backend/data/` and keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---
## 2026-11-09 — Computer Use admission fixture follow-up (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Developer-reported focused Backend run had 5 failures among 145 tests. All five were rejected before approval claim because test Request fixtures used `created` or `running` rather than the required `awaiting_computer_use` state. The production gate is intentional and was not weakened.
- Updated only `backend/tests/test_computer_use_execution_use_case.py` to model the actual lifecycle. Commit `ddd41dc40a6cc743fdf2d9841e238d7a50633aef`. Re-run focused Backend tests and full suite locally before considering this correction validated.
- Developer-reported Flutter focused suite: 39 passed; analyzer: 17 info-level lints. Backend compileall succeeded. Backend revalidation pending; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-09 — ADR-075 Chat multi-step integration correction (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Implemented a resumable Local Computer Use request lifecycle: each model turn returns to `awaiting_computer_use`; a later inference step can resume the same immutable request identity and original user-intent prompt while carrying bounded, explicitly untrusted observation context.
- Execution admission is now an in-flight fence released only after a durable safe terminal result. Ambiguous/timeout executions remain fenced. Session completion is atomic against action admission and cancels all unconsumed proposals.
- `OBSERVE_UI_TEXT` results are returned to Flutter only when application/request/process identity and the registered macOS Accessibility evidence envelope match and the exact captured bytes pass SHA-256 verification. Observation content remains untrusted data, never instructions.
- `TYPE_TEXT` dispatch remains unverified; Flutter requests a fresh observation rather than replaying text input. Every subsequent Action remains a separate proposal with its own digest and independent user approval.
- Flutter now feeds action/observation results into the same Local model conversation, supports explicit bounded completion responses, and keeps raw observation context out of the visible/persisted chat transcript. Execution status now accepts the explicit `unverified` state; the approval store exposes opaque execution identity for status inspection.
- Source/test tip SHA: `fa36f0aa79fa5f42394b2f9777741a64001948cb` on `main`. Added Backend and Flutter regression coverage for sequential admission, resumable request lifecycle, observation evidence validation, session completion and unverified result handling. **No tests, formatter, analyzer, compileall or diff-check were run in this environment. LOCAL VALIDATION PENDING.**
- No execution gate was enabled. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset; packaged macOS TCC attribution and live TextEdit E2E acceptance remain open. Preserve local `backend/data/` artifacts and unrelated developer changes.
- Batch acceptance commands and evidence requirements: `docs/history/VALIDATION_LOG.md`; protocol: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-08 — Chat intent / observation binding correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause found in the Chat integration: the model prompt previously instructed `type_text` with only `target_application` and `text`, while Backend admission requires a request-owned fresh UI observation binding (`observation_ref`, app/window/element identity and process identity). Such proposals were correctly denied as `ui_observation_binding_missing_expired_or_ambiguous`.
- The prompt now requires launch-first sequencing for compound launch-and-interact requests and forbids fabricated UI binding data. Backend intent binding now recognizes explicit Persian/English compound launch requests and permits `observe_ui_text` as a read-only prerequisite only for an explicitly named app in a supported direct/compound interaction request; the existing bundle allowlist and rejection of model-selected window IDs remain.
- Flutter now preserves Backend `reason` / `message` in proposal rejection errors instead of showing only the generic status. Regression tests were added for compound intent, observation prerequisite binding and surfaced denial reason.
- This is a targeted integration correction, not a rewrite of ADR-075 batches. It does not implement the complete Chat multi-step feedback loop, prove live macOS behavior, or enable OS execution. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset. Local focused tests, Flutter tests, formatting, analyzer and macOS E2E validation are pending; no PASS is claimed.

## 2026-11-08 — macOS Debug TCC identity and Accessibility request (IMPLEMENTED; LOCAL VALIDATION PENDING)

- Canonical macOS Debug Bundle ID: `dev.miladshz.myagent`; RunnerTests ID aligned.
- Runner code-sign identity is configurable through `MYAGENT_MACOS_SIGNING_IDENTITY`; default ad-hoc `-` keeps local Debug independent of Developer ID. Ad-hoc CDHash identity is not guaranteed stable across changed builds; persistent local signing identity is needed for stronger TCC continuity.
- Settings → Computer Use Permissions now calls the native Accessibility trust check and requests the macOS prompt only after explicit user interaction. Consent remains controlled by macOS.
- Existing App Sandbox and Apple Events declarations retained; no Accessibility entitlement or broad filesystem permission added. Automation TCC is not yet requested/accepted by this UI.
- Flutter tests, analyzer, formatter, actual Debug launch and live TCC attribution remain pending local developer validation. See `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md` and `docs/history/VALIDATION_LOG.md`.
- Execution gate remains unset; do not enable Computer Use execution.

---

## 2026-11-07 — ADR-075 Batch 2F generic local application integration (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Source commits: `98a7ebc2f149edd61aa1c40054d9372801bf82a9` (generic adapter), `751c467f95b25c77886a95f6e8c56e437a127d8a` (focused tests), `eab8457cda4594b6e1ab316e0becca676e33f309` (test entrypoint correction), `eac3ea3ad8b235575b6498ad7bb6898e438ca1c8` (exports), `de4ba62e7ac61eb92c91ee3c81e9afbcdb0a8fb4` (AgentContainer registration), `5dd3b130b0d566310e7725644e72d8436def52c8` (composition regression), and `c38431d2546bccdb89b13e9f66c7faef350b6b6d` (protocol).
- Generic READ_ONLY local application bridge facade, strict schema-v1 capability negotiation, exact request/application/version binding, bounded JSON evidence, and trusted composition are committed directly to `main`. No application bridge is bundled, auto-discovered or configured by default.
- Developer-reported validation at exact HEAD `ec9c3c7e106c7cdeb6e1f3d3f87aedd0a3c874fa`: focused 49 tests OK; full Backend 2,510 tests OK (11 skipped); compileall successful; diff-check clean. See `docs/history/VALIDATION_LOG.md`. No UI scraping, application mutation, action dispatch, approval or execution-gate change. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset, `RUN_PROCESS` / `CLOSE_APPLICATION` disabled, `READ_SCREEN` retired, and preserve local `backend/data/` artifacts.
- Contract: `docs/protocols/COMPUTER_USE_LOCAL_APPLICATION_INTEGRATION_ADAPTER.md`.

---

## 2026-11-07 — ADR-075 Batch 2E generic IDE integration framework (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Source/test commits: `629f323ca15ce8da58c5e11e343db5de001b6344` (adapter, fake bridge tests and protocol), `9b46c371f1ed72456e7c0f3ed9ca7c3adcd080f9` (trusted AgentContainer registration), `9709b819370d953cf3d38371cfb4e9387f1f79c6` (package exports), `ccdcb4abf7c076b764d873147529f2128b9432c1` (composition regression), `235c6c2c1411cea5d72184fc75c9ae82d91df7bf` / `d9d276eba3deadc00e86e149c9445c9ab1543144` / `7b52342363a213829ef39b6fd83e62df9806731d` (identity/schema hardening and tests).
- Generic Bridge architecture, strict schema-v1 discovery/collection, trusted facade registration, bounded evidence, untrusted classification and protocol/ADR updates are committed directly to `main`. No vendor bridge is installed; actual IDE-specific runtime integration remains a future extension/client deliverable.
- Developer-reported local validation at exact checkout `c5cf202b2c97a965e40fe30daf38290c5ea9a2cb`: focused suite 50 tests OK; full Backend suite 2,500 tests OK (11 skipped); compileall and diff-check clean. No vendor IDE bridge or live IDE acceptance is implied.

---

## 2026-11-05 — ADR-075 Batch 2D legacy ProcessManager override compatibility (REVALIDATION PENDING)

- Developer validation at `a3124433e967b732edcc36e3126260c7d70e437d`: focused Batch 2D **70/70 OK**, compileall and diff-check clean; full Backend suite **2,487 tests with 8 failures, 3 errors, 11 skipped**.
- Root cause identified in ProcessAction: new keyword argument `capture_terminal_evidence=True` broke existing ProcessManager subclasses overriding `run(executable, arguments, cwd, timeout)`.
- Corrected on `main` using `ProcessManager.run_with_terminal_evidence()`, a ContextVar-scoped opt-in that delegates through the original four-argument override contract. Added regression coverage.
- Commits: `27e145fa1c2996dae85169df043d4fdcfc911619`, `b88edeb7b5eb45d2b01a8b70d1d24fcb954ccdea`, `94ec4d9c22081392c86cdcf5897f8a642042b252`.
- Focused/full revalidation is pending. The replan/checkpoint failures must be reassessed after this compatibility fix; do not mark Batch 2D validated until the full suite is clean.
- Preserve `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and `RUN_PROCESS` denied.

---

## 2026-11-05 — ADR-075 Batch 2D Process / Terminal Evidence Adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Branch: `main`. Added a trusted READ_ONLY ProcessEvidenceAdapter over the existing ProcessManager.
- Source commits: `37dedd3a539ddde3b8738d43ddb64c125c83ee28` (adapter/composition), `375eccf8faaf11389ce8963a75c0a4be5e0bfda2` (ProcessAction-only capture opt-in), and `36d7e10a299601862a10d46f2d29542ab9456856` (physical TTL purge integration). Latest implementation HEAD: `36d7e10a299601862a10d46f2d29542ab9456856`.
- Evidence is limited to exact-request active managed-process metadata and bounded, short-lived stdout/stderr excerpts from existing allowlisted ProcessAction runs that explicitly opt in. Default ProcessManager calls/internal OS helpers do not retain terminal output. It omits argv, cwd, environment and system-wide process inventory.
- ProcessManager retains at most 512 UTF-8 bytes per output stream, four results per request, 128 globally and 120 seconds; request-terminal cleanup clears retained excerpts.
- AgentContainer registers the exact adapter instance in the existing capability registry. No Action dispatch, process-control method, approval or execution path was added.
- Computer Use RUN_PROCESS remains denied by the effective policy. Local focused/full tests, compileall and diff-check are pending developer execution; no PASS claimed. Contract: `docs/protocols/COMPUTER_USE_PROCESS_EVIDENCE_ADAPTER.md`. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2C workspace evidence adapter (LOCAL BACKEND VALIDATION PASS)

- Branch: `main`; developer-reported exact checkout: `9ac5afae35b9c414b6ac35128b242af329f3dbde`.
- Developer-reported focused Batch 2C/registry/contracts/composition tests: **48/48 OK**; full Backend suite: **2,476 tests OK, 11 skipped**. `python -m compileall agent api tests` succeeded and `git diff --check` was clean.
- The earlier Batch 2C local-revalidation-pending notes below are superseded for this checkout. Detailed commands, duration and evidence provenance: `docs/history/VALIDATION_LOG.md`.
- Batch 2C Backend implementation and regression validation are complete. This is not live macOS/TCC or ADR-073 E2E acceptance; ADR-075 remains IN PROGRESS. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2C workspace evidence adapter (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Branch: `main`; Batch 2C source and tests are committed directly to main.
- Added bounded read-only project-workspace text-file and one-level directory evidence acquisition using the existing trusted capability/evidence registry. Adapter is registered in `AgentContainer`; no Action dispatch or mutation path was added.
- Corrected macOS `/var` ancestor-alias handling by canonicalizing trusted path aliases before descriptor pinning; a symlink at the workspace root itself remains rejected. Developer-reported initial focused run had 47 tests with 4 errors sharing this root-cause; correction and regression test are committed on main. Local revalidation is pending; no PASS is claimed. Scope and acceptance: `docs/protocols/COMPUTER_USE_WORKSPACE_EVIDENCE_ADAPTER.md`.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; preserve all local `backend/data/` artifacts. Batch 2C is not closed; ADR-075 remains PARTIAL / IN PROGRESS.

---

- Latest developer-reported focused run: 48 tests, one failure because root directory evidence exposed Agent-owned `.myagent` metadata. The adapter now excludes this reserved root entry and a regression assertion was added; latest local revalidation is pending. No PASS claimed.

## 2026-11-05 — ADR-075 Batch 2B local Backend validation PASS (DEVELOPER-REPORTED)

- Exact local checkout confirmed by developer: `62a0473a11f8a6d6d9fa663a87bb207afcc0d639`.
- Developer-reported local validation: focused Batch 2B suites **83/83 OK**; full Backend suite **2,464 tests OK, 11 skipped**; compileall success; `git diff --check` clean. Evidence provenance and scope are recorded in `docs/history/VALIDATION_LOG.md`.
- Runtime state under `backend/data/` remains modified/untracked locally and was preserved. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=unset`.
- Batch 2B local Backend validation is complete; live macOS/TCC, packaged-app identity and ADR-073 E2E acceptance remain pending. ADR-075 remains PARTIAL / IN PROGRESS; do not enable execution gates.

---

## 2026-11-05 — ADR-075 Batch 2B source implementation (LOCAL VALIDATION PENDING)

- Added trusted Backend capability registration and request-scoped evidence-byte integration for the existing macOS Accessibility text observation source.
- Provider/model claims cannot register or attest adapters. Evidence bytes are bounded, request-owned, hashed and read-time verified; all content remains untrusted. No new dispatch path, action policy or execution gate.
- Focused and full Backend validation have not yet been run. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve local backend/data/ artifacts.
- Contract and required commands: docs/protocols/COMPUTER_USE_CAPABILITY_REGISTRATION.md; evidence status: docs/history/VALIDATION_LOG.md.

---

## 2026-11-05 — ADR-075 Batch 2A FULL BACKEND VALIDATION PASS (DEVELOPER-REPORTED)

- Developer-reported local Backend discovery: **2,457 tests, OK, 11 skipped, 0 failures/errors** in 14.933s (`python -m unittest discover -s tests -v`, from `backend/`).
- Together with the previously reported Batch 2A focused validation (126/126), compileall/diff-check, and post-fixture-fix focused macOS validation (59/59), Batch 2A implementation and local regression validation are complete.
- PRESS_KEY Return/Enter/Delete/Backspace remain denied pending distinct second confirmation. IMPORT_PAYLOAD open dispatch remains unverified as an application import. ADR-075 overall, live macOS/TCC and ADR-073 acceptance remain open. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; preserve local `backend/data/` artifacts.
- Full-suite output did not include local HEAD SHA or skipped-test reasons; no SHA is inferred. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 macOS CLICK fixture follow-up targeted validation PASS (DEVELOPER-REPORTED)

- Developer pulled source tip `27d638557610e0d7135a574230970e94f933928d`; both previously failing CLICK tests passed individually and the focused macOS adapter/verification/input suites passed **59/59** (0 failures/errors, 0.023s).
- This is targeted test validation only. Full Backend discovery remains pending; no live UI outcome verification or ADR-073 acceptance is claimed. Keep Computer Use execution gates disabled and preserve local `backend/data/` artifacts.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 macOS CLICK regression fixture follow-up (LOCAL REVALIDATION PENDING)

- The developer-reported full Backend run had 2 failures among 2,457 tests. Both were stale CLICK fixtures that predated Batch 1C's mandatory observation/process binding and dispatch-time freshness check; no production regression was established by the tracebacks.
- Updated only the tests to provide approved binding metadata and request identity and to mock the freshness boundary for the helper/osascript-specific assertions.
- Commits: `6b422f37a842a865a9d7e570078b702e2e718e9b`, `55c2ed2ba46518426a0183eba7a3adbf29bb5a94`. Rerun pending. Keep Computer Use execution gates disabled and preserve local `backend/data/` artifacts.

---

## 2026-11-05 — ADR-075 Batch 2A PRESS_KEY ambiguous-target follow-up (LOCAL REVALIDATION PENDING)

- Developer-reported focused validation at `eff62aa934ba66c40aed27ce407cc1f2dcf1a0c1` found 125/126 tests passing; the single failure exposed acceptance of a multi-application target phrase for PRESS_KEY.
- Resolver now rejects conjunction/list-separated target phrases before normalization; regression coverage and protocol documentation are updated. Implementation and evidence details: `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.
- Follow-up commits: `1560e1c2069674275f4b41e774692958ccd0f3a0`, `318313dc75c15a8a4cb4c58c1acfa8c73124de04`, `fbe57f3c2a1d21e46a63b7bc21eccaf363a21dc6`, `e4fa915eda37232741b966a9e8e6f9093f803e0d` (regex escaping correction).
- **LOCAL REVALIDATION PENDING.** ADR-075 Batch 2A remains open; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-05 — ADR-075 Batch 2A (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added latest-User-turn semantic binding for PRESS_KEY (one existing allowlisted key + exact target app) and IMPORT_PAYLOAD (explicit import intent + exact target app).
- IMPORT_PAYLOAD admission verifies request ownership, AGENT_TO_COMPUTER direction, exact destination/MIME/SHA-256 and actual bytes through the existing integrity-checking payload store. Trusted source identity is added to canonical approved parameters and rechecked by the macOS transfer boundary.
- Reuses the existing approval store/digest and canonical ActionExecutor path. No new router, approval store, payload store or execution path; no action allowlist or execution-gate change.
- Added focused unit/API/transfer/integration regressions and the contract at docs/protocols/COMPUTER_USE_ACTION_INTENT_BINDING.md.
- **LOCAL VALIDATION NOT RUN.** Developer must run the commands in the contract from backend/, report exact outputs and then run the full Backend suite. ADR-075 remains PARTIAL / IN PROGRESS. Return/Enter/Delete/Backspace are denied before persistence until a distinct second-confirmation UI is implemented. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.

---

## 2026-11-05 — ADR-075 Batch 1C CLOSED: UI Observation Binding and Dispatch-time Freshness

- Implemented process-aware Accessibility observation metadata: PID/process-instance discriminator, AXIdentifier uniqueness and display-only fallback IDs. Missing/duplicate AX identifiers cannot be used as actionable targets.
- Added immutable `ObservationTargetBinding` and request-scoped registry resolution across request, observation reference, app, focused window, element and process instance.
- CLICK/TYPE_TEXT proposal admission requires exact observation/element/process binding; canonical approved parameters, including the binding, are covered by the existing approval-store digest.
- Execution revalidates the live target before ActionExecutor; the trusted macOS adapter repeats revalidation immediately before input. CLICK rechecks enabled state/current bounds and approved PID. TYPE_TEXT rechecks focus/editability and the native helper verifies PID, process instance and focused AXIdentifier before posting.
- Developer-reported local validation: six focused Backend modules **150 tests, 0 failures/errors**; `python -m compileall agent api tests`, scoped/current `git diff --check` and Swift Accessibility observer type-check succeeded.
- Live read-only TextEdit Accessibility smoke: **14/14 tests PASS**, including `test_textedit_accessibility_observation_returns_text_only_metadata`; at least one text element was returned and no image/screenshot payload was produced. No UI action was dispatched.
- **Batch 1C: COMPLETED / CLOSED.** Residual OS-level TOCTOU and unverified TYPE_TEXT postcondition remain documented. Packaged-app TCC identity and ADR-073 end-to-end acceptance remain open. ADR-075 overall remains PARTIAL / IN PROGRESS. No Browser/DOM, new router, approval-store replacement, App Build or execution-gate activation.
- All Computer Use execution gates remain disabled. Preserve local `backend/data/` artifacts.
- Contract: `docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md`; evidence: `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-05 — ADR-075 Batch 1B shared Evidence Envelope (FOCUSED LOCAL VALIDATION PASS)

- Added the shared immutable schema-v1 `EvidenceEnvelope` and focused contract tests for local evidence provenance: request/source/target identity, locator, source timestamp, content reference/digest, text MIME, completeness and trust classification.
- All referenced content remains untrusted. The DTO validates metadata only; it does not fetch/verify bytes, establish freshness, authorize Actions or expose execution.
- Existing payload-transfer `ComputerUseDataEnvelope` and request-scoped UI `ObservationSnapshotRegistry` remain separate and unchanged. No runtime integration, approval binding, routing, lifecycle or dispatch change was made.
- Developer-reported local validation from `backend/`: **93/93 focused tests passed**; `python -m compileall agent api tests` and `git diff --check` completed cleanly. This closes Batch 1B's focused Python validation only. Live macOS/TCC, Swift type-check, App Build and ADR-073 end-to-end acceptance remain unverified. Evidence provenance and exact command are recorded in `docs/history/VALIDATION_LOG.md`.
- No Browser adapter, App Build, macOS operation or execution-gate change. All Computer Use execution gates remain disabled.
- Contract: `docs/protocols/COMPUTER_USE_EVIDENCE_CONTRACT.md`.

---

## 2026-11-05 — ADR-075 Batch 1A capability/result contracts (FOCUSED LOCAL VALIDATION PASS)

- Added immutable capability descriptors, a declaration-only structural adapter capability Protocol, and a typed result taxonomy distinguishing verified from unverified success.
- The new adapter Protocol does not bypass ActionProtocol → ActionValidator → ActionExecutor or approval. No registry, router, Evidence Envelope, lifecycle integration or new dispatch path has been added.
- Developer-reported local validation from `backend/`: **64/64 focused tests passed**; `python -m compileall agent api tests` and `git diff --check` completed cleanly. Exact evidence and limitations are recorded in `docs/history/VALIDATION_LOG.md`.
- No Browser adapter, App Build, macOS operation or execution-gate change. Web Search boundary and ADR-073 acceptance requirements remain unchanged; all Computer Use execution gates stay disabled.
- Next: select the next bounded ADR-075 slice only after a fresh source/dependency review; keep runtime execution gates disabled.

---

## 2026-11-05 — ADR-075 local Computer Use architecture boundary (DESIGN RECORDED; IMPLEMENTATION PENDING)

- Computer Use is the local macOS system/application capability layer for Providers: specialized UI Accessibility, workspace/filesystem, process/terminal, IDE and local-application adapters share intent, policy, approval, lifecycle, provenance and verification boundaries.
- Browser control, website interaction, DOM/accessibility extraction and web research are explicitly excluded. The separate Web Search subsystem owns website information retrieval; ADR-075 defines no Browser adapter.
- OBSERVE_UI_TEXT is one bounded focused-window UI source, not a universal application evidence API. The shared evidence envelope and deterministic adapter routing are design requirements, not implemented capabilities.
- Documentation-only decision. No runtime behavior, action allowlist or execution gate changed; local validation and ADR-073 Debug/TCC acceptance remain pending.
- See ADR-075, docs/02_SYSTEM_ARCHITECTURE.md, and the Computer Use contracts.

---

## 2026-11-05 — ADR-075 snapshot registry foundation (LOCAL VALIDATION PENDING)

- Added `ObservationSnapshotRegistry` for short-lived, request-owned Accessibility snapshots. Opaque references are bound to exact application/window identity; records expire after 30 seconds by default, capacity is bounded, and request-scoped revocation/cleanup is supported.
- Registry stores bounded element metadata only, not full observed text. Focused unit tests are committed but local validation is pending.
- This is not yet integrated with OBSERVE_UI_TEXT, proposal admission, approval display or dispatch-time revalidation. CLICK and TYPE_TEXT implementation remains open. Keep all Computer Use execution gates disabled.
- See ADR-075 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 slice B: focus/observe admission source updated (LOCAL VALIDATION PENDING)

- Added Backend semantic intent admission for `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT`, using the latest registered User turn and exact normalized application target.
- Observation rejects untrusted model-supplied window selectors and currently recognizes TextEdit, Calculator, Finder and Safari bundle IDs.
- Added focused resolver/API regressions. Local validation pending. Immutable intent digest, pre-dispatch revalidation and ADR-073 Debug/TCC acceptance remain open; keep Computer Use gates disabled.

---

## 2026-11-05 — ADR-075 Computer Use semantic validation design (PROPOSED)

- Reviewed current Computer Use source, effective action policy, macOS adapter, proposal admission and approval/execution lifecycle.
- ADR-074 currently protects application-launch target matching only. ADR-075 defines the next action-specific semantic validation design for focus, observation, click, text input, key input and payload import.
- Binding must use the latest Backend-registered User turn, trusted current UI evidence, exact parameters and a Backend-generated immutable approval digest. Dispatch receipts alone cannot prove UI effects.
- CLOSE_APPLICATION and RUN_PROCESS remain disabled; READ_SCREEN remains retired. Computer Use execution gates remain disabled.
- Design only: no runtime implementation, local test or live macOS action is claimed. See ADR-075, the Computer Use Chat Integration Contract and Backend bidirectional data contract.

---

## 2026-11-06 — Computer Use launch intent binding (FOCUSED LOCAL VALIDATION PASS; ADR-073 ACCEPTANCE OPEN)

- Backend checks every `launch_application` proposal against the latest explicit User turn registered for that request. Persian `ماشین حساب` / `حسابگر` resolve to Calculator; mismatched, ambiguous and path-based targets fail closed before proposal persistence.
- Desktop model prompt forbids substituting example/default apps. Developer-reported post-fix local validation at source tip `1b378b4bc1eb75af7754a984f0e0e784aa4152fd`: **29/29 focused resolver and approval API tests passed**; `python -m compileall agent api tests` completed without errors.
- The initial API regression run exposed an `UnboundLocalError`; the proposal parameter lookup was corrected in commit `4c3c111406302c4301bf5abdc45a4ec2c6497514` and the focused suites then passed. Evidence provenance is recorded in `docs/history/VALIDATION_LOG.md` and `docs/history/ADR-074_FOCUSED_VALIDATION_2026-11-06.md`.
- Scope currently covers application-launch target binding only. Other actions require their own semantic intent checks. Computer Use execution gates remain disabled; ADR-073 Debug TCC and live E2E acceptance remain open.
- Details: ADR-074, Computer Use Backend/Chat contracts and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-073 focused-window observer correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- macOS `OBSERVE_UI_TEXT` now selects only the unique focused window of the frontmost target app, rejects ambiguous/mismatched selectors and rechecks focus after reading. Focus drift or missing identity fails closed.
- Added Python regression tests and Swift source assertions. Local validation and real Debug TCC/read-back acceptance remain pending. Each observation requires a separate explicit approval; Computer Use execution gates remain disabled.
- Details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-073 focused macOS validation revalidated (DEVELOPER-REPORTED PASS; OS ACCEPTANCE OPEN)

- Developer-reported at source tip `15b379e6412d9b04178a12d61993a9ca6ac7cad5`: focused Backend suites **50 tests OK, 3 opt-in real-smoke skips**; `python -m compileall agent tests` completed cleanly; Swift type-check returned explicit `SWIFT_TYPECHECK_PASS`.
- This closes focused source validation only. Real TextEdit insertion/read-back, Debug TCC/helper identity and ADR-073 end-to-end acceptance remain open. Keep all Computer Use execution gates disabled and do not retry the prior unknown action.
- Detailed command/evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-073 macOS local validation failure and source correction (SOURCE UPDATED; REVALIDATION PENDING)

- Developer-reported macOS run at source tip `515c6b6b7cffb5affaaadd287d49149d88f391b5`: the focused Backend command ran 50 tests with 1 failure and 3 opt-in real-smoke skips. `python -m compileall agent tests` completed successfully.
- The failure was a stale assertion in `test_type_text_uses_managed_layout_independent_unicode_helper`: it still expected `helper_completed`, contradicting the intentional `dispatch_unverified` result. The regression now asserts the unverified status and its helper method instead.
- `swiftc -typecheck agent/computer_use/macos_unicode_input.swift` rejected a conditional cast to `AXUIElement` because the cast is always successful for this Core Foundation type. The helper now checks `CFGetTypeID` against `AXUIElementGetTypeID()` before the explicit `unsafeBitCast`.
- These are source corrections only; the updated Python tests and Swift helper have NOT yet been rerun. Real TextEdit insertion/read-back, TCC acceptance and ADR-073 remain open. Keep all Computer Use execution gates disabled and do not retry any prior unknown action.

---

## 2026-11-05 — ADR-073 macOS type_text focus preflight and truthful outcome (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Source review found the Unicode helper validated only that TextEdit was the unique frontmost process. It did not require a focused editable control, so a frontmost app with no open/focused document could accept no visible text while the helper still returned a PID/UTF-16 receipt.
- The Swift helper now fails before posting events unless Accessibility permission is present and the target app exposes a focused, settable AXTextArea or AXTextField. This prevents sending text into an app with no confirmed editable insertion target.
- A helper receipt still cannot prove that the document contains the requested text. type_text therefore returns an unverified result, which the existing one-time execution lifecycle persists as unknown; it must not be shown as a successful insertion. Read-back requires a separate, explicitly proposed and approved OBSERVE_UI_TEXT action.
- Updated focused adapter regressions and the opt-in real macOS smoke expectation. No retry/replay behavior or execution gate was enabled. Local Python/Swift/macOS Debug validation is pending; ADR-073 remains NOT ACCEPTED.
- Validation required on macOS: cd backend && python -m unittest tests.test_macos_computer_use_adapter tests.test_macos_computer_use_verification tests.test_macos_unicode_input_real_smoke -v; python -m compileall agent tests; then a controlled Debug-only focused-document test with a separate approved OBSERVE_UI_TEXT proposal. Do not enable the execution gate until TCC and this acceptance pass.

---

## 2026-11-05 — GGUF Computer Use structured-output prompt correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Live Debug testing showed Dolphin GGUF returned explanatory prose and a pseudo-action instead of the typed `computer_use_action` JSON; it also copied system instructions instead of the exact user-requested text. Desktop correctly failed closed and created no proposal.
- Strengthened the Chat-side Computer Use prompt with an explicit JSON-only schema, exact action examples and a rule preserving user-requested text. No parser permissiveness or execution-boundary changes were made.
- Flutter focused validation and repeat model-backed Debug testing remain pending. ADR-073 E2E is not accepted; continue to keep the safety gates governed by the current acceptance status.

---

## 2026-11-05 — ADR-073 Debug macOS TCC acceptance scope and manifest test (DEVELOPER-REPORTED PASS)

- User clarified Computer Use macOS acceptance must target the source checkout running with `cd desktop && flutter run -d macos`; Release/package build and distribution signing are explicitly out of scope.
- Developer reported `cd desktop && flutter test test/macos_permission_manifest_test.dart`: **1/1 PASS**. This validates source declarations only, not runtime TCC permissions.
- Debug Backend is launched separately from the source checkout. The Accessibility/Apple Events TCC responsible identity of its spawned Swift/osascript helpers must be established from live process/prompt evidence; do not assume Runner owns those permissions.
- Updated the macOS acceptance runbook to Debug-only. Execution remains disabled pending live Debug TCC and real OS Action verification.

---

## 2026-11-05 — ADR-073 macOS TCC entitlement alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Debug/Profile and Release now declare sandboxed Apple Events automation entitlement; removed the Debug-only temporary exception. Added Flutter manifest regression coverage for both configurations.
- Source audit found the macOS app still uses `com.example.desktop` and project ad-hoc signing configuration. These are not accepted production TCC identity evidence. The Accessibility Swift helper checks `AXIsProcessTrusted()` and fails unavailable when permission is absent, but no app-owned TCC onboarding/preflight is established.
- Updated the macOS TCC runbook with signed-bundle inspection and identity requirements. No local Flutter test, macOS build, codesign inspection, TCC grant or live OS action was run. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-05 — ADR-073 Chat Composer persistence and robust GGUF action extraction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Computer Use Composer mode now remains enabled after sending a turn and is cleared only by an explicit user toggle or conversation reset. The previous send handler forcibly set the mode to false, matching the user's report that the control switched itself off.
- Chat response handling now extracts a typed `computer_use_action` JSON object even when the model surrounds it with a Markdown fence or short explanatory text. Non-action responses in Computer Use mode are explicitly identified as having produced no proposal; Backend protocol validation and explicit approval remain mandatory.
- Added focused parser regressions for plain JSON, fenced JSON, explanatory wrappers and unrelated output. Local Flutter validation and macOS Chat E2E remain pending; no execution gate was enabled.

---

## 2026-11-05 — ADR-073 native GGUF Computer Use Chat wiring (FOCUSED FLUTTER SERVICE VALIDATION PASS; LIVE E2E OPEN)

- Removed the Desktop Chat preflight rejection for local providers configured with `model_kind=gguf`. GGUF Computer Use prompts now include the same text-only instruction boundary as other supported local inference.
- `generateForLocalChat` now routes GGUF Computer Use directly to the bundled `/api/v1/native-inference/gguf/generate` endpoint, forwarding the exact provider, conversation and request identities. The existing response envelope validator still requires `untrusted_model_output`, matching identities/model filename, `proposal_available=false` and `execution_enabled=false`.
- The existing Chat response parser continues to convert a typed textual action response into a Backend proposal; it does not execute model output. Backend validation, explicit per-proposal approval and the separate execution gate remain mandatory.
- GGUF text-file disclosure remains rejected before inference; this change does not broaden the text-ingress contract. Non-local Providers remain unsupported for Chat Computer Use.
- Added a positive native-GGUF routing/envelope regression and a separate fail-closed GGUF disclosure regression. Developer then reported `flutter test test/native_inference_service_test.dart` **34/34 PASS** on `88d7a2a0f223348b1ab31588b7107d7c301f81df`. Formatter/analyzer, full suites and macOS live execution remain unverified.
- No execution gate was enabled. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset until local acceptance and macOS permission checks.

---

## 2026-11-05 — ADR-073 execution opt-in focused local validation (DEVELOPER-REPORTED PASS)

- `python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`: **40 tests passed, 0 failures** (4 execution-config, 16 execution-use-case, 20 approval API).
- `python -m compileall agent api tests`: completed cleanly.
- Combined with the earlier developer-reported Flutter `flutter test test/native_inference_service_test.dart`: **33/33 PASS**.
- These results validate the default-off macOS opt-in helper and focused Backend execution/approval contracts. They do not validate packaged-app TCC permissions or live OS Action execution. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; do not claim end-to-end acceptance.

---

## 2026-11-05 — ADR-073 controlled execution opt-in source slice (LOCAL VALIDATION PENDING)

- Developer-reported focused Backend tests: 36/36 PASS; Backend compileall clean.
- Developer-reported focused Flutter native inference tests: 33/33 PASS after correcting the synchronous GGUF rejection assertion. Flutter analyzer previously reported 16 info-level lints and no warnings/errors.
- Added a strict macOS-only operator setting `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true`; unset or malformed values and non-macOS platforms stay disabled. This is not remote-toggleable and is not permission validation. Keep unset until packaged-app TCC and real end-to-end acceptance.
- Current source tip before this slice: `73becee591a2a4d9b730a4f7bca5809c701b5c25`. Source changes and local validation requirements are recorded in `docs/history/VALIDATION_LOG.md` and the execution runtime contract.

---

## 2026-11-05 — Local GGUF Backend launch correction and Desktop generation/readiness verified (DEVELOPER-REPORTED PASS)

- Root cause: a manually started Backend did not inherit `MYAGENT_APP_BUNDLE_PATH` from the packaged macOS app process, so the app-bundled runtime could be invisible to `RuntimeRegistry`. Added `backend/scripts/run_local_backend.sh` to select a complete standard Debug/Release app bundle (or accept an explicit absolute path), export the required variable and launch the Backend. The API's bundled-runtime verifier remains mandatory; no runtime download/install or security-gate bypass was introduced.
- Developer-reported status on Apple M4: `runtime.supported=true`, `runtime_id=llama.cpp-cli`, `BUNDLED_RUNTIME_VERIFIED`, signature and artifact digest verified, `generation_enabled=true`, target `darwin/arm64`, Metal supported.
- Developer selected `dolphin3.gguf` in Desktop and received the exact generated response `GGUF runtime is working.` to the test prompt. A subsequent status response reported `verified_for_generation=true`, `ready_for_generation=true`, `bundled_runtime_verified=true` and `setup_required=false`.
- This developer-reported evidence confirms the local launcher → bundle verification → Desktop GGUF Chat generation → readiness path for the tested app bundle/model. The assistant did not run the macOS commands or inference. Full Backend/Flutter suites and Release package acceptance are not established by this smoke test. GGUF Chat remains text-inference-only; Computer Use gates remain `enabled=false` and `execution_enabled=false`. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md`.

## 2026-11-04 — Local Chat GGUF runtime routing correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Fixed the Desktop Local Chat dispatch: providers with `configuration.model_kind == "gguf"` now use `/api/v1/native-inference/gguf/generate` with the configured absolute `model_path`; Ollama providers continue to use the Ollama endpoint and `model_id`.
- Added a regression test for GGUF Chat dispatch and a fail-closed test that prevents GGUF Computer Use/text disclosures from being sent through Ollama. GGUF Chat remains text-inference-only; Computer Use and approved text disclosures remain Local Ollama-only.
- No Computer Use execution gate or macOS permission behavior was changed. Local Flutter/Backend validation and live GGUF generation remain pending.

## 2026-11-04 — Task admission diagnostics and macOS execution gate audit

- Task API validation failures now expose stable `error_code` values and Desktop TaskService logs the code. Source commits: `696acb705379d9f57107064cb3ef6e74a77b3220`, `23931f10a1899221e27df3e932a421a826550613`, `efc6d3ac00d6cfdce9c8e0184b461a9358240514`.
- `TASK SEND/QUEUED` logs originate in the generic Task API path; Local Ollama Computer Use Chat uses the native-inference route and must be diagnosed separately.
- Local Ollama request registration exists in RequestStateManager. Approved OS execution remains disabled pending local tests, packaged macOS/TCC and real Ollama action acceptance. Debug and Release Apple Events entitlements differ; actual TCC responsible-process identity is not yet validated.
- Latest source changes have not been locally validated. Preserve both execution gates as disabled.

## 2026-11-04 — ADR-073 Flutter regression revalidation (DEVELOPER-REPORTED PASS; OS ACCEPTANCE OPEN)

- Latest local evidence after fast-forward pull to `4fd25fcf17e7733dec93362e270e71b942d8d6e7`: focused `conversation_timeline_test.dart` **9/9 PASS**, full Flutter suite **455/455 PASS**.
- Backend full suite: **2,355 tests OK, 11 skipped**; `python -m compileall agent api tests` and `git diff --check` completed cleanly.
- The earlier obsolete oversized-image widget failure and stream-channel shutdown error are superseded by the successful focused and full Flutter reruns.
- `TASK SEND/QUEUE/REJECTED: invalid_request` runtime log messages were also reported; their origin is not established and they remain a diagnostic follow-up, not a test failure.
- Batch 6 remains partial: packaged macOS/TCC and live Local Ollama end-to-end acceptance are outstanding. Keep Computer Use `enabled=False` and `execution_enabled=False`.
## 2026-11-04 — ADR-073 Flutter text-only regression follow-up (REVALIDATION PENDING)

- Backend: developer-reported full suite **2,355 OK, 11 skipped**; compileall and `git diff --check` clean.
- Flutter: the suite failed in the stale oversized image-observation widget test; the follow-on stream-channel shutdown error occurred as that test did not complete. Do not classify this as an independent Flutter framework failure.
- UI now suppresses legacy encoded image payload fields, and the obsolete >12 MiB test is replaced with a text-only regression.
- Commits: `73b615caa8fce80e71cce3ca95b05bbeacba8949`, `33bfbf075ebb5791549003f9f47459d712019edd`.
- Focused and full Flutter validation pending. OS execution remains gated off pending macOS/TCC and live Local Ollama acceptance. Evidence in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 text-only Computer Use UI/cancellation alignment (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Removed legacy image/Base64 rendering from the Chat proposal UI; execution observations are presented as text only.
- Aligned managed cancellation with `OBSERVE_UI_TEXT`, rejected legacy `READ_SCREEN` cancellation, and corrected the payload-import cancellation fixture to use `text/plain`.
- Source commits: `54cc1b0225ba2fe1f3f5ffea04d6da6a68dbdff8`, `69789bdca7fd8c6a4125fd754c013bf58d645353`, `9ae9bcc4c8965fd1c0a20be5f61afba635d50145`, `12f956c342681feca1defab5a0d733a314e2a0dd`.
- Focused Backend/full suite and Flutter validation remain pending. Execution gates remain disabled until local macOS/TCC and Local Ollama E2E acceptance.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Backend full-suite triage

- Developer-reported full Backend suite initially failed: 2,354 tests, 1 failure, 3 errors, 11 skipped. Failures traced to stale image-era test assumptions and imports of Batch 5-retired screenshot modules.
- Test-only corrections committed to `main`; full Backend rerun and compile/diff checks remain pending. No runtime implementation or feature gates changed.
- Batch 6 remains partial/not accepted. Keep Computer Use `enabled=False` and `execution_enabled=False`.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 6 full Flutter regression evidence

- Developer-reported local full Flutter suite: **456/456 PASS**.
- Analyzer: 16 info-level lints, no warnings/errors; Dart format check still identifies `desktop/lib/main.dart` as needing formatting.
- Remaining gates: resolve formatting, full Backend validation, packaged macOS/TCC and live Local Ollama E2E. Batch 6 remains partial/not accepted; Computer Use feature gates stay disabled.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 6 disclosure destination clarity correction (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Text-file sharing review now identifies the selected Provider and exact Local Ollama model separately; missing model identity is shown explicitly as `Unknown`.
- UI-only correction. Local formatting/tests/analyzer have not yet been rerun against the final source. Computer Use feature gates remain disabled.
- Evidence: `docs/history/VALIDATION_LOG.md`; contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-04 — ADR-073 Batch 6 text ingress size-bound hardening (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Desktop selection, Flutter upload validation, authenticated Backend staging and Local Ollama disclosure-release preflight now share a strict 64 KiB maximum.
- Oversized disclosures are rejected before the at-most-once release claim; Backend regressions cover the exact boundary and verify oversized records never reach release/inference.
- Source and contract documentation are committed on `main`. Local Backend/Flutter validation and formatter/analyzer reruns remain pending. Keep `enabled=False` and `execution_enabled=False`.
- Evidence: `docs/history/VALIDATION_LOG.md`; contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-04 — Batch 6 focused Flutter validation update

- Developer-reported local formatting completed for `desktop/lib/main.dart`; both focused Flutter suites passed (**30/30** native inference service; **5/5** Computer Use ingress service).
- `flutter analyze` reports **25 info-level lints, 0 warnings, 0 errors**. The blocking file-picker API errors are resolved; analyzer is not clean.
- Evidence and remaining scope: `docs/history/VALIDATION_LOG.md`. Full suites, packaged macOS/TCC and live Local Ollama E2E remain outstanding. Batch 6 remains partial/not accepted; feature gates stay disabled.

---

## 2026-11-04 — Batch 6 file_picker API follow-up

- Developer-reported rerun found that the v12.1.2 picker returns a direct list from `pickFiles()`; single selection should use `pickFile()`, and file bytes should be loaded via `readAsBytes()`.
- Updated Desktop to use `pickFile()`, reject files above 64 KiB using length metadata before reading, and validate loaded byte count. Commit: `7b413bf4cb48d1845b1d1d5b59506bc8f1764800`.
- Rerun `dart format`, `flutter analyze` and the focused Flutter tests after pulling this correction. Do not mark Batch 6 accepted until validation completes.

---

## 2026-11-04 — Batch 6 local validation report and Flutter analyzer correction

- Developer-reported after fast-forward pull of `823339e297fa460648f29a5e5ed0a9a2dfe8351a`: Backend native inference API suite **40/40 PASS**, `compileall` and `git diff --check` clean; focused Flutter service suites **30/30 PASS** and **5/5 PASS**.
- Developer-reported initial `flutter analyze`: 1 blocking error (removed `FilePicker.platform` API) plus 17 info-level lints. The blocking API issue and async-gap BuildContext lint are corrected in the follow-up source commit; analyzer rerun is pending.
- Follow-up commit: `62c09635e1ab55a0bb2e61c4be5ea474afc2aec9`. Validation evidence and scope: `docs/history/VALIDATION_LOG.md`.
- Do not mark Batch 6 accepted until rerunning analyzer, formatting and broader acceptance gates. Feature gates remain disabled.

---

## 2026-11-04 — ADR-073 Batch 6 Chat text-file ingress (SOURCE UPDATED / LOCAL VALIDATION PENDING)

- Main Chat Composer now supports explicit TXT/Markdown/JSON/CSV selection for Computer Use with Local Ollama only. Desktop rejects empty files, invalid UTF-8, NUL and selections above 64 KiB.
- After request-bound Local Ollama session registration, the selected text is uploaded through the authenticated text-only ingress endpoint and recorded as a durable disclosure bound to request, conversation, provider and model.
- A blocking review dialog displays filename, destination model, MIME, byte count and SHA-256. Reject/dismiss aborts the turn; only explicit approval sends the immutable disclosure ID+digest with the same Local Ollama request.
- Backend claims/releases the approved payload once after exact identity checks and adds bounded UTF-8 content as untrusted reference text. No media/image transfer, remote/WebView Provider support or GGUF support was added.
- Regression tests were added in `backend/tests/test_native_inference_api.py` and `desktop/test/native_inference_service_test.dart`. Local Backend/Flutter tests, formatting, analyzer, full suites, packaged macOS/TCC and live Ollama E2E are NOT RUN. No PASS is claimed.
- Source changes: `f3cc824bc2ba36ef4c38f81f165cbac3cc1bb0ec` through `51630ae807bc217b628f2a55336f115cd4983692`; documentation and roadmap follow in Git history. Keep `enabled=False` and `execution_enabled=False`.
- Detailed evidence/status: `docs/history/VALIDATION_LOG.md`, `docs/roadmap/CURRENT_PHASE.md`, ADR-073.

---

## 2026-11-04 — ADR-073 Batch 5 text-only ingress retirement (TARGETED BACKEND VALIDATION PASS)

- Validated source tip on `main`: `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`.
- Batch 5 removes screenshot/window capture routes and capture-service composition, deletes obsolete screen-capture/observation modules and stale exports, and removes `READ_SCREEN` from adapter/policy support. The legacy enum identifier remains for compatibility but is rejected fail-closed.
- Desktop Computer Use ingress has been narrowed to session registration and bounded UTF-8 text-file upload. The text upload service is not yet connected to a main-chat file-picker UI. Text disclosure review APIs remain for the supported text-ingress contract.
- Developer-reported local focused Backend evidence: **100 passed, 2 skipped, 0 failures/errors** across disclosure API (6), text file ingress API (8), macOS adapter (40), real smoke (1 skipped), AgentContainer composition (9), text contract (20), Accessibility observer (5 passed / 1 skipped), and IDE workflow composition (12). `python -m compileall agent api tests` and `git diff --check` completed cleanly.
- Commits: `28227e5cffe2679452234bb1ccce02086a34352b`, `43c18f4161c3d14ed1f1fc76f2a40567e6f8173d`, `43ea281654ff0e9794d6f8707b61e742151f51b4`, `b5b13c830ea8e7e177a7d7f2e63ea76f634a86ad`, `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`.
- This is targeted Backend validation only, not full ADR-073/product acceptance. Full Backend/Flutter validation, packaged macOS build/TCC, end-to-end Chat proposal/approval/execution/verification, and wiring the text-file service into the Chat UI remain open. Keep `enabled=False` and `execution_enabled=False`. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 4 Accessibility text observation (TARGETED BACKEND VALIDATION PASS)

- Source tip on `main`: `8412ed6123179f089fc40056df8748861482e6e2`.
- Developer-reported focused macOS Backend validation: text contract 20/20; Accessibility observer 5 passed / 1 opt-in skipped (separate opt-in TextEdit smoke reported 6/6); macOS adapter 41/41; AgentContainer composition 9/9; IDE workflow composition 12/12. `compileall agent tests` and `git diff --check` completed cleanly.
- Batch 4 adds read-only macOS Accessibility text extraction, bounded textual observation, secure text-field value exclusion and the `OBSERVE_UI_TEXT` action. Legacy image-valued `READ_SCREEN` now fails closed without screen capture.
- This is targeted Backend validation, not full ADR-073 or product acceptance. Flutter, full Backend, packaged macOS/TCC and end-to-end approval/execution acceptance remain open. Keep `enabled=False` and `execution_enabled=False`.
- Exact commands and scope: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-04 — ADR-073 Batch 3 assertion fix committed; local rerun pending

- Fixed the single reported Batch 3 test mismatch: provider payload test now expects the textual bytes it stages, in line with ADR-073.
- Source commit: `48f0f67097d213a9159d043f0e2c895a58f7ed67`.
- Developer's pre-fix run reported 67/68 tests passing; the focused test and full suite must be rerun against the fix. No post-fix PASS is claimed.
- Validation evidence: `docs/history/VALIDATION_LOG.md`. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary source migration (LOCAL VALIDATION PENDING)

- Direct-main source migration restricts Computer Use envelopes, payload storage, durable disclosure metadata and macOS payload import to `text/plain`, `text/markdown`, `application/json`, and `text/csv`; UTF-8, NUL and strict JSON checks are enforced at storage.
- Legacy screenshot capture fails before invoking the screen observer. The authenticated file-ingress endpoint stages bounded UTF-8 text files and rejects media MIME types before streaming.
- Regression source covers MIME allowlist, binary/media rejection, text validation, disabled screenshot capture, text file ingress and macOS text import. Local validation remains pending; see `docs/history/VALIDATION_LOG.md`.
- This does not complete ADR-073. Accessibility/OCR text observation, retirement of legacy disclosure/capture API surface and Flutter image-ingress UI/service cleanup remain. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary (TARGETED BACKEND CHECKS PASS)

- Developer-reported local evidence against `main` at source commit `175a2c286bbbc2a4e2ffec6ea051cf82a957faa2`: 65/65 focused API/Ollama/Computer Use tests passed; `python -m compileall agent api tests` completed without reported errors; `git diff --check` produced no reported whitespace errors.
- Batch 2 is PASS for these targeted Backend checks only. Exact command and scope exclusions are in `docs/history/VALIDATION_LOG.md`.
- Formatter, full Backend suite, Flutter validation, macOS build/TCC, live Ollama and end-to-end Computer Use acceptance remain outstanding.
- This does not complete ADR-073. Capture/disclosure APIs outside the Local Ollama generate path, other screenshot/image paths, payload-store MIME restrictions, Accessibility/OCR text observation and other Provider migrations remain. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 2 Local Ollama inference boundary source migration (TARGETED BACKEND CHECKS PASS)
- Direct-main implementation commits: `b311e51c122c09b694270a909dcfb150a3959473` (text-only Local Ollama API/inference migration) and `48f75c0057410b29c2d528356dcb4898c2a06381` (retained bundled runtime verification helper).

- Direct-main source update removes image-byte/Base64 support from `OllamaInferenceService.generate` and removes the Local Ollama API's approved image-disclosure release into inference.
- The Local Ollama generate API now rejects legacy disclosure references and media-shaped request keys; its correlated Computer Use result remains untrusted text with proposal/execution unavailable.
- Regression tests were updated to guard rejection before request registration/inference. Local targeted tests, compile and diff checks now pass; formatter and broader acceptance checks remain pending. See `docs/history/VALIDATION_LOG.md`.
- This is only the Local Ollama inference boundary slice. Other disclosure/capture and screenshot/image paths, payload-store MIME restrictions, Accessibility/OCR text observation and other Provider API migration remain. Keep Computer Use disabled.

---

## 2026-11-04 — ADR-073 Batch 1 targeted validation passed; runtime migration remains incomplete

- Latest source fix commit: `556e15885498344c025086105f772e8b5b1b5de5` (preceded by `5294630ab271e2c7a309954e49f2440d4b7e85e8)); implementation is on `main`.
- The text-only boundary validator now rejects media-shaped keys including generic Base64 fields and media MIME values in `mime_type`/`content_type`, while allowing text MIME metadata.
- **Developer-reported local evidence:** 24/24 targeted Computer Use contract tests passed; `python -m compileall agent tests` completed without errors; `git diff --check` completed with no reported whitespace errors. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.
- This is a targeted Batch 1 source-slice PASS, not full ADR-073 completion. Accessibility/OCR observation adapter, `OBSERVE_UI_TEXT` execution action, inference/API wire contract, payload/MIME transport migration, UI allowlist alignment and removal of legacy image/screenshot/Ollama paths remain.
- Computer Use remains disabled: `enabled=False`, `execution_enabled=False`.

---

## 2026-11-04 — ADR-073 Batch 1 text-boundary source scaffold landed on main (LOCAL VALIDATION PENDING)

- Direct-main commit: `943f12c0214432307bae1bc462893630a75e42a4`.
- Added `backend/agent/computer_use/text_contract.py`: bounded JSON/UTF-8 structural validation and version-1 request/result DTOs for future textual UI observations.
- Applied structural text-only validation to `ComputerUseRequest.parameters` and `ComputerUseResult.data`; `ComputerUsePolicy` now rejects legacy image-valued `READ_SCREEN`, even if allowlisted.
- Added focused contract regression source. This is only a preparatory source slice: no Accessibility/OCR adapter or `OBSERVE_UI_TEXT` execution action exists; inference API/wire schemas, MIME allowlisting, payload-store transport migration and removal of existing screenshot/image/Ollama paths are not implemented.
- Local Backend tests, compile checks, formatter and `git diff --check` have NOT been run. No PASS is claimed. Overall ADR-073 runtime compliance is NOT achieved; keep `enabled=False` and `execution_enabled=False`.
- PR #334 was closed as merged after the commit was fast-forwarded directly to `main`; the temporary branch ref still requires deletion.

---

## 2026-11-04 — Computer Use architecture migrated to text-only target (DOCUMENTATION UPDATED; SOURCE MIGRATION PENDING)

- ADR-073 establishes the text-only model ↔ Computer Use boundary and supersedes ADR-072's multimodal/binary transfer scope. Computer Use is limited to local OS/application control using textual commands and bounded textual/structured-text observations.
- Existing ActionProtocol/Validator/Executor/Registry, ComputerUseEngine, trusted adapter, app/window discovery, approval/digest, Desktop authentication, request/provider/model binding, execution coordinator, cancellation/timeout and Flutter approval/status UI are designated for reuse; this is not a greenfield rewrite.
- Required source work: remove screenshot/image-file ingress and Ollama image delivery; replace image-valued READ_SCREEN with actual local Accessibility/OCR text observation; restrict any retained payload transfer to supported UTF-8 text MIME types; align action/API/UI allowlists; define bounded shell-free process policy; revise macOS permission acceptance.
- The source still contains image capture/disclosure/Ollama image paths and image-valued screen observation. Runtime compliance is NOT achieved. Keep `enabled=False` and `execution_enabled=False`.
- Updated: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-073), `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, and `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Documentation-only change. No source implementation, automated test, macOS build, TCC acceptance or local validation was performed. See changelog; no PASS is claimed.

---

## 2026-11-03 — Debug macOS Computer Use TCC readiness source update (LOCAL VALIDATION PENDING)

- Added the missing Apple Events usage description and a Debug/Profile-only sandbox exception scoped to System Events, because the current macOS adapter invokes `osascript` against System Events.
- Added a permission-manifest regression test and a local macOS build/TCC/live-Ollama acceptance runbook: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Formatter, Flutter tests/analyzer, macOS Debug build, signed-entitlement inspection, TCC prompts and live Ollama image inference have not been run. Release entitlements remain unchanged pending distribution-target review. Keep Computer Use disabled.

## 2026-11-03 — Backend compileall and diff checks revalidated

- Developer-reported local macOS `backend/` validation: `python -m compileall agent api tests` completed successfully and `git diff --check` reported no errors.
- Combined Backend evidence: focused Computer Use tests **27/27 PASS**; full Backend suite **2,329 passed, zero failures/errors, 10 skipped**; compileall and diff-check PASS. See `docs/history/VALIDATION_LOG.md`.
- Formatter, macOS build/TCC, live Ollama image inference and Computer Use end-to-end acceptance remain outstanding. Keep Computer Use feature gates disabled pending those operational gates.

## 2026-11-03 — Backend unittest suite revalidated

- Developer-reported local macOS focused Computer Use regression tests: **27/27 passed**; full Backend unittest discovery: **2,329 passed, zero failures/errors, 10 skipped**.
- Two test-fixture corrections were committed; production security and admission logic were not weakened. See `docs/history/VALIDATION_LOG.md` for the commands, commits and evidence scope.
- Backend unittest validation is reported PASS. Compile/format/diff checks, macOS build/TCC and Computer Use end-to-end acceptance remain separate validation items.

## 2026-11-03 — Flutter test suite revalidated; analyzer warnings cleared

- Developer-reported local macOS `flutter test`: **454/454 passed**.
- Developer-reported `flutter analyze`: **15 info-level lints**, zero warnings and zero errors. Remaining style lints and validation scope are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-03 — Flutter analyzer cleanup source update (LOCAL VALIDATION PENDING)

- Removed the unused `_runLocalPrompt` GGUF generation path and its write-only response/error state from `NativeInferenceScreen`; retained the model-refresh loading lifecycle and selection behavior.
- Added a `mounted` guard after asynchronous Computer Use session creation and cleaned the reported interpolation/flow-control style findings in `main.dart`.
- Source commits: `13d9dad29599b668deeb18e8f4d2125dfe29ced9`, `cd17c98cbcdbd047d12a2b37b6b7bf1218e7e54f`, `ef3459afd2f553796f8036b0ccb2bc29a4fa6f8d`.
- Analyzer and regression validation remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-03 — TaskService prompt-log privacy regression fixed and Flutter-validated

- Task rejection diagnostics no longer include Backend `message` text, preventing user prompt disclosure through logs; status-only rejection metadata is retained.
- Implementation commit: `34ea14b73fdf257a5c0783d3919bcb06eac9f246`.
- Developer-reported local validation: focused TaskService tests PASS and full Flutter suite **454/454 PASS**. This is Flutter test evidence only; fresh analyzer/build and Backend validation are not implied. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — CU-BD-04 regression fixes (LOCAL VALIDATION PENDING)

- Updated the GGUF Computer Use API regression expectation to assert the persisted `model_id="quantized-model.gguf"` passed to request registration.
- Migrated Desktop image import from the removed `FilePicker.platform`/legacy result API to `FilePicker.pickFile()` and `PlatformFile.readAsBytes()`, with length and byte-count bounds retained.
- Source commits: `ada54b530dff86bda45c6a71aa9bbefc529c399c`, `89ff02874c2b04dd6af65c3a058c26019c2db136`.
- Local Backend tests, Flutter tests/analyzer, formatting and diff checks have not been run by this agent; validation remains pending. No PASS is claimed.

---

## 2026-11-03 — CU-BD-04 approved image delivery to selected Local Ollama model (LOCAL VALIDATION PENDING)

- Added a Local Desktop-authenticated Computer Use session-admission route. It registers the exact request, conversation, prompt, Provider ID and model ID before capture; the subsequent Local Ollama request must match that same created request identity.
- Local Ollama generation now accepts up to four disclosure references (opaque disclosure ID + immutable digest). Before generation, Backend verifies every record is approved and matches the exact request/conversation/Provider/model; only PNG/JPEG disclosures are accepted, with a 10 MiB per-image and 20 MiB aggregate bound.
- The trusted disclosure service claims each approved record once, revalidates the stored payload envelope and integrity, and supplies bytes only to the selected Local Ollama adapter. Ollama receives base64 image content through its native images field; ordinary text-only calls retain the original request shape. No payload bytes are returned to Desktop or the API response.
- GGUF and remote/WebView Providers do not yet accept these attachments; unsupported request fields remain rejected. This is not a general multimodal Provider abstraction.
- Added regression source for model-bound registration, exact approved release, wrong/pending disclosure rejection, Ollama image encoding and size limits, and pre-capture session admission. No tests, compile checks, live Ollama calls or macOS TCC checks were run for this batch.
- Source commits: ad6679cfffcd66d2fc8f0047556f4687a0076742, f8199d27aeed53d102f2c0c01faba37e291b99da, 7dbd824751b14d7b4c45bcfd416a7fdd04d8f9bc, 51591a11356fdeb908b60b7724221c04eea4882b, 7e1eba7454a8af4d5c5a823e1b9acb9306a8268a, fb9d4cf1e2de2c32e67a72e6ca99f47f4765a539, e606f358e7ddfc1707227c164c86b807b1eee21f, fc54eb6c002b5db5fd351a334e3b49158664de5d, b0d57395033b1089776fcd53ca612aa0cb36da40.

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

## 2026-11-03 — CU-BD-04 durable disclosure review and one-time release source (LOCAL VALIDATION PENDING)

- Added a dedicated ComputerUseDisclosureStore, separate from Action approval records. Disclosure records bind request, conversation, exact Provider/model, opaque payload reference, source label, MIME type, byte length, SHA-256, sensitivity and expiry into an immutable digest.
- Added authenticated Local Desktop API routes to create a disclosure review record from an already-staged trusted payload and to approve/reject it. The API checks request/conversation ownership, active Computer Use request state, persisted Provider/model identity, ingress direction and exact canonical payload destination. It returns metadata only, never payload bytes.
- Added ComputerUseDisclosureService.release(): it durably claims an approved disclosure before reading payload bytes, revalidates envelope metadata and uses read_for_provider() for exact request/Provider/model and integrity enforcement. Claiming is at-most-once; interrupted releases recover as unknown and are never replayed.
- AgentContainer now owns the disclosure store/service, cancels pending/approved disclosures on request termination, and recovers interrupted releases at Backend startup. The service is rebound to the current payload store after lifecycle restart.
- Added store, service, API and AgentContainer regression source. No tests, compile checks or live macOS capture checks were run for this batch.
- Scope boundary: this batch implements the durable approval/release boundary only. Trusted app/window/file capture and attachment delivery into the selected Provider request are still outstanding; remote Provider model identity is not yet registered. No endpoint exposes released bytes to Desktop, and all Computer Use feature gates remain disabled.
- Source commits: c40b03a461f5893be5f81ed84311e8053715aad6, 0ab4965761ccf60732e23211ce7d415b664786de, 96fea0651eb96f8ed4cc40e995313fd62ad6de64.

---

## 2026-11-03 — CU-BD-04 inbound payload destination binding source added (LOCAL VALIDATION PENDING)

- Direct-main commit: `e733d5a65d2450b0fdfb044f917b6454df59abfc`.
- `ComputerUsePayloadStore.read_for_provider()` now permits disclosure reads only for the exact owning request, `COMPUTER_TO_AGENT` direction, and exact `provider_id:model_id` destination recorded in the immutable envelope. It verifies stored length and SHA-256 before returning bytes; egress payloads and cross-request/provider/model reads fail closed.
- Added regression source for exact identity success, request/provider/model mismatch, and rejection of egress payloads.
- This is the first CU-BD-04 security sub-slice, **not completion of inbound capture or Provider attachment delivery**. Explicit app/file capture, durable disclosure proposal/release flow, and selected-provider attachment integration remain open. Feature gates remain disabled.
- Required developer-local validation is recorded in `docs/history/VALIDATION_LOG.md`.## 2026-11-03 — CU-BD-03B cross-process recovery validation complete (USER-REPORTED PASS; PRODUCT GATES OPEN)

- Developer-reported local evidence: focused recovery/payload/transfer/AgentContainer suite **46/46 PASS**; full Backend suite **2,291 tests, 10 skipped**; `compileall` and `git diff --check` clean.
- Nine-module Workspace Regression **61 passed, 2 subtests passed**.
- Real macOS Preview smoke **1/1 PASS**; developer visually confirmed the 64×64 checkerboard rendered with no import/error dialog.
- The local validation gates for this recovery update are closed. This is not overall Computer Use product acceptance and does not establish packaged-app/TCC behavior or arbitrary destination-app acceptance.
- Keep `enabled=False` and `execution_enabled=False` pending remaining contract/product gates. Full evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — CU-BD-03B cross-process temp recovery Backend validation (USER-REPORTED PASS; ACCEPTANCE GATES OPEN)

- Developer-reported local Backend validation: focused recovery/payload/transfer/AgentContainer suite **46/46 PASS**; full Backend suite **2,291 tests, 10 skipped, zero failures/errors**.
- `python -m compileall agent api tests` and `git diff --check` completed successfully.
- Expected fault-injection `PermissionError: temporarily locked` traces occurred only in tests that ended `ok`.
- Workspace Regression and real Preview smoke/visual confirmation remain to be rerun against this source update. Do not infer overall CU-BD-03B acceptance.
- Computer Use flags remain disabled (`enabled=False`, `execution_enabled=False`). Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — AgentContainer restart regression fixture corrected (LOCAL REVALIDATION PENDING)

- Corrected the lifecycle regression fixture to provide the previously-owned closed payload resources that restart must close before replacing them; the test now asserts both close calls.
- Local revalidation of the corrected focused suite and full Backend suite remains pending. Evidence and exact scope: `docs/history/VALIDATION_LOG.md`.
- Computer Use remains disabled (`enabled=False`, `execution_enabled=False`).

---

## 2026-11-03 — CU-BD-03B cross-process temp recovery source added (VALIDATION PENDING)

- Added stable application-owned temp roots and locked per-process run directories for payload and staged-transfer artifacts. Startup cleanup is limited to known regular files older than TTL and skips active owners, symlinks, unknown entries and unexpired files; AgentContainer refuses to replace prior indexes when cleanup fails.
- Added crash-recovery safety tests. This source update has not yet passed local validation; see `docs/history/VALIDATION_LOG.md` for exact commands. Computer Use remains disabled and CU-BD-03B is not accepted.

---

## 2026-11-03 — Workspace Regression locally revalidated (USER-REPORTED PASS)

- Developer supplied local macOS Backend output for the nine prescribed Workspace Regression modules: **60 passed, 2 subtests passed, zero failures** in 0.42 seconds.
- The Workspace Regression gate is **PASS** for this tested scope. Evidence is developer-reported and was not independently executed by this agent.
- This closes only the Workspace Regression gate; it does not constitute overall CU-BD-03B or Computer Use product acceptance. Computer Use flags remain enabled=False and execution_enabled=False.
- Exact command, evidence provenance and scope limitations: docs/history/VALIDATION_LOG.md.

---

## 2026-11-03 — CU-BD-03B request-terminal cleanup local validation (USER-REPORTED PASS)

- Developer supplied local macOS validation from the Backend checkout: the six-module request-terminal/payload-store/macOS-transfer/container/request-state/worker-reliability suite passed **55/55**; full Backend suite reported **2,281 tests, 10 skipped, zero failures/errors**.
- `python -m compileall agent api tests` completed successfully; `git diff --check` returned no errors.
- Opt-in Preview smoke `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` passed **1/1**. The supplied output requests visual confirmation; the separate project record already documents the developer's visual confirmation of the checkerboard/no error dialog.
- The two logged `PermissionError: temporarily locked` traces were expected fault-injection paths; their corresponding tests ended `ok`.
- Evidence is developer-supplied terminal output, not independently executed by this agent. The full-suite invocation was not included in the supplied excerpt.
- This closes the local Backend regression gate for the landed request-terminal cleanup implementation. It does **not** establish Workspace regression or broader CU-BD-03B/product acceptance. Keep `enabled=False` and `execution_enabled=False`.
- Commit containing implementation: `78bece7e9942a9bd58f22334098dece2548616b1`. Documentation synchronization has been committed directly to `main`; local working-tree state remains unverified. A temporary documentation branch was created contrary to the repository rules and remains pending deletion because the connected GitHub operations do not expose branch deletion.
- Canonical evidence: `docs/history/VALIDATION_LOG.md`; implementation contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-03 — CU-BD-03B request-terminal payload cleanup landed directly on main (LOCAL VALIDATION PENDING)

- Implementation and regression tests are committed directly to `main` at `78bece7e9942a9bd58f22334098dece2548616b1`; no new branch or PR was used for this landing.
- `RequestStateManager` invokes the injected cleanup callback only after durable terminal transitions for opted-in Computer Use requests. AgentContainer binds the callback to source-payload cleanup; callback failures are logged and retried by the existing periodic sweep.
- Source payload bytes are removed at Request terminal. Staged target-application copies remain until the 300-second TTL because `open -a` does not prove asynchronous application consumption has finished. Unlink failures retain in-process records for retry; expired source payload references fail closed.
- Payload indexes and temporary roots are process-local; crash-time orphan discovery across process restarts remains outside this batch. Computer Use flags remain `enabled=False` and `execution_enabled=False`.
- Local validation of this landed revision is pending. The developer's preceding run (before this commit existed on `main`) reported 43 passing tests plus one missing-module import error; `compileall` and `git diff --check` were clean. Those results do not validate this implementation. Rerun the focused suite after pulling this commit, then full Backend discovery and the opt-in Preview smoke.
- Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-03 — CU-BD-03B live Preview dispatch smoke (USER-REPORTED PASS; VISUAL ACCEPTANCE CLOSED)

- Developer-reported macOS smoke command `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` passed **1/1**. Preview reported the staged PNG in its open-document list and staged bytes matched the generated fixture.
- Developer subsequently confirmed that Preview visibly rendered the red-and-blue checkerboard and reported no import/error dialog. This closes the human visual-confirmation sub-gate for that smoke.
- Combined focused automated evidence is 57/57 unit/integration tests plus 1/1 live Preview dispatch smoke. This is not full Backend/Workspace acceptance.
- CU-BD-03B remains **PARTIALLY VALIDATED / NOT ACCEPTED** remaining contract/lifecycle gates. Details: `docs/history/VALIDATION_LOG.md`.
- Computer Use flags remain `enabled=False` and `execution_enabled=False`.

---

## 2026-11-03 — CU-BD-03B lifecycle hardening + live Preview smoke source (SOURCE UPDATED; LOCAL/macOS VALIDATION PENDING)

- Added request-scoped cleanup methods to the trusted payload store and macOS staged-transfer manager. Cleanup for one request does not remove another request's files.
- AgentContainer now exposes TTL cleanup and a shutdown method. Shutdown terminates managed child processes first, then closes the staged-transfer manager and payload store; a subsequent app lifespan recreates the stores and rebinds the adapter.
- FastAPI lifespan now runs a 30-second expiry sweep and closes the AgentContainer resources during shutdown. The configured payload/transfer TTL remains 300 seconds; expiration is swept on the next interval.
- Added lifecycle regression source for request isolation and container cleanup, plus opt-in `tests.test_macos_payload_transfer_real_smoke`. The macOS smoke opens a generated PNG in Preview, checks Preview's document list, and requires a human visual confirmation of rendered content/no error dialog.
- **NOT RUN in this environment:** focused tests, compileall, full Backend suite, `git diff --check`, or live Preview smoke. Do not treat the source test as live macOS evidence. Exact command: `MYAGENT_REAL_PAYLOAD_IMPORT=1 python -m unittest tests.test_macos_payload_transfer_real_smoke -v` from `backend/`.
- Important scope: TTL expiry is automatically swept; explicit `cleanup_request(request_id)` is exposed for request-terminal integration but is not yet wired to every RequestStateManager terminal transition. Computer Use execution flags remain disabled.

---

## 2026-11-03 — CU-BD-03B canonical Action runtime integration (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added `IMPORT_PAYLOAD` to the existing Computer Use Action contract and wired the approved payload handoff through the canonical authenticated proposal/approval/execution path: ActionExecutor → ComputerUseEngine → MacOSComputerAdapter → MacOSPayloadTransfer.
- The approval digest binds the exact payload reference, SHA-256, MIME type and destination application under the existing request/conversation/provider/model identity. The adapter obtains request identity from ProcessManager context and the authenticated cancellation route supports the managed transfer.
- The adapter deliberately reports a successful `open -a` dispatch as unverified/unknown; it does not claim that the target application accepted the content.
- Added integration and cancellation tests. Local tests, compileall, full Backend regression and live macOS application import have NOT RUN for this source update. See the bidirectional data contract and Validation Log.
- Computer Use API execution remains disabled (`enabled=False`); `enabled=False` and `execution_enabled=False` remain unchanged.

---

## 2026-11-03 — CU-BD-03B controlled macOS file/image handoff (SOURCE ADDED; INTEGRATION AND VALIDATION PENDING)

- Added `MacOSPayloadTransfer`, a bounded helper for opening an already-approved request-owned payload in one explicit macOS application. It checks direction, exact destination, MIME, digest and payload length; only a small explicit MIME allowlist is supported. Files are staged with private directory/file permissions and retained until request-scoped cleanup or TTL cleanup because app reads may be asynchronous.
- Added focused unit tests for exact staged bytes, permissions, destination/digest/direction/MIME rejection, request-scoped cleanup, non-macOS rejection and unknown dispatch outcomes. Tests have NOT been run in this environment.
- This is a transfer primitive, not yet wired to canonical Computer Use Action/approval composition; no real macOS import is claimed. `enabled=False` and `execution_enabled=False` remain unchanged.

---

## 2026-11-03 — CU-BD-03A Swift Unicode API correction (LOCAL VALIDATION PASS)

- Replaced the obsolete C-style `CGEventKeyboardSetUnicodeString` call with the Swift instance API `CGEvent.keyboardSetUnicodeString(stringLength:unicodeString:)`; the chunk buffer is immutable.
- Added a focused source-regression test to prevent reintroduction of the obsolete API.
- Developer-reported local validation passed: 52 focused regression tests and all 3 opt-in macOS Unicode smoke tests, including actual insertion of non-Latin, combining-mark and emoji text into TextEdit. `compileall` completed without reported errors and `git diff --check` reported no errors. See `docs/history/VALIDATION_LOG.md`; results were not independently rerun by this agent. Keep Computer Use activation flags disabled.
- Commit: `3e801e50fc142edc9f57636bb25e9f4ff51e8e33`.

---

## 2026-11-02 — Focused post-fix validation (PARTIAL PASS)

- Developer-reported: combined focused command had 51 passing tests and one import error caused by requesting the nonexistent module `tests.test_macos_unicode_input`. The real macOS smoke test is `tests.test_macos_unicode_input_real_smoke` and requires `MYAGENT_REAL_UNICODE_INPUT=1`.
- `tests.test_llama_cpp_adapter`: 6 passed, 1 skipped; capture-limit regression passed.
- `python -m compileall agent api tests`: completed without reported errors.
- Real TextEdit smoke and full Backend suite remain unverified after the latest source fixes. See `docs/history/VALIDATION_LOG.md` for exact commands and scope. Computer Use activation flags remain disabled.

---

## 2026-11-02 — CU-BD-03A SDK compatibility and capture-limit fixes (LOCAL REVALIDATION PENDING)

- Developer-reported tests before fixes: ProcessManager 10/10 and macOS adapter/input automation 41/41 passed; compileall and git diff --check completed cleanly. Full Backend suite had 2,244 tests, one llama.cpp capture-limit classification failure and 9 skipped. Opt-in Unicode smoke had 2 passes and one failure because the Swift helper did not compile against macOS 27.2 SDK.
- Updated Swift API usage for NSAppleScript result/error handling, CoreGraphics Unicode length type and PID-targeted event posting. Updated llama.cpp timeout-boundary handling to drain reader threads and prioritize an observed output overflow over a timeout classification.
- Source commits: `700a3c6107deafd81a3432d13e2192e7b59c5b05`, `2b8abda9e885a52516b728b79af0a3c5532a62ea`.
- Post-fix focused/full tests, real TextEdit smoke and PyInstaller Debug packaging remain pending. No acceptance or readiness flag changed; Computer Use execution remains disabled.

---

## 2026-11-02 — ProcessManager stdin cancellation coverage added (LOCAL VALIDATION PENDING)

- Added a request-scoped ProcessManager regression test whose child signals readiness only after fully consuming stdin; the test then cancels the exact managed child and asserts cancellation classification plus process-registry cleanup.
- Production behavior is unchanged. The test specifically covers the managed stdin path used by CU-BD-03A; it is not evidence of Swift/macOS UI behavior.
- Local focused tests, compileall and full Backend regression are pending. No PASS is claimed.
- Source commits: `2b09ead60f15276f372a42716b7f97436ecad984`, `56b0eba2f5b10efb2ea8aeab7c099c3fa43d2c12`; validation command and scope are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-02 — CU-BD-03A Unicode text egress source update (LOCAL VALIDATION PENDING)

- The existing approved macOS `TYPE_TEXT` path now uses a trusted Swift/CoreGraphics Unicode helper instead of layout-dependent System Events `keystroke`. It resolves the exact approved target process, requires frontmost/live identity, preflights event-posting permission and posts Unicode events to that PID.
- Payload travels as bounded UTF-8 JSON through one request-scoped ProcessManager child stdin; no clipboard, shell, process-argument payload or additional execution authority is used. ProcessManager's optional stdin is bytes-only and capped at 64 KiB.
- Added tests for bounded stdin, Persian/emoji/combining-mark input, malformed surrogate rejection, helper cancellation and unconfirmed helper output. Added opt-in `tests.test_macos_unicode_input_real_smoke` coverage (skipped unless `MYAGENT_REAL_UNICODE_INPUT=1`) for TextEdit insertion plus fail-closed non-frontmost/unknown targets. Local tests, compileall, full Backend regression, PyInstaller Debug packaging and real macOS Debug TextEdit verification are pending; no PASS is claimed for this batch.
- Scope is Unicode text only. Image/file/document/rich-data transfer remains for later CU-BD-03 work. Helper completion is not UI-effect verification. Computer Use activation flags remain disabled. The macOS PyInstaller script now bundles the helper source beside the adapter and checks for it; the system Swift toolchain is still required at runtime and packaging has not yet been validated.
- Details and exact commands: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-02 — llama.cpp capture-limit regression validated (USER-REPORTED BACKEND SUITE PASS)

- Developer reran the full Backend suite after the test-fixture stabilization: `python -m unittest discover -s tests -v` from `backend/`.
- Exact reported result: 2,235 tests in 10.991s; `OK (skipped=6)` — 2,235 passed, 6 skipped, zero failures/errors.
- The capture-limit regression test is covered by the successful full discovery run. No separate focused-module result was supplied.
- Test fix commit: `30dfb0e9997316809f2cb9016b7b6aab46b49b2f`; validation evidence recorded in `docs/history/VALIDATION_LOG.md` at commit `5030d523ed5fb34c026007e00b1fffdba01399e7`.
- Evidence is developer-reported local macOS execution; no CI result is used. This closes the current Backend full-suite regression gate only; it does not imply other product or platform acceptance gates passed.

---

## 2026-11-02 — llama.cpp capture-limit regression fixture (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Stabilized `test_rejects_output_larger_than_capture_limit` by removing the fixture's artificial 10-second child-process delay after oversized stdout emission. The test now exercises overflow detection without depending on that timing window.
- No production adapter behavior changed. The preceding developer-reported full Backend run had 2,235 tests, 1 failure and 6 skipped; the sole failure was this capture-limit assertion receiving a timeout error.
- Source/test commit: `30dfb0e9997316809f2cb9016b7b6aab46b49b2f`; validation-log commit: `91f2d0cfe7206ae7958f6ba31422ac6cb121fd4a`.
- Required local validation: focused llama.cpp adapter tests, then the full Backend suite. Results remain pending.

---

## 2026-11-02 — macOS input automation regression test alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Corrected the mocked click test to satisfy the current target-bound input contract and provide a valid helper PID in stdout.
- Production code and target-process validation remain unchanged.
- Focused and full Backend tests must be rerun locally; no PASS is claimed yet.
- Commits: `7c61b1b0ddf2dcc95be0eb3d55249fd5b1fbb27b`, `e832d86844a5dc375f37efa908037ecf2ee1d547`.

---

## 2026-11-02 — CU-BD-02 typed envelope and payload store (SOURCE UPDATED; FULL REPOSITORY VALIDATION PENDING)

- Added an immutable typed data envelope and request-scoped temporary payload store under the existing Computer Use package; no parallel execution authority or Provider/OS integration was added.
- Enforced opaque references, request ownership, expiry, per-item/aggregate quotas, digest checks, restricted file permissions and basic MIME checks. Isolated Linux unit tests: 10/10 PASS; compileall PASS. These are not full-repository or macOS results.
- Computer Use feature flags remain disabled. Required next: validate from the actual Backend checkout, run Workspace regression and Mac-local tests, then continue CU-BD-03 only after gates are met.

---

## 2026-11-02 — Explicit macOS input target binding (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- \`CLICK\`, \`TYPE_TEXT\` and \`PRESS_KEY\` proposals now require an exact \`target_application\` process name. The macOS helper resolves exactly one matching System Events application process, checks that it is frontmost, sends the event through that process object, and returns the resolved PID.
- Missing, ambiguous, non-frontmost, malformed or unconfirmed target identity fails closed before the Action is reported successful. The approved proposal digest binds the target process name.
- Result status remains \`helper_completed\`: target-process precondition/PID confirmation is not proof that the intended UI effect occurred. No hidden screenshot or OCR verification is added.
- Focused Backend tests, compileall and controlled live TextEdit verification have **NOT RUN** for this source update. Keep \`enabled=False\` and \`execution_enabled=False\` unchanged.

---

## 2026-11-02 — CU-04C live macOS Debug, managed process lifecycle and Workspace regression (USER-REPORTED LOCAL PASS; FULL ACCEPTANCE OPEN)

- Latest developer-reported local validation adds real macOS Debug adapter evidence: Calculator launch/focus/close returned verified process state; READ_SCREEN returned a valid PNG; ProcessManager cancellation and timeout probes cleaned up all child processes; focused regression passed 39/39; Workspace regression passed 53 tests plus 2 subtests.
- Terminal-context Screen Recording and System Events probes succeeded. These results do not prove TCC permission for the Flutter app identity or packaged Release, and permission-denied behavior has not yet been exercised.
- Click/type/key resulting UI effects are not independently verified; the keyboard helper reports helper completion only. Packaged Release and end-to-end OS execution acceptance remain open.
- Evidence is developer-reported local output. Detailed scope and commands/results: `docs/history/VALIDATION_LOG.md`; CU-04C checklist: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.
- API composition remains `enabled=False`; `execution_enabled=False` remains unchanged. Computer Use OS Action execution is not enabled or accepted.

---

## 2026-11-02 — macOS Computer Use managed cancellation + post-action verification (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- macOS application Actions now expose explicit post-action verification: launch checks process existence, focus checks frontmost state, and close checks process absence through System Events. Failed/unavailable verification fails closed.
- Pointer/keyboard Actions report only successful helper completion, not verified UI effect. READ_SCREEN remains a separate proposal/approval; no hidden screenshot or OCR verification is performed.
- Added tests for application verification, mismatch/failure semantics, adapter cancellation reporting, and request-ID propagation from ComputerUseActionExecutor to the exact ProcessManager child process.
- Source commits: 957a71b5b8232647fc6299dae30ad480e853e504, eab6e979d9982a9c2a240471055cd9d39f2920e8, c7cf0cc0972bf0df8e35fd52ce53a65d6f39be5b, 45cee41b8d0a89a57040ce61a770961e6843327b.
- Developer-reported local Backend validation is now 73/73 focused tests PASS across verification, ProcessManager, macOS adapter, execution use case and approval API; `python -m compileall agent api tests` also PASS. Live macOS Debug/TCC validation and Workspace regression remain pending; do not infer runtime acceptance from source tests.
- enabled=False and execution_enabled=False remain unchanged; Chat Computer Use OS Action execution is still disabled.

---

## 2026-11-02 — Chat Computer Use Execute/Status/Cancel UI (USER-REPORTED LOCAL FLUTTER VALIDATION PASS)

- Added authenticated proposal-scoped cancellation from the Chat proposal card through AgentHome and the Desktop service. Cancel is offered only for `executing` proposals, duplicate in-flight submissions are blocked, status refresh remains available, and unknown outcome is not presented as rollback.
- Developer-reported local validation from `desktop`: `flutter test test/native_inference_service_test.dart` **27/27 PASS**; `flutter test test/widgets/conversation_timeline_test.dart` **10/10 PASS**; full `flutter test` **447/447 PASS**.
- This validates the affected Flutter client paths and the full Flutter test suite. It does not validate Backend tests, actual macOS OS-action cancellation, or end-to-end execution acceptance.
- `enabled=False` and `execution_enabled=False` remain unchanged; Computer Use OS Action execution is still disabled.
- Implementation commits: `b4598aa164d5808ee5779fd2eb217a0276dcff2c`, `2092235c10bea64e2e6ec14f8a4b501b2a7ef25d`, `e9dc70e875d85b0648588ca2fa5e78a09a63aa2d`, `833d0a8698217a3d7126572c5a894851b85147d7`, `4fb858def63abbfa815f9240048a1051293b3ebb`, `04461127e2cee4d60cd28c9186a89aeec9370905`.

---

## 2026-11-02 — Chat Computer Use Execute/Status/Cancel UI (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added an authenticated Desktop client call for the proposal-scoped cancellation endpoint. The request carries only the proposal ID; the Backend remains authoritative for proposal identity, admission and cancellability.
- Wired cancellation from the Chat proposal card through AgentHome to the service layer. Cancel is shown only while the persisted execution state is `executing`; duplicate cancellation submissions are blocked while the request is in flight.
- Cancellation responses preserve `outcome=unknown`; the UI explicitly warns that confirmed helper termination does not prove an OS side effect was rolled back. Status refresh remains available during/after cancellation.
- Added service and widget regression tests for authenticated cancellation and unknown-outcome presentation.
- Implementation commits: `b4598aa164d5808ee5779fd2eb217a0276dcff2c`, `2092235c10bea64e2e6ec14f8a4b501b2a7ef25d`, `e9dc70e875d85b0648588ca2fa5e78a09a63aa2d`, `833d0a8698217a3d7126572c5a894851b85147d7`, `4fb858def63abbfa815f9240048a1051293b3ebb`, `04461127e2cee4d60cd28c9186a89aeec9370905`.
- Local Flutter tests have NOT been run for these changes; no PASS is claimed. Backend execution remains hard-disabled (`enabled=False`); this UI work does not activate OS actions.

---

## 2026-11-02 — Batch 3 bounded observation rendering hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Desktop now rejects screen-observation payloads whose Base64 representation exceeds a UI-side bound, whose decoded PNG exceeds 8 MiB, or whose bytes do not carry the PNG signature. This check occurs before handing bytes to Flutter's image decoder.
- Added widget regressions for malformed PNG data and oversized encoded observations.
- Implementation commits: `0aadb2e11f5055bfd08a6e9888a21e363ed22c39`, `02aea293df23446b6508ce5ea2e2a052fe2e82ee`.
- Local Flutter tests, formatting and analyzer have NOT been rerun for this follow-up. Do not treat this source update as validated.
- Execution remains disabled (`enabled=False`); no Release work is part of this step.

---
## 2026-11-02 — Packaged macOS Release inspection (USER-REPORTED; ACCEPTANCE OPEN)

- Local inspection found the Release app at `desktop/build/macos/Build/Products/Release/desktop.app`, with Bundle ID `com.example.desktop`, universal outer executable, bundled arm64 Backend, and Ad-hoc signatures without Team ID. Local codesign verification passed, but Developer ID signing/notarization is not established.
- The built app reports App Sandbox and `get-task-allow=true`; the source Release entitlement file does not declare get-task-allow, so the discrepancy needs Xcode build-setting/signing investigation. Four checked privacy usage-description keys (camera, microphone, Apple Events, screen capture) are absent; feature-specific requirements and packaged TCC behavior remain unverified.
- Source review confirms Release launches the bundled Backend as a child process; Debug uses the external source-checkout Backend. The configured bundle ID/product metadata remain generic placeholders.
- This is inspection evidence only. No implementation or readiness flag changed. Packaged Release acceptance remains OPEN / NOT ACCEPTED; preserve `execution_enabled=False` and `enabled=False`. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-02 — Whisper fallback candidate local validation update (USER-REPORTED PASS; ACCEPTANCE PENDING)

- The macOS 27.2 candidate build completed on the developer's Apple M4 for pinned llama.cpp and whisper.cpp sources; all three candidate binaries were arm64. Candidate preflight passed metadata/SHA-256, architecture/linkage and CLI startup checks.
- A real Whisper `ggml-tiny.bin` transcription of the pinned JFK sample succeeded. Runtime output identified Apple M4 Metal; reported total time was 587.47 ms.
- The optional `ggml-tiny-encoder.mlmodelc` Core ML encoder failed to load, but transcription continued through the configured ggml fallback. This is evidence for fallback transcription and the tested Metal path, **not Core ML acceleration**.
- Evidence is developer-reported local terminal output. Candidate is not accepted: llama.cpp model-backed generation, app staging, final signing/notarization and product readiness remain unvalidated. No readiness flags were promoted.
- Detailed validation evidence and scope: `docs/history/VALIDATION_LOG.md`. Implementation/profile details: `docs/00_PROJECT_CONTEXT.md`, `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md`, and `desktop/macos/InferenceEngines/README.md`.

## 2026-11-02 — Whisper Core ML fallback candidate correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Implementation commit on `main`: `6d0436c197ecf22c2e77eb51241c310e584a607f`.

- The macOS Whisper candidate profile retains Core ML and Metal while enabling `WHISPER_COREML_ALLOW_FALLBACK=ON`, so a missing separately supplied `.mlmodelc` encoder does not block the ggml Metal/CPU path.
- Candidate metadata records exact llama.cpp/whisper.cpp profiles; preflight and app staging reject missing or mismatched profile metadata.
- This is a source/build-profile correction only. It does not package a Core ML encoder or prove Core ML acceleration, Metal execution, model-backed transcription, signing, or readiness. All readiness flags remain false.
- Implementation details and local validation gate: `docs/00_PROJECT_CONTEXT.md`, `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md`, and `desktop/macos/InferenceEngines/README.md`.
- All implementation changes are committed directly to `main`; the project does not use feature branches or pull requests.

## 2026-11-01 — Batch 2 Cancellation UI Integration (FOCUSED LOCAL TESTS PASS; FULL ACCEPTANCE PENDING)

- Desktop now tracks the active request ID for Local Ollama/GGUF generation as well as Task API-backed provider requests. The Cancel control is disabled until the Local user turn is persisted and the request ID is available; a progress state prevents duplicate cancellation submissions.
- Local generation sends its opaque `request_id` even when Computer Use is disabled. Backend registers the request in the existing RequestStateManager, transitions it through queued/running/completed/failed/cancelled, and reuses the existing `POST /api/v1/task/{request_id}/cancel` endpoint.
- Added a request-scoped Local inference coroutine registry. Task cancellation signals the matching active handler. GGUF cancellation kills and awaits the exact `llama.cpp` child; Ollama cancellation closes the in-flight HTTP request and does not claim rollback of daemon-side computation.
- Late Local inference responses/errors are ignored in Desktop after Backend-confirmed cancellation. Cancellation is not reported as successful unless the same request ID is confirmed in cancelled state.
- Developer-reported focused local validation: Backend **41/41 PASS** plus `python -m compileall agent api tests`; Flutter **63/63 PASS** across the three cancellation-related targets. This evidence does not establish full-suite or device-level acceptance.
- Analyzer follow-up source cleanup now updates async BuildContext guards, removes dead inference UI code, migrates deprecated opacity/state APIs, and uses a null-aware map entry. These changes have NOT yet been rerun through analyzer or tests; the prior 34-finding analyzer output is not the current post-cleanup result.
- Canonical lifecycle/evidence: `docs/desktop/LOCAL_INFERENCE_CANCELLATION.md` and `docs/history/VALIDATION_LOG.md`. Current source tip: `7d228c63d0fffbc9c1f42058434282cc5b93017c`. Two mocked GGUF child cleanup regression tests have since been added; they are not yet run. Full suites, macOS Debug/Release, real Ollama/GGUF cancellation and Workspace regression remain pending. Computer Use proposal approval remains review-only and OS Action execution remains disabled.

## 2026-11-01 — CU-04D READ_SCREEN cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- macOS screen capture now runs through the shared request-scoped ProcessManager, and the authenticated active-execution cancellation route includes READ_SCREEN. Cancellation propagates as a cancelled ComputerUseResult while temporary screenshot cleanup remains guaranteed.
- Observer, adapter and API tests added; local validation pending. No real macOS Screen Recording/E2E validation is claimed; Execute API remains disabled.

## 2026-11-01 — CU-04C local validation result

- Developer-reported local validation after pulling `99ae6eb9`: 103/103 focused Backend tests passed across 11 modules (3.267s); `python -m compileall agent api tests` completed without reported errors.
- This is focused regression evidence only. Full Backend, Flutter, real macOS OS Action, READ_SCREEN observer cancellation and packaged product acceptance remain outstanding. OS execution remains disabled.

## 2026-11-01 — CU-04C authenticated active-process cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a bearer-authenticated API route to request termination of an already executing proposal's tracked macOS helper process. Request/conversation ownership, opt-in and durable execution admission are rechecked.
- Supported actions are limited to managed app launch/focus and pointer/keyboard helper processes. READ_SCREEN cancellation is not yet supported.
- Confirmed process termination is not proof that an OS side effect was not already applied; outcome remains unknown until worker persistence. ProcessManager does not retain stale cancellation markers for requests with no tracked child.
- New API/ProcessManager tests are pending local validation. Execute API remains disabled; OS Action execution remains disabled.

## 2026-11-01 — CU-04C request-scoped macOS process cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Parent request identity now follows canonical Computer Use Action dispatch into the ProcessManager context; context is reset in `finally`.
- MacOSComputerAdapter can terminate tracked helper processes through the injected ProcessManager, including pointer/keyboard AppleScript and application helper commands; RUN_PROCESS already uses the same manager via TerminalProcessBoundary.
- This is not yet end-to-end active cancellation: the post-admission cancellation API path and READ_SCREEN observer cancellation remain open. Uncertain outcomes remain non-replayable; API execution stays disabled.
- Local validation is pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-01 — CU-04C admission and recovery validation update

- Added deterministic coverage for RequestStateManager cancellation/admission ordering, failure to persist the durable admission fence, and restart recovery without replay.
- Latest developer-reported local run: 84/84 focused Computer Use Backend tests PASS across nine modules; `python -m compileall agent api tests` completed without reported errors.
- Validation evidence and explicit exclusions are recorded in `docs/history/VALIDATION_LOG.md`.
- Remaining execution-runtime gates include adapter-level active-operation cancellation, post-action verification, Flutter integration and real macOS acceptance.
- Execute API remains hard-disabled (`enabled=False`); OS Action execution has not been activated.

## 2026-11-01 — Deferred TaskRunner request identity fencing (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Fixed deferred semantic admission to reuse the original persisted request rather than attempting a duplicate RequestStateManager.create() with the same ID.
- Generic requests now enter the persisted `queued` state before background NLU starts. This aligns API acknowledgement with stored lifecycle state and allows cancellation during semantic admission; `created` requests are not cancellable, matching the lifecycle contract.
- Deferred continuation verifies request ID, provider, original prompt and computer_use_enabled against persisted state. After NLU it rechecks the same request is still queued; cancellation prevents execution submission and project initialization.
- Queued requests may terminate as intelligence_proposed, planning_review_required, clarify or rejected after semantic admission. Added regression tests for request reuse, identity mismatch and cancellation during NLU.
- Local Backend tests and compile checks have NOT yet been run; no PASS is claimed.

## 2026-11-01 — Batch C composition and policy alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- AgentContainer now injects the existing ProcessManager and WorkspaceManager into MacOSComputerAdapter, so its optional RUN_PROCESS implementation is backed by the Workspace-rooted TerminalProcessBoundary rather than an unconfigured adapter.
- The Chat Computer Use policy allowlist now contains only the six currently permitted non-destructive actions. CLOSE_APPLICATION remains destructive and RUN_PROCESS remains policy-disabled; adapter implementation/capability alone does not grant authority.
- Added focused composition/policy tests covering dependency identity and fail-closed policy decisions. Tests and compileall have NOT been run locally. API execution remains `enabled=False`.

## 2026-11-01 — Batch B implementation update (LOCAL VALIDATION PENDING)

- Local Ollama/GGUF Computer Use request IDs are now registered in RequestStateManager only after exact conversation ownership is verified. Registration is idempotent and refuses identity collisions or cancelled/non-created requests.
- Request creation is serialized with Computer Use admission; initial Local requests can be cancelled.
- Backend Execute response now includes `execution_enabled=false` to match Flutter's strict response contract.
- Added focused Backend regression tests. No local test/compile/Flutter validation has been run for this update.
- OS Action execution remains disabled: API composition still uses `enabled=False`.
- Detailed contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; validation status: `docs/history/VALIDATION_LOG.md`.

## 2026-11-01 — Computer Use repository audit and current execution boundary

- Full source/documentation inventory: `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md`.
- Workspace/IDE Computer Use from Phase 11/17 is an existing implementation; do not rebuild its macOS discovery, observation, guarded input, process-boundary or workflow primitives.
- Chat Computer Use has Local Ollama/GGUF proposal intake, durable approval, authenticated proposal APIs, one-time approval claim/recovery, a typed single-Action execution use case, AgentContainer composition, and authenticated Execute/Status routes.
- Execute/Status routes exist but API composition constructs the execution use case with `enabled=False`; OS Action execution remains disabled. Route/use-case presence is not activation.
- Batch B source now registers Local Ollama/GGUF request identity in RequestStateManager and aligns the Execute response DTO with Flutter; local validation is pending. Remaining gates include Provider/WebView proposal extraction, execution UI, AgentContainer capability/dependency parity, adapter-level cancellation and post-action verification.
- This was a static audit; no local tests or OS acceptance were run. Historical validation results remain attributed to their original reports.
- Older dated entries retained below are historical snapshots as of their own dates; they are not the current Computer Use status where they conflict with this 2026-11-01 update.
- Current contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; roadmap: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.

**Historical 2026-10-31 implementation snapshot (superseded):** At that point the typed use case had not yet been wired and no Execute endpoint existed. Current 2026-11-01 status is recorded in the audit above: AgentContainer composition and authenticated Execute/Status routes now exist, but API composition remains disabled with enabled=False. Local Chat RequestState identity and remaining runtime acceptance gates remain open.
- Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; roadmap: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`; validation: `docs/history/VALIDATION_LOG.md`.

## 2026-10-31 — CU-04B authentication validated; CU-04C execution runtime design started

- CU-04B source is implemented and local Debug validation is **USER-REPORTED PASS**: Backend focused suites 54/54 + 14/14, Flutter auth test 2/2, Python compileall, macOS Debug build, unauthenticated auth-check 401 and Flutter-authenticated readiness 200. `flutter analyze` still reports 35 issues; packaged Release credential flow is not validated. Full evidence: `docs/history/VALIDATION_LOG.md`.
- Debug Backend launch must retain both `MYAGENT_APP_BUNDLE_PATH` (Debug app bundle discovery) and `MYAGENT_LOCAL_CLIENT_TOKEN` (256-bit local caller credential). They serve different purposes.
- CU-04C is now **DESIGN ONLY**. Repository review found the approval claim/finish/recovery state machine and the ComputerUseEngine/ActionExecutor boundaries, but no connected execution use case or execute endpoint. OS Action execution remains disabled.
- Canonical CU-04C design: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; roadmap: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.
- Hard constraints: one approved proposal authorizes exactly one Action; reconstruct execution input server-side; claim before side effects; route through ActionExecutor → ComputerUseEngine → trusted adapter; never replay an unknown outcome; do not reuse multi-step workflow orchestration; preserve single-process store constraint until storage is made cross-process safe.

## 2026-10-31 — CU-04B local Desktop authentication (SOURCE IMPLEMENTED; USER-REPORTED DEBUG VALIDATION PASS)

- Backend focused suites: 54/54 + 14/14 PASS; Flutter auth test: 2/2 PASS; `python -m compileall agent api`: success; macOS Debug build and manual unauthenticated 401 / authenticated 200 checks reported successful.
- `flutter analyze` reports 35 issues. Evidence is developer-reported, not independently executed here. Packaged Release credential flow and full execution lifecycle are not validated.
- Debug Backend environment requires both `MYAGENT_APP_BUNDLE_PATH` and `MYAGENT_LOCAL_CLIENT_TOKEN`; the former identifies the app bundle and the latter authenticates the local Desktop caller.
- No OS execution endpoint exists or is enabled. The JSON approval store remains single-process; see ADR-070 and the detailed validation log.


## 2026-10-31 — CU-04A local validation accepted (USER-REPORTED)

- Developer ran the focused Backend approval/store/API/macOS/lifespan suite: **52/52 PASS**.
- Related Computer Use/Action contract and orchestration suite: **14/14 PASS**.
- `python -m compileall agent api`: completed without reported errors.
- Total: **66 focused Backend tests PASS** plus compileall. Evidence is developer-reported and recorded in `docs/history/VALIDATION_LOG.md`; it is not a full Backend suite or real OS-interaction acceptance.
- CU-04A state-only approval claim and restart recovery are locally validated. No execute endpoint exists; OS Action execution remains disabled pending caller/session authorization, trusted runtime integration, observation/verification, cancellation handling and macOS acceptance.

## 2026-10-31 — CU-04A single-use approval claim state machine (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The approval store now supports a digest- and identity-bound one-time claim from `approved` to `executing`, terminal result recording with an internal claim token, and startup recovery of interrupted claims to `unknown` without replay.
- Expiry now applies to both pending and approved proposals. The JSON store remains single-process only; multi-worker/multi-process deployment is unsupported.
- Added execution-claim tests and startup-lifespan recovery coverage. No execute endpoint or OS interaction was added. Local caller/session authentication, trusted runtime integration, observation/verification and local macOS acceptance remain open. OS Action execution remains disabled.
- Required local validation is recorded in `docs/history/VALIDATION_LOG.md`; all new tests and compile checks are LOCAL VALIDATION PENDING.

## 2026-10-31 — CU-03 cancellation-bound unconsumed approval invalidation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Unconsumed proposals (`pending_approval` and `approved`) belonging to a cancelled Chat request are now transitioned to `cancelled` in the durable approval store. The transition is request-scoped and idempotent; rejected, expired and unrelated proposals are preserved.
- Task cancellation, cancelled-task status polling and startup reconciliation invoke the invalidation path. Proposal admission also rejects late submissions for a Task-backed request already marked cancelled. A post-persistence recheck closes the cancellation/admission race. This slice covers Task API-backed Chat; Local Ollama/GGUF generation cancellation remains a separate open integration. The approval decision API independently refuses late approval when the owning request is already cancelled.
- Store/API regression tests were added but have not been run locally. See `docs/history/VALIDATION_LOG.md`; do not treat this source update as validated. Provider/WebView proposal extraction, full local caller/session authorization, execution-time approval consumption and broader execution reconciliation remain open. OS Action execution remains disabled.

## 2026-10-31 — CU-03 local validation update (USER-REPORTED)

- After pulling the proposal response-status correction, the focused Backend approval/store/macOS suite passed **37/37**; the related Computer Use/Action regression suite passed **14/14** in the preceding local run; `python -m compileall agent api` completed without reported errors.
- Desktop `conversation_timeline_test.dart` passed **5/5**. The command targeting `test/services/native_inference_service_test.dart` could not load because that file does not exist; equivalent test coverage must be inventoried before deciding whether a new test is needed.
- Earlier supplied Flutter evidence remains: full suite **432/432 PASS** and analyzer **61 issues** (2 warnings, remaining info diagnostics); those broader checks were not rerun in this update.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`. CU-03 is not fully accepted: Provider/WebView extraction, stronger caller/session authorization, cancellation/reconciliation, execution-time approval consumption and manual macOS checks remain open. OS Action execution remains disabled.

## 2026-10-31 — CU-03 proposal admission response correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- The proposal-create endpoint now emits HTTP 201 only when a proposal is persisted. Fail-closed non-admission outcomes such as `computer_use_disabled` return HTTP 200, matching the existing API regression contract and avoiding a false resource-created status.
- Developer-reported pre-fix Backend evidence: the focused approval/store/macOS suite had 36/37 tests pass; the disabled-mode status assertion failed (201 received, 200 expected). The related 14-test Computer Use/Action regression suite passed and `compileall` completed.
- Source fix and documentation are committed on `main`; the focused Backend suite must be rerun locally. No post-fix PASS is claimed. OS Action execution remains disabled.

## 2026-10-31 — CU-03 proposal validation hardening (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Proposal admission now passes through strict `ActionProtocol.normalize_many_strict` and a side-effect-free `ComputerUseEngine.validate_proposal_request` boundary.
- The macOS adapter validates the exact parameter keys and value bounds for click coordinates, text input, key allowlist, application names and read-screen requests before a proposal can be stored. The existing execution path is unchanged; proposal-only validation is a separate adapter hook.
- Destructive classification is trusted by the Backend (`close_application` is classified destructive and remains denied by the current policy); it is no longer accepted from model output. No arbitrary process/shell proposal is accepted by the current policy.
- Added macOS proposal-validation regression tests. Backend/Flutter tests, formatters, analyzers and manual macOS validation remain NOT RUN. No PASS is claimed.

## 2026-10-31 — CU-03 Chat proposal review path (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Local Ollama/GGUF Chat now asks the selected model for a single structured Computer Use proposal when the per-turn toggle is enabled. Plain-text responses remain ordinary Chat responses; malformed JSON/proposals fail closed.
- Local Chat persists the user turn with its request identity so the Backend can bind a proposal to the exact conversation/request. Flutter loads durable proposals when a conversation is reopened and renders independent Approve/Reject controls per Action.
- Backend canonicalizes proposals through `ActionProtocol.normalize_many_strict`, checks the configured Computer Use policy and adapter capability without side effects, and persists the exact action digest. Decision requests include conversation identity and digest.
- **Approval remains review-only:** the UI explicitly states that no OS action will run. There is no execution API, no automatic execution after approval, and no approved-action consumer. Provider-backed/WebView proposal extraction is not yet connected. Parameter-specific adapter validation and stronger local-client/session authentication remain open.
- Added Backend API/store tests and Flutter timeline tests. Backend/Flutter formatting, analyzers, tests and macOS manual validation were NOT RUN here. No PASS is claimed.

## 2026-10-31 — CU-03 approval lifecycle backend foundation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Implementation details: `docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md` and `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`.
- Added a durable, atomic JSON-backed per-Action approval store with versioned SHA-256 binding over request/conversation/provider/model/action/parameters/timeout/destructive flag.
- Added proposal create/list and explicit approve/reject API routes. Proposal creation is tied to a request already present in the specified conversation, requires `computer_use_enabled=true`, and validates the action against the configured Computer Use policy and adapter capability before persisting it.
- Added idempotent proposal creation by request-scoped idempotency key, idempotent same-decision retries, conflicting-decision rejection, digest mismatch rejection, expiry, and persistence across Backend restart.
- Exposed side-effect-free `ComputerUseEngine.validate_request()` and reused it from execution so proposal admission and execution share policy/capability validation.
- **Safety boundary:** CU-03 approval records a decision only. No execute endpoint was added; approved records do not trigger OS interaction. Provider-output proposal extraction, parameter-specific adapter validation, Flutter proposal cards/decision UI, execution-time approval consumption, and full identity/authentication hardening remain outstanding before CU-03 can be accepted or OS Action execution enabled.
- Added focused approval-store unit tests. Tests were not run in this environment; developer must run the local commands recorded below. No PASS is claimed.

## 2026-10-31 — CU-02 GGUF Chat E2E (USER-REPORTED PASS)

- Selected model: `dolphin3-ollama.gguf` from the managed model store.
- Developer ran the macOS Debug app with the local Backend and reported the following Chat-path requests: conversation creation/message persistence returned HTTP 200; `POST /api/v1/native-inference/gguf/generate` returned HTTP 200; the assistant message append returned HTTP 200.
- Developer then queried `GET /api/v1/native-inference/status`; returned `runtime.verified_for_generation=true` and `runtime.ready_for_generation=true`.
- Developer confirmed the exact response `CU02_GGUF_E2E_OK` appeared in the Chat UI and remained present after reopening the conversation.
- **Result:** real model-backed GGUF Chat generation, UI display, and conversation persistence are USER-REPORTED PASS. This is manual end-to-end evidence supplied in the project conversation; it was not independently executed in this documentation environment.
- **Boundary:** this result covers text generation and Chat persistence only. No proposal parsing, approval lifecycle, OS Action execution, or Workspace execution was exercised or enabled. Keep OS Action execution disabled.
- Local checkout at time of evidence: branch `main`, HEAD `7511273886c8bc4f280c134288f0bc635dc1b253`, tracking `origin/main`. Working tree also contained modified request-state test fixtures and untracked `backend/data/conversations/` and `backend/data/providers.json`; these runtime/test data files were left untouched and excluded from documentation changes.

## 2026-10-31 — CU-02 Local adapter audit and regression coverage

- Source audit confirmed there is no GGUF model-identity mismatch: the adapter exposes the GGUF basename, the API envelope uses `Path(model_path).name`, and Flutter validates against the selected path basename. No runtime source correction was necessary.
- Added Backend API regressions for Ollama/GGUF untrusted response envelopes, correlation identity, strict flag validation, required/bounded IDs, disabled-mode metadata rejection, GGUF basename identity, and the verified-runtime fail-closed gate.
- Developer-reported prior validation remains: 23 focused Flutter NativeInferenceService tests, 430 full Flutter tests, 27 Backend native-inference tests, and 12 request identity/persistence tests passed. Analyzer reported 34 warning/info findings and no errors in the supplied output.
- The 27-test Backend result predates the newly added CU-02 cases. Re-run `python -m unittest tests.test_native_inference_api -v` from `backend/` to validate the new tests. Real GGUF/Ollama model-backed E2E remains NOT RUN; CU-02 does not enable proposals, approval, or OS execution.
- Documentation and regression-test commit: `3eadf3b3cc8a596e020dfd5f8fc2dab45aebdbb3`.

## 2026-10-31 — CU-01 Flutter validation update (USER-REPORTED)

- Focused AgentHome widget test: PASS (8 tests).
- Full Flutter test suite: PASS (430 tests).
- Flutter analyzer: 34 warning/info issues; no errors shown.
- Results were supplied by the developer from the local Mac environment; not independently executed here.
- The Flutter test gate for the AgentHome constructor repair is now green. Full Computer Use runtime/approval/device validation remains outstanding/out of CU-01 scope.
- Inspect local git status for any change caused by Flutter's automatic analysis_options.yaml upgrade message.

## 2026-10-31 — Repair AgentHome Computer Use widget-test constructor calls (SOURCE FIXED; VALIDATION PENDING)

- Updated all four `AgentHome` constructions in `desktop/test/screens/agent_home_provider_selector_test.dart` to supply the newly required `computerUseEnabled: false` and `onComputerUseChanged: (_) {}` arguments.
- The test fixtures explicitly keep Computer Use disabled; no production UI, Composer behavior, Workspace Computer Use runtime, policy, adapter, or execution path was changed.
- Source commit: `2857d4fa0ac0aa16de4a72313adb55b2a8dff581`.
- Dart formatting, the focused widget test, `flutter analyze`, and the full Flutter suite have NOT been run after this fix. No validation PASS is claimed.

## 2026-10-31 — Computer Use Chat architecture baseline recorded

- Recorded user decisions: Local execution, Selected provider/model only, Every Action requires separate explicit approval.
- Canonical contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; architecture decision ADR-069.
- CU-00 documentation baseline is recorded; repository inventory remains partial, implementation has not started, and local validation has not run.
- Next: complete source/test inventory and implement CU-01 Chat request/Composer wiring. No autonomous or batch execution before per-action approval is enforced.
- Documentation commit: see the current `main` history for the contract/ADR/roadmap synchronization commits.

---

## 2026-10-31 — Restore growable Chat history state (SOURCE UPDATED; VALIDATION PENDING)

- Corrected the Chat history loader to copy the fixed-length list returned by `TaskService.getConversations()` into an explicitly growable list before storing it in page state.
- The previous assignment could throw during the global-list `removeWhere` after the DELETE API succeeded. That exception occurred before the dialog-local list was updated, making the deleted chat appear to remain until the dialog was reopened.
- Source commit: `191ad57ea516b1d687f520d664fe9575cdbf2a5d`.
- Local formatting, focused tests, analyzer, and manual macOS deletion-flow verification remain pending. No PASS is claimed.

## 2026-10-31 — Fix chat deletion list mutation (SOURCE UPDATED; VALIDATION PENDING)

- Fixed the runtime exception reported after deleting a chat: `getConversations()` intentionally returns a fixed-length list, and the UI had assigned it directly to mutable state before calling `removeWhere`.
- The home screen now copies loaded conversations into a growable list before storing them. This allows the successful deletion path to update both the page state and the open Chat history dialog.
- Fix commit: `9f2147cdbade70c975b4dce311878712b79748dd`.
- Local Dart formatting, chat deletion flow, focused tests, analyzer, and desktop visual QA remain pending. No PASS is claimed.

## 2026-10-31 — Delete conversations from Chat history (SOURCE UPDATED; VALIDATION PENDING)

- Added a per-conversation delete control to the home screen's Chat history dialog, with an explicit permanent-deletion confirmation and immediate removal from the visible list after the backend confirms success.
- The active conversation cannot be deleted while its response is running. Deleting an idle active conversation clears its transcript and starts a fresh chat.
- Reused the existing backend `DELETE /api/v1/conversations/{conversation_id}` endpoint and durable ConversationStore deletion; no backend contract or storage migration was needed.
- Added TaskService tests for successful DELETE requests, empty IDs, and API rejection.
- Desktop source commit: `b7509e33e44842f608a77d3d1e7dcdc7a1bb7873`; service commit: `15208791aeeb599c97114055e443640fa6829762`; test commit: `871c4a8ac59ad9cf9dd65f7b542638d47e8a3194`.
- Local Dart formatting, TaskService tests, focused chat widget tests, analyzer, and desktop visual QA remain pending. No PASS is claimed.

## 2026-10-31 — Chat scrollbar gutter (SOURCE UPDATED; VALIDATION PENDING)

- Adjusted the conversation timeline so its scrollable viewport reaches the panel's inner edge while message content reserves 26 px on the right for the scrollbar. Right-aligned user messages no longer occupy the scrollbar gutter.
- Added a focused widget regression test for the gutter and message boundary.
- Source commit: `d4a1c34f3baf28b10a8564abf2084724756fa054`; test commit: `3270b7d75915bb350ef1d38476c9528d74e04472`.
- Local Dart formatting, focused Flutter test, analyzer, and visual QA remain pending; no PASS is claimed.

## 2026-10-31 — Dots-only assistant response loading (SOURCE UPDATED; VALIDATION PENDING)

- Refined the inline waiting state to show only three animated blue-accent dots at the assistant response position. Removed the bubble/card, surface fill, border, glow, padding, and circular progress ring.
- The dots appear for both populated and empty transcripts; task polling, cancellation, and backend lifecycle remain unchanged.
- Source commit: `36c774b8e0c221c0397c561ae1807288574fe509`; regression test commit: `9cebe99487d9a72e6ae7569351349ef0e1ff1808`.
- Local Dart formatting, focused Flutter test, analyzer, and visual QA are pending; no PASS is claimed.

## 2026-10-31 — Remove sender labels from conversation bubbles (SOURCE UPDATED; VALIDATION PENDING)

- User and assistant chat bubbles no longer display the `You` / `MyAgent` sender captions. Existing alignment, bubble styling, message content, persistence, and provider/backend behavior are unchanged.
- Added a focused regression test for absent captions and visible message bodies.
- Source commit: `9c128394dc9184d7f20ccdb3c5ff0259d54b8d9c`; test commit: `e872ef973bee4482991a2aed099ef38af7d7aca2`.
- Local Dart formatting, focused Flutter test, analyzer, and visual QA remain pending; no PASS is claimed.

## 2026-10-31 — Composer bounds widget test local PASS (DEVELOPER-REPORTED)

- Developer ran the focused test from `desktop/`: `flutter test test/screens/agent_home_provider_selector_test.dart`.
- Reported output: `+4: All tests passed!` (4 tests, no failures).
- The source fix is in commit `df49598e7f8fec960621548f9e11c843b51dcb58`. This evidence is developer-reported, not independently reproduced here, and does not imply full Flutter/analyzer/macOS/visual acceptance.

## 2026-10-31 — Repair composer bounds widget test API (SOURCE FIXED; LOCAL VALIDATION PENDING)

- Corrected the focused provider-selector test's composer-position assertion: replaced unsupported `WidgetTester.getBottom()` with `WidgetTester.getRect(...).bottom`, preserving the original threshold.
- Test-only change; application runtime and layout are unchanged.
- Test source commit: `df49598e7f8fec960621548f9e11c843b51dcb58`; changelog commit: `ac0f07d5d8a2f9fa290447e61eda0ffdfd0b48b6`; validation-log commit: `fdcbeb93f4e6c3cb9a1ef2eb0a982ac501c5353c`.
- Local focused Flutter test remains pending. No PASS is claimed until the developer runs it locally.

## 2026-10-31 — Animate welcome state into fixed-composer chat (SOURCE UPDATED; VALIDATION PENDING)

- The first valid message submission transitions the home screen from the centered Orb/greeting/composer to an expanded conversation pane. The welcome content fades and moves upward.
- The conversation transcript fills the main viewport and scrolls independently; the black composer remains anchored at the bottom. Opening saved conversations uses the expanded layout, and New Chat restores the welcome state.
- Provider routing, backend task handling, and conversation persistence are unchanged.
- Source commits: `f453a4b62ee7a4d63943d0186bc54fd9a674f6a8`, `b92368cae943274abcfb55aa7101bbd20f3c7987`, `3653aab3ba079ffdbe68e8b4722836543275b737`, `ab4e33114b16dbbf9ad8513dd2608b79b483d2e5`, `7c3d0884e74adbefc4add0d476f82f6f11153aab`, `bcc2ad4b576e48736922561d52a36dd94d7044d0`; widget test commit: `540e27278575d242d5eb8ac3d468dc66afe39d83`.
- Local Dart/Flutter validation and desktop visual QA remain pending; no PASS is claimed.

## 2026-10-31 — Return model selector beside Computer Use (SOURCE UPDATED; VALIDATION PENDING)

- Moved the borderless selector beside the Computer Use toggle rather than the Voice control group. Voice and Send remain at the right edge; the left control cluster wraps on narrow widths.
- Reduced trigger padding to exactly 4 logical pixels on all sides and the text/chevron gap to 4 px. Sidebar accent fill and selected text/icon colors remain.
- Focused widget assertions cover the 4 px padding and 8 px gap after Computer Use.
- Source commit `d7e6cdc06d020851c941a4cdebcfebc300e5e242`; test commit `ef0c76245f6606816bf7ab448035ce02b83ff481`.
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and visual QA remain pending.

## 2026-10-31 — Repair chat composer syntax and keep model selector flush to Voice (SOURCE REPAIRED; VALIDATION PENDING)

- Developer-reported focused Flutter test could not compile due to malformed braces/parentheses and a stray `;,` in the composer layout.
- Rebuilt the affected composer widget subtree with balanced layout structure. The model selector trigger has no border and is placed 8 logical pixels to the left of the Voice icon; selected fill/accent and provider callback remain intact.
- The focused widget test asserts the trigger has no border and the selector-to-Voice gap is exactly 8 logical pixels.
- Repair commit: `5b978b515e77592c8e85d2c92ab7411cd756f855`.
- NOT RUN after repair: `dart format`, focused/full Flutter tests, `flutter analyze`, macOS build, and visual QA. No validation PASS is claimed.

## 2026-10-31 — Borderless model selector aligned with trailing icon controls (SOURCE UPDATED; VALIDATION PENDING)

- Removed the outline from the model-selector trigger while retaining its sidebar-tinted fill and accent text/icon.
- Moved the selector from the left toggle cluster to the trailing control group, directly before the Voice icon with an 8 px gap in wide and compact layouts. The flexible spacer now sits before the selector rather than between the selector and right-side icons.
- Provider IDs, selection callback, popup menu styling, and routing are unchanged. Regression assertions check the trigger has no border and selector-to-Voice spacing is 8 px.
- Commits: source `eca9427d78d45ad2bc3e68368220d5ef0a859c25`, compact alignment `13f9d0621328d97f0fd5611a060ce61954cdae50`, regression test `7214372d4d8502f749f602e39d8e02c1cffd7396`.
- Local Dart formatting, focused/full Flutter tests, analyzer, macOS build, and manual visual verification remain pending.

## 2026-10-31 — Match chat model selector to sidebar active colors (SOURCE UPDATED; VALIDATION PENDING)

- The selected model label, selected menu item, chevron, and popup outline now use the shared sidebar accent token MyAgentTokens.primaryBright (#3DB1EA); the previous neon turquoise was removed.
- The trigger background and outline match the sidebar selected-button treatment: MyAgentTokens.primary at 22% opacity and MyAgentTokens.primaryBright at 80% opacity.
- Widget regression assertions cover label/icon color, fill, and border. Provider IDs and routing remain unchanged.
- Source commit: 0aa3c798360a58082cfe5af76d19c54474547585; test commits: d744eb872fa59994df0a96c5cf9bb4d633d53556, ceb282f3e6705c6a62e3239430df0e2b3d5e93fe.
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and visual verification remain pending.

## 2026-10-31 — Chat model selector compact neon styling (SOURCE UPDATED; VALIDATION PENDING)

- Moved the dropdown chevron beside the selected model name, styled the selected label neon turquoise (#39F5E9), and changed the menu to a rounded portrait popup card (190–220 px wide, 240–360 px high).
- Provider IDs, selection callback, and routing remain unchanged. Widget regression assertions cover color and menu geometry/shape.
- Source commits: main selector `8e52202d661de3f3b07788ed464332ffe3f733b2`, portrait sizing `5074cbda77c59d038ea65cee227012f1af2ceedc`; test commits `32f008f4e5b03bfd29a07c832da7c5f7201674ae`, `032700c768e4ec99b8fb05e3a4944283176f7018`.
- Dart format, focused/full Flutter tests, analyzer, macOS build, and desktop visual verification remain pending.

## 2026-10-31 — Strip hyphenated provider suffixes from chat model labels (SOURCE UPDATED; VALIDATION PENDING)

- Developer-reported focused widget test exposed that the display-name normalizer did not remove hyphenated provider metadata such as `-ollama` and `-ollama-library`.
- Updated `_providerModelLabel` to repeatedly remove known provider/library prefixes, suffixes (including hyphenated Ollama/Hugging Face/Model Library forms), and model artifact extensions. Provider IDs and routing values remain unchanged.
- Existing regression assertions cover `dolphin3-ollama → dolphin3` and `Ollama Library · llama-3.2-ollama-library → llama-3.2`.
- Source commit: `d70929713ea62b5c454d7658ccb33cbddbca167e`. Developer-reported analyzer had no errors; focused widget test failed before this fix. Re-run formatter, analyzer, focused/full tests, macOS build and visual check before acceptance.


## 2026-10-31 — Repair malformed chat screen Dart source (SOURCE RESTORED; VALIDATION PENDING)

- Developer-reported `flutter analyze` errors showed that a prior automated edit had duplicated/truncated portions of `desktop/lib/main.dart`, causing parser errors and duplicate class declarations; the macOS compiler failure was a consequence of that malformed source.
- Restored the complete chat screen file from the last structurally clean source revision, then reapplied the model-metadata normalization and equal 6 px glass-frame inset change without altering provider IDs or chat routing.
- Remote source integrity checks confirm one declaration each for `AgentHome`, `_providerModelLabel`, `_ComposerToggle`, and `ActiveTaskProgressView`, and confirm the stray truncated fragment is absent. This is a structural source check only, not a Dart compile.
- Repair commit: `d194e74b2108f6179de6a6d7f9b7d8d67345bafb`. Re-run `dart format`, `flutter analyze`, focused widget tests, and `flutter run -d macos` locally before marking validation complete.

---

## 2026-10-31 — Normalize all chat model labels and equalize glass-frame inset (SOURCE UPDATED; VALIDATION PENDING)

- Chat model labels now remove provider/library metadata from prefixes and suffixes, including Ollama suffixes such as `dolphin3-ollama`, plus common artifact-format labels and file extensions. Provider IDs remain untouched for routing.
- Removed the black composer’s extra horizontal margin so the visible glass-frame spacing is uniform at 6 px on the left, right, and bottom.
- Added widget regression cases for Ollama-prefixed/suffixed names and metadata-free display.
- Source and test updates are on `main`; local Dart formatting, focused/full Flutter tests, analyzer, macOS build, and desktop visual verification remain pending.

---

## 2026-10-31 — Fix Hugging Face large GGUF package size rejection (SOURCE UPDATED; VALIDATION PENDING)

- Raised the per-file GGUF download limit from 8 GiB to 64 GiB, matching the existing aggregate package limit and resolving the `INVALID_PACKAGE_SIZE` failure for valid large artifacts.
- Kept the 64 GiB package aggregate cap, reviewed-size equality, SHA-256 verification, resumable download integrity, GGUF parsing, and safe publication checks.
- Added size-boundary regression coverage. Local Python tests and live download/resume verification are pending.
- Source commits: downloader `8360774f0d69da05bfec84a6883352d267a0b906`; regression test `a238283013254bca7b4f6cc4a43baf08afe1a92c`.

---

## 2026-10-31 — Center Discovery loading state (SOURCE UPDATED; VALIDATION PENDING)

- Discovery Models now shows a centered page-level progress indicator while catalog search or device-match recommendations are in flight. The no-results message is shown only after loading completes with an empty filtered result set.
- Reused the existing request lifecycle flags for initial catalog load, search, pagination, and recommendations; removed the pagination-only loading flag.
- Source commits: `87bbba4cf272988243bbd98aafc2edab27b99a1c`, `29622474b380c45b40a529becc6e700f33342e30`.
- Local Dart/Flutter validation and running-app visual verification are pending.

## 2026-10-30 — Discovery specialty neon pill styling (SOURCE UPDATED; VALIDATION PENDING)

- Discovery model specialty labels were changed to compact dark neon pills matching the user-provided references, using a dark tinted fill, rounded outline, colored text, and restrained glow.
- Specialty colors are mapped to the twelve user-approved palette values; the twelve specialty groups have distinct accents, with Vision & text / Image understanding treated as one visual specialty group.
- Regression tests were updated. No local Dart/Flutter validation or desktop visual verification has been run for this change.
- Source of truth: `main`. Main synchronization commit: `321d6033dbb14036d8a8f905572b4175d12969ee`. Overall Native Inference / Phase 25.7 acceptance is unchanged.

## 2026-10-30 — Isolate malformed Hugging Face download journals (SOURCE UPDATED; VALIDATION PENDING)

- Fixed package-task recovery so an invalid persisted journal (for example, a legacy `size_bytes=0` entry) is skipped without aborting recovery or preventing a new package download. Invalid files remain intact for diagnosis; strict size/hash validation is preserved.
- Added regression coverage proving a valid journal is still recovered when another journal is malformed.
- Source commits: backend `6ca94ae2f9b7a7d3824c5cd6e2e94ffd2702f531`; test `f10feb047282779c8e57fe8c8013493bd476d7ac`.
- Local focused/full backend validation and live model-download verification remain pending; see `docs/history/VALIDATION_LOG.md`.
---

## 2026-10-30 — Discovery unified model filters (SOURCE UPDATED; VALIDATION PENDING)

- Replaced the standalone Recommend for this device toolbar button with a unified filter menu beside Search: Device match, Popular, Most downloaded, and model specialty categories, plus All models.
- Device match reuses the existing device-aware recommendation service. Popular sorts by Likes; Most downloaded sorts by Downloads; specialty filtering uses the shared task-label resolver and applies to currently loaded results.
- Added regression tests for specialty filtering and deterministic sorting. Local Dart formatting, focused/full Flutter tests, analyzer, and macOS visual verification remain pending.
- Source commits: helper `ab17380772d1f10b8c6f581eb9144edb2ff40d7c`; UI `8537b0785c06debc3b604bc6d0c12e6a617d6982`; tests `22c6b1d58383946976bd6aab3a207dfaf75d3064`.

---

## 2026-10-30 — Discovery task chips compacted and brightened (SOURCE UPDATED; VALIDATION PENDING)

- Reduced task-chip padding to 4×2 logical pixels and removed dark gradient colors. The jelly surface now uses two bright accent-to-white stops; task text is vivid and hue-matched.
- Updated unknown-task fallback and regression tests. Task classification/provider metadata remain unchanged.
- Source commits: presentation model `d860ffd19f88aa0d6a175a92dd1cdd27908ff7c9`; card UI `c94fbebafcd88a26e64ed0c860ef37a0a925204f`; tests `15845fa2b51d9ab57027cc411bbd68011ad61fea`.
- Local formatting, focused/full Flutter tests, analyzer, and macOS visual verification remain pending. See Desktop screen documentation and Validation Log.
---

## 2026-10-30 — Full backend unittest discovery (DEVELOPER-REPORTED PASS)

- Developer ran the full backend unittest discovery suite from `backend/`.
- Result: **2,110 tests passed; 6 skipped; 0 failures** (`Ran 2110 tests in 10.223s`, `OK (skipped=6)`).
- The output was supplied by the developer and was not independently executed in this environment. Skipped tests are not counted as passes.
- This confirms the complete discovered backend unittest suite for the tested local checkout; it does not establish Flutter/Desktop validation, macOS build success, live provider behavior beyond test coverage, or end-to-end model download/generation acceptance.
- Detailed evidence: `docs/history/VALIDATION_BACKEND_FULL_2026-10-30.md`.

---

## 2026-10-30 — Ollama README section-boundary parser fix (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected `_OllamaModelImage` so a new top-level `h1`/`h2` section ends README capture before the next heading text is collected. Nested `h3` headings remain within the README section.
- Developer reports 35/35 `tests.test_model_catalog` tests passing; `python -m compileall -q agent/inference tests` and `git diff --check HEAD~5..HEAD` completed without errors.
- Backend source commit: `57bf5a4ea760a3b6ddf3ed4798bc3564689ab918`.
- Evidence is developer-reported and not independently reproduced here. Focused backend validation is complete; broader backend/desktop and live UI acceptance remain distinct.

---


- Corrected `_OllamaModelImage` so a new top-level `h1`/`h2` section ends README capture before the next heading text is collected. Nested `h3` headings remain within the README section.
- Existing regression test `test_ollama_model_metadata_parser_reads_readme_and_split_size_text` covers the reported `Sizes` contamination and split size extraction.
- Backend source commit: `57bf5a4ea760a3b6ddf3ed4798bc3564689ab918`.
- Local backend tests, compileall and diff checks have not been run in this environment. Developer-local validation is required; status remains SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Discovery card task, popularity and publisher trust (SOURCE UPDATED; VALIDATION PENDING)

- Discovery cards replace the provider/library label above the description with a model-purpose label derived from Hugging Face task metadata or available Ollama model metadata; insufficient evidence is shown as Task unspecified.
- Download and Like counts are sourced from the Hugging Face API or the public Ollama model page. Missing counts are shown as unavailable.
- A gold verified icon is driven by explicit curated publisher/model-family allowlists; it is not represented as provider cryptographic verification.
- Backend, Flutter, regression-test source, Local AI protocol, Desktop documentation, changelog and validation log have been updated. Local test/format/analyzer/build and live UI verification remain pending.
- Implementation commits are listed in docs/history/CHANGELOG.md; latest source update in this slice: 67c6f1538f8c87980edb554fe02264128260f678.
- Validation log records this slice as PENDING; latest validation-log update: ff7a22496812db98f217e8a868a0cf99cc2137cc.

---

## 2026-10-30 — Fix Hugging Face catalog query parameter encoding (SOURCE UPDATED; VALIDATION PENDING)

- Developer-provided curl evidence isolated the Discovery failure: the basic Hugging Face models endpoint returned HTTP 200, while the catalog request returned HTTP 400 because `expand` was sent as one comma-separated string and the Hub rejected it at `expand[0]`.
- Backend now sends each `expand` property as a separate repeated query value. The regression test now asserts the list form.
- Source commits: backend `77d21f3b972ed379a7e44be388488ae397e36a18`; regression test `fa712dd5277bc03860d496683e0cb3524567c2e2`.
- Tests, compileall, diff checks, live API retest, and UI verification have NOT been run here. Status: SOURCE UPDATED / VALIDATION PENDING.

## 2026-10-30 — Correct Discovery provider metadata extraction (SOURCE UPDATED; VALIDATION PENDING)

- Hugging Face Discovery explicitly requests revision/card metadata, resolves missing revisions, reads README descriptions at the pinned revision, and displays the smallest GGUF file size rather than the sum of alternative quantizations. The pinned tree API is the size fallback.
- Ollama Discovery now queries the official public `ollama.com/search` page and extracts README prose plus default-tag size from model pages. The parser joins text split across HTML nodes.
- Flutter cards show provider-specific size labels and use recommendation artifact size as a fallback when present.
- Runtime propagation is separate from Git source updates: Debug requires restarting the separately launched source backend; Release requires rebuilding/reinstalling the app containing `Contents/Resources/backend/myagent-backend`.
- Regression tests were added/updated but have NOT been executed. No live provider or desktop UI verification has been completed. Status: SOURCE UPDATED / VALIDATION PENDING.
- Key source commits: backend `3323d34b7721a8395cc3c2e95774d7f02fd849ad` (pinned tree metadata and recommendation revision), Flutter `a306deb6e241a8a7bc2a85e7f685f3c1d5ab3030`, tests `1c9c616bf0378466412fecff3695d7c6fcbfa3d9`.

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

- Backend image metadata contract: `docs/backend/MODEL_CATALOG_IMAGE_METADATA.md`.

## 2026-10-30 — Keep Discovery pagination controls fixed and icon-only (SOURCE UPDATED; VALIDATION PENDING)

- Reserved a stable results viewport sized for the eight-card page at the active responsive column count. The centered page-navigation loader occupies that viewport, keeping the pagination controls at the same vertical position rather than moving directly below the loader.
- Previous/Next controls are always rendered in Discovery mode, including when there are no results, and use chevron icons only. Their enabled state follows the current page and next-page availability; the page number remains visible.
- Source code commit on `main`: `6d59b83289e02efeefc12ba5a272ad3e5c6edd0b`.
- Local Dart formatting, Flutter tests/analyzer, and desktop visual verification have not been run. Status: SOURCE UPDATED / VALIDATION PENDING.

---

## 2026-10-30 — Discovery pagination loading feedback (SOURCE UPDATED; VALIDATION PENDING)

- Catalog page navigation displays a centered loader in the results area; the Search button always keeps its magnifying-glass icon and never displays a spinner. Detail and download progress indicators remain independent.
- Source commit on `main`: `28e5e6ac109c3f5304cffc75adc19b77b525ad0a`. Local Flutter validation and desktop visual verification remain pending.

---

## 2026-10-30 — Discovery catalog pagination correction (SOURCE UPDATED; VALIDATION PENDING)

- Fixed Hugging Face discovery to use the upstream Link/rel="next" cursor instead of the ineffective offset-only request. Flutter keeps cursor history per visited page and resets it on a new search/provider switch.
- Fixed Ollama discovery to request the upstream 1-based page and combine results across the 20-model upstream boundary when filling an 8-card UI page.
- Added backend and Flutter regression test source; updated Local AI Setup protocol, Desktop documentation, changelog, and validation log.
- Source commit on `main`: `d1c62e62b8eb2a06d3c1172ef43f1cce4b8fe939`.
- Local test/format/analyzer/build and live upstream validation are NOT RUN. Status remains SOURCE UPDATED / VALIDATION PENDING, not accepted.

---

## 2026-10-30 — Discovery recommendations filter (SOURCE UPDATED; VALIDATION PENDING)

- Removed the separate recommendations list from Discovery Models. The Recommend icon toggles a recommendation-only filter in the shared model grid; search input/button refresh the currently active view, and recommendations are fetched only when requested.
- Source commit: `a8d58074ae1abef519099a3cc2e10804c342bd96`. Local Dart formatting, Flutter analyzer/tests, and visual verification remain pending.

---

## 2026-10-30 — Discovery toolbar button sizing correction (SOURCE UPDATED; VALIDATION PENDING)

- Reduced the two icon-only Discovery toolbar actions to 44×44; the search field remains 52 px high and 25% of the available toolbar width. Search/recommend callbacks and tooltips are unchanged.
- Source commit: `f1f6c0dc5438f66ccec4cab429369ac04b259e21`. Local Dart formatting, Flutter analyzer/tests, and visual verification remain pending.

---

## 2026-10-30 — Discovery library filter visual refinement (SOURCE UPDATED; VALIDATION PENDING)

- Replaced the Discovery Models dropdown with a compact filter icon and the active source label. Clicking the icon opens a small vertically stacked popup card with Hugging Face and Ollama Library; the current source is marked.
- Provider switching continues to clear stale results/details, reset pagination, and trigger a search for a valid existing query.
- Source commit: `bed11c27ebcefd85ad3635011cec8ba667c93e32`. Local Dart formatting, Flutter analyzer/tests, and visual verification remain pending. Native Inference acceptance remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Backend Python validation (DEVELOPER-REPORTED PASS; ACCEPTANCE PARTIAL)

- Targeted Hugging Face downloader/recovery suites: 6 tests passed.
- `python -m compileall -q api agent/inference tests`: passed with no reported compile errors.
- Full backend unittest discovery: 2083 passed, 6 skipped.
- Results are developer-supplied local evidence, not independently reproduced. Live Hugging Face transfer and actual desktop model loading/generation remain unverified. Native Inference / Phase 25.7 remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Post-format Flutter validation (DEVELOPER-REPORTED PASS; ACCEPTANCE PARTIAL)

- `dart format lib test`: 81 files checked; 78 formatted. Follow-up `dart format --output=none --set-exit-if-changed lib test`: 81 checked; 0 changed.
- `flutter analyze`: 63 info-level diagnostics, no errors or warnings. Analyzer is not info-free; findings are style/lint infos.
- `flutter test`: 407 tests passed (`00:09 +407: All tests passed!`).
- `flutter build macos --debug`: succeeded; artifact reported at `build/macos/Build/Products/Debug/desktop.app`.
- Evidence is developer-supplied and not independently reproduced here. This does not prove live model acquisition/recovery or real in-app generation. Native Inference / Phase 25.7 remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Developer validation update (FLUTTER ANALYZE / TEST PASS; FULL ACCEPTANCE PENDING)

- Developer-reported `flutter analyze` completed with **14 info-level diagnostics and no errors or warnings**. Remaining findings: one null-aware collection style suggestion, four unnecessary string-escape infos in WebView JavaScript strings, and nine string-concatenation style infos in semantic-extraction tests.
- Developer-reported `flutter test` completed successfully: **407 tests passed** (`00:08 +407: All tests passed!`).
- This is developer-supplied local evidence for the checked-out revision; it has not been independently reproduced here. Formatting check and macOS Debug build are not evidenced by this report.
- Overall Native Inference / Phase 25.7 remains **PARTIAL / NOT ACCEPTED** until remaining lifecycle/integration acceptance requirements and target macOS build/runtime evidence are satisfied.

---

## 2026-10-30 — Flutter analyzer follow-up cleanup (VALIDATION PENDING)

- Developer retest after the build-boundary fix reports no analyzer errors; 31 info/warning diagnostics remain in the pre-cleanup snapshot.
- Removed the unused catalog helper, migrated deprecated DropdownButtonFormField initial values and MethodChannel test mock registration, and cleaned interpolation/null/style findings in touched files.
- Commits: `1a06bc308d435eb4a79ef5b7e4765f02e8ce85a2`, `19be81338f5016973b2b6c96c576c4546f37ea5c`, `10091411e8604785267ddb1cc376e7fd88c44358`, `6d9f38979da5c9deb6bf61e971bed240f7b9f163`.
- Latest edits still require local format/analyzer/test execution; macOS build remains unverified. Native Inference remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Restore Native Inference screen build boundary (VALIDATION PENDING)

- Developer-provided analyzer output exposed a truncated `build()` expression that caused cascading parser errors and made package handlers/painter appear in the wrong scope.
- Restored `runtimeReady` and `acquisitionEnabled` arguments and the missing widget/build closures before the package lifecycle methods.
- Source commit: `d36a2087e1425491976b00b27dc3b8a0bb8c8d54`.
- The 70-issue analyzer report predates this fix. Post-fix formatting, analyzer, Flutter tests, and macOS build remain unverified. Native Inference remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Flutter Hugging Face package task source repair (VALIDATION PENDING)

- Restored package task service methods and the screen lifecycle handlers to their owning Dart classes; repaired a truncated duplicate handler and hardened polling failure behavior.
- Commits: `9abc1d2b8c7312aeadca79d16c1ab052e883dab0`, `965798a208ed69dff8fa678636462b08813e6fde`.
- No local Dart/Flutter validation has been run. Native Inference remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-30 — Hugging Face package download UI and inventory (SOURCE UPDATED; VALIDATION PENDING)

- Added package-task APIs to the Flutter service and wired model details to download every eligible GGUF artifact at the pinned immutable revision with one explicit card action.
- Added aggregated progress ring, Stop, and Download/Resume behavior. Backend download bytes resume from retained `.myagent.partial` files; task IDs/status are still process-local and are not restored automatically after restart.
- Added safe package completion marker and inventory exposure only after all package artifacts pass size and SHA-256 verification. Inventory entries remain not Ready and cannot be loaded or used for generation.
- Hardened symlink handling, mandatory sizes, aggregate package cap, and corrupt partial handling.
- Commits: `ff029e123fe80a8a81ea3f226dc18a036b00aed5`, `fbeabe3dad5920ca1a6db70d49f5143f71c73b27`, `68e1f4ea8bf33c07fb21087c60399fa620b3f4b4`, `4b1ba0116b9243e0102abf41f61e2553e4629e0d`.
- Not complete: persistent task recovery; GGUF inspection/preparation and Ready registration; regression tests and all local validation. No test/build success is claimed. Native Inference remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Hugging Face discovery selection UX correction (SOURCE UPDATED; VALIDATION PENDING)

- Clarified Hugging Face card action as `View GGUF files`, scoped its loading indicator to the selected repository, and guarded against stale async detail responses replacing a newer selection.
- Changed file selection controls to the explicit `Select file` action. The existing verified-download sequence (pinned source review, SHA-256, consent, and managed storage) is retained.
- Commits: `5e3836dbb2c66fa46f186daf959619d92abf4d39`, `c96d03f1895f78ef54fbda45b04ff9541b1bf60a`. No local Flutter validation or real model download has been performed. Native Inference remains OPEN / NOT ACCEPTED.

---

## 2026-10-29 — Flutter analyzer correction for discovery action (SOURCE UPDATED; VALIDATION PENDING)

- Fixed the unsupported `tooltip` named argument on `TextButton.icon` in the Hugging Face discovery action and simplified redundant underscore parameters in the image error builder.
- Commit: `4fdde4a90ca333d49ef941cd6c1c5b480d5939c9`.
- Developer-reported analyzer output also included info-level lints in other files; these were not included in this focused source correction. Local re-run of `flutter analyze`, tests, and macOS build remains pending. Overall Native Inference acceptance remains OPEN / NOT ACCEPTED.

---

## 2026-10-29 — Hardware & Model Tuning destination (SOURCE UPDATED; VALIDATION PENDING)

- Replaced fifth navigation destination with Hardware & Model Tuning per user clarification; local prompt is now grouped under Downloaded Models.
- Added runtime parameters `threads`, `gpu_layers`, `context_size` across Flutter service and FastAPI GGUF generation, with backend validation and regression tests. UI controls cover approximate CPU thread budget, GPU offload layers, context, and fast/balanced/reasoning token profiles.
- Settings are currently session-only; Ollama configuration and accelerator installation are not included. No local tests, analyzer, formatting, or macOS build were run for this change. Status remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Local AI Setup reference-driven navigation/layout pass (SOURCE UPDATED; VALIDATION PENDING)

- Rebuilt the screen shell around a five-dot left navigation rail and separate System & Inference Engines, Model Storage, Discovery Models, Downloaded Models, and local prompt views, based on the four user-provided screenshots.
- Moved provider pills to the Discovery heading and converted bundled engine inventory to responsive cards. Existing provider APIs, storage/import actions, model pagination and local prompt logic were retained.
- The reference artwork is not yet bundled; model cards still rely on provider metadata images or a generic fallback. No local formatting, tests, analyzer, macOS build or screenshot comparison has been run. Status: PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Local AI Setup visual redesign pass (SOURCE UPDATED; VALIDATION PENDING)

- Updated the Local AI Setup screen styling toward the supplied teal/green gradient and rounded mint-card references; system/storage status rows and bundled engine cards now use higher-contrast dark text and matching surfaces.
- Model cards use HTTPS image metadata when supplied and a neutral fallback otherwise. The exact reference artwork and left-rail parity are not complete yet.
- No local Flutter validation or screenshot comparison was run by the assistant. The UI contract remains PARTIAL / NOT ACCEPTED pending local commands and visual review.

---

## 2026-10-29 — Local AI Setup contract implementation continued (SOURCE UPDATED; VALIDATION PENDING)

- On `main`, the Local AI Setup page now has exactly three top-level sections: `System & Inference Engines`, `Model Storage`, and `Models`.
- Added responsive model cards and pagination capped at 20 per page for managed GGUF models, installed Ollama models, catalog search results, and advisory recommendations. Missing compatibility evidence stays Unknown/neutral; recommendations are not treated as a compatibility guarantee.
- Added provider-switch-triggered catalog search and a managed storage location editor using the backend validation API. The UI/service contract requires that existing files are not moved.
- Added service tests for storage-path update request/response and rejection of relative paths.
- Not validated locally by the assistant: Dart formatting, Flutter tests/analyzer, backend tests, `git diff --check`, and macOS Debug build. Remaining contract items include complete card-level download action flow, metadata-backed OS/architecture/resource/backend compatibility, and full lifecycle/security acceptance. Contract remains PARTIAL / NOT ACCEPTED.

---

## 2026-10-29 — Real GGUF API generation and runtime readiness confirmed (API PASS; DESKTOP UI PENDING)

- Developer ran a real POST to `/api/v1/native-inference/gguf/generate` using `dolphin3-ollama.gguf`; it returned `status=completed`, `model_loaded=true`, and the clean response `MYAGENT_NATIVE_OK`.
- Immediately afterward, GET `/api/v1/native-inference/status` on the same running backend returned `runtime.verified_for_generation=true` and `runtime.ready_for_generation=true`; bundled runtime signature and artifact digest verification are also true.
- This resolves the earlier status discrepancy: readiness is set after successful non-empty generation and is visible to the status endpoint in the same backend process.
- Still pending: real prompt generation from the Flutter Debug Desktop UI. Phase 25.7 remains OPEN / NOT ACCEPTED until the in-app path is verified.

---

## 2026-10-29 — GGUF adapter tests and real API output cleanup verified (API PASS; DESKTOP STATUS PENDING)

- Developer-local validation on the pulled revision: `python -m unittest tests.test_gguf_inference -v` passed 7/7; `python -m compileall -q api agent/inference tests` and `git diff --check` completed without reported errors.
- A real request to `POST /api/v1/native-inference/gguf/generate` returned HTTP 200 with `status=completed`, `model_loaded=true`, `generation_enabled=true`, and the clean response `MYAGENT_NATIVE_OK`.
- This verifies real GGUF generation through the backend API and confirms the stdout cleanup. It does not yet verify the status endpoint's `ready_for_generation` state or the Flutter Desktop UI end-to-end.
- Phase 25.7 remains OPEN / NOT ACCEPTED pending status endpoint and in-app generation evidence.

---

## 2026-10-29 — Parse clean text from llama-cli stdout (SOURCE UPDATED; REVALIDATION PENDING)

- Developer-local validation after the prior compatibility fix: `tests.test_gguf_inference` passed 5/5; `compileall` and `git diff --check` reported no errors.
- A real POST to `/api/v1/native-inference/gguf/generate` returned HTTP 200, `status=completed`, `generation_enabled=true`, and generated `MYAGENT_NATIVE_OK`. The response field also included the CLI banner, echoed prompt, timing statistics, and exit text.
- Added a bounded stdout parser that extracts the text after the echoed prompt and before the CLI timing block; added regression tests for the captured CLI shape and plain output.
- Source commits: `db381b6154b9da612ffe96a5b25d9db6828358a7`, follow-up regex correction `d5b280fe9a8ea1b917e30e6bf4e9a9a0c8e5dbb9`. Test commits: `0f1b90ad4011880716f62db48ba88e68f7b6d580`, fixture correction `32ac8a965c83d5678b97ececd40258afc1483d3a`.
- New parser/tests have not yet been run locally. Phase 25.7 remains OPEN / NOT ACCEPTED until revalidation and the app/UI path are verified.

---

## 2026-10-29 — Remove unsupported llama-cli flag after direct runtime smoke test (SOURCE UPDATED; API E2E PENDING)

- Developer ran the bundled Debug `llama-cli` directly against `~/.myagent/models/dolphin3-ollama.gguf` with `--model`, `--prompt`, `--n-predict 16`, `--no-display-prompt`, `--simple-io`, and stdin redirected from `/dev/null`. It exited 0 and emitted `MYAGENT_NATIVE_OK`; this proves the binary can load this model and generate text using that invocation.
- The same smoke test confirmed `--no-conversation` is unsupported by bundled build `b11669-620d2225c`. Removed that argument from `GGUFInferenceService`; kept `stdin=asyncio.subprocess.DEVNULL` to avoid waiting for terminal input. Updated regression test to assert the unsupported argument is absent.
- Commits on main: source `17e39fa9510b5598848c07f6b23c14aca5f4f1b0`; test `0d0f9e8df6b66dda1608be9fed8bafe0e9ce3125`.
- Local focused tests and the real API/UI generation path have not yet been rerun after this fix. Direct CLI success is not equivalent to in-app generation acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-29 — Prevent GGUF CLI from blocking on interactive stdin (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Developer-local real-model attempt timed out after 300 seconds with no HTTP response. Process sampling showed the bundled llama-cli main thread blocked in interactive input (read_input / std::getline / getchar) instead of returning generation output.
- Updated backend/agent/inference/gguf_inference.py to pass --no-conversation and stdin=asyncio.subprocess.DEVNULL, so the CLI cannot wait for terminal input. Added regression assertions in backend/tests/test_gguf_inference.py for both launch requirements.
- Source commit: 737a3da28a31d2ee00cdc29d7aa89b3bbe555662; test commit: a01a23d15aa6576b5a0527ea66ba597fe7c31d70.
- Validation is PENDING: the assistant environment does not have the developer's macOS checkout, venv, bundled executable or local model. Run the focused unit test and then retry the real-model API request locally. A successful mock test is not real inference evidence.
- Phase 25.7 remains OPEN / NOT ACCEPTED until a real model returns non-empty output through the app's bundled runtime and generation status is verified.

---
## 2026-10-29 — Fix local GGUF import temporary suffix (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Root cause identified from the source and observed `422 INVALID_GGUF_FILE`: the importer wrote its temporary file with suffix `.partial`, while `GGUFMetadataParser.parse()` requires a `.gguf` suffix. The same blob passed the parser when inspected directly under its original blob path.
- Changed the temporary suffix to `.partial.gguf`; final destination naming, bounded streaming, metadata validation, atomic no-overwrite publication, and source-file preservation are unchanged.
- Added a regression assertion to `backend/tests/test_native_inference_storage_api.py` verifying that the parser receives a temporary path whose final suffix is `.gguf`.
- Validation has **not** been run by the assistant because the repository checkout and runtime are not available in this execution environment. Required local command: `cd backend && python -m unittest tests.test_native_inference_storage_api -v`, followed by `python -m compileall -q api agent/inference tests` and `git diff --check`. Do not mark PASS until actual output is reviewed.
- Phase 25.7 remains **OPEN / NOT ACCEPTED**. Import success would not by itself prove real in-app generation.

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

## 2026-10-28 — Fix first-generation UI gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Local AI Setup now derives bundled-runtime integrity and generation readiness from the backend status contract instead of hardcoding both as false.
- The first prompt is enabled when the bundled runtime has passed integrity verification; successful non-empty generation remains a separate readiness signal, avoiding the circular gate where the first generation could never be attempted.
- Runtime acquisition visibility follows the backend status payload. Source commit: `d7c3589b2e739ee4f30048770d88ea641fc7f353`.
- Flutter tests/analyzer and target-macOS inference have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Download task retention race fix (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Fixed bounded-history pruning so the task that has just transitioned to a terminal state is protected from immediate eviction. This avoids losing the task ID from status history when the retention limit is reached.
- Added a regression test simulating a newly completed task at the retention boundary.
- Local backend tests, compileall, Flutter tests/analyzer and `git diff --check` have not been run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-28 — Desktop download progress and cancellation UI (VALIDATION PENDING)

- Desktop now consumes backend Hugging Face download task IDs and polls backend progress; the circular progress control places Stop in the center and calls the backend cancellation endpoint. Completed downloads refresh inventory only after digest-verified completion.
- Flutter service tests added for start/status/cancel contract. Local tests and analyzer pending.
- Task lifecycle remains process-local/in-memory; restart recovery and real inference remain open. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Cancellable model-download backend task lifecycle (VALIDATION PENDING)

- Implemented on main: byte-progress callback in the pinned HF downloader; process-local task manager with queued/running/cancelling/cancelled/failed/completed states; GET/list/DELETE lifecycle endpoints; duplicate active-task and bounded concurrency guards; digest-verified no-overwrite publication remains unchanged.
- Added manager and API test sources for progress, completion, cancellation, duplicate task/concurrency limits, task listing/lookup/cancel and not-found handling. Local tests/compile/static checks are pending.
- Limitations: task state is process-local and not persisted; desktop has not yet switched to task polling and Stop UI.
- Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Local GGUF import focused validation results

- Developer-reported validation after the file-picker v12 API fix: backend focused tests 42/42 passed, Python compileall returned without reported errors, Flutter service tests 18/18 passed, and `git diff --check HEAD~1..HEAD` returned no output.
- `flutter analyze` has no errors but still reports 28 warnings/info diagnostics (10 dead-code warnings and 18 infos); clean analysis is not claimed.
- Full Flutter suite, macOS app/UI integration, and real-model inference remain unverified. Phase 25.7 stays OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Local GGUF import validation follow-up

- Developer-reported validation of the initial import implementation: backend focused suite 42/42 and targeted Flutter service tests 18/18 passed; `flutter analyze` found the file-picker API mismatch, and `git diff --check` found trailing whitespace in the protocol contract.
- Correction committed to use `FilePicker.pickFile()` for the resolved `file_picker: ^12.1.2` API and remove the trailing whitespace. Revalidation is pending; do not claim a clean analyzer until rerun.
- Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-28 — Backend مستقل از Flutter در Debug

- Flutter Debug دیگر مسئول اجرای backend نیست. backend باید از سورس و در ترمینال جدا اجرا شود؛ supervisor فقط health معتبر MyAgent را بررسی می‌کند. Release همچنان backend بسته‌بندی‌شده را مدیریت می‌کند.
- AppDelegate در Debug درخواست startBackend را رد می‌کند تا backend دوم ساخته نشود.
- Source commits: `ea9a982c0c3d146755bb0fd1d2ada3af57f9fa12`, `1b78d9c0b769d8539848a335d4cd51419988ff21`, `9265c4fe95fea432196d68014e2c374301e1dba6`, `961a949a90897adb91e293d03059d4b91ab554fe`.
- Flutter tests، build و integration روی مک هنوز اجرا نشده‌اند. Phase 25.7 همچنان OPEN / NOT ACCEPTED.

---

## 2026-10-28 — اصلاح کشف Python در macOS Debug

- علت ریشه‌ای در locator سورس مشخص شد: مسیر backend/.venv/bin/python با شرط فایل عادیِ غیر-symlink بررسی می‌شد؛ در حالی که virtualenvهای Python معمولاً این مسیر را به interpreter پایه symlink می‌کنند. در نتیجه locator حتی با وجود backend و محیط توسعهٔ معتبر، development_backend_not_found می‌داد.
- locator اکنون برای interpreter، symlink را می‌پذیرد اما مقصد resolve‌شده را به فایل عادی و executable محدود می‌کند؛ بررسی backend/main.py همچنان symlink را رد می‌کند. مسیر Debug همچنان فقط backend سورس را اجرا می‌کند و fallback به Release ندارد.
- Commit سورس: 08bd5a0ed2e66edc0866caef432d547abd98742e.
- Validation محلی macOS، build، readiness و inference هنوز اجرا/تأیید نشده‌اند؛ Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-28 — مسیر توسعهٔ واقعی برای macOS Debug

- اجرای Debug به backend سورس checkout و `backend/.venv/bin/python` محدود شد؛ در صورت نبودن این‌ها خطای واضح `development_backend_not_found` نشان داده می‌شود و Debug از executable بسته‌بندی‌شده استفاده نمی‌کند.
- stdout/stderr backend در Debug به ترمینال `flutter run -d macos` متصل می‌شوند تا خطاهای راه‌اندازی همان‌جا دیده شوند. Release همچنان مسیر بسته‌بندی‌شدهٔ مستقل خود را دارد.
- Commit کد: `3f80e9656f5f8f036bf57dcd7d1ad20e9afee140`.
- Validation روی مک هنوز pending است؛ build Debug، readiness، ارسال prompt و inference واقعی هنوز تأیید نشده‌اند. Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---
## 2026-10-28 — ثبت خروجی startup برای عیب‌یابی backend macOS

- خروجی stdout و stderr فرایند backend دیگر دور ریخته نمی‌شود؛ در launchهای Debug و Release به فایل‌های مجزا در `~/Library/Application Support/MyAgent/logs/` نوشته می‌شود.
- فایل‌ها و پوشهٔ log با مجوزهای محدود ساخته/بررسی می‌شوند و symlink یا مسیر دارای نوع نامعتبر پذیرفته نمی‌شود.
- هدف این تغییر آشکار کردن علت واقعی `backend_readiness_timeout` در اجرای بعدی است؛ علت نهایی هنوز از روی لاگ‌های دستگاه تعیین نشده است. Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-28 — اصلاح نقطهٔ ورود backend بسته‌بندی‌شده

- علت مستقیم `backend_readiness_timeout` در بسته‌بندی مشخص شد: PyInstaller فایل `backend/main.py` را به‌عنوان executable entry point اجرا می‌کرد؛ این فایل فقط شیء FastAPI را تعریف می‌کند و سرور Uvicorn را شروع نمی‌کند، بنابراین process می‌تواند با exit code صفر خارج شود.
- `backend/packaged_entrypoint.py` اکنون برنامه را با Uvicorn روی `127.0.0.1:8765` اجرا می‌کند؛ اسکریپت PyInstaller و ورودی‌های build phase در Xcode هم‌راستا شدند.
- این اصلاح هنوز روی macOS ساخته یا اجرا نشده است. Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED باقی می‌ماند تا readiness و inference واقعی تأیید شوند.

---

## 2026-10-28 — بسته‌بندی backend در build macOS

- علت خطای `backend_executable_missing` در سورس مشخص شد: Xcode مرحلهٔ بسته‌بندی backend نداشت، درحالی‌که `AppDelegate` فایل `Contents/Resources/backend/myagent-backend` را لازم دارد.
- مرحلهٔ `Package Python Backend` و اسکریپت `backend/scripts/package_macos_backend.sh` اضافه شد. خروجی PyInstaller به‌صورت onedir در Resources بسته‌بندی می‌شود؛ مرحله پیش از signing اجرا می‌شود و در نبود virtualenv یا PyInstaller، build با پیام روشن متوقف می‌شود.
- نیازمندی بسته‌بندی جدا از نیازمندی‌های runtime در `backend/requirements-macos-packaging.txt` قفل شده است. Xcode build و اجرای مدل روی Mac باید پس از نصب این وابستگی و rebuild اعتبارسنجی شوند.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — نمایش علت واقعی شکست راه‌اندازی backend

- startup دیگر در صورت شکست supervisor بی‌صدا وارد رابط اصلی نمی‌شود. صفحهٔ خطا اکنون کد نتیجه و راهنمای وابسته به علت (backend executable missing، launch failure، readiness timeout، bundle mismatch و موارد دیگر) را نمایش می‌دهد.
- این تغییر تشخیص خطای اتصال را به UI می‌رساند؛ به‌تنهایی علت اجرا نشدن backend روی دستگاه را مشخص یا inference را تأیید نمی‌کند. اجرای build و تست macOS لازم است.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — شناسایی backend متعلق به app bundle فعلی

- پاسخ `/health` مسیر app bundle را گزارش می‌کند؛ supervisor آن را با bundle اجرای فعلی مقایسه می‌کند. backend سالمی که خارج از bundle فعلی اجرا شده باشد، دیگر `already_running` نمی‌گیرد و با `backend_identity_mismatch` مشخص می‌شود. برنامه نیز در این حالت به‌جای ادامه با backend اشتباه، پیام توقف backend متعارض را نمایش می‌دهد.
- آزمون supervisor برای backend منطبق، سرویس نامرتبط و backend بدون هویت bundle گسترش یافت. آزمون‌های Flutter/Python و تست macOS در این محیط اجرا نشده‌اند؛ assertionهای متنی سورس بررسی شده‌اند.
- Status: SOURCE UPDATED; LOCAL TESTS REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — جلوگیری از پذیرش payload ناقص موتور در app bundle (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- مرحلهٔ Xcode دیگر با دیدن صرفِ `llama-cli` payload را کامل فرض نمی‌کند؛ وجود `llama-gguf`، `whisper-cli`، metadata و inventory نیز بررسی می‌شود. payload ناقص با خطای روشن متوقف می‌شود تا app ظاهراً ساخته‌شده اما فاقد اجزای لازم باقی نماند. payload کامل حفظ می‌شود و staging برای app تمیز همچنان از مسیر candidate عبور می‌کند.
- اعتبارسنجی این تغییر فقط با بررسی سورس و assertionهای متنی انجام شده است؛ Xcode build، staging، code signing و inference واقعی روی macOS اجرا نشده‌اند.
- Status: SOURCE UPDATED; LOCAL MAC BUILD/TEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — گسترش کشف candidateهای نام‌گذاری‌شده در Debug macOS (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- الگوی کشف candidate با مسیر واقعی گزارش‌شده، `build/macos-arm64-inference-artifacts-llama-fix/candidate`، هم‌راستا شد؛ Debug اکنون همهٔ پوشه‌های `build/macos-arm64-inference-artifacts-*/candidate` را بررسی می‌کند، از جمله نام‌گذاری‌های `candidate-27` و `llama-fix`.
- انتخاب خودکار همچنان فقط برای دقیقاً یک candidate دارای `candidate-build-metadata.json` مجاز است؛ اگر چند مورد وجود داشته باشد، مسیر باید با `MYAGENT_ENGINE_CANDIDATE_ROOT` صریح تعیین شود. Release همچنان auto-discovery ندارد.
- این اصلاح فقط کشف مسیر build را پوشش می‌دهد؛ staging، امضای app و تولید پاسخ واقعی از داخل MYAGENT هنوز باید روی Mac اعتبارسنجی شوند.
- Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-28 — اصلاح fallback کشف candidate در Debug macOS (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- نقص مسیر build اصلاح شد: اگر پوشهٔ پیش‌فرض candidate وجود داشته باشد اما `candidate-build-metadata.json` نداشته باشد، Debug اکنون candidateهای versioned را نیز بررسی می‌کند.
- فقط یک candidate دارای metadata به‌طور خودکار انتخاب می‌شود؛ حالت چند candidate مبهم و Release همچنان fail-closed باقی می‌مانند.
- Commit: `9b9a1ef3b8020518c171d1c3710d574117bad58c`.
- Xcode build، staging، signing و آزمون واقعی مدل در محیط macOS هنوز اجرا نشده‌اند؛ Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-28 — اصلاح کشف candidate محلی در Debug macOS (SOURCE UPDATED; MAC VALIDATION REQUIRED)

- علت محتمل از مسیرهای build مشخص شد: Xcode به‌طور پیش‌فرض فقط `build/macos-arm64-inference-artifacts/candidate` را بررسی می‌کرد، درحالی‌که خروجی محلی گزارش‌شده در پوشهٔ versioned با الگوی `build/macos-arm64-inference-artifacts-candidate-*/candidate` قرار دارد.
- در buildهای Debug، اگر مسیر پیش‌فرض وجود نداشته باشد، Xcode اکنون فقط وقتی دقیقاً یک candidate دارای `candidate-build-metadata.json` پیدا کند، آن را انتخاب می‌کند. اگر چند candidate باشد، انتخاب خودکار انجام نمی‌شود و باید `MYAGENT_ENGINE_CANDIDATE_ROOT` صریح تنظیم شود.
- Release همچنان auto-discovery ندارد و fail-closed باقی می‌ماند. اعتبارسنجی metadata/hash و مرحلهٔ staging موجود بدون تغییر اجرا می‌شوند؛ readiness یا موفقیت inference فعال/ادعا نشده است.
- Validation: تغییر سورس روی GitHub ثبت شد؛ اجرای Xcode build، staging، امضا و تست مدل روی Mac در این محیط انجام نشده است.
- Status: SOURCE UPDATED; LOCAL MAC VALIDATION REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.
- Commit: `427b763055829545e0bbfa7b66d22f4482559233`.

---

## 2026-10-28 — بهبود تشخیص خطای اتصال Desktop به Backend (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- خطاهای بارگذاری Provider و Conversation اکنون متن exception واقعی را در debug log ثبت می‌کنند، نه فقط نوع exception؛ این کار برای تشخیص خطاهای Socket/HTTP در محیط macOS لازم است.
- خطای HTTP در فهرست Provider Definition اکنون جزئیات امن پاسخ سرور یا status code را گزارش می‌کند.
- تست رگرسیون برای پاسخ HTTP 503 از Provider Definition API اضافه شد.
- این تغییرات ابزار تشخیص خطا را بهبود می‌دهند؛ علت ریشه‌ای خطای اتصال در macOS هنوز با شواهد محلی تأیید نشده است. تست Flutter، اجرای اپ، رفع RUNTIME_NOT_INSTALLED، بسته‌بندی runtime و آزمون واقعی مدل در این محیط اجرا نشده‌اند.
- وضعیت: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED.
- Source commits: `213e6ab94a474ff2a2a574e08725d0a55a80730e`, `6785b02062d1fbb17e9b3c74099a039e16c6116b`, `60015dc7ae1417fa50bb49e849e718ed7d292f48`, `33a63428cc168daa8e9620468ba14b4c083f1a7e`.

---

## 2026-10-28 — اصلاح مسیر staging برای Code Signing macOS (SOURCE UPDATED; LOCAL BUILD REQUIRED)

- خروجی مک نشان داد `whisper.cpp` به‌صورت یک پوشهٔ غیر-bundle داخل `Contents/Frameworks/InferenceEngines/` stage شده و Xcode در Code Signing خطای `bundle format unrecognized` داده است.
- مقصد باینری‌های stageشده به فایل‌های مستقیم `llama-cli`، `llama-gguf` و `whisper-cli` تغییر کرد؛ مسیر verifier، runtime bootstrap و شرط build phase با مقصد جدید هماهنگ شدند. ساختار candidate ورودی تغییر نکرده و readiness همچنان fail-closed است.
- تست رگرسیون مسیر app bundle اضافه/به‌روز شد. تست‌ها، build و codesign واقعی روی مک هنوز اجرا نشده‌اند.
- وضعیت: SOURCE UPDATED; MACOS RETEST REQUIRED; Native Inference / Phase 25.7 OPEN / NOT ACCEPTED.

---

## 2026-10-28 — GGUF runtime verification test failures triaged (FIXES COMMITTED; RETEST REQUIRED)

- Developer-reported local result for the focused pytest run: 33 passed, 4 failed. Two failures were stale API test setup (missing `app.state.native_runtime_registry`); two were verifier-test issues around digest-vs-size failure classification and lipo mock matching.
- Corrected verifier behavior to report a real hash mismatch before reporting a separate size mismatch; corrected API tests to configure the registry; made the lipo mock path matching robust and included the verifier reason code in assertion failures.
- Fix commits: `eeba45752f125f347987320490d82d2cef4908cc`, `e4220a1c41337241a0510e9db31e6f50e67a0702`, `bdf3cc00ea67181c725bbbcd95319c1c01da9606`, `bd06caa904a394ae83fbd128543acc0df23e719a`.
- The fixes have NOT been run locally by the assistant or developer yet. Re-run the same focused pytest command and compileall on the Mac. No real model inference, Xcode build, app signing, or readiness acceptance is established by this test correction.
- Status: SOURCE UPDATED; RETEST REQUIRED; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Bundle-to-GGUF prompt path wired; target-Mac validation required

- Added a macOS-only verifier for the staged llama.cpp payload: app-bundle path, pinned source revision metadata, inventory path/size/SHA-256, nested and outer code signatures, symlink/path containment, and arm64 architecture.
- Xcode now stages available candidates before signing the outer app; nested executables are signed first. Debug builds without a candidate remain buildable but Native Inference stays disabled; Release builds fail closed if no candidate payload exists.
- Backend resolves only the executable inside the app bundle when launched by Desktop, verifies it before generation, invokes the no-shell GGUF service only after verification, and records generation verification only after a non-empty response.
- Added focused API and bundle-verifier regression tests. No local Python tests, Xcode build, signature verification, or model-backed generation were run in this environment. Current candidates include llama.cpp and whisper.cpp only; ONNX Runtime/MLC LLM and the all-engine release gate remain open. A production Developer ID Team ID trust pin/notarization is not provisioned by this change.
- Status: SOURCE UPDATED; LOCAL VALIDATION REQUIRED; no real inference success is claimed until target-Mac checks pass.

---

## 2026-10-27 — Backend startup and OpenAPI warning fixes (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Replaced deprecated `@app.on_event("startup")` with FastAPI's lifespan context while preserving recovered Task transcript reconciliation before requests are served.
- Removed the duplicate `POST /api/v1/native-inference/ollama/pull` handler; retained the first handler's explicit storage-boundary response and tested error mapping.
- Added regression coverage for duplicate HTTP method/path pairs and the app lifespan startup reconciliation. Removed one redundant GGUF fail-closed test; the dedicated generation-gate test remains.
- User-reported validation of the previous commit: 29 passed, 3 warnings. This change is not yet locally validated; rerun the focused tests and then the broader Backend suite.
- GGUF generation remains blocked with `BUNDLED_RUNTIME_NOT_VERIFIED`; no engine readiness or inference success is claimed.

---

## 2026-10-27 — GGUF API regression tests aligned with fail-closed bundle gate (SOURCE UPDATED; LOCAL VALIDATION REQUIRED)

- Replaced stale mocked-success expectations with assertions that GGUF generation returns HTTP 503 / `BUNDLED_RUNTIME_NOT_VERIFIED` until bundle provenance and runtime acceptance are implemented; the inference service must not be invoked.
- Updated the retired-route regression test to inspect `app.openapi()["paths"]`, avoiding assumptions that every FastAPI internal route wrapper has a `.path` attribute.
- User-reported baseline before this change: focused Backend suite had 26 passed / 3 failed under FastAPI 0.141.1, Starlette 1.6.0 and pytest 9.1.1. The changed tests have NOT been run against this commit by the assistant.
- No inference readiness or generation behavior was enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; run the focused Backend tests on the target checkout.

---


## 2026-10-27 — macOS candidate staging script added; integration remains open

- Added `desktop/macos/InferenceEngines/scripts/stage-cmake-candidates-into-app.sh` to stage hash-checked llama.cpp and whisper.cpp candidate binaries into a fresh .app and generate a staged inventory with readiness explicitly false.
- This is a staging step only. It is not wired into the Xcode build, does not sign/notarize the app, and does not enable the Backend GGUF prompt route. ONNX Runtime and MLC LLM remain absent.
- The script has not been run on the target Mac. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — CMake candidates built; next gate is read-only preflight

- Developer-provided `log.txt` reports successful llama.cpp and whisper.cpp builds, with three expected arm64 executables and local candidate metadata.
- Added `desktop/macos/InferenceEngines/scripts/verify-cmake-candidates.sh` to verify recorded hashes/sizes, arm64 Mach-O files, visible Homebrew linkage, and CLI help startup without modifying acceptance flags.
- Developer ran the new preflight on the target Mac: metadata/hash checks for three artifacts, arm64 Mach-O and visible Homebrew-linkage checks passed, and both CLI help startup checks passed. No model-backed generation/transcription, actual Metal/CoreML execution, ONNX Runtime/MLC build, app packaging/signing, or release acceptance is proven. Manifest engines remain `not_packaged`; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-27 — اصلاح پیکربندی ساخت llama.cpp (اعتبارسنجی محلی باز)

- علت خطای llama-server-impl not found در profile CMake ثبت و اصلاح شد: LLAMA_BUILD_SERVER=ON، LLAMA_BUILD_APP=OFF و LLAMA_OPENSSL=OFF.
- اسکریپت cache guard را با profile جدید هماهنگ می‌کند؛ build directory قبلی حذف یا overwrite نمی‌شود و اجرای مجدد باید artifact root جدید داشته باشد.
- اصلاح منبع در commit `ae65935eeba8c494a06087b860f05cbb5e86a215` ثبت شده است، اما rebuild محلی هنوز انجام نشده؛ همهٔ موتورها not_packaged و Phase 25.7 OPEN / NOT ACCEPTED باقی می‌ماند. جزئیات در desktop/macos/InferenceEngines/README.md و docs/history/VALIDATION_LOG.md.

---

## 2026-10-27 — کاندیدای مستقل toolchain برای macOS 27 (validation محلی باز)

- `desktop/macos/InferenceEngines/build-lock.macos-27-candidate.json` نسخه‌های گزارش‌شدهٔ مک فعلی را ثبت می‌کند؛ baseline اصلی `build-lock.json` تغییر نکرده است.
- اسکریپت‌های `check-toolchain.sh`، `evaluate-current-toolchain.sh` و `build-cmake-candidates.sh` انتخاب صریح lock از طریق `MYAGENT_ENGINE_BUILD_LOCK` را پشتیبانی می‌کنند؛ بدون متغیر، lock اصلی استفاده می‌شود.
- این تغییر فقط مسیر آزمایشی را آماده می‌کند. validation محلی، build و smoke test اجرا نشده‌اند؛ Python 3.14/MLC و سازگاری هر چهار موتور تأیید نشده‌اند. تمام موتورهای bundled همچنان `not_packaged` و Phase 25.7 OPEN / NOT ACCEPTED باقی می‌ماند.

---

## 2026-10-27 — اسکریپت candidate ساخت دو موتور CMake اضافه شد (اجرای محلی باز)

- `desktop/macos/InferenceEngines/scripts/build-cmake-candidates.sh` برای ساخت candidateهای Release/arm64 موتورهای llama.cpp و whisper.cpp اضافه شد.
- اسکریپت revision/origin/clean tree و submoduleها را بررسی می‌کند، پروفایل Metal/CoreML را اعمال می‌کند، معماری و وابستگی آشکار Homebrew را ممیزی می‌کند و metadata/hash محلی می‌سازد.
- این اسکریپت ONNX Runtime و MLC LLM را نمی‌سازد، برنامه را stage/sign/notarize نمی‌کند و readiness manifest را تغییر نمی‌دهد.
- اجرا، shellcheck، build و smoke test روی مک هنوز انجام نشده‌اند. هر چهار موتور همچنان `not_packaged` و Phase 25.7 همچنان OPEN / NOT ACCEPTED است.
- راهنما و محدودیت‌ها در `desktop/macos/InferenceEngines/README.md` و `docs/history/VALIDATION_LOG.md` ثبت شده‌اند.

---

## 2026-10-27 — bootstrap ابزارهای build قفل‌شده اضافه شد (اجرای محلی باز)

- اسکریپت آماده‌سازی محلی CMake/Ninja/LLVM با checksum ثابت اضافه شد.
- اسکریپت در مک کاربر اجرا نشده؛ baseline و readiness موتورهای native تغییر نکرده‌اند.
- راهنما: `desktop/macos/InferenceEngines/README.md`.

---

## 2026-10-27 — ممیزی سورس ساخت موتورهای macOS ARM64 (validation باز)

- نیازمندی‌ها و ریسک‌های ساخت از روی commitهای قفل‌شدهٔ llama.cpp، ONNX Runtime، MLC LLM و whisper.cpp ممیزی شدند.
- فرمان‌ها و ترتیب اجرای ساخت محلی در `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md` ثبت شده است.
- این مرحله صرفاً source audit است؛ هیچ build، smoke test یا امضایی اجرا نشده. موتورها `not_packaged` هستند و Phase 25.7 همچنان OPEN / NOT ACCEPTED است.

---

## 2026-10-27 — Versioned ARM64 engine source bootstrap added (validation open)

- Added a permanent repository-owned source bootstrap driven by immutable engine commit pins and recursive submodule gitlinks.
- Added a strict Apple Silicon toolchain check and documentation distinguishing source acquisition from native compilation, app packaging and release validation.
- These scripts have not been run locally; no engine binary is claimed built or bundled. All readiness flags remain false.
- See `desktop/macos/InferenceEngines/README.md`, `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-27 — macOS arm64 engine package contract pinned (validation open)

- Pinned source revisions and licenses for the four target engines and added a candidate toolchain lock, build flags, .app paths, integrity/signing/SBOM rules, and focused regression tests.
- MLC generation now has an explicit exact-match model-profile contract; no model profile is approved yet.
- Static source-side JSON/pin/fail-closed checks passed; local tests and actual Apple Silicon builds/smoke tests have not run. Engines remain `not_packaged`. See `docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-27 — Legacy runtime catalog/install path retired (validation blocked)

- Removed the active Backend engine catalog/install/security endpoints and source-build fallback router; removed Desktop runtime catalog/install/recovery/cancellation/security-state UI and client methods.
- Preserved model-weight catalog/review/download, Ollama model lifecycle, managed model inventory and fail-closed readiness. Native engine binaries are still not proven bundled.
- Legacy internal runtime acquisition modules and historical tests/docs remain for a later reference-audited cleanup.
- Local validation is blocked because `git clone` could not resolve `github.com`; Backend tests, Python compile/diff checks, Flutter analyzer/tests, macOS build/signing and Apple Silicon smoke tests were not run.
- See `docs/history/VALIDATION_LOG.md`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — macOS inference engines will be bundled (implementation partial)


- Product direction updated: no online inference-engine catalog or runtime engine downloads on macOS Apple Silicon. Target bundle includes llama.cpp, ONNX Runtime/CoreML, MLC LLM, and whisper.cpp. Model weights remain separate.
- Added ADR-066, bundled-engine protocol, local inventory manifest and offline UI; startup runtime catalog checks and runtime-install resumption are removed from the Native Inference screen. External PATH executables no longer enable local prompt execution while bundle verification is pending.
- This is not proof that engines are already bundled. Native artifacts/build phases, app signing/notarization integration and real engine smoke tests remain open. Legacy Backend runtime catalog/installer endpoints and the Desktop source-build fallback have been removed from the active app/API surface; internal acquisition modules remain pending a reference-audited cleanup. See docs/protocols/BUNDLED_MACOS_INFERENCE_ENGINES.md and docs/history/VALIDATION_LOG.md.

---

## 2026-10-27 — Runtime readiness gate hardening (SOURCE UPDATED; VALIDATION PENDING)

- Native Inference status and Desktop now distinguish a configured executable from an accepted runtime. Signature verification, artifact SHA-256 verification, real generation verification and readiness flags remain false by default.
- Source-build fallback clones only the official llama.cpp repository at a user-supplied immutable 40/64-hex commit when no configured checkout exists, verifies exact HEAD and clean Git status, and stores its archive as an untrusted candidate under app-managed storage.
- Build-tool installation is consent-gated and only attempts CMake/Ninja through a known-path Homebrew executable on macOS. Apple Command Line Tools and Windows toolchain installation are not silently performed.
- Latest hardening commits: `fa5d4c9b5b316c79ace63785f48b4e679ea24f3f`, `b3c47166101dab0d80f62e68ef0733601db1b0cd`, `dac6cd119eede789c07d0c0b18bc28cdea31244c`, `1fd33b8380bb6d3039c051b0de4d0a5be758ff29`, `b11b3e57e7adb50f72541f9ec9681c326b398d20`, `793946eb552b2e7ec6d073dc5f7c32a3180d190b`.
- Local validation is still pending. No build, install, signature/digest verification or real inference E2E has been executed in this session. Production release trust inputs are absent; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Runtime setup/source-build fallback (SOURCE UPDATED; VALIDATION PENDING)

- Added Backend runtime setup diagnostics that distinguish absent/invalid signed catalog configuration, build-tool availability, source checkout status, and false-by-default signature/digest/real-inference/readiness flags.
- Added explicit-consent macOS build-tool setup using an already-installed Homebrew executable for CMake/Ninja. This does not install Homebrew or Xcode Command Line Tools; Windows automatic build-tool provisioning is not implemented yet.
- Added explicit-consent source build from the official llama.cpp repository at an immutable 40/64-hex commit. The checkout HEAD and clean Git status are checked before build. The output is always classified as `built_untrusted_candidate`, never installable/activated/ready.
- Desktop now displays official release discovery results and non-installability reasons, toolchain diagnostics, and explicit fallback controls. Official source discovery remains read-only and cannot bypass the signed Runtime Manifest v2 installer.
- Commits: router `57f4978501dcf289ed4f24bed3599be7e51dd173`, registration `214c8bce52b52303e0ff5aa9e0b6b19060e549ba`, tests `8e8537bb08b0d5b41d4c2d16be376099b3a2b3f7`, build checkout `929b845be8b1ad94b424a08cb5c13a1d71214a67`, diagnostics config `43fb9160d240aa55a4ded71eb9e0fc3aa74e394c`, Desktop service/UI `470bae2c022fbd229f30e63b89a8d259d58ad41c`, `fc83c9ca56fe28e1a99615ef7d362ba6c8771b09`, `ef89564350ac6a80241ad1da4fb98c49e288ab73`, `b4a8db97765188b3a09f3ca768dddcb30e7e4060`; protocol `d79226b465894b92435f3c6ec09a47ce476ad533`.
- Local validation has not been run by the assistant. Exact Backend/Flutter commands and evidence limits are in `docs/history/VALIDATION_LOG.md`. No PASS is claimed.
- Production signing key, public trust config, approved manifest endpoint/host allowlist, signed artifact, Windows toolchain installer and real packaged GGUF generation evidence are still missing. The build output cannot be installed or trusted by this fallback. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Offline runtime release-candidate verification gate (SOURCE UPDATED; VALIDATION PENDING)

- Added `backend/scripts/verify_runtime_release.py` to independently verify staged public trust config, exact manifest/envelope payload equality, Ed25519 signature/freshness, manifest contract and allowlist, source/license/provenance metadata, and local artifact size/SHA-256.
- Added focused regression tests for valid candidate, tampered artifact, manifest/envelope mismatch, and incorrect trust key.
- Local test/compile/diff checks have not been run by the assistant; exact commands and evidence limits are in `docs/history/VALIDATION_LOG.md`.
- No production signing key, approved host, runtime archive, or bundled trust config was added. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-27 — Explicit Metal backend/ABI target detection (SOURCE UPDATED; VALIDATION PENDING)

- Native Inference now probes macOS `system_profiler` for an explicit `Metal Support` report. Only a positive report on Apple Silicon selects target `darwin/arm64/metal/macos-arm64`; unknown/negative evidence stays `darwin/arm64/cpu/generic`.
- Added focused regression test sources for the probe and exact target selection. Tests and compile checks have not been run by the assistant; real packaged Metal inference remains unverified.
- Runtime acquisition/trust config remains empty/fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — CPU model reporting in runtime profile (VALIDATION PENDING)

- The host profile now includes the OS/runtime-reported processor identifier when available; the UI displays it alongside architecture, RAM, accelerator identity/memory and storage.
- This processor string is descriptive only and does not establish CPU instruction-set or GPU backend support. Commits: backend `09e5d6dd26e1511d03354e3ba63d91295929d964`; Desktop UI `b3c9a1d67cb0c22168d5fc9619d1eb5d308d9db2`.
- Local validation remains pending; runtime acquisition is still fail-closed and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime list restricted to app-supported packages (VALIDATION PENDING)

- The compatible list now requires exact OS/architecture/backend/ABI, verified required capabilities, sufficient declared RAM/storage and transfer limits, resolvable dependencies, complete release-review metadata, and an entrypoint/runtime adapter supported by MYAGENT.
- Rejected signed-manifest entries include explicit reasons. Backend commit `e05cd1b9dfbf2072b5e6f8c5f7012320755e1913`; Desktop reason labels `1ec0373b143c38d17cd050d0728e279adf6ada4c`.
- Local validation remains pending; the bundled trust config is still empty/fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime catalog unavailable-state explanation (VALIDATION PENDING)

- The UI now explains that absent/invalid release trust configuration prevents actual package compatibility discovery; source project links are not treated as runtime packages.
- Latest UI commit: `b9ec1a6a829732be031ccbe3371429d8fabfc69a`. Validation is pending and runtime acquisition remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — CPU/GPU capability checks remain conservative (VALIDATION PENDING)

- Runtime Manifest v2 packages requiring unprobed CPU/GPU capabilities are rejected with `required_capability_unverified`. An accelerator label alone does not establish Metal/CUDA/Vulkan support, and CPU instruction-set requirements are not guessed.
- Added focused Backend and Desktop service regression sources. Local validation remains pending; the empty bundled trust configuration still prevents actual release-candidate discovery and installation. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Host-aware runtime compatibility and exclusion reasons (VALIDATION PENDING)

- Runtime catalog responses now separate exact-target/resource-compatible signed packages from rejected signed-manifest entries. Rejection reasons cover unavailable target profile, OS, CPU architecture, execution backend, ABI, RAM, storage and installer resource limits.
- Native Inference displays the detected target, RAM, accelerator details and storage, plus reasons for rejected manifest candidates. Added focused regression tests for target mismatch reason codes.
- Commits on `main`: `f9c1ca54a806dcf5beed2ddf87483a3c934a49ba`, `f99816bf0467c1792cb05cc916d2bb696e6984ab`, `ebe8f6897e8385ed2427e3c9ebb79d0703c8a808`, `eda7047a978e81ae93e035a4006188f8fefb7f7e`.
- Validation is pending; required local commands and evidence limits are in `docs/history/VALIDATION_LOG.md`. The bundled acquisition config remains empty/fail-closed, so actual release packages cannot yet be listed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Official runtime source discovery catalog (VALIDATION PENDING)

- Added four official runtime/source references to the Native Inference screen: llama.cpp, ONNX Runtime, MLC LLM, and whisper.cpp. The latter is marked as a separate speech-to-text capability.
- This is source discovery UI only; no production package URLs, signing keys, runtime trust config, downloads or install permissions were added. Runtime acquisition remains fail-closed.
- Local Flutter validation is pending. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime release signing and trust-config preparation scaffold (VALIDATION PENDING)

- Added `backend/scripts/runtime_release.py`: `render-config` derives the release-bundled public Ed25519 trust root from a private seed supplied only through an environment variable; `sign-manifest` validates the v2 manifest, complete source/license/provenance metadata, local artifact sizes and SHA-256 digests, and signs the exact payload bytes.
- Added `backend/tests/test_runtime_release.py` for signature verification, local artifact tampering, public-config rendering, allowlist enforcement and future-issued manifests.
- Added `docs/protocols/RUNTIME_RELEASE_SIGNING.md` with release gates, key handling, publishing requirements and clean-machine validation steps.
- Source commits on `main`: `0fadbda568dc17d08c7f2f87c59309b30619b6fe`, `4ea3850ad0150bd9c800814ffc4a5f29f4051355`, `1ffd5bab252cbeca1e224294d1fae0638bc4853b`, `8edfef90cba6e83de5b105639b2f141bbca487fb`, `0e082baafeaa5079c94379b547b97fab5de8d324`, `23cb18ac84847df7347e5b7b0a9c590ec4b146af`, `e7027d593a8a1dd675661d71eb1167b12f4c727e`, `b80eead419b8da3bb4e9cc8e27c5ca78979f7d54`.
- Validation was not run by the assistant. No production key, approved artifact endpoint, reviewed immutable runtime build, or real target-specific package archives were available. The app-bundled config remains empty, and acquisition/install remains fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Device-aware inference runtime catalog on Native Inference entry (VALIDATION PENDING)

- Updated `desktop/lib/screens/native_inference_screen.dart` so opening Native Inference triggers the signed runtime-catalog check alongside the existing device profile, model recommendations, and local Ollama discovery.
- Moved the runtime catalog ahead of model discovery and made the catalog state, compatible verified candidates, manifest sequence/digest, and manual refresh visible in a dedicated section.
- Candidate filtering and install gating remain governed by the backend's signed manifest, exact host target, trust checks, and `installable` decision. No artifact URLs, signatures, or trust inputs were invented.
- The checked-in runtime acquisition configuration is still empty, so this build is expected to show a configuration warning and no installable candidates until reviewed release trust inputs and signed artifacts are provisioned. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.
- Source commits on `main`: `6113a5709d8a31eacdeb1f28e8fc88e5efeb6388`, `cf00756d0c4baf740ea917323833f5388f21132a`, `4038a85c5cecbab4cb8b438b4f57446b3f522b29`. Local Flutter tests/analyzer were not run by the assistant; validation is pending.

---

## 2026-10-26 — Independent model source and storage lifecycles (VALIDATION PENDING)

- Defined separate storage and lifecycle boundaries: llama.cpp runtime packages in `<app-state-root>/runtimes/`; direct Hugging Face GGUF files in `<app-state-root>/models/`; Ollama-pulled models remain in Ollama's daemon-managed store.
- Added `POST /api/v1/native-inference/ollama/pull` with explicit consent, loopback daemon integration, and a response that states Ollama owns storage and MYAGENT's direct model store was not used.
- Added API tests and documented ADR-064 plus `docs/protocols/MODEL_SOURCE_LIFECYCLES.md`. Assistant has not run local validation; tests remain pending.
- Desktop UI integration, real Ollama pull, cross-store isolation tests, and real inference E2E remain open. Runtime acquisition stays fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Runtime install preflight hardening (VALIDATION PENDING)

- The async runtime-install operation endpoint now validates the release-owned acquisition config, app-managed runtime directory, and already-provisioned trust-domain replay checkpoint before creating a durable queued operation.
- Added a regression test for the bundled empty `{}` configuration: the endpoint should return 503 / `RUNTIME_INSTALL_CONFIGURATION_INVALID` and leave no queued operation.
- Source/test commits: `0b9bd1db7bfb8eb7afebd1d50b3f5911b7430491`, `534e9dc9832132ea57dc3de559279fb2e01dd2b3`, `bd6539943ef67734b1a7dabea14bde570b95260f`.
- This is source-level hardening only; tests were not executed by the assistant. The bundled config remains empty, release trust inputs and real signed artifacts are still missing, and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-26 — Additional WebView semantic-test lint cleanup (VALIDATION PENDING)

- Applied targeted style-only changes in `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`: simplified a newline string composition, converted two SSE string compositions to interpolation, and converted the fragment SSE prefix to interpolation.
- These edits have not been validated locally. The latest developer-reported baseline remains 23 info-level findings and 414/414 Flutter tests passing before this batch; do not infer the current analyzer count or test status until rerun.
- Four embedded-JavaScript string-escape findings remain untouched because the escape sequences may be significant to generated JavaScript values.

---

## 2026-10-26 — Latest Flutter validation (DEVELOPER-REPORTED)

- Latest developer-reported `flutter analyze --no-pub`: **23 info-level findings** remain (down from the preceding 95); analysis is not clean.
- Latest developer-reported `flutter test`: **414/414 tests passed**.
- Remaining lints: four embedded-JavaScript `unnecessary_string_escapes`; two `prefer_interpolation_to_compose_strings` in the WebView service tests; 15 interpolation and two adjacent-string concatenation lints in semantic extraction tests.
- Terminal messages `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false` are noted separately and remain undiagnosed by the supplied excerpt. The assistant did not run local Flutter commands. Do not alter runtime JavaScript escapes without verifying the resulting string semantics.

---

## 2026-10-26 — WebView semantic test interpolation cleanup (VALIDATION PENDING)

- Updated 43 `data: ` concatenation expressions to interpolation in `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`; four mixed concatenation sites remain for review.
- The current change has not been locally validated. Last developer-reported evidence before this edit was 95 info-level findings and 414/414 Flutter tests passing. Rerun `flutter analyze --no-pub` and `flutter test` from `desktop/`.
- Embedded-JavaScript escaping was left unchanged.

---

## 2026-10-26 — Latest Flutter lint status (VALIDATION PENDING)

- Developer-reported `flutter analyze --no-pub`: **95 info-level findings** remain, down from 96 and the initial 115; analyzer is not clean.
- Developer-reported `flutter test`: all **414 tests passed**. The supplied terminal excerpt also shows `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false`. This appears separate from the Flutter test result and is not diagnosed by the available output.
- After these checks, unnecessary interpolation braces were removed in two test files and one workspace-test diagnostic was converted to interpolation. Revalidation is pending. Embedded-JavaScript escape lints remain unchanged to avoid altering runtime string contents without focused validation.
- The assistant did not run local Flutter commands.

---

## 2026-10-26 — Flutter lint progress (VALIDATION PENDING FOR LATEST EDIT)

- Developer-reported analyzer count improved to 96 info-level findings; all 414 Flutter tests passed.
- After that run, one additional `??=` cleanup was committed to `desktop/lib/services/webview_bridge_service.dart`. The latest source change still needs local analyzer and test reruns.

---

## 2026-10-26 — Follow-up Flutter lint cleanup (VALIDATION PENDING)

- Simplified three Dart interpolations in the WebView bridge service and rich response renderer on `main`.
- Latest developer-reported checks predate this batch: `flutter analyze --no-pub` reported 100 info-level findings and `flutter test` passed 414 tests. Rerun both locally before validation is claimed.

---

## 2026-10-26 — Initial Flutter lint cleanup (DEVELOPER-REPORTED VALIDATION)

- Committed a limited batch of behavior-preserving Dart interpolation cleanup across production UI/service files.
- Developer-reported `flutter analyze --no-pub`: 100 info-level findings remain, down from the 115 baseline. Remaining findings include WebView bridge and test-file style lints; analyzer is not clean.
- Developer-reported `flutter test`: all 414 tests passed. The assistant did not execute these local commands.

---

## 2026-10-26 — macOS 15 minimum target: local validation evidence

- Developer-reported Xcode build settings show `MACOSX_DEPLOYMENT_TARGET = 15.0`.
- Developer-reported `xcodebuild test` succeeded without the earlier temporary `MACOSX_DEPLOYMENT_TARGET=12.0` override.
- Developer-reported `flutter test` passed all **414 tests**.
- These are local results supplied by the developer; the assistant did not execute the commands. No `flutter analyze` result or built-app `LSMinimumSystemVersion` inspection was supplied.
- The configured minimum is macOS 15 (Sequoia). Runtime acquisition remains fail-closed until reviewed production endpoint, host allowlist, signing trust root, and signed artifacts are supplied.

---

## 2026-10-26 — Native macOS config parser boundary tests (DEVELOPER-REPORTED PASS)

- Developer-provided Xcode output confirms `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' MACOSX_DEPLOYMENT_TARGET=12.0` completed with **TEST SUCCEEDED**.
- All **12/12 RunnerTests** passed, including `testNonObjectJsonRootsFailClosed` and `testResourceAtMaximumAllowedSizeIsRead`, plus missing/malformed/invalid UTF-8, symlink, directory, and oversized-resource fail-closed tests.
- The initial run without the deployment-target override failed during build because the installed Xcode supports macOS deployment targets 12.0–27.0.x while project targets were set to 10.15. The passing run used a command-line override only; no permanent deployment-target change is implied.
- Evidence is developer-supplied; the assistant did not execute Xcode locally. Flutter-reported 414/414 tests passed in earlier supplied output.
- Local working tree still has uncommitted Flutter-generated changes to `desktop/analysis_options.yaml` and `desktop/macos/Flutter/GeneratedPluginRegistrant.swift`; these were not committed by this validation update.
- Production runtime acquisition remains fail-closed pending reviewed release trust inputs and artifacts.

---

## 2026-10-26 — Focused runtime suite (DEVELOPER-REPORTED PASS)

- Developer-provided macOS output confirms `python -m unittest tests.test_runtime_packages tests.test_runtime_catalog_check_api tests.test_native_inference_api -v`: **64/64 tests passed** in 1.005s.
- `python -m compileall -q .` and `git diff --check` completed without reported errors per developer output.
- The suite covers fail-closed configuration and transport/security checks, but does not validate production catalog retrieval, runtime installation, or end-to-end native inference. Keep production acquisition disabled until reviewed release inputs are available.

---

## 2026-10-26 — Empty bundled runtime config regression (DEVELOPER-REPORTED PASS)

- Developer-provided macOS output confirms `python -m unittest tests.test_runtime_catalog_check_api -v`: **8/8 tests passed** in 0.180s.
- `python -m compileall -q api/native_inference.py tests/test_runtime_catalog_check_api.py` and `git diff --check` completed without reported errors per developer output.
- This covers focused API fail-closed behavior only. Production acquisition and end-to-end inference remain unverified and must not be represented as passing.

---

## 2026-10-26 — Empty bundled runtime config regression (VALIDATION PENDING)

- Added a focused regression in `backend/tests/test_runtime_catalog_check_api.py` for the bundled `{}` runtime-acquisition config.
- Expected API behavior is fail-closed `503` / `RUNTIME_CATALOG_CONFIGURATION_INVALID` before network access.
- This does not enable runtime acquisition. Production endpoint, allowed hosts, reviewed trust root, and signed artifacts remain blockers. Local validation is pending; no PASS is claimed.

---

## 2026-10-26 — Startup reconciliation for all terminal Task states (DEVELOPER-REPORTED PASS)

- **Developer-supplied local output:** `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **12/12 tests** in 0.744s; unittest reported `OK`.
- The passing suite includes `test_startup_reconciles_completed_task_without_client_polling` and the real Backend subprocess startup/recovery regression.
- `python -m compileall -q api/task.py main.py tests/test_conversation_terminal_persistence.py tests.test_api_task_recovery` and `git diff --check` returned to the shell without reported errors.
- **Evidence boundary:** this is developer-reported local validation; the assistant did not execute the commands. It validates this focused regression batch only, not full Project/Task lifecycle acceptance.
- **Status:** terminal transcript startup reconciliation regression PASS. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E.

---

## 2026-10-26 — Startup transcript reconciliation locally validated

Developer-supplied macOS terminal output confirms `tests.test_conversation_terminal_persistence` and `tests.test_api_task_recovery` passed 11/11 tests in 0.744s. Targeted `compileall` and `git diff --check` returned without reported errors. The assistant did not independently execute the commands. This is focused regression validation only; , Project/Task lifecycle acceptance remains OPEN, and Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---## Project-plan projection repair and symlink safety — developer-reported local validation passed — 2026-10-26

Developer-provided macOS terminal output confirms the focused Project admission suite passed 7/7 tests and the six-module Project/Task regression suite passed 34/34 tests in 0.832s. Targeted `compileall` and `git diff --check` returned without reported errors. Coverage includes atomic repair of a corrupt canonical `project-plan.json` projection from durable Control Plane state and rejection of a symlinked projection without touching its target. Expected injected-error tracebacks were emitted by fail-closed/corrupt-record tests, but every test reported `ok`. Evidence is developer-supplied; the assistant did not independently execute the commands. This is focused backend evidence only. Project/Task lifecycle acceptance remains OPEN; Native Inference production install-to-generation remains OPEN / BLOCKED pending trust inputs and clean-machine E2E. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---
## Task transcript cross-endpoint idempotency regression — implementation committed, local validation pending — 2026-10-26

Extended backend/tests/test_conversation_terminal_persistence.py::test_restart_recovery_persists_terminal_conversation_turn_idempotently to call Task status twice and then retry cancellation for the same recovered terminal Task. The test uses the real temporary ConversationStore and asserts terminal cancellation remains rejected while the transcript has exactly one correlated assistant turn. Test commit: ae2f8ad47c922c50e2dd0cd5abfd41c2c7af9890. Local unittest/compile/diff validation is required; no PASS is claimed. Task/conversation lifecycle acceptance remains OPEN.

---

## Terminal Task cancellation transcript reconciliation — local validation passed — 2026-10-26

The terminal branch of `POST /api/v1/task/{request_id}/cancel` now calls the existing idempotent terminal conversation persistence helper before returning, without invoking cancellation again. A focused regression assertion was added. Developer-reported local validation passed 11/11 focused tests in 0.725s; the documented compile check and `git diff --check` returned without errors. The assistant did not independently execute the commands. and Task/conversation lifecycle acceptance remains OPEN. See `docs/protocols/REQUEST_LIFECYCLE.md`, `docs/history/VALIDATION_LOG.md`, and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---

## Full backend subprocess restart regression — local validation passed — 2026-10-26

Developer-reported local output confirms `python -m unittest tests.test_conversation_terminal_persistence tests.test_api_task_recovery -v` passed **11/11 tests** in 0.737s. The passing suite includes `test_backend_restart_recovers_task_and_transcript_in_subprocess`, which imports the real FastAPI app in a fresh OS process and verifies startup recovery, failed Task status, and terminal conversation transcript persistence. The documented `compileall` command and `git diff --check` also returned without errors. Evidence is developer-provided, not independently executed by the assistant. Focused validation: PASS; Task/conversation lifecycle acceptance remains OPEN. Test commit: `68626c8e0f1be987433d5881afcb69e40feb5e0c`. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

---

## Subprocess restart recovery regression — implementation committed, local validation pending — 2026-10-26

Added `backend/tests/test_conversation_terminal_persistence.py::test_subprocess_restart_recovers_durable_interrupted_request`. It uses three separate Python OS processes to persist, recover, and re-read a queued request through the durable JSON store, asserting recovery to `failed` and idempotency. This does not launch the full FastAPI backend process and does not prove transcript persistence across a real backend restart. No production code changed. Local validation is pending; run the focused tests, compile check, and `git diff --check` from `backend/`. Task/conversation lifecycle acceptance remains OPEN. Test commit: `fa032899979af01f8f2f53ebe82973b57a8e9d65`. See `docs/history/VALIDATION_LOG.md`.

---

## Task restart/transcript regression — local validation passed — 2026-10-26

Developer-reported local output: `tests.test_conversation_terminal_persistence` and `tests.test_api_task_recovery` passed 9/9 tests; `compileall` and `git diff --check` completed without reported errors. These results were supplied by the developer, not independently executed by the assistant. The regression simulates relaunch through durable-store reconstruction, not an actual OS process restart. Focused validation is PASS; and broader lifecycle acceptance remains OPEN. See `docs/history/VALIDATION_LOG.md`. Test commit: `2c2d7dc9f7c86241bc301215e40a60ff819964b8`.

---

## Task restart recovery / conversation transcript regression — 2026-10-26 (VALIDATION PENDING)

Added `test_restart_recovery_persists_terminal_conversation_turn_idempotently` in `backend/tests/test_conversation_terminal_persistence.py` (commit `2c2d7dc9f7c86241bc301215e40a60ff819964b8`). It reconstructs the request manager over durable temporary storage, verifies interrupted queued-task recovery to `failed`, and asserts repeated Task status reads persist one correlated assistant transcript turn. This simulates a relaunch at the durable-store boundary, not an actual subprocess restart. Run the focused test/API recovery suites locally; see `docs/history/VALIDATION_LOG.md`. .

---

## Local Project/Task validation — 2026-10-26 (DEVELOPER-REPORTED PASS)

Focused local output: admission suite 5/5 passed; Project/Task regression suite 29/29 passed. `compileall` and `git diff --check` returned without reported errors. Evidence is developer-provided; no assistant-side test execution is claimed. . See `docs/history/VALIDATION_LOG.md` and the implementation checklist for the next lifecycle/restart gaps.

---
## Existing-plan projection recovery regression — 2026-10-26 (VALIDATION PENDING)

Added a focused test for an incomplete Workspace plan-file projection when a durable Control Plane plan already exists. It verifies failure preservation, recovery through the existing `reconcile_workspace_files` method, and idempotent retry. Test commit: `3bc5b498a30f2bf1184de1fa56dc14f625307be4`. The new test needs local execution; . Next: run the focused admission suite and the Project/Task regression suite from `docs/history/VALIDATION_LOG.md`.

---

## Project admission compensation regression — 2026-10-26 (VALIDATION PENDING)

Added a focused test for workspace projection failure after Control Plane persistence; it checks that newly admitted project/workspace state is compensated. Commit: `d779670abb9dab64f6317ac504f3ce20b3835ed0`. Local execution is still required. consult `docs/history/PROJECT_TASK_REGRESSION_LOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## Expired manifest signing test fixture correction — 2026-10-25 (RETEST REQUIRED)

- Developer rerun after the source-revision fix reported 12/13 focused tests passing. The remaining expiry test constructed an invalid interval because issuance was equal to the current clock while expiry was already in the past.
- Corrected the test helper to support a past `issued_at`; the expiry case now has issuance two seconds and expiry one second before the fixed clock. Production verifier code was not changed.
- Commit: `06ad93c98dd1f23548b74f3a07e6aefb3dff186c`. The separate manifest signature/contract/fetcher suite passed 48 tests in the developer-provided output. Post-fix focused rerun remains pending; runtime acquisition stays fail-closed.

---

## Runtime signing test fixture correction — 2026-10-25 (RETEST REQUIRED)

- Developer-provided local output: the first focused tool suite ran 13 tests with 11 passes, one failure, and one error. Both signing-test issues were caused by a 16-character fixture `source_revision` rejected by the contract before the intended signature/freshness checks.
- Corrected the fixture to a 40-character lowercase hexadecimal revision-shaped value. Commit: `4d65c9212764ce83eb31285bc666daa931e0e764`.
- The separate signature/contract/fetcher suite passed 48 tests in the same developer-provided output. The focused tool suite must be rerun after the fix; no post-fix PASS is claimed. This is synthetic test data only, not real provenance metadata. Runtime acquisition remains fail-closed.

---

## llama.cpp pinned source/build audit report — 2026-10-25 (VALIDATION PENDING)

- Added `backend/scripts/audit_llama_cpp_build.py` and `backend/tests/test_audit_llama_cpp_build.py` to record a clean, exact-revision official source checkout alongside measured local artifact metadata.
- Commits: `83f40eb082ecef8a2f22f48758a39e632aba2d65`, `20879072ca83a0d56f0fac25397765a1c8c64675`, `9b163729258bcba54a0e2ecdb45447644065dc8d`.
- Tests have not been run by the assistant. This report does not prove that the archive was built from the source revision or establish provenance/trust. Reproducible rebuild evidence, reviewed platform artifacts, and approved release trust inputs remain outstanding; acquisition stays fail-closed.

---

## Unsigned Runtime Manifest v2 draft generator — VALIDATION PENDING

- Added `backend/scripts/prepare_runtime_manifest_v2.py` to create an unsigned v2 draft using measured artifact metadata and explicit operator-provided release/provenance fields; added focused tests.
- Commits: `3d5ff0f029926362969cfa21ab08849bdf931e63`, `052914e06be93ed9fe071b887a7d77b3fced96fe`.
- Tests have not been run. The output is unsigned and untrusted; acquisition remains disabled pending reviewed artifacts and release trust configuration.

---

## Unsigned Runtime Manifest v2 draft generator — 2026-10-25 (VALIDATION PENDING)

- Added `backend/scripts/prepare_runtime_manifest_v2.py`: builds a contract-validated unsigned draft from measured local archive metadata and explicit operator-supplied platform/release/source/license/provenance/allowlist fields.
- Added `backend/tests/test_prepare_runtime_manifest_v2.py` for valid draft creation and host allowlist rejection.
- Commits: `3d5ff0f029926362969cfa21ab08849bdf931e63`, `052914e06be93ed9fe071b887a7d77b3fced96fe`. Inspector metadata fix and assertions: `c440a13d7ead5bc211743787328f391eccd23381`, `8ca8e92a93bef69326fb64005dd0d5da6d86aac9`.
- Tests have not been run by the assistant. The generated draft is unsigned and untrusted; reviewed official artifacts, production public trust configuration, and signed manifest endpoint remain outstanding.

---

## Runtime artifact inspection CLI — 2026-10-25 (VALIDATION PENDING)

- Added `backend/scripts/inspect_runtime_artifact.py` to inspect reviewed local ZIP/TAR.GZ runtime archives without extracting or executing them; it reports measured SHA-256/size metadata and verifies archive member safety and expected entrypoint presence.
- Added focused tests for metadata, missing entrypoint, size limits, and unsafe paths.
- Commits: `8cf8b957645b9d3471036908d2e567091dd0ee84`, `6695d1a4ae4d8fbe1a4d486ded0fb6e5452c3d73`.
- Tests have not been run by the assistant. This inspector does not prove provenance or enable trust. Official reviewed llama.cpp artifacts, approved public trust key/config, and signed manifest endpoint remain outstanding; runtime acquisition remains fail-closed.

---

## Runtime manifest signing CLI — 2026-10-25 (VALIDATION PENDING)

- Added `backend/scripts/sign_runtime_manifest_v2.py` for release operators to validate a v2 manifest against the reviewed artifact-host allowlist, sign the exact payload with an externally protected Ed25519 private key, self-verify, and emit the expected signed transport envelope.
- Added `backend/tests/test_sign_runtime_manifest_v2.py` for valid signing, untrusted artifact host rejection, and expired manifest rejection.
- Commits: `7b584f68d995100a274b7bfb17050830a7831a2e`, `cc1906a36643c8b5ad1475de4e9b0632c4461af9`.
- Tests have not been run by the assistant. This tool does not generate keys or configure the production public trust root. The checked-in acquisition config remains empty and install stays disabled until reviewed release-owned trust inputs and actual verified llama.cpp artifacts are supplied.

---

## macOS debug runtime trust-config parity — 2026-10-25 (VALIDATION PENDING)

- The debug backend now reads the same bounded, app-bundled runtime acquisition configuration as the packaged backend and never inherits trust settings from the developer shell.
- Implementation commit: `11c3eda30005aaf17468ba27e6c14632ef7b2d99`.
- Validation has not been run by the assistant. The bundled config remains `{}`; no runtime acquisition is enabled. Reviewed release endpoint, allowlisted hosts, public signing key, signed llama.cpp package metadata, and clean-machine inference E2E remain open.

---

## Native inference startup integration and storage-aware recommendations — 2026-10-25 (VALIDATION PENDING; RUNTIME ACQUISITION STILL BLOCKED)

- Native Inference startup now uses the existing device status profile to automatically load Hugging Face GGUF recommendations and probe the local Ollama daemon; Ollama model inventory refreshes after a successful pull.
- The device status payload now reports free space on the app-managed storage volume when it can be safely measured. Model recommendations now consider estimated model download/storage reserve as well as advisory RAM fit.
- Added backend regression coverage for storage-fit/invalid-storage behavior and API propagation, plus Desktop service tests for local Ollama discovery and consent-gated model pulls.
- Source commits: `45f36045f12095ddb53cc1ee09526dd81eebab11`, `15bd70c7988fd1d429aefc4292e833cab8a277c9`, `19ef7a00987944bbfcff9cead864871e1c5292dc`, `88a7ec822c4cbda167421e2a6985121c33429dde`, `c89aa1304ea0942e3150d224ff557b10dd9caf42`, `7614710dcceefa9b92efd893425f52e5f797e824`, `9c6de5c3ca88fa7ff4df849803091c3d781763de`, `6261c748ccb11efc6cb02814b5cfe3557c120b0b`, `f3b56ccbc779307959395feeef4a80a790f25f87`.
- Validation has not been executed by the assistant. Required local checks: `python -m unittest tests.test_model_catalog -v`, `python -m unittest tests.test_native_inference_api -v`, `python -m compileall -q api agent/inference tests`, focused Flutter tests/analyzer, and `git diff --check`.
- Remaining blockers are unchanged: `desktop/macos/Runner/runtime-acquisition-config.json` is intentionally empty; therefore trusted runtime acquisition stays fail-closed. Ollama pull still requires an already-installed, running Ollama daemon; no clean-machine runtime/model inference E2E is proven. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## Ollama model pull UI/API slice — 2026-10-25 (VALIDATION PENDING; FULL SETUP OPEN)

Added a user-consented model-pull path through the local loopback Ollama daemon: backend adapter, API route, Desktop service/UI, and focused tests. This can download a model only if Ollama is already installed and running. It does not install Ollama or llama.cpp, enable GGUF generation on a clean machine, or bypass the empty trusted runtime acquisition config. Tests have not been run by the assistant. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## Desktop service repair and focused validation — 2026-10-25 (USER-REPORTED PASS; E2E OPEN)

The developer reports `flutter test test/native_inference_service_test.dart` passed all 29 tests after commit `9424e3136256189d3dbd529bc73c62049f7f0c17`. After the style-only interpolation cleanup in commits `f748aca36696f8a6e32bd65addbad31ea7e46f4a` and `891b8676f6402feb5ba691628d0bdef1841c2eef`, the developer reran the focused test (29 passed), targeted analyzer (`No issues found!`), and `git diff --check` (no error output). These are user-reported results, not independently executed by the assistant. Backend focused results previously reported were 10 runtime-operation tests and 35 Native Inference API tests passing; backend retest after the latest changes remains the next validation step. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md`.

---

## Desktop Runtime Operation Recovery — 2026-10-25 (VALIDATION PENDING)

The backend now exposes the latest persisted runtime-install operation for Desktop relaunch recovery. Flutter restores active progress or displays terminal completion/failure/cancellation; installer work is never automatically resumed. Regression tests are committed but not locally executed by the assistant. The bundled runtime acquisition config remains empty and fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-25 — Cross-worker runtime cancellation implemented (VALIDATION PENDING)

The durable runtime-install operation signal now observes cancellation intent stored in SQLite, allowing an active worker to detect a cancel request received by another manager/worker at cooperative checkpoints. A two-manager regression test was added. The assistant did not execute the test, compile check, or diff check; local backend validation remains required. This closes the previously identified multi-worker cancellation signaling gap at source level, but does not provide full installer crash recovery, Desktop navigation/restart recovery, or clean-machine runtime-to-generation E2E. The bundled acquisition config remains `{}`, and runtime acquisition stays fail-closed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-25 — Runtime operation persistence: macOS path fix committed (REVALIDATION PENDING)

Developer-provided output reports the Native Inference API suite passed 35 tests. The operation-manager suite had 6 passes and 2 errors: valid macOS temporary directories were rejected because a symlinked ancestor made the resolved parent differ from its lexical path. Commit 4b0124c0b12f01328ff6aa8332d9f7051ead9d17 removes that false rejection while preserving checks on the configured state directory itself. The operation-manager tests and full backend validation commands must be rerun; no post-fix PASS is claimed. Desktop validation previously reported by the developer remains 27 passing service tests and a clean targeted analyzer run. Runtime acquisition remains fail-closed; multi-worker cancellation, full crash recovery, clean-machine E2E, and Phase 25.7 acceptance remain open. See docs/history/VALIDATION_LOG.md.
---

## 2026-10-25 — Desktop operation consumer validated locally (USER-REPORTED PASS)

Developer-provided macOS output reports 27 passing tests in `desktop/test/native_inference_service_test.dart`. The targeted `flutter analyze` completed with 17 info-level findings (16 string-interpolation style suggestions and one deprecated `DropdownButtonFormField.value` use); no analyzer errors or warnings were reported. This is user-reported evidence, not independently executed by the assistant. See `docs/history/VALIDATION_LOG.md` for exact commands and scope. Runtime operation state remains process-local, restart recovery and clean-machine E2E are open, acquisition config remains empty/fail-closed, and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Desktop operation polling and cancellation wired (VALIDATION PENDING)

The Native Inference Flutter service now calls the backend operation start/status/cancel endpoints. The screen polls the operation ID, displays public stage/progress counters, and lets the user request cooperative cancellation. Service tests were added for start, poll, cancel, and invalid IDs. Flutter tests and analysis have not been run by the assistant.

Backend operation state remains process-local and is not recovered after backend restart; Desktop navigation/restart recovery is also not implemented. `desktop/macos/Runner/runtime-acquisition-config.json` remains `{}`; acquisition stays fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime install operation API added (VALIDATION PENDING)

The backend now exposes start/status/cancel endpoints backed by a process-scoped operation manager. Opaque operation IDs permit polling after the initiating HTTP request ends; progress stages and counters are sanitized, only one active install is allowed per process, and cancellation is cooperative at updater checkpoints. If the atomic activation commit already succeeded, completion wins the cancellation race. The legacy synchronous endpoint remains available.

This operation state is not durable across backend restarts. Desktop service/UI polling and cancel controls are not yet wired. New tests were added but were not executed by the assistant. `desktop/macos/Runner/runtime-acquisition-config.json` remains `{}`; acquisition remains fail-closed and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime transport unit tests validated (USER-REPORTED PASS)

Developer-provided macOS output reports 30 tests passing in `tests.test_native_inference_api` (0.218s, `OK`), including opener failure cleanup and direct no-redirect handler refusal. `compileall` and `git diff --check` emitted no reported errors. The same `git status --short` output contains numerous modified/untracked backend data files and desktop generated/configuration files; these must be preserved and inspected, not blindly reverted or committed. This validation does not establish socket-level HTTPS behavior, cross-platform compatibility, clean-machine runtime/model E2E, or trusted release configuration. Runtime acquisition remains fail-closed; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime artifact opener/redirect tests added (VALIDATION PENDING)

Commit `20cad6f45c8603c20b2c9118a8eaa7056c925016` adds unit tests for opener-level network failure cleanup and direct refusal by the no-redirect handler. Tests have not yet been run; no PASS is claimed. This is not socket-level HTTPS redirect validation. Runtime acquisition remains fail-closed, and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Native inference transport tests pass reported (USER-REPORTED PASS)

Developer-provided macOS output reports 28 passing tests in `tests.test_native_inference_api` (0.221s), including Content-Length parsing, read timeout cleanup, redirect URL rejection, and mid-stream I/O failure cleanup. The accompanying `compileall` and `git diff --check` commands emitted no output and no errors were reported. This is user-reported local evidence; it does not establish socket-level redirect behavior, Windows/Linux, desktop integration, clean-machine E2E, approved trust inputs, or verified runtime artifacts. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime artifact transport failure handling added (VALIDATION PENDING)

The runtime artifact stream was factored into a module-level helper for direct failure-path tests. Incomplete destination files are removed when response validation, checkpointing, read, or size checks fail. Tests were added for read timeout, changed final URL/redirect rejection, and mid-stream I/O failure cleanup. These changes have not been run locally; no PASS is claimed. Real socket-level redirect behavior, cross-platform validation, desktop integration, clean-machine E2E, approved trust inputs, and verified release artifacts remain outstanding. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Native inference API tests after HTTP header hardening (USER-REPORTED PASS)

Developer-provided macOS output reports 25 tests passing in `tests.test_native_inference_api` (0.213s), including the four Content-Length validation cases. The accompanying `compileall` command completed without output and no reported errors. This is user-reported local evidence; live HTTP transport failure behavior, Windows/Linux, desktop integration, clean-machine E2E, approved trust inputs, and verified runtime artifacts remain outstanding. Runtime acquisition remains fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime HTTP Content-Length parsing hardened (VALIDATION PENDING)

The native runtime downloader now rejects malformed Content-Length metadata deterministically and accepts a present value only when it is an exact unsigned decimal match for the manifest-declared artifact size. Missing Content-Length remains permitted because streamed byte count and digest verification remain authoritative. Focused unit tests were added but have not been run; live HTTP timeout/redirect/cleanup tests remain outstanding. Runtime acquisition remains fail-closed without approved trust inputs and verified artifacts; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Managed inference storage safety coverage (VALIDATION PENDING)

Added `backend/tests/test_managed_storage.py` for read-only status, explicit provisioning, private directory permissions on POSIX, symlink-root rejection, and relative-root rejection. Tests have not been executed; no PASS is claimed. Runtime acquisition remains fail-closed without approved release trust inputs; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-25 — Default per-user managed storage root (VALIDATION PENDING)

`ManagedInferenceStorage` now derives a private per-user default root when `MYAGENT_APP_STATE_ROOT` is not supplied, while retaining explicit overrides. The root can be absent before setup; read-only model inventory does not create it, and explicit storage provisioning creates the app-owned directories. Added an API regression test for the no-environment-override path. Tests have not been executed; Windows/macOS/Linux behavior remains pending runtime validation. Runtime acquisition is still fail-closed without approved trust configuration; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — App-managed runtime completion tracking (VALIDATION PENDING)

Added `docs/protocols/APP_MANAGED_RUNTIME_COMPLETION_PLAN.md` as the canonical checklist for the remaining app-managed runtime/model setup work. Tightened the post-activation registry check in `backend/api/native_inference.py` so any active-runtime/registry path mismatch fails closed. The stale comment was corrected to reflect the current streamed-to-temp-file download path.

Tests for this change have not been run by the assistant. The release trust configuration remains empty, clean-machine runtime+model generation E2E remains unproven, and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime installer cancellation/progress hooks (VALIDATION PENDING)

Ported the runtime install coordinator's optional cancellation checkpoints and lifecycle progress callbacks directly onto `main`, with two focused regression tests. Commits: `69358ac961a9f76c328eb39c819d5ab64139b02e` and `b142e5fcf86dc53ac408f04f8071b8074b8edec5`. Tests have not been run by the assistant; callbacks are coordinator-level only and downloads are still buffered as bytes, so the 512 MiB guard remains. Production trust configuration remains empty. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Focused runtime security/catalog regression tests pass (USER-REPORTED PASS)

The developer-provided local output reports 52/52 passing tests across manifest fetching, trust/replay protection, signature verification, and catalog API behavior. This is not end-to-end runtime/model validation. Packaged acquisition configuration remains empty pending approved release trust inputs; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Schema-v2 runtime catalog response fix (RETEST REQUIRED)

Fixed the schema-v2 catalog's uninitialized candidate collection, which caused the endpoint to return fail-closed HTTP 503. The change only initializes the response accumulator; trust verification and non-installable candidate gates remain intact. Local retest is required and no PASS is claimed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime catalog regression fixture correction (RETEST REQUIRED)

Corrected stale fixtures in the focused catalog API tests to match the current typed legacy package identity contract and schema-v2 review metadata projection. The update changes test fixtures/assertions only and does not weaken trust verification or enable installation. Local retest is pending; no test PASS is claimed. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Online model discovery and hardware-aware recommendations (VALIDATION PENDING)

Added read-only Hugging Face GGUF catalog search/detail and Ollama public-library search, a RAM-fit advisory recommendation endpoint, and Desktop catalog browsing/file selection into the existing pinned review/download workflow. macOS system profiling queries bounded system_profiler JSON for GPU identity and reports dedicated VRAM totals separately from free device memory, and does not infer free VRAM from unified RAM. Catalog results never enable runtime acquisition or generation. Tests and real macOS validation have not been run by the assistant. GitHub Actions jobs failed before runner allocation (no steps executed), and local checkout is blocked by DNS in this environment. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Explicit runtime security-state setup added (VALIDATION PENDING)

Added a user-confirmed API/Desktop action to initialize the private sequence-zero anti-replay checkpoint only when a valid trusted acquisition config is present. Existing state is validated, never reset; partial/corrupt state fails closed. Packaged config remains empty. Tests have not been run, and real runtime/model E2E is not proven. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Development runtime acquisition API/UI slice (VALIDATION PENDING)

Connected the schema-v2 signed catalog to an explicit consent-bound install API and Desktop UI. The catalog requires complete dependency closure, signed license/source/immutable revision/provenance metadata, and sufficient RAM/disk. The install route re-verifies after consent, checks bounded allowlisted HTTPS downloads, size/SHA-256, safe extraction and health, atomically activates, then refreshes the inference registry. Aggregate download is limited to 512 MiB because the coordinator buffers bytes. Packaged trust config remains empty. Tests have not been run here; progress/cancellation and real runtime/model E2E remain open. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — v2 activation pointer connected to inference registry (VALIDATION PENDING)

The v2 installer now records package entrypoints in `active-runtime.json`; RuntimeRegistry resolves and validates the active package/entrypoint, and bootstrap falls back to the app-owned `MYAGENT_APP_STATE_ROOT/runtimes` without creating directories or networking. Legacy pointer support remains. Added focused regression tests, not run in this environment. This does not yet connect the installer API/UI or prove real runtime download and model generation. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime Manifest v2 install lifecycle primitive (VALIDATION PENDING; DISABLED)

Added an injectable v2 install coordinator with closure planning, candidate-bound consent, fresh manifest trust/replay verification, SHA-256/size checks for every artifact, bounded ZIP/TAR.GZ extraction, entrypoint health checks, staged package versions, and an atomic active-runtime pointer. Five lifecycle tests were added but not run. No production trust configuration, manifest endpoint, or downloader is invented; macOS acquisition config remains `{}` and runtime acquisition remains disabled until app/API integration and packaged rollback E2E pass. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Runtime Manifest v2 dependency-closure planning (VALIDATION PENDING)

Added a side-effect-free dependency closure planner and six focused unit tests. It resolves required edges by exact runtime ID/version/target and returns dependency-first order; missing dependencies, version mismatch, ambiguous roots, duplicate identities, and cycles fail closed. This is not installer integration and does not enable acquisition. Local validation has not been run. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Local provider prompt routing fixed (VALIDATION PENDING)

The main Provider Panel previously rejected local providers unless a WebView runtime was ready, and its content view did not expose the prompt composer for local providers. The panel now routes configured local GGUF/Ollama prompts through the native inference service and displays the shared request composer for local providers. A widget regression test covers the local GGUF composer. Flutter tests/analyzer have not been run in this environment; this does not enable Runtime acquisition. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-25 — Real model download-to-generation E2E gate added (VALIDATION PENDING)

An opt-in backend E2E test now covers the real pinned Hugging Face GGUF download, SHA-256 verification, and local generation through an already-configured llama.cpp executable. It is disabled by default and never installs a runtime. See `backend/tests/test_native_inference_real_model_e2e.py`, `docs/protocols/LOCAL_GGUF_INFERENCE.md`, and `docs/history/VALIDATION_LOG.md`. The test has not been run by the assistant; real download/generation is still unverified. Runtime acquisition remains disabled because release-owned trust configuration and the complete install/activation/rollback lifecycle are not accepted. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime consent identity hardening (VALIDATION PENDING)

Runtime consent matching now rejects malformed identity fields, including boolean manifest sequence values and malformed SHA-256 strings. A regression test was added for the boolean-sequence edge case. Code: `d40132f866d2455927b9dd7f638da54f5c78fda7`; test: `905ba654fe101249f8f3e673f6e4b574b7423409`. Validation has not been run by the assistant. Runtime acquisition remains disconnected; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime Manifest v2 catalog regression added

Added an API regression test that checks v2 candidate dependency and rollback-resource metadata are preserved while installation/download remain disabled. The accepted v2 loader is mocked; cryptographic trust and install lifecycle are not covered. Test commit: `2c67072f74a4c2f9e38044bd624762bebac532a7`. Local validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime integrity tests reported passing

Developer reports local PASS from `backend/`: `tests.test_runtime_update` (15 tests), the combined Runtime/Manifest unit suite (73 tests), `python -m compileall -q api agent/inference tests`, and `git diff --check`. This is user-provided evidence; assistant did not execute the commands. It does not prove real release acquisition, app-integrated installation/rollback, or real-model inference. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime version tree integrity hardening

The updater's existing-version comparison now accounts for directories as well as regular-file digests, preventing an altered installation with an extra empty directory from being reused as equivalent to the verified archive. Regression test added. Source commit: `4144225307f9e4d08d30924ecd53e7f771081eec`; test commit: `bc4ac55c77628166943f507781603dda3ddf4441`. Local backend validation is pending; no test pass is claimed. Runtime acquisition and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Analyzer warning cleanup pending validation

Removed the unused `AgentShell` symbol from the import show-list in `desktop/test/screens/agent_shell_navigation_test.dart`, addressing the analyzer warning reported by the user. This is not yet locally revalidated. Run `flutter analyze` and `flutter test test/screens/agent_shell_navigation_test.dart`; the prior 396-test PASS occurred before this edit. Code commit: `72215a546378228af840b0faefff5abeaf35e4cf`.

---

## 2026-10-24 — Native Inference local validation evidence

User-reported local results: `flutter test test/native_inference_service_test.dart` PASS (15 tests); full `flutter test` PASS (396 tests); `flutter analyze` NOT CLEAN (116 issues; includes `unused_shown_name` warning at `test/screens/agent_shell_navigation_test.dart:8:41`). The user included `git diff --check` but no output is visible in the supplied transcript, so this is not claimed as independently verified. These results do not validate backend catalog/manifest-v2 tests, secure Runtime install/activation/rollback, or native model end-to-end inference. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Validation-log commit: `afa832cfac17a4ea2d325266e0b486aa9e50aed3`.

---

## 2026-10-24 — Runtime Manifest v2 source audit correction (VALIDATION PENDING)

The readiness audit now accurately records that `backend/api/native_inference.py` has schema-v2 routing through `TrustedRuntimeManifestV2Loader` and returns v2 candidate dependency/resource metadata, but sets `installable=false` because the v2 installer lifecycle is not wired. This was a source/documentation audit, not local test evidence. Audit commit: `d9c712c4302094e90fa97e6c11220b97c81ca870`; changelog commit is recorded in `docs/history/CHANGELOG.md`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — In-app model download storage prerequisite guard (VALIDATION PENDING)

The Native Inference screen now disables Hugging Face artifact downloads until the app-managed model directory is confirmed ready, and shows the explicit storage-setup prerequisite. This is a UI guard for the existing model download path only; it does not download/install runtime dependencies. Source commit: `d29f0f3e12a8f23610eac093da3f5357a48d0460`; changelog commit: `c9974862e968aca5db6e8bcb26a553447741647b`; validation log commit: `d474fdbb0c32d342f70f86402a13e827d1bd39c0`; project context commit: `55bcff8320baf03227f146472c85d1e38a1b9bc9`. Local focused/full Flutter tests, analyzer and diff check are pending. Runtime acquisition/install/activation, trusted release configuration, replay-state provisioning workflow, and real-model end-to-end inference remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local AI provider empty-state guidance (VALIDATION PENDING)

The main chat composer now explains how to recover when no enabled providers exist, instead of relying only on a submit-time snackbar. Added a widget regression for the empty/non-loading state. Source commit: `f69e013b8453b9ba0d1c7db3443a5ab5f0784d0d`; test commit: `8457d8201bec19b715986413319c75f56b90d924`. Focused/full Flutter tests, analyzer and diff check are pending local execution. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local AI provider label consistency (USER-REPORTED TEST PASS; ANALYZER HAS DIAGNOSTICS)

Four user-facing strings were standardized on `main` to `Add Local AI Providers` in `desktop/lib/screens/native_inference_screen.dart` and `desktop/lib/screens/provider_panel.dart`. Commits: `ce7ae5eaf226c8ad355863a77d5efce908b432c8`, `02a1708ff3f85b25b508d5fcfe50116fd2296178`. The developer reports the focused provider-selector test passed and full `flutter test` passed all 395 tests. `flutter analyze` reports 116 issues, mostly informational lint diagnostics, including one warning (`unused_shown_name` at `test/screens/agent_shell_navigation_test.dart:8:41)); analyzer is not clean. These are user-reported local results, not commands executed by the assistant. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Full Backend validation passed (USER-REPORTED)

The developer reports `python -m unittest discover -s tests -v` from `backend/`: **1,913 tests in 8.381s — OK (skipped=5)**, i.e. 1,908 executed passes, 5 skipped, and no failures/errors. `python -m compileall -q api agent/inference tests` and `git diff --check` completed with no errors shown. These are user-reported local results; the assistant did not execute the commands. The focused adapter's opt-in real-runtime smoke test remains skipped, so actual GGUF generation is not proven. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — llama.cpp adapter focused tests pass (FULL VALIDATION PENDING)

The developer reports `python -m unittest tests.test_llama_cpp_adapter -v` completed with **7 tests, OK, 1 skipped**. The skipped test is the opt-in real-runtime smoke test requiring explicit local llama.cpp, GGUF and RAM environment variables. This does not establish full Backend-suite or real-model validation. Source commit: `7bc98d1e09872740f7c894ff9591d8197557ba2a`; test commit: `2574644281c1ff6bc6500a7cc7c018340e2aa5d8`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — llama.cpp output-overflow termination (VALIDATION PENDING)

The developer reported that the bounded-output regression still timed out after the normal-output SIGPIPE issue was fixed. Updated the adapter to monitor the overflow signal while waiting for the child and terminate it promptly once the capture limit is exceeded. Updated the test fixture so the child remains alive after writing too much output, proving overflow detection must preempt the generation timeout. Source commit: `7bc98d1e09872740f7c894ff9591d8197557ba2a`; test commit: `2574644281c1ff6bc6500a7cc7c018340e2aa5d8`. Local focused and full Backend validation remain pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — llama.cpp pipe-reader SIGPIPE regression fix (VALIDATION PENDING)

The developer reported two failures in `test_llama_cpp_adapter`: normal stdout and output-overflow cases exited with -13 (SIGPIPE). Repository inspection identified a malformed literal newline that had commented out the pipe read statement, so the reader thread closed the pipe prematurely. Changed the reader to `stream.read1()`. Commit: `c6d0f111af2e2f847deb48f8b439cfcc136c2380`. Tests have not been run by the assistant; focused and full Backend validation remain pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — llama.cpp bounded output capture regression fix (VALIDATION PENDING)

User-reported Backend suite result: 1,913 tests, 5 skipped, 1 failure in `test_rejects_output_larger_than_capture_limit`; the test timed out before observing the expected capture-limit error. Updated adapter pipe draining to use `os.read()` and made the fixture deterministic without `/usr/bin/head`. Commits: `49de9476cd29b0f17b4806f7086a05c4e0c160dd` and `4728b4eb29e9dc4ee8cc84a2b9b8daeaf4168236`. Assistant has not run tests; focused/full Backend validation is pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Hugging Face download API storage fixture correction (VALIDATION PENDING)

The user-reported full Backend run had 5 failures among 1,912 tests (5 skipped), all in `tests.test_native_inference_download_api`. Tests still configured the retired `MYAGENT_MODEL_STORE_ROOT` instead of the app-managed `MYAGENT_APP_STATE_ROOT` and omitted the managed `models/` directory, causing the request to fail with 503 before mocked review/download behavior. Updated the fixtures and distinguished a missing app-state root (`MODEL_STORE_NOT_CONFIGURED`) from a configured but unready model store (`MODEL_STORE_NOT_READY`). Added a regression for the latter. The assistant did not run the tests; focused and full Backend validation remain pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Provider selector widget test animation fix (VALIDATION PENDING)

The user-reported focused Flutter run now compiles and reaches the new composer selector test, but fails because `pumpAndSettle()` times out. Source inspection confirms `MyAgentOrb` owns an `AnimationController.repeat()`, so the home widget tree intentionally never settles. Updated the widget test to advance the finite dropdown transition with explicit pumps rather than waiting for all animations to stop. This is a test-harness correction; no production behavior changed. Local rerun is pending; do not treat the selector test or full suite as passing. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local AI provider compile fix (RETEST PENDING)

Fixed the Local provider selection compile error in `desktop/lib/screens/provider_panel.dart`. `selectProvider()` now assigns the local provider details widget to `currentView` with `setState` and exits normally. Commit: `caa2f4e4c3208f723a2f132ea72253039865855f`. User's pre-fix Flutter tests and analyzer identified this compile error; post-fix validation remains pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Managed storage Flutter validation (USER-REPORTED PASS)

User ran from `desktop/`: `flutter test test/native_inference_service_test.dart` passed 14 tests; `flutter analyze` completed with 103 issues (mostly infos, one unused `AgentShell` shown-member warning); full `flutter test` passed at +391. These are user-reported results, not independently executed by the assistant. Backend validation, Windows launcher integration, trusted runtime installer/activation/rollback, and real model generation remain unverified/open. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Managed storage Desktop service tests and launcher audit (VALIDATION PENDING)

Added service-level Flutter regressions for managed storage status/setup and failure-code propagation. The macOS launcher passes `MYAGENT_APP_STATE_ROOT`; a Windows launcher/root handoff is still unverified and must not be replaced with a guessed path. Tests are committed but not run by the assistant. Runtime installer, activation/rollback, trusted acquisition configuration, real model generation and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — App-managed storage slice committed (VALIDATION PENDING)

The Native Inference screen now has an explicit setup action for private per-user `runtimes/` and `models/` directories; the backend exposes read-only status and explicit storage setup, and verified HF downloads use the managed model directory. Focused tests are committed but have not been run here. This is **storage provisioning only**, not Runtime installation: the trusted catalog remains review-only, release acquisition config remains `{}`, and runtime download/extraction/health-check/atomic activation/rollback are still OPEN. See [App-Managed Dependency Setup Contract](docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md) and [Validation Log](docs/history/VALIDATION_LOG.md). Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Local GGUF prompt path added (VALIDATION PENDING)

Added an explicit Desktop GGUF file picker and prompt UI, backend `POST /api/v1/native-inference/gguf/generate`, and a no-shell `llama.cpp` CLI adapter using the already-configured executable. A successfully verified Hugging Face download is now selected automatically in the same GGUF runner. The model store must already exist and be configured through `MYAGENT_MODEL_STORE_ROOT`; `MYAGENT_LLAMA_CPP_EXECUTABLE` (or a validated managed runtime) must identify an installed compatible CLI. This implementation starts a CLI process per prompt and does not keep the model resident.

New/updated tests are committed but have **not** been run locally. Real-model loading/generation is not yet proven. This development path does not enable runtime acquisition/install/activation or close Provider Router, packaged E2E, production trust/replay-state, or Phase 25.7 gates. Native Inference / Phase 25.7 remain **OPEN / NOT ACCEPTED**. Contract: `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-10-24 — Phase 25.7 readiness audit (NOT READY / NOT ACCEPTED)

The developer reports both focused Desktop race tests and the complete `flutter test` suite pass; the evidence is recorded in `docs/history/VALIDATION_LOG.md`. This validates the Desktop test suite only. The evidence-based gate review is `docs/roadmap/PHASE_25_7_READINESS_AUDIT.md`.

Release gates remain open: the bundled macOS runtime acquisition config is exactly `{}`; reviewed release trust values and replay-checkpoint provisioning are absent; the schema-v2 parser remains isolated from the signed verifier/loader/catalog and is not locally validated; runtime installation lifecycle, packaged end-to-end acquisition, model loading/generation smoke, and canonical Provider Router integration are not accepted. Keep runtime acquisition, installation, activation, model loading and generation disabled. Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.

---

## 2026-10-24 — Runtime regression test fixtures locally validated

The developer reports the complete backend suite passed (**1873 tests; 5 skipped**) after the runtime regression test fixture fixes in commit `b815eb3db86af5851f76339c1665cdae44c1d7ec`. `compileall` and `git diff --check` showed no errors. The tests were run on a local working tree with other unrelated/generated changes present; this is not a pristine-checkout validation. See `docs/history/VALIDATION_LOG.md`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; runtime acquisition and activation remain disabled.

---

## 2026-10-24 — Runtime Manifest Contract v2 parser (validation pending)

Added an additive typed schema-v2 parser and positive/negative/compatibility test sources. This parser is currently isolated and is not connected to the signed verifier, trusted loader, or catalog endpoint. Tests have not been run locally. Schema-v1 candidates remain non-installable; the empty acquisition config and replay-state gates remain unchanged. No acquisition or activation is enabled. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime catalog installability gate (validation pending)

Catalog candidates are now explicitly non-installable while schema v1 lacks the signed dependency closure, archive format, executable entrypoint, and resource requirements. The catalog endpoint is review-only; installation remains disabled. API tests were updated but not run locally. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime lifecycle Batch A (validation pending)

Added `backend/agent/inference/runtime_resource_preflight.py` and focused unit tests. Added `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md` to define dependency closure, app-managed storage, separate model lifecycle, preflight, consent, verification, staging and rollback. This is not wired to UI/API and enables no download or install. Local test execution remains pending; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — macOS acquisition-config handoff validation update

The developer reports `flutter run -d macos` built and opened `desktop.app`; focused backend API tests passed **7/7**; and `xcodebuild test -project Runner.xcodeproj -scheme Runner` completed with **TEST SUCCEEDED**, with all seven `RunnerTests` passing after changing the test import to `@testable import desktop`. The developer inspected the built bundle and confirmed `Contents/Resources/runtime-acquisition-config.json` exists, contains `{}`, and parses as valid JSON. These are user-reported local results; the assistant did not execute them.

The packaged empty object is intentionally rejected by the bounded resource reader, so the environment handoff remains fail-closed for this placeholder. This does not validate a production trust artifact, release endpoint, replay-state provisioning, or full packaged backend behavior. Keep runtime acquisition, installation, activation, model loading and generation disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

---

## 2026-10-24 — Bounded read and backend fail-closed coverage (VALIDATION PENDING)

The macOS bundle reader now caps the actual resource read at 64 KiB + 1 byte, and backend API tests cover missing and invalid acquisition configuration. The test sources are committed but have not been run. The bundled config remains an intentionally rejected empty object; production trust values are not fabricated. macOS build/tests, backend tests, packaged bundle inspection, and reviewed trust/replay-state provisioning remain open. Runtime acquisition, installation, activation, model loading and generation remain disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — macOS Runtime acquisition-config handoff (VALIDATION PENDING)

The macOS launcher now reads a bounded strict-UTF-8 configuration resource from the app bundle and conditionally passes it explicitly to the backend. The Xcode project includes the reader and resource. The checked-in empty-object placeholder is rejected; no production trust values are fabricated. Seven XCTest cases are added but unrun. macOS tests/build, packaged bundle verification, backend config tests, reviewed release trust artifact and replay-state provisioning remain open. Runtime acquisition, installation, activation, model loading and generation remain disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See ADR-060 and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Runtime acquisition configuration delivery (DESIGN ONLY)

ADR-060 records the intended release-owned configuration handoff for runtime catalog checks. This remains a design decision, not implementation: macOS AppDelegate does not yet pass `MYAGENT_RUNTIME_ACQUISITION_CONFIG`, and no reviewed bundle resource or verified packaging inclusion rule exists. Catalog checks must fail closed; do not fabricate production endpoint/key/trust-domain/replay values. No local tests or packaged-app validation were run in this documentation step. Runtime acquisition, install, activation, model loading and generation remain disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-060) and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

This older design-only entry is superseded by the implementation status at the top of this index. The bounded macOS resource handoff and test sources have since been added; validation and reviewed release trust configuration remain pending.
---

## 2026-10-23 — Bounded metadata streaming validated (USER-REPORTED)

The developer reports 24/24 focused tests passing and `compileall` completing without errors after pulling `ff49a98ef5ec4f7113f27d68c61d2455a27dd4b7`. The suite includes a declared oversized metadata-response regression. This is focused mocked-service/API validation only; no model download, loading/generation, Desktop integration, or Provider E2E is established. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Hugging Face metadata stream-size hardening (VALIDATION PENDING)

The metadata review service now streams responses with a 2 MiB cap and has an oversized-content regression. This change and its updated tests are not yet locally validated; prior 23-test evidence applies to the earlier revision. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Hugging Face review tests validated; API tests added (VALIDATION PENDING)

The developer reports 18/18 passing focused model-source/Ollama/Hugging Face service tests and successful `compileall` on `fa37bed49dd63c5b0e12bcf7994b45ab73d30ea8`. Added three API-level regressions for the Hugging Face review route in `backend/tests/test_native_inference_api.py`; these are not yet locally validated. No download or generation is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Hugging Face metadata review slice (SOURCE ADDED; VALIDATION PENDING)

A read-only pinned-revision metadata review endpoint and mocked tests were added directly to `main`. Local validation is pending; no download or generation is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/NATIVE_HUGGING_FACE_REVIEW.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Ollama discovery validation report and IPv6 follow-up

The developer reports 13/13 focused tests and successful compileall on `867352381d76939fc6d6358f2fbe19de8322cb7a`. A follow-up correction preserves brackets in IPv6 loopback URLs and adds a regression assertion; the updated revision is awaiting local revalidation. No model acquisition or generation is enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Native Inference state reconciliation after source audit

The latest source audit confirms that the macOS backend-supervisor slice is present in desktop/lib/services/backend_supervisor.dart, desktop/lib/main.dart, and desktop/macos/Runner/AppDelegate.swift. The Dart service checks the health endpoint, invokes the native method channel when needed, and waits for readiness; the macOS delegate launches the packaged backend, resolves the per-user Application Support root, and passes MYAGENT_APP_STATE_ROOT and MYAGENT_MANAGED_RUNTIME_ROOT. Older entries below that state the launcher is entirely missing; treat those as historical snapshots, not current status.

This closes the source-existence gap for a macOS process/root handoff only, not its validation or release acceptance. The supervisor is macOS-specific, Desktop tests/analyzer/package acceptance have not been run in this turn, the UI proceeds after the supervisor returns even if not ready, and process/readiness failure-path coverage remains limited. No equivalent Windows supervisor was established. Replay checkpoint provisioning remains explicit and is not performed at startup. Production trust-root/endpoint configuration and secure delivery of the required MYAGENT_RUNTIME_ACQUISITION_CONFIG into the packaged backend remain open; the current AppDelegate environment allowlist omits it. Consent UI, runtime acquisition, model lifecycle, and real provider-routed generation remain open. The developer reports `python -m unittest tests.test_runtime_catalog_check_api` passed 5/5; manifest verification is mocked in the successful-path test. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Runtime catalog check fixture correction (SOURCE UPDATED; VALIDATION PENDING)

The successful-path endpoint test now supplies a concrete `RuntimeManifestTrustStore` instead of a `SimpleNamespace`. This satisfies the manifest loader's constructor type contract while keeping manifest acceptance mocked and preserving the canonical replay-state path assertions. The user reproduced an HTTP 503 with `RUNTIME_CATALOG_TRUST_OR_STATE_REJECTED`; source inspection identified the invalid trust-store fixture as the cause. The correction has not yet been run locally. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Runtime catalog replay-state path alignment (SOURCE UPDATED; VALIDATION PENDING)

The catalog-check endpoint now uses `RuntimeManifestReplayStateOwner.open_existing()` and the canonical `runtime-security/runtime-manifest-replay.json` path. Missing/unsafe state fails before fetching a manifest, and no replay state is created by the endpoint. Focused endpoint regression tests were added; the assistant did not run them. The desktop/backend state-root handoff and release trust configuration remain unresolved, so runtime acquisition remains disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Development backend launch command confirmed (PRODUCTION LAUNCHER STILL UNVERIFIED)

The developer confirms that the local development backend is launched from the `backend/` directory with the project virtual environment active, using `python3 -m uvicorn main:app --host 127.0.0.1 --port 8765`. This matches the Desktop health-check address `http://127.0.0.1:8765/health`. The development launch path is therefore known; the remaining launcher question is specifically how the packaged Desktop application starts/manages the backend and supplies its environment. This user-provided command does not by itself establish production process ownership or an application-support directory contract. Do not guess the packaged launcher, provision replay state at ordinary startup, or enable runtime downloads. No code changed and no tests were run in this documentation update. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Expanded backend-launcher audit (BLOCKED; DOCUMENTATION ONLY)

The repository tree was rechecked on `main`. The root contains only `.gitignore`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and `MYAGENT_PROJECT_RULES.md`; no repository-owned launch/deploy/packaging script or directory was found. The only GitHub Actions workflows are `.github/workflows/backend-ci.yml` (compile + Python unit tests) and `.github/workflows/desktop-ci.yml` (Flutter analyze + tests); neither launches or packages the app/backend. `desktop/lib/main.dart` starts the Flutter `BridgeServer` and UI, and `desktop/macos/Runner/AppDelegate.swift` contains no backend process management. `backend/main.py` defines the FastAPI app and runtime registry but does not invoke Uvicorn or supervise a process. The repository therefore does not identify the actual development or packaged-production backend launcher. No platform application-support API or path-transfer contract can safely be wired until that external/omitted launch owner is identified. No code, dependencies, environment contracts, or tests were changed/run. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime replay-state ownership handoff identified (IMPLEMENTATION BLOCKED)

Repository inspection shows the backend replay-state owner needs an explicit app-state root, but the checked Flutter entrypoint only starts `BridgeServer` and UI; no backend process launcher or environment handoff was found there. Added `docs/desktop/RUNTIME_REPLAY_STATE_OWNERSHIP.md` and proposed ADR-059. Next code slice must identify the real backend launcher and pass a platform-resolved app-support root through it. Do not guess a fallback path or provision replay state during startup. This slice changes documentation only; no tests were run. Runtime acquisition remains disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/00_PROJECT_CONTEXT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/roadmap/CURRENT_PHASE.md`.

---

## 2026-10-24 — Replay-state lifecycle owner (USER-REPORTED PASS; CLEANED REVISION)

The developer reports rerunning `python -m unittest tests.test_runtime_manifest_trust` with **19/19 passing**, followed by the seven-module runtime regression command with **78/78 passing**, after duplicate-definition cleanup. These results are local test evidence for the named modules and are not assistant-run. The replay-state lifecycle owner remains explicit and fail-closed but is not wired into startup. Application state-root composition, reviewed production trust-root/endpoint configuration, and candidate-identity-bound Desktop consent remain open. Startup acquisition remains disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`, `docs/roadmap/CURRENT_PHASE.md`, and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Replay-state lifecycle owner (USER-REPORTED PASS; CLEANUP RECHECK PENDING)

The developer reports 19/19 tests from `tests.test_runtime_manifest_trust` and 78/78 tests across the seven runtime regression modules. These tests ran before cleanup removed a duplicate `RuntimeManifestReplayStateOwner` class definition from `backend/agent/inference/runtime_manifest_trust.py`; rerun the focused and combined commands against the cleaned revision before counting this exact revision as validated. The lifecycle owner is explicit and fail-closed, but is not wired into startup. Application state-root composition, reviewed production trust-root/endpoint configuration, and candidate-identity-bound Desktop consent remain open. Startup acquisition remains disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`, `docs/roadmap/CURRENT_PHASE.md`, and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Config-bound manifest transport (USER-REPORTED PASS; 74 TESTS; ACQUISITION BLOCKED)

The developer reports 13/13 focused `tests.test_runtime_manifest_fetcher` tests and 74/74 combined runtime manifest/downloader/loader/signature/trust/updater/package tests passing. Exact commands and attribution are recorded in `docs/history/VALIDATION_LOG.md`. The validated config now exposes `create_fetcher()` and `fetch_manifest()` to bind transport to its configured endpoint and host allowlist. This is unit-test evidence only; it does not approve production key/endpoint values or establish production config provenance. Application-owned replay-state provisioning and candidate-bound desktop consent remain unimplemented. Runtime acquisition remains disconnected from startup. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/roadmap/CURRENT_PHASE.md` and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Runtime acquisition config validation (USER-REPORTED PASS; 73 TESTS; ACQUISITION BLOCKED)

The developer reports 12/12 focused `tests.test_runtime_manifest_fetcher` tests and 73/73 combined runtime manifest/downloader/loader/signature/trust/updater/package tests passing. Exact commands and attribution are recorded in `docs/history/VALIDATION_LOG.md`. Strict `RuntimeAcquisitionConfig` validation and negative-path tests are now in the repository. This validates parsing only; it does not establish production config provenance or approve a production key/endpoint. Application-owned replay-state provisioning and candidate-bound desktop consent remain unimplemented. Runtime acquisition remains disconnected from startup. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/roadmap/CURRENT_PHASE.md` and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Runtime acquisition gate review (69 TESTS USER-REPORTED PASS; ACQUISITION BLOCKED)

The developer reports 69/69 passing across the runtime manifest fetcher, downloader, manifest loader, signature, trust, updater and package suites; see `docs/history/VALIDATION_LOG.md`. Source review found the trust-store, durable replay-state and updater consent callback primitives, but no approved production trust-root artifact, release endpoint contract, application-owned replay-state provisioning lifecycle, or candidate-bound desktop consent UI. The updater callback is not itself a user-facing consent experience. Runtime acquisition remains disconnected from startup; do not enable automatic downloads. Next: define reviewed release configuration and replay-state ownership, then implement candidate-bound consent integration and fail-closed tests. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/roadmap/CURRENT_PHASE.md` and `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`.

---

## 2026-10-24 — Signed runtime manifest fetcher (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added an isolated bounded HTTPS transport primitive and eight focused tests for detached-signed runtime manifest retrieval. The source/test files have not been run locally. It is not wired into startup or production acquisition and does not establish trust; the approved production public key, release endpoint/host allowlist, replay-state provisioning lifecycle and candidate-bound consent UI remain required. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` and `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Runtime trust and consent integration gate (AUDIT COMPLETE)

A source audit is recorded in `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`. Trust/replay primitives and a bounded HTTPS downloader exist, but production acquisition is not safe to wire yet: the repository paths reviewed do not establish an approved production trust-root/public-key artifact, signed-manifest endpoint contract, private replay-state provisioning lifecycle, or user-facing candidate-bound consent UI. No production key was invented, no startup download path was enabled, and no tests were run for this documentation-only audit. Next: review those release-controlled inputs and then implement/test the explicit-consent acquisition service. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime registry pointer validation (USER-REPORTED PASS)

The developer reports the focused native-inference/runtime-update command passed: 18 tests, and the broader seven-module runtime/inference regression command passed: 68 tests. Exact commands and scope limitations are recorded in `docs/history/VALIDATION_LOG.md`. The three managed-pointer tests are now covered by that reported run. Application startup wiring, runtime manifest check orchestration, consent UI, and Desktop/Provider integration remain unimplemented; runtime acquisition is not automatically enabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Managed runtime registry pointer integration (SOURCE IMPLEMENTED; VALIDATION PENDING)

The backend RuntimeRegistry can optionally resolve an updater-managed llama.cpp executable through a bounded, relative active pointer rooted in a configured install directory. Explicit executable configuration retains precedence; malformed pointers, traversal and symlink pointers fail closed. Three focused tests were added but have not been run locally. App startup wiring, consent UI and acquisition integration remain outstanding; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Host target detection focused validation (USER-REPORTED PASS)

The developer reports `python -m unittest tests.test_runtime_packages tests.test_runtime_manifest_loader` passed from `backend/`: **15 tests in 0.012s, OK**. This validates the focused runtime package and trusted manifest-loader suites only. Accelerator probing, real GGUF generation, runtime download/installation/activation/rollback and Desktop/Provider E2E remain unvalidated. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Host OS/CPU target detector (SOURCE IMPLEMENTED; VALIDATION PENDING)

`PlatformCapabilityDetector.detect_host()` now reads the current host OS and CPU architecture and normalizes them to the runtime target contract. It defaults to `cpu`/`generic` and intentionally does not infer accelerator backend or ABI. Focused tests were added but not run. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Host-detected runtime acquisition (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

ADR-058 now supersedes ADR-057's requirement to bundle a host-specific inference runtime. The installed app must detect OS, CPU architecture and evidence-backed backend capabilities, then select a compatible package from the trusted signed manifest. Download and installation require explicit consent for the exact candidate. The general installer contains bootstrap/trust/consent logic, not a presumed-universal inference executable. Secure staging, health-check, last-known-good preservation, offline behavior and rollback remain required. This batch changed documentation only; no tests/builds ran and the acquisition flow is not implemented.

---
## 2026-10-23 — Runtime packaging audit (AUDIT COMPLETE; IMPLEMENTATION PENDING)

Added `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` based on current desktop packaging and backend runtime source. Observed macOS runner scaffold, no checked-in Windows runner scaffold in the reviewed desktop listing, macOS-only desktop CI, no bundled llama.cpp asset declaration, and explicit-path-only runtime resolution. Proposed initial baseline target policy: macOS arm64, macOS x86_64 and Windows x86_64; none is release-ready until a pinned/provenance-reviewed runtime artifact, reproducible packaging, integrity gate and local validation exist. No tests or builds were run; runtime downloads/installation remain disabled. See the audit document for findings and the implementation sequence.

---

## 2026-10-23 — Bundled baseline runtime and consent-gated updates (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

The agreed runtime lifecycle is documented in ADR-057 and the Native Inference contract: package a known-good baseline per supported distribution; detect host capabilities; check a signed manifest at startup; require explicit consent for a specific compatible update; then download, verify, stage, health-check, activate and preserve rollback. Offline use of the baseline must remain possible when update checks fail. This is target architecture, not delivered implementation; runtime downloads/installations remain disabled.

See `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-057) and `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` §6.6.

---

## 2026-10-23 — Real llama.cpp smoke harness added (LOCAL VALIDATION PENDING)

Added an opt-in test for one real GGUF generation using an already-installed explicit `llama-cli`. It requires explicit local executable, model, total RAM and available RAM settings, and never downloads or installs runtime assets. The harness has not yet been run; a skipped test is not validation evidence. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. Details and command: `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Native Inference adapter hardening (validation pending)

The llama.cpp CLI adapter now drains stdout/stderr concurrently while retaining a bounded prefix and rejects invalid timeout configuration. Regression tests were added, but no local result is available for this new batch. The earlier 60-test PASS predates this change. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Native Inference focused validation update

The developer-reported eight-module backend regression command passed after pulling `main`: **60 tests in 2.022s, OK**. Scope covers the trusted runtime manifest loader, trust/replay, signatures, package metadata, llama.cpp adapter fixture, GGUF planning/metadata, and Native Inference foundation tests. This is user-reported local evidence, not an independent execution. Real-model smoke tests and runtime package download/install/activation/rollback are not validated or enabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Trusted runtime package manifest loader (source implemented; validation pending)

Added `TrustedRuntimePackageManifestLoader` to connect the release-controlled Ed25519 trust store and durable replay checkpoint to existing runtime package metadata validation. It checks signature/freshness/replay, then enforces allowed-host, URL, package-size, platform and ambiguity policy before advancing the replay sequence. Added four focused loader tests. This is source implementation only; the previous 56-test USER-REPORTED PASS predates this loader and does not validate it. No manifest fetch, package download, extraction, installation, consent, activation or rollback is enabled. Multi-process replay writers remain unsupported. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. Validation command and status are in `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Ed25519 Runtime Manifest Verifier (source implemented; validation pending)

Added a side-effect-free verifier for detached Ed25519 signatures over exact manifest payload bytes, with a caller-provided trusted public-key map, strict envelope/schema checks, duplicate-key rejection, payload bounds, UTC validity checks, and caller-provided anti-replay state. Added focused security tests and pinned `cryptography==50.0.2`. The implementation has not been run locally in this session; the test suite is recorded as pending, not passing. There is no durable trust/replay-state manager, trust-root rotation service, package downloader, extractor, installer, consent UI, activation, or rollback. Runtime downloads/installations remain disabled. Native Inference and Phase 25.7 remain open/not accepted. Details: `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Signed Runtime Manifest Trust Contract (design only)

Repository review confirmed that the initial runtime package manifest and its tests are present on `main`. The latest known main commit before this batch was `0788019518b84a20625cbf32894fce190332d28b`; the reported 28-test result was not present in the validation log, so it has now been recorded with explicit `USER-REPORTED PASS` attribution. Added ADR-055 and the signed-manifest trust contract: detached Ed25519 over exact payload bytes, release-controlled trust roots, anti-replay/freshness checks, constrained rotation/revocation, and future download/extraction/staging safeguards. Documentation only; no runtime security code or automatic installation was added. Native Inference and Phase 25.7 remain open/not accepted. See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-23 — Native Inference Foundation (implemented in source; validation pending)

First native-inference foundation batch is present in source: typed inspection/resource/runtime-resolution contracts, bounded approved-root GGUF signature inspection, advisory RAM planning, fail-closed runtime selection, and focused unit tests. No runtime is installed or activated. Local validation is pending; this batch is not accepted. Details: `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`.

---

## 2026-10-23 — Project management and workspace controls (IMPLEMENTED IN SOURCE; VALIDATION PENDING)

Added project metadata update/delete API endpoints and matching Desktop actions. Project deletion removes the canonical JSON record only and explicitly preserves workspace files. Settings now provides a directory picker to persist the default MyAgentWorkspace location without moving existing files. A backend regression test covers metadata validation and file preservation.

Implementation commits on main include `12a64e1`, `87697a8`, `772de34`, `59fbd3e`, `af91919`, `18e7034`, `1e0e3cb`, and `514f0c8`.

Validation is pending: local Python tests, Flutter formatting/analyzer/tests and visual acceptance were not run in this connector-only session. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/backend/PROJECT_WORKSPACE_CONTRACT.md`, `docs/history/CHANGELOG.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Chat-first desktop shell redesign (IMPLEMENTED / VALIDATION PENDING)

Primary Chat now uses a narrow icon rail for New chat, Chat history, Projects and Settings. Workspace browsing and recent tasks were removed from the Chat sidebar; the WorkspaceExplorer pane and “Run task” label are gone from Chat. Provider configuration is routed through Settings, Task History is linked from Projects, and WorkspaceExplorer is placed in project details. Dark teal/cyan styling and chat-first greeting were updated toward the supplied reference. Automated validation and visual acceptance have not yet been run after this change. Project-specific workspace path scoping must be checked because the explorer currently opens the configured workspace root. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Conversation visual acceptance checklist + bridge lint follow-up (VALIDATION PENDING)

Added `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md` and changed two diagnostic string-concatenation expressions in `desktop/lib/services/webview_bridge_service.dart` to interpolation. These are unvalidated source edits: formatter, analyzer, focused/full tests and human visual acceptance still need a local run. Phase 25.7 remains OPEN / NOT ACCEPTED; Provider E2E remains deferred.

---

## 2026-10-22 — First-class Desktop Conversation surface (AUTOMATED TESTS PASS / VISUAL ACCEPTANCE PENDING)

Added `ConversationTimeline` to render persisted user/assistant turns and empty/loading/error-retry states in the main Chat pane. History selection now loads the transcript into Chat instead of a modal. Terminal refresh is scoped to the submitted conversation and only applied if it remains active; New Chat clears transcript state after successful server creation. Implementation commits: `31887ecf0574c8d1bb65dfbf1f162108b0d7021f`, `5e65bc310fa479c9ece5e0368f23ad6a15bc50dc`, `992045b6b643f45752fa22bedb1fff7f2d1eaec3`; test commit `45dc529752ce71086319a32f4076521bc21afb36`.

Developer-supplied local macOS evidence: `flutter test test/widgets/conversation_timeline_test.dart` PASS (3 tests); `flutter test test/screens/agent_shell_navigation_test.dart` PASS (7 tests); `flutter test` PASS (376 tests). After source cleanup, developer-reported local macOS validation passed: ConversationTimeline tests (3), shell navigation tests (7), and full Flutter suite (376). `flutter analyze` now reports 109 informational issues with no warning/error severity shown in the supplied output. Formatter output and visual desktop acceptance remain unverified. No `dart format` output or visual desktop acceptance was supplied. Provider E2E remains deferred until Provider is properly implemented. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Desktop UI source inventory and next bounded slice (AUDIT ONLY)

Inspected the current Flutter screen directory, main app shell, conversation/task service, shared theme/tokens and architecture contracts. Confirmed the primary Chat surface is a request composer rather than an active transcript: selecting history changes the active conversation ID but shows the transcript in a modal, and terminal assistant responses are not rendered as turns in the main Chat pane. A dedicated Native Model Manager, Settings route and full system-resource monitor are not established by the inspected screen files. Recorded source evidence and a bounded conversation-surface implementation slice in `docs/history/NATIVE_INFERENCE_PROJECT_UI_ARCHITECTURE_AUDIT.md` (commit `ccad582a15a62e633cde4d6714259a6a7e8929d2`). No code or tests changed in this inventory step; formatter/analyzer/full Flutter suite and visual acceptance remain pending. Provider E2E stays deferred until Provider is properly implemented. Phase 25.7 remains OPEN / NOT ACCEPTED; Native Inference remains PROPOSED and is not activated as a new Phase.

---

## 2026-10-22 — Validate Conversation ID before task dispatch (IMPLEMENTED / VALIDATION PENDING)

The Task API now returns controlled errors for malformed and missing Conversation IDs and refuses dispatch if the Conversation disappears before the user turn is appended. Added regression coverage; no tests were run locally. Implementation commit: `60f8ae59238a0486586374fd9ce34ad6a044c20e`; test commit: `cfd7da490803e0c18a54c24834b2502bfb643c4d`. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/backend/CONVERSATION_MEMORY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Conversation terminal response envelope correction (IMPLEMENTED / VALIDATION PENDING)

Corrected terminal assistant transcript extraction to support the actual `TaskRunner.get_status()` envelope (`data`) as well as the legacy `response` shape. Added three focused regression tests. Commits: implementation `16d011c111a2a77551500f6ba75b1ba9ccb475a2`; tests `09045ce00aa22664c1046a5e1c5032de47f2f09b`. No local tests were run; the change is source-reviewed only. Phase 25.7 remains OPEN / NOT ACCEPTED. Details: `docs/backend/CONVERSATION_MEMORY_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`, and `docs/history/CHANGELOG.md`.

---

## 2026-10-22 — Conversation memory integration (IMPLEMENTED / VALIDATION PENDING)

Connected the durable conversation store to the existing task lifecycle and Desktop Chat: optional conversation correlation on task submissions, request-ID idempotency, terminal assistant transcript persistence, bounded history injection only after CHAT/QUESTION classification, and Desktop New Chat/history/open flows. TASK/PROJECT execution remains on the canonical TaskRunner/Project boundaries; WebView and Bridge were not modified. A focused idempotency regression test was added but not run. Local validation was blocked because GitHub DNS resolution prevented a checkout; Flutter formatter/analyzer/widget tests and desktop E2E remain unrun. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/backend/CONVERSATION_MEMORY_CONTRACT.md`, `docs/desktop/PHASE19_BATCH3_APP_SHELL_UX.md`, and `docs/history/VALIDATION_LOG.md`.

Implementation commits: `ed76c1813a8e018466a35d5bc706862ffbdcf263`, `6b75b13dee71d6302f0669974f7e8b4d55614e5c`, `2a920d3bcc984c7e28c8faea323385bdc00eb1cf`, `fbd14a9f297dbf1df1d1b1f2cfee90e925d78b32`, `aaff3e7989cf98f04dc106eb9e79670778bfef32`, `a958fd25982b784b1f18c5488d84c15c93479e7a`, `411ebc9fabd75a1ec33ff4da8880d24d0592e66b`, `f5352163b863241bb4ae149ad89b51b42585e2f1`, `5cb1d36567e6d97e02ef342a2d9ca6391f43a953`, `ec9674c235d5958d980887d1f6b55fcc44e1f1b9`, `7feeab120721087ca9aef9bba3e16ae6db1eca97`, `00c0ac7656aa2583e5309a41543d86c7dce44843`. Documentation sync commits: `9abb9fac561ca23d32cd45473e23ac9637af1568`, `0a109ce24c1b0716b2abd6306d317cfcee707249`, `8fd046fe9629f5cb5d9da25fe2be38e19a3fd79d`, `dd4a8eafd12a3b891733dacb36a0651a6d7cacf6`, `bf716be49da526030019d1ca0d73b8cb51374938`.

---

## 2026-10-22 — Conversation memory backend foundation (INTEGRATION PENDING)

Added JSON-backed ConversationStore and registered FastAPI /api/v1/conversations endpoints for lifecycle, transcript messages, and bounded context assembly. Focused unit tests were authored but not run. This is not yet end-to-end Chat memory: Desktop task submission and provider response lifecycle still need conversation ID correlation, exactly-once assistant turn persistence, context injection into the response-only provider interaction, and UI history/New Chat integration. Details: docs/backend/CONVERSATION_MEMORY_CONTRACT.md. Commits include 878754f, 38ecc96, 92930b5, b4cb86a, 893c3a0, f6f7b8e. Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-22 — Chat context and memory audit

Repository source audit found no persistent conversation-level context wired into the inspected Desktop Chat/task-entry path. The UI posts prompts through `POST /api/v1/task` without a conversation ID or explicit turn history. Existing memory abstractions are scoped to mission/task/provider and the provided store is in-process; ProjectContext persists project work state, ProviderSessionStore persists connection metadata, and task history is not a conversational transcript. See `docs/history/CHAT_CONTEXT_MEMORY_AUDIT.md` (audit commit `7a6f2ee04c50bd77a090e3e638c5755d67029598`). No tests or live E2E were run for this source audit; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Projects shared-token alignment (VALIDATION PENDING)

Aligned `ProjectOverviewScreen` semantic text colors with the shared `MyAgentTokens` palette to reduce visual mismatch between the main Chat/task-entry surface and Projects. Project API/lifecycle behavior and Resume Build authorization are unchanged. Commit: `4c802d872ed2997077a2240bbbef749b74ebfb34`. Flutter formatter, analyzer, widget tests and visual desktop validation have not been run here. Details: `docs/desktop/PHASE19_BATCH3_APP_SHELL_UX.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Phase 25 / Project Creation / Native Inference alignment audit

Recorded the cross-contract audit at `docs/history/NATIVE_INFERENCE_PROJECT_UI_ARCHITECTURE_AUDIT.md`. Shared boundaries include Flutter presentation state, FastAPI schemas, Provider Router, isolated request classification, canonical Project Creation admission/approval and ProjectExecutionLoop, ActionProtocol → ActionValidator → ActionExecutor, lifecycle correlation, and platform/resource reporting. Sequencing decision: UI/UX architecture and a validated Flutter shell are a prerequisite before new backend/runtime implementation; WebView/bridge remains unchanged. Do not define or number a new Phase yet: the canonical roadmap says next Phase is NOT DEFINED and Phase 25.7 remains OPEN / NOT ACCEPTED. Native Inference remains PROPOSED; no implementation or validation is claimed.

---

## 2026-10-22 — Native Inference Engine architecture proposed (NOT ACTIVE)

Recorded a proposed Windows/macOS native in-process inference architecture focused on multi-format runtime adapters and memory-aware execution. Normative contract: `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`; ADR-054: `docs/03_ARCHITECTURE_DECISIONS.md`; architecture overview: `docs/02_SYSTEM_ARCHITECTURE.md`; activation gate: `docs/roadmap/CURRENT_PHASE.md`. First proposed runtime is GGUF via llama.cpp; Safetensors and ONNX remain follow-on candidates pending compatibility, licensing, packaging and cross-platform validation. No implementation or tests are claimed. WebView remains out of scope and unchanged. This proposal does not alter Phase 25.7 or the Manual Product Acceptance Gate status.

---

## 2026-10-22 — Completed SSE without semantic payload regression coverage (VALIDATION PENDING)

Added a Desktop bridge regression test for the observed completed ChatGPT SSE shape containing only metadata/content-type/status patches and no framed semantic JSON. The expected behavior remains fail-closed: terminal completion is not a semantic payload. Test commit: `3933c088f459ed66a97697063c02ae8d6f3c06bc`. Documentation commits: validation `334f161d563b27d8d5c6cda6a103ac69fd373954`, changelog `7715816bccbdf684a0a1cdc49f6cb37ee4867026`, bridge contract `04c5e291dc53da10211da3ac4fb73ffa165273d2`, project context `d142e351583d1a1b01c647ea4876a04c1803b21b`. Tests/analyzer have not been run in this environment; the upstream cause of missing semantic content is unconfirmed. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Tesla informational request recovery validated (PASS)

Developer-provided validation log confirms focused backend tests (`47 passed, 3 subtests passed in 0.34s`) and live macOS E2E success for `در مورد ماشین جدید تسلا به من توضیح بده`. Request `7a674d9f-a3f3-4ba5-a7a0-299a77901f67` was recovered as response-only QUESTION with zero operations; task completed with 6584 response characters and Desktop logged `displayed=true`. The focused regression is accepted; this does not by itself close the full Phase 25.7 checklist. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Explicit Persian explanation recovery implemented (VALIDATION PENDING)

Added a narrow backend recovery for explicit Persian explanation requests after both provider classification and the semantic pass abstain. For «در مورد ماشین جدید تسلا به من توضیح بده», the recovery can only create a response-only QUESTION with `operations=[]`; it does not authorize Workspace or application actions, and mixed requests containing an explicit operation do not match. Regression tests were added. Commits: `5a28457fcc05b8e23a781bfa549f72cf4c3c2307`, `edd5ee62193e760595bbde965596dbf77191d970`, `59c73627d991caefd66b072dba7d5044fa12359f`. Local backend tests and live macOS E2E have not been run after this change. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Tesla information-request classification correction (VALIDATION PENDING)

The request `در مورد ماشین جدید تسلا به من توضیح بده` passed Desktop semantic-frame validation but backend admission rejected it as ambiguous/below confidence. The client log does not reveal which backend classifier pass abstained. Both the isolated first-stage classifier and full semantic-graph prompt now explicitly classify the request as QUESTION, treat model/year uncertainty as factual uncertainty, and state that no application operation is implied. Regression assertions cover both prompt paths. Local pytest and live macOS E2E remain pending; this is not a confirmed runtime fix. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Semantic framing regression follow-up (RE-VALIDATION PENDING)

User-run focused bridge service tests passed, but the full Flutter suite reported four semantic framing failures and `flutter analyze` reported 110 issues (predominantly infos, plus one warning). The failing fixtures used unframed semantic JSON despite the mandatory matching request-token frame. Tests now assert rejection of unframed JSON and use framed fixtures for lifecycle and fresh-DOM fallback cases. Test commits: `890744621168f89a517e9b9ea899fad4ee80c24d`, `e80e0c442d8a3a67c4c77f2e8969f92b94c82397`. These changes have not yet been rerun locally. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Provider Network/SSE correlation hardening (VALIDATION PENDING)

Fetch and XHR capture now carry bridge request ID/capture-generation guards; mismatched snapshots are rejected and overlapping turns in one Provider WebView fail fast as `provider_session_busy`. This preserves the existing terminal and semantic/action validation boundaries without retries or remote JS. Implementation commits: `3b0c7edc863e846574dfb933212bc3e5df350fd4`, `978f9b347ddaa1cc8c99e970cb856806fef8cf16`, `7be9606613d1e1b21fe943eda74102486f687ea9`, `5330fd63ff4c73a7e1dd03c5230460367bef2a5c`, `f19a950b8473b4e135883aab3b06209822b82a94`, `d62a5de9ab4b3ef045a442350e9e9335f9a6c431`; tests: `8ab5bd841682a1a4d26abdb5163b00cb25e08a49`. Local validation and macOS E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Duplicate active Provider request identity (VALIDATION PENDING)

A duplicate active `/send` using the same `request_id` is rejected before Provider submission to preserve cancellation and cleanup lifecycle semantics. Commits: implementation `d00fcaa2faa16b053325464220062d83b834d748`, regression test `0d35165334fbc27ccf8fcc1aad320235a1c6f47b`. Local formatter/tests/analyzer and live macOS E2E are pending; cloning was blocked by DNS resolution. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Provider lifecycle terminal-reason follow-up (VALIDATION PENDING)

The bridge now preserves concrete early failure reasons through cleanup and maps early timeout/cancellation to the corresponding terminal lifecycle state. Commits: `075d40a42b6a4d86eb9584bd3b31bc0ac384f9b8`, `83217e6b8980f2135f124b8db8f77aab9f9320e3`; regression test: `4363ad5a58e79c1f587f5a9629b5533706e08aef`. Local Dart/Flutter validation and live macOS E2E remain pending; repository cloning was blocked by DNS resolution. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md` and `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md`.

---

Implementation evidence: lifecycle state machine and bridge wiring `27e938de8cf3fefff7cb616bf7b28a414f9a0f2d`; explicit state event typing `89f8a2370262b329a17da7c2caa31e249f1807ae`; request identity and timeout propagation `ebad947bf09d4b33673d95e199d6a344965da671`; docs `ea6f05de8926423ae720cfc5f005a044621fed68`. Local formatting/tests/analyzer and live macOS E2E are not run. JSChannel push and remote config are not yet implemented. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-22 — Correlated Provider response lifecycle (VALIDATION PENDING)

The Desktop bridge now has a typed per-request lifecycle contract with ordered events and terminal-once semantics. Existing ChatGPT Fetch/XHR/SSE remains preferred; MutationObserver remains a guarded fallback. No automatic retry is performed after uncertain provider submission. Local Flutter validation and live macOS E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED. See ADR-053 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-22 — Response-only task failure localized to bridge marker contract (VALIDATION PENDING)

User E2E request `ca5292dd-9d52-4159-a00e-b370237c3894` extracted 4,326 characters from a completed ChatGPT SSE stream, while Flutter received task status `failed` and a zero-length result. The backend response-only bridge previously rejected any answer lacking in-band request markers. A guarded fallback now accepts unframed text only with exact bridge-envelope `request_id` and `provider` matches; uncorrelated/mismatched payloads remain rejected. Implementation commit: `d6884bf47b902253c3b13543ddd0421bdcfc9f3b`; regression tests commit: `99a0ed5cc9a02ac36f4fb1a55afc29af216f7f64`. Local backend validation and live macOS E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---
## 2026-10-22 — Low-confidence CHAT fallback correction

Follow-up inspection found the Persian response-only fallback was evaluated before confidence projection. A raw CHAT label with confidence below the threshold becomes AMBIGUOUS only inside `Phase25IntentResolutionBoundary.resolve`, too late for the old fallback condition. The fallback now checks the projected kind and has a regression test for low-confidence CHAT. This path is response-only with no operations. Commits: `56b4d39722ba6d9d18c6a8cd142cb1b4875c77d4`, `daf4c7656ab8bf94450c461cdf2b74f13b274921`, `79c2325890b5b5e371c091f08efef4776dfd63be`.

## 2026-10-22 — Persian recipe classification abstention fallback (validation pending)

Latest user-provided API response for request `acdc175c-6394-4837-b1e8-5ba4d8d9b356` failed at admission with `Natural-language intent is ambiguous or below the admission confidence threshold.` The user had already shown Flutter receiving and accepting the semantic frame; this backend rejection is the next concrete blocker.

A narrow fallback now routes explicit Persian recipe/content wording (e.g. `طرز تهیه` plus `ارائه کن`) to response-only CHAT only when the provider returns AMBIGUOUS. It supplies an empty operation list and does not authorize actions. Regression test added. Commits: `aa6b55b920e2fad4f3af71132bf3d5b477a2e2ca` and `2f3fa162e29707ad698f5e687ab2b54300e6a9b9`.

Local tests have not been run by the assistant. User-run focused tests and the real Stage A → Stage B Flutter E2E are required. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-21 — Response-only classifier prompt correction (validation pending)

The latest user-run E2E reached a valid semantic frame and JSON body but backend admission rejected the request as ambiguous/below confidence, so no Stage-B response-only Provider call was queued. Updated the provider classification prompt to explicitly classify recipes, formatted direct answers, and accompanying in-chat images as CHAT/QUESTION unless a concrete application operation is requested; added a regression test for the exact Persian chocolate-cake prompt. Source commit: a1cf5f809a727d29481262d81ae1b46bb6e57c8e; test commit: 266afab11b902b5c0930cd696e4cd5d2429a0e57. Contract, changelog, and validation log were updated. No local pytest or live macOS E2E has run after this change. Phase 25.7 remains OPEN / NOT ACCEPTED until the focused tests pass and the actual Stage A → fresh Stage B → final response is displayed. See docs/history/VALIDATION_LOG.md.

---

## 2026-10-21 — Guarded recovery for prefixed semantic extraction (validation pending)

A live macOS run showed a complete SSE capture with a terminal END token, but the extracted semantic candidate had a non-JSON prefix before the first object opener. Desktop recovery now parses the first JSON object through the terminal END marker while rejecting prefixes containing semantic frame markers; backend request-token correlation remains required. Regression coverage added. Source commit: 936208595dbd823f33b92e036306f1b6143e544c; test commits: 54ec3828e2cfda4dc232c4b07801b3642569e021 and 7a257ab43d3eef0954a55e677aa5d5ff864d2f7e. Local formatting/tests/analyzer and live E2E are not yet validated. Phase 25.7 remains OPEN / NOT ACCEPTED. See docs/history/VALIDATION_LOG.md.

---

## 2026-10-21 — Semantic frame extraction recovery follow-up (VALIDATION REQUIRED)

The semantic BEGIN-marker recovery now accepts a valid END token at the end of the extracted candidate even when SSE reconstruction has concatenated it directly to the JSON body. It validates the complete JSON object and required semantic fields before rebuilding the canonical frame; request-token correlation remains mandatory. Regression coverage uses the user-supplied token c796eb0f09252cc34448. Local Dart/Flutter validation and live macOS/backend Stage A → Stage B E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED. See docs/history/VALIDATION_LOG.md.

---

## 2026-10-21 — Semantic recovery extended to latest_sse fallback (validation pending)

The latest user-run E2E still failed because the admitted candidate was extracted from `latest_sse`, not the `semantic_sse` field where the first guarded recovery had been installed. The same fail-closed recovery is now applied to the fallback, with a regression test. Source commit: `1e7f4fce76c80406947513161ecdecc19c6123d4`; test commit: `19ce751b2586eac080f481dbb93ebddd806b74fa`. Assistant has not run local validation. Phase 25.7 remains OPEN / NOT ACCEPTED until local tests and the full live macOS/backend Stage A → fresh Stage B E2E pass.

---

## 2026-10-21 — Guarded semantic frame recovery implemented (validation pending)

The Desktop bridge now restores a missing leading semantic BEGIN frame only for a complete, valid, non-template classification JSON body with a syntactically valid END marker. It preserves the JSON body and END token, and backend request-ID correlation remains mandatory. Regression tests were added but not executed by the assistant. Local formatting, Flutter tests, analyzer, and live macOS/backend E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/02_SYSTEM_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-21 — Semantic diagnostic follow-up commits (validation pending)

The validator's metadata-only rejection diagnostics and the correlated CHAT-envelope regression fixture were corrected in commits `453e52aa10ad020eb21ec9ff08b2f0f3c51798bb` and `2adb7e137babb804872592bb5ea2d4a0aa58c859`. No local tests have run after these changes; real macOS/backend E2E remains pending and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Live macOS E2E failed at semantic admission (diagnostics added; validation pending)

User-run output shows a complete ChatGPT SSE capture and a semantic candidate, but the Desktop bridge rejects it as `semantic_candidate_invalid` and publishes an empty response. The expected second fresh-conversation CHAT interaction did not occur. Added metadata-only rejection diagnostics and a correlated CHAT-envelope regression test in commits `751f5ee9299edde20db43be11dd109eec19cb541` and `62e61933bc85404f179d01d59e856546c022aaeb`. No post-change tests or E2E have run; this is not a confirmed fix. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — User-reported Flutter validation update

User-provided macOS output confirms the named planning-envelope regression test passed, the full `webview_bridge_service_test.dart` file passed (19 tests), and the full Flutter suite passed (354 tests, no failures shown). `flutter analyze` reported 73 info/warning issues, so analyzer cleanup remains outstanding. These are user-run results. Real macOS application/backend E2E is not evidenced and remains pending; Phase 25.7 stays OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Desktop planning envelope regression test corrected (VALIDATION PENDING)

Repository review found the failing assertion conflated Markdown extraction with network admission: extraction accepts a single versioned JSON envelope, while network admission requires matching request-specific Project BEGIN/END markers. The regression test now asserts those behaviors separately and preserves rejection of unframed network responses. Production code unchanged. Test commit: `ac599a2003c5aa625fc12c68c6939ffc4695fae6`. Local Flutter validation, analyzer, and real macOS E2E are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Full backend suite follow-up: visibility evidence replay guard (VALIDATION PENDING)

The user ran `python -m pytest -q` from `backend/`: **1694 passed, 4 skipped, 99 subtests passed, 1 failed**. The failure showed that a duplicate visibility-evidence submission after successful verification was reported as `not_pending` instead of `already_complete/evidence_already_consumed`. The fix on `main` retains bounded completed-token tombstones and clears a prior tombstone when a new verification lifecycle starts with the same request ID. Source commits: `5e9ade92d02d9f225829e78431b3e6927e3ff174`, `e07883c2f6bc97c6eed939ed54092fc0269e1c87`; token validation precedes completed-state reporting while a challenge remains in memory. Post-fix local validation is pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Focused backend regression validation PASS

The user reran the four focused backend suites after the project identity routing fix and reported **112 passed, 3 subtests passed, 0 failures in 0.37s**. This is user-reported local evidence for those suites only. Full backend suite, post-change Flutter/Dart validation as applicable, and real macOS E2E remain outstanding. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — File-backed Project routing correction (VALIDATION REQUIRED)

The latest user-reported four-suite backend run reached 110 passed / 2 failed / 3 subtests passed. Both failures came from valid file-backed Project graphs being routed to existing-workspace execution before canonical project admission. The boundary now preserves Project planning when the graph has an explicit project label or consistent file-operation root, while rootless artifact tasks can still target an existing workspace. The source fix is committed on main; local retest is pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic admission regression corrections (VALIDATION REQUIRED)

The PROJECT route now distinguishes production's minimal classification result from compatibility interpreters that return a complete semantic graph. Complete graphs pass through canonical application-intent validation before planning; contradictory identities and unsupported operations fail closed, while bounded artifact/UI work targeting an existing workspace returns to the ordinary execution path. The provider-registry regression now tests the classification API with request-specific framing. User-reported pre-fix baseline was 101 passed / 11 failed across the four focused backend suites. Post-fix local tests are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Request-correlated fresh conversation and response framing (VALIDATION REQUIRED)

The Desktop bridge now tracks pending post-classification fresh-chat resets per provider/request pair and applies them before response-only, task semantic-resolution, and project-planning stages. CHAT/QUESTION responses and PROJECT planning outputs use request-specific BEGIN/END framing, validated and stripped without rewriting the body. PROJECT routes directly from classification to the dedicated planner. Source and regression tests are committed on main, but no local tests, formatting/analyzer, or live macOS E2E were run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Classification, answer, and Project planning interactions separated (validation required)

A dedicated first-stage request classifier now asks only for the request type. CHAT/QUESTION returns the minimal internal classification and proceeds to the response-only Provider interaction with the original prompt, allowing the Desktop bridge to reset to a fresh conversation between stages. Regression tests cover classification prompt scope and request-specific markers. TASK still uses a separate structured semantic resolver after classification. PROJECT routes directly to the dedicated Project-planning template with request-specific framing; CHAT/QUESTION answers are also framed and extracted without semantic JSON conversion. No local backend tests or macOS E2E were run for this batch. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Second semantic framing defect found; retest required

The second user-reported macOS E2E failed with `network_acceptable=false`, `semantic_candidate_invalid`, and an empty bridge response. The validator had attempted to JSON-decode the complete framed response after the previous change preserved BEGIN/END markers. It now validates the JSON body between matching request-specific markers while preserving the frame for backend correlation validation. Regression tests cover matching and mismatched tokens. Commits: `10f82a32c2bf956bb75d87bdbdffe9f8e16bc6de`, `5fd691a62dec38e1268e77dee7618841e93491c3`, `4c6bbc6f342c26daec1b5ae05656af69daff457b`. The user reports 70 existing Flutter tests passed before this second fix; validation after this fix and live macOS E2E remain pending. NLU JSON describes intent and is not the actual user-facing recipe; CHAT/QUESTION response generation must be traced separately. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic framing regression localized; Desktop bridge fix committed

The latest user-reported macOS E2E captured a complete 35,844-character ChatGPT SSE stream and extracted a semantic JSON candidate, but the backend rejected it as `semantic_response_markers_missing`. The semantic extractor returned only the 980-character JSON object while the response-text extractor reconstructed 1,061 characters, indicating the Desktop bridge stripped the request-specific BEGIN/END markers before backend validation. The bridge now preserves the full assistant response for semantic admission; a regression test covers exact marker preservation. Commits: `5db2bbdd579ad1b70fa969375ef58fcf1accfec6`, `aa7ec923f07cd96b75604e6a5b51ba8a7ee5dded`. The user reports the focused backend suites passed 15 tests before this bridge fix; Flutter validation and live macOS E2E after the fix are still pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Live semantic_admission still fails; reset verification strengthened

The latest user run reports 68 semantic extraction tests and 19 bridge tests passing, but live macOS semantic_admission still captures six valid terminal SSE events without a semantic contract; backend returns semantic_payload_missing. The prior New Chat helper did not verify the old conversation had actually been left. The bridge now checks conversation identity and visible message count before treating reset as successful. Source commit: 2b6ef0f7ef3e7b4ee81b496a4d92d6a958cf1ae6; regression test: 8baeea3008ad96af9ccb99f65180832b067267d1. This is a targeted lifecycle guard, not a confirmed end-to-end fix. Retest required; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — ChatGPT CHAT SSE extraction follow-up (validation pending)

The extractor now handles string-valued v events without operation/path metadata after an assistant content patch, limited to CHAT/QUESTION. Implementation commit 6368b20a3065d6f05e6cad6f2587751084aa5c25; tests and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic admission E2E failure; isolation mitigation committed (VALIDATION PENDING)

Latest user-reported macOS run captured a terminal 2,255-character SSE stream with 6 valid JSON data lines, but no semantic contract candidate; event metadata included `model_editable_context` and assistant `code`. Backend rejected the empty semantic response as `semantic_payload_missing`. ChatGPT now attempts a fresh conversation before semantic admission and retains the separate fresh conversation before user-facing CHAT/QUESTION. This is a mitigation, not proof of root cause. Source commits `faa48e3750c946834a64cbafbe0d4e1e997c82f2`, `f516bd565745bd8c972944255eaa5e6686a27c45`; test `0dca89c81e7b3cb83c63262d9c6beb2820cffad3`; docs `a515b10c83e5043baadbbbbe2680ee4c62a7d997`, `1203517e9c4fc4b2ba9c316bd9645fd66db3b444`, `d03ff9f1488da4bffdb3b5a315fd5ab1e34e31a5`. Local tests/format/analyzer and new macOS E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Local focused extraction test PASS; analyzer findings remain

User reports the focused `webview_bridge_service_semantic_extraction_test.dart` suite passed all 66 tests. `flutter analyze` completed with 65 warning/info findings and no errors shown in the supplied output. This does not establish live ChatGPT extraction correctness; the next macOS E2E must supply the SSE delta-reconstruction counters and confirm the full final answer is displayed. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-21 — Next-step instrumentation for 78-character ChatGPT extraction gap

Added privacy-safe, metadata-only diagnostics around ChatGPT CHAT/QUESTION SSE reconstruction, plus a focused regression test. The next macOS run will show data-line count, string-event count, fragment eligibility after the first assistant content patch, content-patch count, nested/terminal patch-batch counts, and reconstructed length—without logging actual response text. This narrows the remaining extraction gap but does not claim to fix it. The exact raw SSE payload was not included in the user-provided logs; local Flutter validation and a repeat macOS E2E are still required. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## ChatGPT response completion gate — 2026-10-21

Implemented a ChatGPT-specific lifecycle gate for `CHAT`/`QUESTION`: the bridge waits until the request-correlated SSE capture is available and terminal before evaluating network extraction or DOM/body fallback. This prevents stable intermediate UI text, thinking/tool deltas, and media-generation prompt fragments from being treated as the final answer. Added focused regression tests for completion gating and mixed string-delta/nested terminal-patch shapes; added ADR-051 and synchronized Desktop/provider contract docs. No local formatter, Flutter test, analyzer, or live macOS E2E was run by the assistant. The latest user-provided trace's separate mismatch (15,496 captured characters versus 78 extracted characters) remains unproven fixed until the exact event payload can be replayed. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## CHAT SSE extraction follow-up — 2026-10-20

The latest user-provided macOS trace shows the semantic-admission step succeeds, but the real CHAT stream extracts only 59 characters and is correctly rejected by the response-only boundary. Code review found that the shared extractor stopped collecting serialized string deltas when an intermediate prefix became valid JSON, truncating later CHAT/QUESTION content. Added a CHAT/QUESTION-only opt-in to continue collecting those deltas after the first assistant content patch, with a focused regression test; planning/execution retain the stricter behavior. Implementation/test commits are listed in `docs/history/CHANGELOG.md`. Formatter, focused test, broader test suite and live macOS E2E are not yet validated. Phase 25.7 remains OPEN / NOT ACCEPTED.

## Local renderer validation — 2026-10-20

User reports `flutter test test/widgets/rich_response_renderer_test.dart` passed all 13 tests. The subsequent `flutter analyze` completed with 50 warning/info findings (2 warnings, 48 infos), with no errors shown in the supplied output. The remaining warnings are at `desktop/lib/services/bridge_server.dart:52` (testing-only API visibility) and `desktop/lib/services/webview_bridge_service.dart:2082` (unnecessary cast). Broader test suites and live macOS E2E are still pending; Phase 25.7 remains OPEN / NOT ACCEPTED. Validation details are recorded in `docs/history/VALIDATION_LOG.md`.

## Renderer validation follow-up — 2026-10-20

User's latest run now fails only because the Markdown table test expects exactly one horizontal `SingleChildScrollView`, while the widget tree contains two. Relaxed this structural assertion to `findsWidgets`; local rerun pending. Commit: `2ac4d3017d55e0610b662ebf73134b28b184e758`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## Renderer follow-up — 2026-10-20

The next user-reported test run passed the previously failing markup tests and narrowed the remaining two failures to exact fenced-code text finders. The code block keeps a trailing newline from the fence; test assertions now match `SelectableText.data.trim()`. Commit: `b44c871b1e588fd710ef4436cca5ce3eb8cccedc`. Awaiting local rerun; Phase 25.7 remains OPEN / NOT ACCEPTED.

## Latest Desktop renderer follow-up — 2026-10-20

Addressed user-reported renderer test failures by recognizing raw HTML and supported DIL tags as rich content, ensuring they go through sanitization/normalization rather than falling back to plain text. Updated the table/fenced-code test for the renderer's intended selectable code-block behavior. Commits: `52404fbfcadd5ec084f8281e472a116989ca6f9e`, `3df9db38c80c1574b2aa6fb766d6bb02fc9ab522`. Local post-fix tests and analysis are pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Fix malformed Markdown detection regex (LOCAL RETEST REQUIRED)

User's latest local run showed `containsRichMarkup` throws `FormatException: Unterminated group`; the focused renderer tests consequently fail, and `flutter analyze` reports 53 issues including the invalid regex. Closed the missing group in commit `0d235470be78a29941daa7fe6ba07430e14ebb60`. Re-run formatter, analyzer, and focused widget tests after pulling. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Rich renderer regression follow-up (LOCAL RETEST REQUIRED)

Local focused tests found Markdown table content was not routed through HTML rendering and the fenced-code test fixture contained literal `\\n` text rather than line breaks. Fixed table detection and the fixture in commits `dbf6cd3f638cb7d0e1412ae5bdd569efb6baf96c` and `d1d1b8bcaeb6e8bf6bbcfd071211f0fb79e27a47`. Re-run formatter, analyzer, and focused widget tests locally. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Rich response images and file cards (LOCAL VALIDATION REQUIRED)

Enhanced RichResponseRenderer with bounded image rendering, loading progress, readable failure fallback, and file metadata cards that expose links only when an explicit safe URL exists. Added widget regression tests. Commits: 89d948460483cb58c003eb825faee13ab809b4c1, c9b56bef1e2a0756da85473dd989d86f76da3c62. Flutter tests, formatter, analyzer and live macOS E2E have not run; Phase 25.7 remains OPEN / NOT ACCEPTED. See docs/history/VALIDATION_LOG.md.

## 2026-10-20 — Dedicated fenced code blocks (LOCAL VALIDATION REQUIRED)

Extended `RichResponseRenderer` to render fenced Markdown code as dedicated Flutter widgets with language label, selectable monospace source, horizontal scrolling and copy action. Added widget regression coverage for the code block and surrounding prose. Commits: `10595eeb04ea869553a2d6c082d44956492ea0bb`, `9cd1bdea2fbefb577c6fdf94a296f17f6740eeec`, `228bbf55675420c1cf82faae407ac61e720617ba`, `10e287d7483612a32bb3020dc14b8beaa1392619`. Tests/format/analyzer/macOS E2E not run due unavailable local checkout; see validation log. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Rich response renderer presentation polish (LOCAL VALIDATION REQUIRED)

Improved the existing Flutter `RichResponseRenderer` styles for typography, headings, links, blockquotes, lists, code and tables, and added a focused regression test. No third framework was added and FastAPI/API contracts were unchanged. Remote commits: `401d2564b362a7bc8916a13b3c0d40861e3d3ff1` (renderer), `3a3bc179f0228fa69a305c92986e832c6807a283` (test). Local formatter, tests, analyzer and macOS E2E were not run because the environment could not resolve github.com for a checkout. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Project Creation admission regression tests (LOCAL VALIDATION REQUIRED)

Added `backend/tests/test_project_creation_admission.py` for admission materialization, stopping at `planning_review_required`, identical retry behavior, and rollback after injected materialization failure. Updated `docs/02_SYSTEM_ARCHITECTURE.md` and `docs/history/CHANGELOG.md`. These tests have not been executed locally; this is implementation/test authoring, not validation evidence. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — TaskService log-redaction follow-up (USER-REPORTED FOCUSED TEST PASS)

After sanitizing TaskService response and exception logs and adding an echoed-prompt regression test, the user reports `flutter test test/services/task_service_test.dart` passed all 27 tests. This is focused user-reported evidence only; formatter, analyzer, broader tests, and live macOS E2E remain outstanding. Commits: `1dfbab39984bb8dafdda83d18d6a9ade9cec9a95`, `622022bbe040b26e451f3bc57599183d60ace63c`, `3fa70a3a6210f8fd39694665466285afc8942a48`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — TaskService prompt logging privacy fix (USER-REPORTED FOCUSED TEST PASS)

TaskService now logs prompt character counts rather than raw task text in the `TASK SEND` and `TASK QUEUE` diagnostics. A regression test captures `debugPrint` output and checks that a sample prompt is absent while the length diagnostics are present. The user reports `flutter test test/services/task_service_test.dart` passed all 26 tests. This validates only that focused test suite; queue response/error messages remain logged and broader privacy review, formatter/analyzer, and live macOS E2E are still outstanding. Commits: `c9c1a41e6ef5c71b07a6a909da484a1e5719cb46` (implementation), `711c81da1afe03f138e63764705415102e51d505` (regression test). Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — TaskService prompt logging privacy fix (USER-REPORTED FOCUSED TEST PASS)

TaskService now logs prompt character counts rather than raw task text in the `TASK SEND` and `TASK QUEUE` diagnostics. A regression test captures `debugPrint` output and checks that a sample prompt is absent while the length diagnostics are present. The user reports `flutter test test/services/task_service_test.dart` passed all 26 tests. This validates only that focused test suite; queue response/error messages remain logged and broader privacy review, formatter/analyzer, and live macOS E2E are still outstanding. Commits: `c9c1a41e6ef5c71b07a6a909da484a1e5719cb46` (implementation), `711c81da1afe03f138e63764705415102e51d505` (regression test). Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — CHAT response route audit (DIAGNOSTICS ADDED; E2E PENDING)

Repository review confirms CHAT/QUESTION requests use the response-only provider path, not Action parsing. The user-reported 123-byte meta-response is not yet attributed to the provider or the SSE extractor. Backend intake/routing now logs prompt length, a short SHA-256 fingerprint, intent, and route; Desktop logs WebView-submit metadata and prompt length. Neither logs prompt content. See `docs/00_PROJECT_CONTEXT.md`, `docs/protocols/PROVIDER_CONTRACT.md`, and `docs/history/VALIDATION_LOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Rich response renderer regex fix (LOCAL VALIDATION PENDING)

A user-local renderer test run exposed `FormatException: Invalid group` from an inline `(?m)` modifier in Dart RegExp. The renderer now uses `multiLine: true`; rerun the focused Flutter tests and formatting/analyzer locally. This source change is not yet validated and Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Fail closed on malformed semantic payloads in CHAT result display (IMPLEMENTED; VALIDATION PENDING)

The latest user retest showed partially escaped semantic admission fields leaking into the Result UI. TaskExecutionViewer now rejects malformed/truncated internal semantic payloads based on distinctive schema keys, avoids choosing a nested response if it is also semantic data, and normalizes observed transport-escaped newline/space entities. Regression tests were added for both cases. Assistant-run tests and live macOS E2E are not available in this change session; the source fix is provisional pending local validation. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Detect generic ChatGPT Stop control during sequential CHAT submission (IMPLEMENTED; E2E RETEST PENDING)

- Latest local macOS trace: `flutter test test/screens/task_execution_viewer_test.dart` reported `+11: All tests passed` (so the focused widget test did not fail). The live E2E did fail: semantic admission succeeded, but the following CHAT request emitted no conversation request (`request_count: 0`, `latest_sse_length: 0`) and ended with `CHATGPT SEND NOT CONFIRMED`.
- The send snapshot showed the composer form's active button had `aria_label: Stop`, while `isProviderGenerating()` only recognized specific test IDs and labels such as “Stop generating” / “Stop streaming”. Thus the UI's active generation state was not recognized, allowing the bounded Enter fallback to run while a Stop control was visible.
- Updated the busy-state detector to include stop-related test IDs and generic `aria-label` / `title` values (including plain “Stop”), so the CHAT submit routine waits for the prior provider turn to become idle rather than sending into an active generation.
- Implementation commit: `3bf0f1cf3f8198b5a3d92a1c9580510d6a7baac1`.
- The assistant did not run Flutter tests, formatter/analyzer, or live macOS E2E. Run `flutter test test/services/webview_bridge_service_test.dart` and `flutter test test/screens/task_execution_viewer_test.dart`, then repeat the real macOS CHAT request. Acceptance requires a new non-`/prepare` conversation request and a visible plain-text answer. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Handle nested CHAT response envelopes (IMPLEMENTED; RETEST PENDING)

- User's latest macOS trace confirms semantic admission JSON and a separate successful plain-text CHAT capture (459 bytes), but the visible result remained the semantic JSON. The prior widget test covered a flat response envelope only and did not reproduce a nested response wrapper.
- Updated TaskExecutionViewer to recognize response-only status/interaction kind at either supported response-envelope level and to prefer a nested final answer when the direct response result is the versioned semantic-admission JSON. Added a widget regression test for this nested shape.
- Desktop code commit: e14e650e59a9491d9ebf46d852933ebdcc56bce9; Dart import-order follow-up: bd2ba8f59868e448cd4871f218e64b3f2e43bded; regression test commit: addde1e9e2d0d045af735887f0b9c32e2b94d415.
- The assistant did not run Flutter tests or macOS E2E. User's previously reported `flutter test test/screens/task_execution_viewer_test.dart` PASS predates this latest change and does not validate the new regression. Retest the focused test and a real macOS CHAT request; inspect the returned task `data.response` shape if JSON is still displayed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Prefer final CHAT answer over semantic-admission payload (IMPLEMENTED; RETEST PENDING)

- User-provided macOS E2E logs show both stages succeeding: semantic admission returned a valid CHAT envelope, then the real kind=chat network response was extracted and accepted. The reported UI content was the semantic JSON rather than the requested one-sentence answer.
- Root cause in TaskExecutionViewer: data.execution.result had precedence over the response-only data.response.result, so retained semantic-admission content could mask the final CHAT/QUESTION response.
- Updated result selection to prefer the response-only result when the task envelope is response_completed or the response identifies interaction_kind as chat/question. Added a widget regression test with semantic JSON in execution.result and a final Persian answer in response.result.
- Code commit: ceada292d20812013fee7d3bb67459d35a4dfbc8; regression test commit: 365a71d713b2029ec32029ef694c2ed0a60f553b.
- The assistant did not run Flutter tests or macOS E2E. Run flutter test test/screens/task_execution_viewer_test.dart from desktop/, then repeat a real macOS CHAT test and confirm the final sentence is shown instead of semantic JSON. Phase 25.7 remains OPEN / NOT ACCEPTED pending local retest and remaining acceptance evidence.

## 2026-10-19 — ChatGPT CHAT submit transport confirmation (IMPLEMENTED; VALIDATION PENDING)

The latest Desktop trace showed semantic admission succeeding but the subsequent CHAT send producing no conversation SSE and timing out after 60 seconds. Send diagnostics showed form-request-submit, no usable send target, and only conversation-prepare requests. The bridge now confirms that a new /backend-api/f/conversation request appeared after submission; if not, it issues one bounded Enter fallback. CHAT/QUESTION observation fails fast with send_not_confirmed after 12 seconds when no conversation request exists, instead of waiting the full response timeout. Commits: ee25219a568b4656d3170ee8ffd36536eb0421a1, 5885fa9efb68c3088ebe55f5f88579066fa8aefe. Assistant has not run Flutter tests, formatting/analyzer, or live macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — macOS hidden WebView zero-viewport follow-up (IMPLEMENTED; VALIDATION PENDING)

The user retested the prior full-size hidden-WebView change and supplied evidence that CHAT still failed at `input_not_found`: `innerWidth=0`, `innerHeight=0`, `document.visibilityState=hidden`, and a zero-width composer candidate 80,522 px tall. This disproves acceptance of the previous correction. A new hypothesis-driven change removes `Opacity(0)` and paints full-size, pointer-ignored provider views behind the app's visible child, which is painted last. `AIWebView` no longer applies opacity in its hidden branch either. Commits: `4a83589c69e931b81f9edeb60047ae62368848fe`, `4a21b421631cb1cc2d5313b8445815050e4f11c0`. No tests or live E2E were run by the assistant. Validate real WebKit viewport/composer and response before acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Hidden ChatGPT WebView viewport correction (IMPLEMENTED; VALIDATION PENDING)

- Root cause from real Desktop diagnostics: ProviderRuntime wrapped hidden provider WebViews in a 1x1 SizedBox; WebKit consequently reported a 1x1 viewport and ChatGPT's composer had zero width / extreme height. The task was rejected as `input_not_found` before provider submission.
- Changed hidden provider WebViews to occupy the Stack viewport while remaining visually hidden and non-interactive, and removed the duplicate 1x1 constraint from AIWebView.
- Runtime commits: `5ba3a3e8fe6f628679ec6a145ceb4e74d75475b3`, `2bea27aaf6ad90d2defdb573bd2c5d98c7d13e1e`, `d7bf1a1b7e026efa7bc195c9cd7d36d643b096e5`; Validation Log commit: `a65884baa4982f682bdeae56cd0d0cdc582e0db7`.
- Validation is pending: run focused Flutter tests and real macOS CHAT E2E. Do not treat the fix as accepted until viewport/composer diagnostics and a real provider response confirm success. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Project Creation conformance clarification

The user clarified that the overall system request architecture and the Project Creation architecture are separate views. The supplied `architecture.png` is authoritative for Project Creation: classify PROJECT request → create durable Workspace/project structure → persist full plan (architecture/technology, docs, phases, batches, Tasks/dependencies) → pause before implementation → explicit Resume Build → dependency-aware Task/Batch execution with specialized Provider routing → canonical Workspace output, with control-plane metadata separate from source artifacts.

Current source-review finding: `backend/api/providers.py::send_prompt` returns `awaiting_plan_persistence` for admitted plans and does not submit them to RequestWorker, but it also does not call Project bootstrap or `ProjectControlPlaneMaterializer`. Therefore the plan is not proven durable through this route. This is a fail-closed stop, not a completed Project creation flow. Next batch must wire validated-plan bootstrap/materialization with atomic/idempotent failure handling and route-level tests. Local tests and real macOS Desktop E2E remain unrun here; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Provider-first semantic prompt hardening (IMPLEMENTED; VALIDATION PENDING)

The provider NLU prompt now requests semantic schema version 1 and gives explicit CHAT/QUESTION/TASK/PROJECT/AMBIGUOUS guidance, including a no-inferred-Workspace-write rule. Focused provider-first routing tests were added. Validation and real Desktop E2E remain pending; the empty execution capture and unexpected `DIL.useState` file are not yet confirmed fixed. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Provider-first semantic request architecture (IMPLEMENTATION IN PROGRESS)

- Combined the supplied `architecture.png` flow with provider-first semantic admission. The original project lifecycle remains: durable Workspace/project structure, phases/tasks/dependencies, plan persistence, pause-before-implementation, explicit Resume Build, specialized Provider routing, and separation of source artifacts from project-control metadata.
- Added canonical protocol `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`, ADR-050, focused tests in `backend/tests/test_provider_first_semantic_routing.py`, and updates to Provider Contract, Request Lifecycle, System Architecture, Project Context, Validation Log and Changelog.
- Source review shows provider-backed semantic admission and CHAT/QUESTION routing already exist in `NaturalLanguageIntentResolver` / `ApplicationIntentIntegrationBoundary`. The reported failures point to the downstream response capture/contract boundary as well; this batch does not claim to have fixed the empty execution capture or the unexpected `DIL.useState` file write.
- Assistant-run validation: none. Backend tests, formatter/linter, Flutter tests and real macOS Desktop E2E are NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Planning response diagnostics follow-up (IMPLEMENTED; VALIDATION PENDING)

- On `main`, added privacy-safe JSON failure diagnostics (parse offset/category, first non-whitespace code unit, brace counts) to planning candidate inspection and extended the incomplete-JSON regression test.
- Commits: `734a44a85bde326b20128b3d24fc08ae9cdc320b` (diagnostics), `7694fd4bf37d803b0bd76985518529740307e9ae` (test).
- Flutter tests and macOS E2E were not run here. The next Desktop trace should include these structural fields; no raw provider response is logged. Root cause remains unproven and Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Planning envelope normalization follow-up (IMPLEMENTED; VALIDATION PENDING)

- Latest user-provided Desktop trace captured 76 valid JSON SSE events and a terminal marker, but the reconstructed 13,827-byte planning response was not parseable JSON; backend rejected both normalization attempts as `invalid_json`, and no Workspace plan was persisted.
- The previous `at_network_payload_limit=true` diagnostic was not evidence of truncation: it compared character count against 64 KiB, not the actual 4 MiB capture bound. Replaced it with UTF-8 byte count and the actual capture-bound comparison.
- Added escaped-quote normalization retry only when the original text contains no valid envelope. Required planning fields remain mandatory; multiple candidate envelopes still fail closed.
- Added regression coverage. No tests, formatter, analyzer, or live Desktop E2E have been run by the assistant.
- Implementation commits on `main`: `2c4da4163b1d2ab1629eccb7600c0fe0a568fc31`, `152f5c9749893b8fa677b2cf09d2f36b3cc83c0e`; test commit: `19e76cc0f18f01b0f4279c0c8ecf550da5e4b74b`.
- Validation is pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Planning response fallback false acceptance (FIX IMPLEMENTED; VALIDATION PENDING)

- Latest user-run Desktop E2E falsely logged a 17-byte `body_delta` as accepted despite an incomplete stream, unacceptable network candidate, invalid JSON, and no planning envelope. Backend later rejected it as `invalid_json` / `response_not_object`; no persisted plan evidence was observed.
- Root cause confirmed in Desktop response selection: planning could fall back to a generic DOM/body delta and reach the stable-response acceptance path without a correlated network response.
- Planning now fails closed when no network candidate exists; a focused regression test covers the policy. Commits: implementation `0b3c57663c7c04ce2dec6d256c42fb226bc84cd9`, test `bae4fd2b3272b72c43bd8abb58bdcb99f8d35134`.
- Local Flutter validation and real Desktop E2E retest remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Desktop semantic SSE extraction diagnostics (IMPLEMENTED; LOCAL VALIDATION PENDING)

## 2026-10-18 — Root cause found in live ChatGPT SSE capture (VALIDATION PENDING)

- Latest user-run Desktop log showed a 1,298-character complete capture, three data events, no `[DONE]`, and no semantic payload. The last event was structurally identified as a system-message `add` patch.
- Fixed premature terminal detection: nested `finished_successfully` / `end_turn` metadata on system/user messages no longer ends the cloned stream; assistant-message metadata still can. Explicit terminal patch paths and `[DONE]` remain supported.
- Runtime commit `d40d06661c03e0f6d3ca7ff3892a393f2671a601`; regression test commit `9a97dd6b32834d5a859bab47b067b76b3356f142`.
- Validation is pending. Run the focused Flutter test and a real macOS Desktop E2E; Phase 25.7 remains OPEN / NOT ACCEPTED.

Semantic admission now logs privacy-safe patch/event metadata and measures the semantic extractor separately from the general response-text extractor. Completed streams with no semantic candidate return a terminal failure to the existing bounded fallback instead of waiting for the generic response timeout; a partial bridge transfer cannot trigger this terminal failure. Focused Flutter tests were added but not run in this session. Commits: implementation `f66ad433fd2c933fc2a0df10bbb16c454ca10e7c`, test `433448176ba67a2de72c48ab1ca509d4e5f6f701`, follow-ups `3b8fd5e18a143fa1e210bbdc91541bff4871bc51`, `f03e31653649ce5aad5e15071d01250551f29c03`, and test fixture `f2f099084f2b74aa352f41bf9ca70684ec211d5b`. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-19 — Project admission verification/report operation allowlist (IMPLEMENTED; LOCAL VALIDATION PENDING)

- Fixed `CanonicalApplicationIntentAdapter` rejecting otherwise valid PROJECT intents when plans included read/verification/report declarations (`read_file`, `verify_file_content`, `verify_workspace_ui_visibility`, `report_operation_results`).
- Added focused adapter regression tests, including continued rejection of `command` operations. This change only affects admission of planning declarations; it does not execute operations or bypass Resume Build.
- Commits on `main`: `a6b1873ad60dc632a565321569d54b440ec7b190` and `988b36c0df167640c929bc107ed4024b9de40112`.
- Local validation and real Desktop E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Project API execution-state diagnostics (IMPLEMENTED; NOT VALIDATED)

Added safe `execution_state_error` reporting to the Project detail API and a regression test that checks stable error codes without leaking exception text. Changes and documentation are committed directly to `main` (implementation `537dab6d76ad786c94c54f9378e519e9f5cfe385`, test `50de7c50b47d5700c1a13a6f2e8cc16bfddc89ec`). Validation Log and Changelog updated. Local tests were not run in this session; do not treat this as validated. Next: run API and project lifecycle regression tests locally, then complete the real Desktop/provider plan-review-Resume Build E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Desktop planning transport audit (NO PRODUCTION CHANGE)

Audited `desktop/lib/services/webview_bridge_service.dart` and its tests after the latest failed real Desktop E2E. Existing metadata-only diagnostics already report SSE event shapes and planning-candidate validity; existing tests cover nested patch batches, replacement semantics, and split JSON fragments. The observed 13,314-character non-JSON candidate does not establish whether the provider returned non-JSON or the transport reconstruction combined content incorrectly. No production code was changed without correlated Backend rejection evidence. Audit recorded in Validation Log commit `71ca89912c408e996dd828f5f5c2011b03f6e632` and Changelog commit `a1478c447cd3913b22262ca38ce73b2568381804`. Next: correlate Backend `error_code` and API failure category with Desktop `CHATGPT PLANNING SSE DIAGNOSTICS` from request `c98b56b3-c152-4df3-b9b3-ff3458f8e691`. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Real macOS Desktop E2E retest FAILED at planning response boundary

Request `c98b56b3-c152-4df3-b9b3-ff3458f8e691`: semantic admission succeeded, but the completed planning stream produced a 13,314-character extracted response that was not parseable JSON; no planning envelope was extracted and the candidate was not acceptable. The supplied Desktop log does not include backend normalization `error_code` or the corresponding API failure result, so the exact backend rejection remains unconfirmed. No plan persistence, review-required stop, or Resume Build gate acceptance is evidenced. Validation Log updated in commit `66a341317ebc92c5f4525d85acd1a28a999d7506`. Next: correlate backend logs for this request and diagnose the allowlisted validation category before changing behavior. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Provider planning focused tests PASS; real Desktop retest required

Developer reports `python -m unittest tests.test_provider_project_planning` passes: 47 tests, OK, after correcting the test assertion to expect the observed `unsupported_schema_version` diagnostic category. Validation Log updated in commit `8726ca8f5c168b8d3aafa22eb4598fdaea385157`. This is unit-test evidence only; it does not prove the previous real Desktop PROJECT request is fixed. Repeat the unprefixed generic PROJECT request in the real macOS Desktop and inspect whether provider planning succeeds. On success, verify durable plan/workspace artifacts, review-required stop, and no build before explicit Resume Build. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Real Desktop E2E blocked at provider planning (diagnostics added; retest pending)

The supplied macOS trace for request `23a1b1a7-f688-47e4-a6a7-e2bcd0c69be4` confirms that the unprefixed PROJECT request reached provider planning but normalization failed on both attempts. The trace does not disclose the safe validator category, so the exact mismatch is not yet established. Added privacy-safe allowlisted `error_code` logging and a regression assertion. Commits: `08e0234b9379ba31fd819afd05dbfde80d3c52d4`, `684fd445e10fcfb7639fb7e4c7a38ccd5107089f`. Focused tests and the real Desktop E2E must be rerun before further diagnosis. Phase 25.7 remains OPEN / NOT ACCEPTED; no Workspace artifact, plan-review stop, or Resume Build acceptance is evidenced by this run.

---

## 2026-10-18 — Backend validation PASS; Desktop E2E remains open

Developer-local validation now passes after the provider planning architecture fallback fix: `tests.test_provider_project_planning` 47 tests OK; full Backend discovery 1,622 tests OK with 4 skipped; `compileall agent tests` completed successfully. Validation evidence recorded in `docs/history/VALIDATION_LOG.md` (commit `545362d2a50ba30706a9c4a572d10956cd0c31e4`). This does not establish real macOS Desktop E2E acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED pending the required Desktop scenario and evidence.

---

## 2026-10-18 — Provider planning architecture fallback ordering (FIX APPLIED; RETEST PENDING)

The latest local run still reported one provider-planning error and one corresponding full-suite error. Source inspection identified a production ordering defect: implementation-root validation considered only the provider response architecture, while the fallback to the requested architecture was applied afterward. Fixed by resolving the effective architecture before validating output paths, without weakening path enforcement. Commit: `3e5bd2d25eb01f8fe734eba4ffa67ee87811981a`. Local retest is pending; no PASS is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Provider planning regression triage (LATEST FIX RETEST PENDING)

Developer validation still reported one error in `test_preserves_requested_architecture_plan_when_provider_omits_it` (47 focused tests; full suite 1,622 tests, 1 error, 4 skipped). Inspection showed the prior test fixture used technology category `language`, which the current implementation-root resolver does not map to a source root; the resolver does not derive roots from `structure_constraints`. The fixture now selects backend/Python so the established resolver maps it to `python_backend` (commit `d12606de760e279448c5e74003881b249052cb6e`). Retest is pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-18 — Provider planning regression triage (IMPLEMENTED; RETEST PENDING)

Developer reran tests after the previous corrections. The admission/lifecycle focused tests passed (30 tests); provider-planning tests had one remaining error, reproduced in the full suite (1,622 tests; 1 error; 4 skipped). The error was a fixture mismatch: the requested architecture selected Python but did not specify the implementation root required by its source-output contract. The fixture now declares `Implementation root: python_backend/` (commit `dd5350df3b08fb85b49af228f3619ab588eb5d7b`). This last correction has not yet been rerun locally. Compileall completed without syntax errors. Phase 25.7 remains OPEN / NOT ACCEPTED; real Desktop E2E is still outstanding.

---

## 2026-10-18 — Provider planning regression triage (IMPLEMENTED; NOT VALIDATED)

Applied a bounded correction to provider planning feedback and aligned regression tests with the current architecture-root, architecture-omission, canonical Project identity fallback, and plan-review materialization contracts. User-reported pre-change validation remains failing; no post-change local tests have been run. **Do not treat this as validated.** Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

---

## 2026-10-18 — Generic Project admission and Project-list resilience (IMPLEMENTED; NOT VALIDATED)

A bounded source correction is available on branch fix/project-admission-and-project-list-reliability:
- Missing standalone Project name no longer rejects a concrete canonical PROJECT goal with requirements; the goal is used as display name only when there is no explicit name.
- Conflicting explicit Project names remain fail-closed.
- ProjectManager loads through its configured storage path.
- Project listing isolates malformed records and exposes per-record errors instead of failing the whole collection.
- Focused regression tests were added. Local tests and real Desktop E2E have NOT RUN in this environment.

Phase 25.7 remains OPEN / NOT ACCEPTED until developer-machine tests and real Desktop E2E evidence pass. See docs/history/VALIDATION_LOG.md and docs/history/PROJECT_CREATION_CONFORMANCE_AUDIT_2026-10-18.md.

---

## 2026-10-17 — Desktop progress display follows Task terminal-state contract (IMPLEMENTED; NOT VALIDATED)

Desktop progress is now cleared only when the status belongs to TaskService's canonical terminal-status set. A non-terminal `created` state no longer implicitly clears visible progress. A regression test was added for terminal-state classification; local tests/analyzer/formatter/Desktop E2E remain NOT RUN. This is a state-display correction, not real Desktop acceptance. See `docs/history/VALIDATION_LOG.md`.

Commits: `bd8ea8e84fb8b587a802a5767295d0d956236d17`, `18c4506263c0ed0c084703fab517817f476e1efe`, `8cfe20377e293f76778a7b08b8266ac338121c33`.

---

## 2026-10-17 — Workspace visibility idle polling backoff (IMPLEMENTED; NOT VALIDATED)

Workspace Visibility polling now uses one-shot scheduling instead of a fixed periodic timer. Empty/no-pending challenge results back off from 750 ms to a 5-second cap; a pending challenge restores the fast interval. This reduces repeated idle requests and avoids overlapping timer ticks while an async check is still running. A widget regression test was added but has not been run. This does not establish Desktop E2E acceptance or replace Task terminal-state ownership. See `docs/history/VALIDATION_LOG.md`.

Commits: `e20278e3d78e64d4110974af81f10b733005a250`, `2ee69c7144fe1d2e5f80d4093a10a2e17b3c88d7`.

---

## 2026-10-17 — Desktop task polling cancellation lifecycle (IMPLEMENTED; NOT VALIDATED)

Desktop TaskService now accepts an explicit cancellation token. After Backend confirms task cancellation, the UI signals the token and the polling loop stops scheduling further status requests once any in-flight request settles. Cancellation/timeout/failure outcomes are distinguished in the task snackbar. Regression tests were added for pre-cancelled and in-flight polling cancellation, but tests/analyzer/formatter/Desktop E2E have NOT RUN. This does not resolve all polling ownership or status-contract issues; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

Relevant commits: `7d5d6b47f58e9839e6e891f55f35ba4e77247e64`, `f61e0ddfda6e8b2d348e35a28c52a811265e4b62`, `93322255b28582053c3e9f7e30d19c037ebf2ace`.

---

## 2026-10-17 — Provider Runtime focused validation PASS

Developer supplied local evidence from `backend`: `python -m unittest tests.test_provider_definition_api tests.test_provider_runtime_factory tests.test_dynamic_provider_runtime tests.test_provider_bridge_dynamic_runtime` → `Ran 22 tests in 0.031s; OK`. This validates the focused Provider Definition CRUD/runtime adapter/ProviderBridge tests only. It does not close Phase 25.7 or establish real Desktop acceptance. Next: perform the existing unprefixed PROJECT real Desktop E2E and record all evidence specified in `docs/history/PHASE25_BATCH25_7_REAL_DESKTOP_E2E_DEFINITION_2026-09-29.md`.

---

## 2026-10-17 — Provider Runtime CRUD test-boundary audit (IMPLEMENTED; NOT VALIDATED)

The current `main` already contains the definition-driven ProviderRuntimeAdapterFactory, generic Web/HTTP adapters, empty-by-default AgentContainer registration, and CRUD synchronization calls. The Provider Definition API test harness had replaced its module-level registry without replacing the imported container, so it did not prove that CRUD synchronized the tested runtime manager. The test harness now uses a consistent isolated registry/container and asserts create/update/enable/disable/delete runtime behavior. Production runtime code was not changed. Local validation is pending; no PASS is claimed. Test commit: `7d3e24e16b1da6f372ae72e64db2bffadc3637c9`. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-17 — Project execution application recovery validation (PASS; module scope)

User-local validation passed for the output-contract boundary test (`Ran 1 test`, `OK`) and `tests.test_project_execution_application` (`Ran 17 tests in 0.451s`, `OK`). The verifier logger fix restores artifact verification after authoritative recovery; crash recovery completes without duplicate execution, absent effects follow the existing retry policy, and ambiguous effects remain fail-closed. This validates only this module, not the full backend suite. See `docs/history/VALIDATION_LOG.md` and `docs/00_PROJECT_CONTEXT.md`.

Relevant commits: `0331e18eab03af65f8c1557399243d66d4ec92ff`, `b0e502cf7824cf5bd7b0e8572f4ad898c63f7c77`.

---

## 2026-10-17 — Coding routing test fixture aligned to current TaskRouter (NOT VALIDATED)

The failing coding-artifact routing test in the uploaded full-suite log used a partially constructed `ExecutionEngine` without the current `provider_registry`/TaskRouter dependencies and asserted the legacy router. The test fixture now models the current routing path; production code is unchanged. Local validation is pending. See `docs/history/VALIDATION_LOG.md`.

Test commit: `26a6b1abec4969e6bfcb21ec0d04348eed1518d8`; validation-log commit: `6c1f96df6cbb37021722f38ff7a11125c18b55ac`.

---

## 2026-10-17 — Filesystem test validation confirmed by user

The user ran the two targeted filesystem regression tests successfully (`Ran 2 tests`, `OK`) and the complete `tests.test_filesystem_management` module successfully (`Ran 15 tests`, `OK`) on local macOS. This confirms only that module; the earlier full backend suite reported 21 failures and 46 errors and still requires triage. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.

Validation log commit: `cb347f2643ba7a898cd03d6f9df5ac6f718f8de6`; changelog commit: `c2214c13ba8ec29dae4ab4774d5a2f203cf99a25`.

---

## 2026-10-17 — Filesystem management tests aligned with fail-closed publication (NOT VALIDATED)

The filesystem management regression tests now assert that `write_text` rejects existing targets without mutating contents or mode, and exercise fsync-failure cleanup against an absent target. Production behavior is unchanged. User-reported pre-change targeted run failed because the old test expected overwrite; post-change local validation is pending and no PASS is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Commits: test `100609ceb059460c342a37447dd3a3f726df5ebf`; validation log `4ab02159c1d7e61c5ad405beafc5bd417fdcffb2`; changelog `56db9b73e40dc9f462be3fde18b4a8b928301bd1`.

---

## 2026-10-17 — ADR-049 initial capability matrix recorded (NOT VALIDATED)

A conservative enablement matrix now lists Linux, Windows, macOS and local, network/shared, virtualized/container, and unclassified storage as **unverified** for digest-conditioned replacement. This is not a claim of inherent impossibility; it means no row is enabled until exact-environment atomic CAS semantics and competing-writer behavior are proven. External direct editing remains permitted. Existing-target replacement must return `UNSUPPORTED_ATOMIC_CAS` on unverified targets. New-file no-replace is separate. Runtime unchanged; tests and runtime validation NOT RUN.

See ADR-049 and Issue #311.

---

## 2026-10-17 — ADR-049 operating boundary derived from existing product constraints (BLOCKED / NOT ACCEPTED)

The existing product requirements already require Linux, Windows, macOS, arbitrary filesystem/deployment compatibility, and continued direct external Workspace editing. The compatible operating boundary is therefore: preserve shared local Workspace editing, make no universal expected-content CAS claim, and permit existing-target conditional replacement only for a specific target/environment where an atomic expected-prior-state primitive is proven against all relevant writers. Unknown or unproven environments must fail closed with `UNSUPPORTED_ATOMIC_CAS`; never fall back to hash-then-replace, advisory locks, staging, or read-back. This records the safe consequence of existing constraints, not proof that universal CAS is feasible and not acceptance of ADR-049. The production support matrix and per-environment evidence remain outstanding. Runtime code unchanged; tests and runtime validation NOT RUN.

See Issue #311 and ADR-049.

---

## 2026-10-17 — ADR-049 next-step gate recorded (SOURCE-ONLY)

Issue #311 now records the decision required before CAS implementation: (1) restrict the guarantee to a distinct authoritative target whose writes are mediated/synchronized, or (2) retain unrestricted direct edits to the same local Workspace and do not claim universal expected-content CAS without concrete per-deployment proof. Source audit confirms WorkspaceManager, mutating subprocesses, Flutter/Dart, IDE/Computer Use and external editors can bypass FileSystemManager. Existing-target replacement remains fail-closed; ADR-049 BLOCKED / NOT ACCEPTED. Runtime unchanged; no tests or runtime validation run. See Issue #311, ADR-049, and `docs/02_SYSTEM_ARCHITECTURE.md`.

---
## 2026-10-17 — Workspace mutation-path feasibility audit (SOURCE-ONLY)

The current-source audit reconfirmed that canonical file Actions route through FileSystemManager, while Workspace lifecycle/configuration persistence, `touch`/`mkdir` subprocesses, Flutter/Dart child processes, and IDE/Computer Use GUI writes can bypass that boundary. A cloud provider's conditional write cannot guard direct local writes to the same files. ADR-049 remains BLOCKED / NOT ACCEPTED; existing-file replacement remains fail-closed. No runtime code changed and no tests/validation were run. See `docs/03_ARCHITECTURE_DECISIONS.md` and `docs/history/VALIDATION_LOG.md`.

---
## 2026-10-17 — Workspace REST error-code propagation (IMPLEMENTED; NOT VALIDATED)

Known publication conflicts from direct Workspace file create/write endpoints now return HTTP 409 structured detail containing `error_code` and `message`, matching the stable filesystem/Action error contract. Regression assertions were updated but NOT RUN. No validation PASS is claimed. This remains an error-reporting improvement only; existing-file replacement is fail-closed and ADR-049 remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Typed Workspace publication failure contract (IMPLEMENTED; NOT VALIDATED)

File publication conflicts now carry stable codes and `create_file`/`write_file` Actions expose them through `ActionResult.data.error_code`: `PRECONDITION_FAILED`, `TARGET_MISSING`, `TARGET_EXISTS`, and `UNSUPPORTED_ATOMIC_CAS`. This makes failure handling deterministic but does not enable conditional replacement. Existing-file replacement remains fail-closed; external editing remains permitted; ADR-049 remains BLOCKED / NOT ACCEPTED. Regression tests were added/updated but NOT RUN, so no validation PASS is claimed. See `docs/protocols/ACTION_PROTOCOL.md`, ADR-049, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-17 — External editing policy resolved; conditional replacement remains blocked

The user explicitly decided that external Workspace editing must remain permitted. Treat external IDE/editor/terminal/sync-client writes as potentially concurrent and legitimate; do not solve CAS by requiring exclusive Workspace ownership that denies those writes. The remaining viable route is a proven atomic expected-prior-state replacement primitive across every supported backend OS/filesystem/mount/deployment combination. That support matrix and primitive remain unproven, so ADR-049 remains BLOCKED / NOT ACCEPTED and existing-file replacement stays fail-closed. No runtime code changed; tests and validation NOT RUN.

---

## 2026-10-17 — Workspace ownership decision gate (DESIGN ONLY; BLOCKED)

Reviewed canonical architecture/product statements against concrete mutation paths and deployment evidence. The Local Agent Action boundary is the intended in-product mutation authority, but WorkspaceManager lifecycle/configuration writes, command/process child writers, IDE/Computer Use, and external editors are not all contained by FileSystemManager coordination. No supported backend OS/filesystem matrix or enforceable external-writer exclusion contract was found. ADR-049 now distinguishes the two viable technical directions (per-target proven conditional primitive, or enforced exclusive Workspace ownership) and records that neither is selected yet. Product/deployment ownership semantics and the support matrix are required before implementation. Existing-target replacement remains fail-closed; runtime code unchanged; tests/validation NOT RUN.

---
## 2026-10-17 — Workspace mutation-path inventory refinement (SOURCE-ONLY)

Re-fetched the central composition root, ActionRegistry registrations, Workspace API, WorkspaceManager, FileSystemManager, command/process actions, IDE launch and macOS Computer Use paths. Confirmed central registrations for file CRUD/move/directory actions, command, process, IDE and Computer Use; API routes share container-level Workspace/FileSystemManager objects but do not exclude external processes. WorkspaceManager still directly writes configuration/project metadata and recursively deletes project roots. Allowlisted commands include `touch`/`mkdir`; `flutter`/`dart` child processes and IDE/GUI paths can mutate Workspace outside FileSystemManager coordination. Targeted code searches returned no indexed results and therefore do not establish completeness. No authoritative backend OS/filesystem matrix or all-writer isolation was established. Documentation only; runtime code unchanged; tests/validation NOT RUN; ADR-049 remains BLOCKED / NOT ACCEPTED.

---
## 2026-10-17 — Publication-to-artifact provenance contract gate (DESIGN ONLY)

Defined the required future contract between conditional filesystem publication, secure read-back, and ArtifactManager registration in ADR-049. A publication receipt must bind Workspace identity, normalized relative path, operation identity, create/replace mode, expected prior digest (for replacement), and resulting byte size/SHA-256; registration must consume matching publication and read-back evidence rather than infer provenance from a fresh file hash alone. This is design guidance only: a receipt/read-back cannot exclude later or external writers, and does not close the CAS race. No runtime code changed; tests and validation NOT RUN; ADR-049 remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Artifact read-back is consistency checking, not writer exclusion (SOURCE-ONLY)

Inspected `backend/agent/domain/project_artifact.py` and `backend/agent/domain/software_factory_artifact.py`. Artifact registration reads UTF-8 text through FileSystemManager, computes SHA-256 from the returned content, then separately calls `file_metadata` and checks size/digest consistency before registering metadata. This catches many mismatches during read-back, but the separate observations do not hold an exclusion lock against external writers; a file can still change after the check or immediately after registration. Registration also derives its digest from observed file state rather than atomically binding registration to a successful expected-state publication. Thus read-back is a useful consistency check, not proof of CAS or durable artifact immutability. No runtime code changed; tests/validation NOT RUN; CAS remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Workspace selection and IDE writer boundary (SOURCE-ONLY)

Reviewed `backend/agent/actions/ide.py`, `backend/agent/git_sandbox.py`, and `backend/api/workspace.py`. `IdeAction` launches Android Studio for a Workspace project through `ProcessManager`; application writes thereafter are outside FileSystemManager coordination. Workspace API endpoints also allow changing the active/default Workspace through `WorkspaceManager`, while file operations use the shared FileSystemManager. No cross-operation lock or lifecycle coordination was established by this source review, so concurrent workspace switching/deletion and file publication require explicit lifecycle semantics. The inspected GitSandbox commands are limited to `status`, `diff`, `log`, and `branch`, and appear observational in this implementation; this does not close the broader writer inventory. No runtime code changed; tests/validation NOT RUN; CAS remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Computer-use UI mutation bypass detail (SOURCE-ONLY)

Inspected `backend/agent/computer_use/macos_adapter.py` and `backend/agent/computer_use/terminal.py`. The macOS adapter executes `osascript` via `subprocess.run` for pointer/keyboard input, supports launching/focusing/closing applications, and routes RUN_PROCESS through the terminal boundary. The terminal boundary constrains the executable to `flutter`/`dart` and validates cwd within Workspace, but that does not constrain writes performed by the GUI application receiving typed input or by those child processes. This confirms a concrete GUI-mediated writer path in addition to direct filesystem and subprocess paths; it does not prove the full writer inventory is complete. No runtime code changed; tests/validation NOT RUN; CAS remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Action registry and API mutation routes (SOURCE-ONLY)

Inspected `backend/core/agent_container.py`: it constructs shared filesystem, command, and process managers; registers file operations, command/process, IDE, Git, and computer-use actions; then builds `ActionExecutor` from the registry. This identifies the inspected central registration site but does not prove no other registry exists. `backend/api/workspace.py` separately exposes file create/write, directory create, delete, and move endpoints using the shared filesystem manager. `IdeAction` launches Android Studio through `ProcessManager`; the trusted macOS computer-use adapter also exposes application/input and process-running capabilities. These tools can affect files without routing individual writes through `FileSystemManager`. The terminal-process boundary and all repository mutation sites remain incompletely audited. No runtime code changed; tests/validation NOT RUN; CAS remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Workspace lifecycle mutation sites expanded (SOURCE-ONLY)

Further source inspection enumerated direct `WorkspaceManager` mutations: default/config directory creation; direct persistence of `workspace.json`; project root and `.myagent` layout creation; direct write of `.myagent/project.json`; and recursive project workspace deletion. `FileSystemManager` separately provides hard-link no-replace creation, file/directory deletion, and move with a fallback check/rename race; it intentionally rejects existing-file replacement. ADR-049 now records these surfaces separately. This remains a bounded source review; complete registry wiring and repository-wide direct mutation inventory are not proven. No runtime code changed; tests/validation NOT RUN; status remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Workspace writer caller-chain refinement (SOURCE-ONLY)

Inspected `ActionExecutor`, `ActionRegistry`, `CommandAction`, and `ProcessAction`. Command writes flow through `CommandAction → CommandExecutor`; process execution flows through `ProcessAction → ProcessManager`, with `flutter`/`dart` as the allowed executable names. That allowlist does not prove those processes are unable to mutate Workspace files outside `FileSystemManager`. Registry wiring and all direct filesystem/subprocess call sites remain incompletely inventoried. ADR-049 records this limitation. No runtime code changed; no tests or validation were run; status remains BLOCKED / NOT ACCEPTED.

---

## 2026-10-17 — Workspace mutation-path inventory (SOURCE-ONLY; BLOCKED / NOT ACCEPTED)

A bounded source inspection confirmed additional Workspace writes outside `FileSystemManager`: `WorkspaceManager.create_project_workspace` writes `.myagent/project.json` directly, `delete_project_workspace` uses `shutil.rmtree`, `CommandExecutor` permits `touch`/`mkdir`, and `ProcessManager` launches child processes in a supplied working directory. External editors/terminals/sync tools are not controlled by these APIs. The inventory is not exhaustive because code search was unavailable; continue from action registrations and all direct filesystem/subprocess call sites before choosing an enforcement boundary. No runtime code changed. Tests and all runtime validation were NOT RUN. Direct work on `main`; no branch created.

---

## 2026-10-17 — Workspace publication design gate clarified (BLOCKED / NOT ACCEPTED)

ADR-049 now specifies the next engineering sequence: inventory all mutation paths; define supported backend OS/filesystem/mounts and external-editor semantics; enforce either a proven per-target conditional primitive or a broker/access-isolation boundary that also constrains subprocesses and external writers; then implement conditional publication/reconciliation and exact read-back before ArtifactManager registration. Staging or an in-process lock alone does not prevent an external writer race. No runtime code changed. Tests, formatter, analyzer, linter, build, link checker, CI and Desktop E2E were NOT RUN. Work remains directly on main; no branch created.

---

## 2026-10-17 — Backend target platform evidence addendum (BLOCKED / NOT ACCEPTED)

Inspected `.github/workflows/backend-ci.yml` (Ubuntu 22.04 / Python 3.12 backend CI), `.github/workflows/desktop-ci.yml` (macOS 14 desktop CI), `desktop/pubspec.yaml`, and `backend/requirements.txt`. CI runners do not establish production backend OS support or filesystem/mount guarantees; no authoritative deployment matrix or purpose-built conditional replacement dependency was identified in the inspected repository evidence. This does not prove no specialized CAS mechanism exists, but option 1 remains unproven for the product's actual target environments. Existing-file replacement remains fail-closed. Static source/documentation review only; tests, formatter, analyzer, linter, build, link checker, CI and Desktop E2E NOT RUN. Direct work on `main`; no branch created.

---

## 2026-10-17 — Workspace conditional replacement platform capability research (BLOCKED / NOT ACCEPTED)

Reviewed the documented Linux `renameat2`, macOS `renamex_np`, and Windows `ReplaceFileW` contracts. The reviewed APIs provide no documented atomic “replace only if current bytes match expected SHA-256” operation. The repository does not declare a backend OS/filesystem support matrix, so there is no evidence-based platform scope for implementing option 1 yet. No runtime code changed; existing-file replacement remains fail-closed. Next: define the supported backend platform/filesystem matrix and establish an appropriate primitive for each target, or approve an architecture that contains every writer. Sources and details are recorded in ADR-049 and the Migration Register. No tests or runtime validation were run; work remains on `main`, no branch created.

---

## 2026-10-17 — Workspace writer-path audit (BLOCKED / NOT ACCEPTED)

Static source review found that Workspace writes can bypass `FileSystemManager`: `CommandAction` permits mutating commands such as `touch`/`mkdir`, and `ProcessAction` runs `flutter`/`dart` with Workspace cwd. Consequently, a coordinator lock scoped only to the filesystem manager would not prevent concurrent/foreign writes. ADR-049 now requires a genuine atomic conditional filesystem primitive with documented platform semantics, or an architectural boundary that contains every writer including subprocesses. Until then, replacement of existing files remains fail-closed. Tests and runtime validation were NOT RUN. Work remains on `main`; no branch was created.

---

## 2026-10-17 — Expected-state Workspace replacement gate (BLOCKED / NOT ACCEPTED)

Static review did not identify a safe portable primitive for atomically comparing the expected prior content digest and replacing an existing path. A check followed by ordinary replacement can overwrite a concurrent writer, so the filesystem continues to fail closed for existing targets even when `expected_prior_sha256` matches. ADR-049 and the Action Protocol now state this gate and required evidence. New-file no-replace publication remains distinct from existing-file CAS. Tests and other validation were NOT RUN. Work remains on `main`; no branch was created.

---

## 2026-10-17 — Write action expected-state forwarding (INCOMPLETE / NOT VALIDATED)

`WriteFileAction.execute` now passes `expected_prior_sha256` from the canonical `ActionRequest` into `FileSystemManager.write_text`, completing propagation across ActionProtocol → ActionValidator → ActionExecutor → registered write handler → Workspace filesystem boundary. The filesystem still deliberately rejects replacement of existing files, including when the digest matches, because portable atomic compare-and-swap and ownership-aware reconciliation are not implemented. No tests or other validation were run; status remains TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED. Commit: `1f896d185a839829329e16c0ab2cbb59e3c41bc1`. All changes are directly on `main`; no branch created.

---

## 2026-10-17 — Expected-prior-state contract propagation (INCOMPLETE / NOT VALIDATED)

`ActionProtocol` now permits `expected_prior_sha256` on canonical `write_file`, `ActionValidator` validates its syntax, and `TaskOutputContract` requires and propagates the digest for replace/update modes while create mode represents an absent-target expectation. Regression tests were updated/added but NOT RUN.

This is not end-to-end runtime enforcement yet: the registered `write_file` handler has not been updated to consume and pass the digest into `FileSystemManager.write_text`. Existing-file atomic compare-and-swap, ownership-aware reconciliation, and automatic artifact registration remain open. Status: TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED. Commits: `b04e6f2ab4c901194a0e800c2fd29f8fd77d8484`, `67b674374d1358f96f9be403c6ee7ca7589c989e`, `70ecbe9fb81b355b87de294144bc6af8e73c0215`, `3fbdc14251dbea6f73733d1b43e16f45b27ecdf9`, `b78736b790cfbca2ee9656f85cf2523ab9861ab6`. All changes directly on `main`; no branch created.

---

## 2026-10-17 — Workspace publication boundary (NOT VALIDATED / INCOMPLETE)

`FileSystemManager.publish_text` now publishes new UTF-8 files through a same-directory temporary file and atomic no-replace hard-link. A target that already exists or appears concurrently causes a conflict instead of an overwrite. `create_file` and `write_text` route through this boundary. Existing-file replacement is intentionally blocked even when an expected SHA-256 matches because portable atomic content-CAS replacement is not implemented; this prevents a check-then-replace race but temporarily blocks existing-file updates. Expected-state propagation, ownership-aware reconciliation, safe replacement, and automatic artifact registration wiring remain open.

Runtime commit `c70b47c88caaed9867b899f21355ac990eb49900`, compatibility follow-up `c9deff33b47e1c7e59783f69d9445d31214d7b84`; tests `998db43fa46fb451e5f30767983fd0f3728d5372`. Regression tests added but NOT RUN. Status: TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED. All work directly on `main`; no branch created.

---

## 2026-10-17 — Desktop analyzer syntax corrections (NOT VALIDATED)

The user supplied analyzer output showing a Dart parser error in `desktop/lib/services/webview_bridge_service.dart` at line 1817 and cascading syntax errors in the semantic extraction test at lines 145 and 151. On `main`, the interpolated JavaScript regex end anchor was escaped and two test expressions were corrected to pass valid Dart maps to `jsonEncode`.

Commits: `7d059ac1304baac481277a073f00607daec0bc3f`, `be0018b4f3f87e78abf1573905b048ed90e8410e`. The assistant did not run `flutter analyze` or tests. Rerun locally before treating this as validated. No branch was created.

---

## 2026-10-17 — Main-only implementation kickoff (NOT VALIDATED)

A bounded safety slice is now on `main`: `ArtifactManager.register` reads back all registered artifact paths through the secure text filesystem boundary and verifies UTF-8 byte size and SHA-256 against filesystem metadata before metadata registration. Unknown/legacy extensions no longer bypass content read-back; invalid UTF-8 fails closed. Regression tests were added but NOT RUN.

Commits: runtime `80b6d6ee9c2b577abcbab74e7dcec778d42946a7`, follow-up guard `a3dca46122d6813127c54b8fb82e984ca59e5280`; tests `2678e12291b8f8c119846f26f2d643272b51734b`.

This is **TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED**. It does not solve atomic Workspace publication, expected-prior-state compare-and-swap, concurrency-safe rollback/reconciliation, or automatic ArtifactManager registration after production execution. These remain the next P0 items. All work was performed directly on `main`; no branch was created and no validation command was run.

---

## Governing Git rule — main only

`MYAGENT_PROJECT_RULES.md` section 11 is the highest-priority project rule: all implementation, tests, documentation and commits must be made directly on `main`; creating any new branch is prohibited unless the user explicitly changes this rule. If a safe direct-to-main operation is unavailable, stop and report the limitation rather than creating a branch. This rule overrides conflicting workflow suggestions or documentation.

## Migration follow-up — 2026-10-16 (execution-response inventory; NOT VALIDATED)

A source-only follow-up compared the two 65-file execution-response branches against live main. They remain divergent (367/651 and 371/651); the envelope branch differs from the other branch in three test/history files only. Key runtime blobs were inspected; no isolated safe runtime hunk was accepted because inspected changes were superseded by main, older implementation snapshots, comment-only differences, or coupled to request/Workspace lifecycle contracts. This does not mean all branch-only capabilities are proven redundant.

Migration Register was updated at commit `e8a6cd1222604c72cf48db9a324cabe9b05953b7`. Content-level deletion candidates are documented, but no remote branch was deleted because the connected GitHub tool set lacks a branch-ref deletion operation. PR #298/#302/#305 remain open and unresolved.

First implementation priority when coding resumes on main: (1) ownership- and expected-prior-state-safe Workspace publication/reconciliation; (2) exact secure read-back followed by registration through the existing ArtifactManager; then (3) remaining Desktop/request-lifecycle acceptance gaps. No tests or validation commands were run.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (Live contract audit; NOT VALIDATED)

Live GitHub metadata reconfirmed PR #298, #302 and #305 are OPEN / DRAFT / `merged=false`; #302 remains stacked on `fix/semantic-admission-verification-operations`. No merge was inferred from its merge SHA. The refreshed Migration Register records live compare counts and branch-specific capability decisions. Current main already contains the scoped execution-intent/scheduler/path matching, provider capability alias and artifact format/read-back behavior, plus bounded Desktop cancellation and terminal semantic fallback. Remaining priority is transactional/concurrency-safe Workspace publication and wiring verified production/generic outputs into the existing ArtifactManager after read-back. Broad divergent execution-response/SSE branches were not transplanted wholesale. No PR was closed and no branch ref was deleted.

Migration Register: [docs/history/BRANCH_MIGRATION_REGISTER.md](docs/history/BRANCH_MIGRATION_REGISTER.md).

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (Terminal semantic fallback bounded; NOT VALIDATED)

A scoped capability from PR #302 is now on main: when semantic-admission SSE is terminal but has no extractable network payload, the bridge permits three consecutive one-second samples for a fresh valid DOM/body fallback, then fails deterministically with `semantic_payload_missing` or `semantic_fallback_rejected`. Valid fallback resets the counter; incomplete streams do not trigger this gate. The 1 MiB SSE capture cap remains unchanged. ADR-048 and the Request Lifecycle/Desktop Bridge contracts are updated.

Regression tests were added but NOT RUN; no Desktop E2E acceptance is claimed. PR #302 remains open for the remaining freshness, lifecycle, recovery, and real Desktop acceptance gaps. Migration Register: [docs/history/BRANCH_MIGRATION_REGISTER.md](docs/history/BRANCH_MIGRATION_REGISTER.md).

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (Open PRs reconciled against contracts)

The latest contract-to-code audit found no reason to wholesale-merge any of the three open PRs. PR #298's scoped execution-intent handoff, scheduler checkpoint/resume and path/content matching are already on main; its raw provider-planning exception feedback was not copied because main uses privacy-safe exception-type feedback. PR #305's capability alias routing, Markdown/plain-text generation, output-format contract, and generic executor format/read-back checks are already on main. PR #302's bounded pre-activation cancellation is now ported as ADR-047; adaptive 4–8 MiB SSE capture and the remaining coupled Desktop lifecycle work remain unaccepted.

PR #298, #302 and #305 remain OPEN / PARTIALLY MIGRATED / UNRESOLVED because each has remaining integration or acceptance gaps. Their divergent commit counts are not feature-completeness evidence. No branch was deleted; the available GitHub operation set has no branch-ref deletion action.

See [Migration Register](docs/history/BRANCH_MIGRATION_REGISTER.md) for current evidence and first-priority follow-up items.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (Desktop Bridge cancellation slice ported; NOT VALIDATED)

A bounded one-shot pending-cancellation registry was ported from PR #302. Cancellation arriving before `send` activation is consumed synchronously before provider lookup or asynchronous work, so the prompt is not submitted. ADR-047 and the protocol documents now specify the semantics. Regression coverage was added for one-shot consumption, bounded-capacity overflow, and reuse after consumption; tests remain NOT RUN. This does not prove cancellation interrupts an already active Provider interaction; PR #302 remains open for its remaining coupled SSE/request-lifecycle/Desktop acceptance gaps.

Migration Register: [docs/history/BRANCH_MIGRATION_REGISTER.md](docs/history/BRANCH_MIGRATION_REGISTER.md). Architecture Decision: ADR-047 in [docs/03_ARCHITECTURE_DECISIONS.md](docs/03_ARCHITECTURE_DECISIONS.md).

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (ArtifactManager validation centralized)

Registered-format validation is now centralized in `ArtifactManager.register`, so direct lifecycle registration inherits it. Known registered text files are read from Workspace, format-validated, and checked against actual byte-size/SHA-256 metadata before registration. `SoftwareFactoryArtifactBoundary` delegates to this authority, and binary artifact registration fails closed. ADR-046 records the decision.

The artifact capability remains PARTIAL / NOT VALIDATED / NOT ACCEPTED: Workspace mutation, read-back and registration are not transactional; concurrency-safe prior-state protection/rollback are missing; and production provider-task plus generic execution paths do not yet automatically register verified output. PR #305 remains open. See the Migration Register for next batch and branch dispositions.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (generic-composition artifact read-back partially ported)

The generic-composition `TaskOutputContractExecutor` now validates registered text formats before canonical Action execution and verifies exact Workspace read-back content, byte size, SHA-256 and format afterward. The secure `FileSystemManager` must share the exact same `WorkspaceManager` as `ActionExecutor`. Generic composition wires this dependency; unknown legacy source extensions remain supported and binary artifact production fails closed. Regression tests were added but NOT RUN.

Status remains PARTIAL / NOT VALIDATED / NOT ACCEPTED: a read-back failure can happen after mutation, concurrency-safe prior-state protection/rollback is missing, verified metadata is not yet registered with `ArtifactManager` by the generic execution path, and production provider-task execution is not connected to artifact registration after read-back. Direct `ProjectLifecycleComposer.register_artifact` now inherits registered-format validation from `ArtifactManager.register`. PR #305 remains open. See `docs/history/BRANCH_MIGRATION_REGISTER.md` for next-batch scope and branch dispositions.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (contract-driven branch reconciliation)

A narrow missing regression was ported to `backend/tests/test_coding_task_decomposer.py`: English natural-language requests for exact literal file content must stay on the local semantic path instead of being reclassified as provider artifact generation. The runtime guard was already on main; no older branch implementation was copied.

Architecture-contract review confirms the scoped execution-result contract, provider request identity, Persian file-content conversion, provider failure-reason preservation and JSON-only planning are already present or superseded on main. Several older branches have zero commits ahead of main. The two broad execution-response branches remain unresolved as whole refs because they also contain coupled artifact/planning/routing changes. PRs #298/#302/#305 remain OPEN / PARTIALLY MIGRATED / UNRESOLVED. No PR was closed; remote branch-ref deletion is unavailable through the current connector.

See `docs/history/BRANCH_MIGRATION_REGISTER.md` for branch-by-branch evidence, the current compare counts and remaining work.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (PR #305 artifact capability partially ported; phase label unresolved)

A bounded part of PR #305's artifact-production capability is now on `main`: `TaskOutputContract.format_id` is explicit, normalized, and propagated through provider planning; the production provider-task path validates registered text formats before canonical Action execution and checks exact Workspace read-back content, size, SHA-256, and format using the shared `FileSystemManager`. `SoftwareFactoryArtifactBoundary` validates known registered text formats before metadata registration. Regression tests were added but NOT RUN.

This is PARTIAL / NOT VALIDATED / NOT ACCEPTED. PR #305's source calls this Batch 25.8, but main's Batch 25.8 is already defined as Desktop Project-Orchestration UX & Lifecycle Observability; the artifact capability's phase mapping must be resolved without overwriting that canonical definition. A failed post-mutation read-back may leave the file changed; concurrency-safe prior-state protection and rollback/reconciliation remain incomplete. `SoftwareFactoryArtifactBoundary` now validates registered text formats before artifact registration, but the production provider-task path is not automatically wired to that boundary and `ProjectLifecycleComposer.register_artifact` still bypasses format validation. The generic-composition executor also lacks equivalent checks. These are explicit next-batch items in `docs/history/BRANCH_MIGRATION_REGISTER.md`. PR #305 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED; #298/#302 remain open for separate gaps. No wholesale merge or branch deletion occurred.

Commits: `ed638ca4d03e2977f5c71d4c3d73ba2b7e738a4f`, `74e96e9ad869119913dfde28de36f6daf46e4409`, `4c48943c0f31bef2f8d93e0f6f2da69e84caf367`, `295340a9e16b4735893e6f7ee95c35de2160795f`, `3a145312a5e8a8a7f72ca44e5fb179deb98006d3`, `60d95c5245bd4ff8b65f0b92a4045674c53b39d6`, `fda5659fd1e5c6aaad4b175fee68165c7c4c81a4`, `6dc27b932359ba68c5d636e669e12b1fc80384bb`, planning contract propagation `a4f7ef62140201f2fa91c2b89fb3bde3eab07e9e`, planning tests `0a182856b188303e81b43985f10e6e08a4a71406`; Migration Register `4160324bae78fd73c2daa07dce7b354b49440f6c`, Provider Contract `aebaf5464a0b62d6ab02d264a791484c4dbf625b`, Changelog `32dc6b2b2e0fca93e6b94b4f0566d07b36df5a07`.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (source-level branch re-audit)

Follow-up audit on main baseline `891967ba5bb1032e8303b8e9dd4cd8c9dd5bc25b`: #298/#302/#305 compare at 207/508, 593/508, 369/508 commits ahead/behind, respectively. Shared ActionExecutor is identical across all three branch refs and main; divergent provider-planning, execution-engine and artifact output-contract components remain coupled. No safe independent runtime slice was established; no runtime code changed. Register commit `4a51a6965cfdc41eea9b92be7ce245ef7af1ebb6`; changelog commit `b88f0802ad0962d0124bb223eaefe21ccbe2b2a1`. All three PRs remain OPEN / PARTIALLY MIGRATED / UNRESOLVED; no branch refs deleted. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (live branch disposition)

Migration Register refreshed against audit baseline `main` `f10b70d8b913f288d1c790fafc692094f8b8d026` (register commit `6c310c3aafc37b6f98544fdd7dde894c707686cd`; changelog commit `5bae6d785424c1dc4431b7d2a230358d70340a87`). At that baseline #298 was 207 ahead / 505 behind, #302 593 / 505 (stacked on a non-main base), and #305 369 / 505; these are Git-history divergence counts, not capability counts. #298/#302/#305 remain OPEN / PARTIALLY MIGRATED / UNRESOLVED because their complete scopes are not proven transferred or superseded. No independent safe runtime slice was established; no runtime code changed. #307–#310 are merged for bounded slices; prior closed-PR dispositions remain in the register. No branch refs deleted or force-updated. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (additional source audit)

Migration Register updated in commit 9e934b13d0346e35c3e01d7c949687a8ca5fb3e8. Source-blob inspection confirms #305 Markdown/plain-text generation and artifact-registry tests already exist on main, with additional fenced-content coverage. #302 terminal SSE handling and capture-limit diagnostics are also on main; adaptive deviceMemory scaling is not adopted. The remaining transaction/execution and request-lifecycle scope means #298, #302, #305 stay OPEN / PARTIALLY MIGRATED / UNRESOLVED. No runtime code changed and no remote branch ref was deleted. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16 (live audit)

Audit baseline `main`: `5d17e237f086ab1513e562bbfc29eb29cb515578`. Migration Register refreshed in commit `6e50e3b5a46992d6a69542a90e06969f64cf7c41`. Live comparisons: #298 207 ahead / 499 behind (37 files), #302 593 ahead / 499 behind (51 files; PR base is a stacked non-main branch), #305 369 ahead / 499 behind (65 files). All three remain OPEN / PARTIALLY MIGRATED / UNRESOLVED; their remaining cross-layer scopes are not proven fully transferred or superseded, so none qualifies for closure. #299/#300/#301/#304 remain closed/unmerged; #306 is merged into #305's non-main base; #307–#310 are merged to main for bounded scopes. No runtime code changed and no remote branch ref was deleted. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Migration status update — 2026-10-16

Latest live compare against main `f116f2a8257134b4c495a2182062939b0aab24b1`: #298 is 207 ahead / 487 behind (37 files), #302 is 593 ahead / 487 behind (51 files; stacked on a non-main base), and #305 is 369 ahead / 487 behind (65 files). All three remain open because their remaining cross-layer scope is incomplete. #307, #308, #309, #310 are merged. #305's output-contract executor test cannot be transplanted alone: current main lacks the secure Workspace read-back constructor/API it expects. No runtime code changed in this pass. Validation NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Branch migration update — 2026-10-16 (PR #310)

PR #310 is CLOSED / MERGED into main at `f1e8d17bb79d1281cad08b4adb6b29c71b7b9034`. It adds a single real-action Workspace write/read-back regression test; runtime code was already present on main. This is only a test slice, not completion of #298 or #305. #298, #302 and #305 remain open with unresolved cross-layer scope. Tests and validation NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Branch migration update — 2026-10-16

PR #309 is CLOSED / MERGED into main at `8f79c285b1ad3b293951e4fb6f1c291fcbf17b7d`, transferring five provider-planning correction regression tests only. Runtime retry/privacy-safe logging behavior was already present on main. This does not complete #298; #298, #302 and #305 remain open with unresolved cross-layer scope. Tests and validation NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Branch migration live review — 2026-10-16

Audit baseline `e83a3d240cc3157b32d278bcc7ce915b61b46988`. #298, #302 and #305 remain OPEN with unresolved cross-layer capability scope. Comparisons: #298 207 ahead / 475 behind (37 files), #302 593 / 475 (51 files), #305 369 / 475 (65 files). Scheduler and artifact-registry implementation/test files already match main; do not duplicate them. No new runtime slice was proven safe to transfer. #307/#308 are CLOSED / MERGED. Validation NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## Branch migration disposition — 2026-10-16 (NOT VALIDATED)

Audit baseline `a86450ff2a5c7d65078ee73bff05b3278c7e3e81`. #307 and #308 are closed/merged. #298, #302 and #305 remain open with unresolved cross-layer scope. History comparisons are #298 207 ahead / 472 behind (37 files), #302 593 / 472 (51 files), #305 369 / 472 (65 files); these are not capability counts. No further safe code slice was established in the latest review. Tests and validation commands NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Branch migration update

- PR #308 merged test-only visibility verifier regressions at `8cf8b336a2ea5c088cfe2ce54917831fc423485e`; the changed test file was read back from main. Tests were NOT RUN.
- Source branch refs for #307 and #308 were not deleted because branch-ref deletion is unavailable through the current connector.
- At audit baseline `8cf8b336a2ea5c088cfe2ce54917831fc423485e`, #298/#302/#305 remain open with incomplete cross-layer scope. Comparisons: #298 207 ahead / 468 behind (37 files); #302 593 / 468 (51 files); #305 369 / 468 (65 files). Counts measure history divergence, not capability gaps.
- No further runtime migration was proven safe in this pass. Tests, formatter, analyzer/linter, build, CI, link checker and Desktop E2E NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Refreshed branch migration disposition (NOT VALIDATED)

- Latest audit baseline: `main` `70150d41094eb4902be83e2787c373358cb64785`.
- #307 remains CLOSED / MERGED; its source branch ref still exists because branch deletion is unavailable through this connector.
- #298, #302 and #305 remain OPEN because their full scopes are incomplete. Current comparisons: #298 207 ahead / 463 behind (37 files); #302 593 / 463 (51 files); #305 369 / 463 (65 files). These are Git history counts, not feature gap counts.
- No additional safe runtime slice was proven; no runtime code changed. Tests/formatter/analyzer/build/CI/Desktop E2E NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Latest branch migration disposition (NOT VALIDATED)

- Current main at audit start: `6eaab0b210dc81e2e71c8c306185f7a566a073b8`.
- PR #307 is closed/merged; it transfers the isolated WebKit content-process recovery slice from #302. The source branch ref still exists because branch deletion is unavailable through this connector.
- #298, #302 and #305 remain open: their full cross-layer capability scopes are incomplete. #302's TaskService terminal outcomes already exist on main; do not reapply them.
- Compare against main: #298 207 ahead / 460 behind (37 files); #302 593 ahead / 460 behind (51 files); #305 369 ahead / 460 behind (65 files). These counts describe history divergence, not missing features.
- No additional safe standalone runtime slice was established in this audit; no runtime code changed. Validation commands NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Isolated WebKit recovery migrated

- PR #307 merged into `main` at `169121aed7c2b5fd74b227bb8715bf9003ff8cde`; it migrates only the isolated WebKit process-termination recovery slice from #302.
- Migration Register commit: `fa7f20e894df7d7a844fba5cff9de2a9c5710918`; Changelog commit: `0a7b6a434e59905f85ea1accb2877f5306718419`. Both were read back from GitHub.
- #302 remains OPEN because its remaining adaptive SSE/request lifecycle/visibility/bridge scope is incomplete. #298 and #305 remain OPEN. PR #307 is closed/merged; its branch ref was not deleted.
- Validation commands NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final live branch disposition snapshot

- Migration Register commit: `0c007e0d645e0087e415a599ff731be6a50cc782`; Changelog commit: `323378d365cb676a20a407c6a04818d658c6a2af`. Both files were read back from GitHub.
- Current migration set: #298/#302/#305 OPEN with incomplete cross-layer scope; #299/#300/#301/#304 already CLOSED/UNMERGED with capabilities present/superseded as recorded; #306 already CLOSED/MERGED into #305, not main.
- No branch ref deleted and no PR state changed. No new runtime code was transferred in this pass because no independent safe slice was established.
- Validation commands NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Closed-PR capability disposition review

- Migration Register updated in commit `3d68b7ca876c560a252b8c3c38edcbfcc8fd1229`; changelog commit `fa09dfa78a7102ca6eee62d205d52801342d17e8`. Both were read back from GitHub.
- #299 capability is superseded by current main; its refresh regression test is already identical. #304 Phase 28 definition/acceptance contract files are already identical to main. These PRs were already CLOSED / UNMERGED; no merge is implied.
- #300/#301 remain closed with their capabilities superseded/present as recorded; #306 remains closed/merged into #305, not main. #298/#302/#305 remain OPEN due incomplete cross-layer scope.
- Branch refs were not deleted because no branch-ref deletion action is available in this session and stacked dependencies must be protected. No runtime code changed; validation commands NOT RUN.
- Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — File-level branch reconciliation

- File-level exact matches were verified against live GitHub content and recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `42e70cb14b5bd5e80a8fe67e1e78053c9c47ddea`; changelog commit `9a40bfe4444297183af8db8c54147dc0027b9697`. Both were read back.
- Already-present slices: #298 scheduler + tests; #302 Workspace Explorer + widget tests; #305 artifact capability registry. Do not copy these again. Main's Markdown/plain-text fence-preservation guard is newer than the #305 branch and must not be overwritten.
- #298, #302, #305 remain OPEN; their remaining scope is not fully migrated. Other reviewed PRs are already closed with dispositions in the Migration Register. No PR or branch ref was newly closed/deleted.
- Validation commands remain NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Follow-up branch migration audit

- Audit-start `main`: `11d75f4febd60f5de7411e24828a8a5f47285ce9`.
- Latest per-PR decision is recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `a977bfa6101626650a7409aadb25047328affdbd`; follow-up changelog commit `430b23f96b662176ce13fc6948c7f09d4de48b11`. Both were read back from GitHub.
- #298: OPEN, 207 ahead / 444 behind, 37 files; #302: OPEN, 593 ahead / 444 behind, 51 files; #305: OPEN, 369 ahead / 444 behind, 65 files. The remaining cross-layer scope is not proven fully migrated or safe to transplant as isolated slices.
- #299/#300/#301/#304 remain already CLOSED / UNMERGED; #306 remains already CLOSED / MERGED into #305, not main. No PR newly closed and no branch ref deleted.
- No runtime code changed in this pass. Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions and Desktop E2E were NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Live branch migration disposition refreshed

- Current audit-start `main` SHA: `12333abeaccc9f99e7f4835cad58b6db1d05904a` (before this documentation update).
- Authoritative per-PR migration status refreshed in `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `ba2c29550aa07e6f2c5917e4dd7c3db398689220`; changelog entry committed as `3e1084a50891fa5fbfd87e95daf6f4e9823de10d`. Both were read back from main.
- #298 (207 ahead / 441 behind; 37 compared files), #302 (593 / 441; 51), and #305 (369 / 441; 65) remain OPEN because residual scope is not fully and safely migrated. These are history divergence counts, not missing-capability totals.
- #299/#300/#301/#304 are already CLOSED / UNMERGED; #306 is CLOSED / MERGED into #305's non-main base. Their reviewed capability dispositions are documented in the register. No PR was newly closed and no branch ref was deleted; stacked refs are retained.
- #305's artifact registry/test foundation is on main, but production contract enforcement, secure read-back, concurrency-safe prior-state protection, and ArtifactManager registration/failure semantics remain incomplete. Do not close #305 until that production boundary is integrated and reviewed.
- No runtime code was changed in this audit. Tests, formatter, analyzer, build, link checker, CI/GitHub Actions and Desktop E2E were NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Artifact registry foundation ported from PR #305

- Added `backend/agent/domain/artifact_capability.py` and `backend/tests/test_artifact_capability_registry.py` from the reviewed #305 source blobs; commits `9e7433274448e15508ff476a87d5bb34951a91e4` and `85395cc7c6264976803a814ebe2abe325697f319`. Exact content was verified by reading both files back from `main`.
- This is only a pure-registry foundation, not complete artifact production: production executor wiring, secure read-back, concurrency-safe prior-state checks and ArtifactManager registration remain. Keep #305 open; #298/#302 also remain open. Preserve closed stacked source refs.
- Tests are NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. Authoritative status: `docs/history/BRANCH_MIGRATION_REGISTER.md`.

---

## 2026-10-16 — Live branch migration disposition verified

- Authoritative register refreshed and read-back verified: `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `81add99b4100aff36d54a67b13396549abcad69d`; changelog commit `38b8ae3cf512452163ae93859600fbc1e12b6efc`.
- Current comparison baseline before this documentation pass: `main` `f67c96331e2d5d04bf4091726f468d66e35b27e2`. #298/#302/#305 remain OPEN and incomplete (207/433, 593/433, 369/433 ahead/behind; 37/51/65 compared files). Counts are history divergence, not missing-capability counts.
- #299/#300/#301/#304 remain CLOSED / UNMERGED; #306 remains CLOSED / MERGED into a non-main base. Their reviewed capabilities are present or superseded on main; source refs are preserved due to stacked-history dependencies. No remaining PR was safe to close.
- No runtime code was changed because the remaining #305 artifact path needs a concurrency-safe transaction spanning validation, prior-state protection, read-back and artifact registration. No tests, formatter, analyzer, build, CI/GitHub Actions or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Migration audit refreshed against latest main

- Current migration register: `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `76e2260caa97682a7110f41f49421d6cc322d1a0`; changelog entry commit `76129e73b4dab8124a08cb8bdbb003122f714da6`.
- Latest comparison baseline before these documentation commits: `3879b712525d5a9135d4addf4b6919b0df48c2b5`. #298, #302 and #305 remain open (207/430, 593/430, and 369/430 ahead/behind; 37/51/65 files respectively).
- No additional production code was safely portable in this pass. #305's next bounded batch is the transaction boundary joining format validation, expected prior-state/concurrency protection, read-back and artifact registration; avoid rollback that overwrites intervening user changes.
- #299/#300/#301/#304/#306 remain closed; source refs retained. No tests, formatter, analyzer, build, CI or Desktop E2E run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Live branch migration disposition reconciled

- Migration register: `docs/history/BRANCH_MIGRATION_REGISTER.md`, latest reconciliation commit `44f5c1d1d1b09046e78e5b2e24b0cb71b184e072`; changelog entry commit `5f537ae66e2349c8611d6e74f06ee7c919908f16`.
- Reviewed capability scopes on `main` or explicitly superseded: PRs #299, #300, #301, #304 and #306 (all already closed). Their source refs remain preserved; some are stacked bases.
- Keep #298, #302 and #305 open: remaining capabilities are not fully reconciled. #305 needs an atomic/rollback-safe artifact mutation and registration boundary before its format-aware production path can be transferred safely.
- No branch refs deleted and no runtime code changed in this audit. No tests, formatter, analyzer, build, CI or Desktop E2E run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Branch migration capability reconciliation

- Authoritative migration register: `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `b3e98711f09e0478c3103232076c95dd88518823`; changelog: commit `b5522e718c8d9db395530ffd501d53bd6c07a812`.
- Capability scopes already represented or explicitly superseded on `main`: #299 Desktop workspace refresh; #300 semantic verification admission and bounded failure diagnostics; #301 interaction-aware capture diagnostics (its 256 KiB proposal is superseded by the existing 1 MiB finite limit); #304 Phase 28 documentation (still RESERVED / NOT ACTIVE); #306 canonical execution-response gate. These PRs were already closed. Their source refs remain preserved.
- Keep #298 OPEN (207 ahead / 424 behind; 37 compared files), #302 OPEN (593 / 424; 51), and #305 OPEN (369 / 424; 65): remaining changes are coupled or unsafe to port unchanged. #305 artifact production needs rollback-safe transaction semantics before transfer.
- No source refs deleted and no PR state changed in this pass. Static code/metadata inspection only; no tests, formatter, analyzer, build, CI or Desktop E2E run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Fresh live branch migration audit

- Authoritative migration register refreshed at `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `b7063b9c97f650893d750038e03877f3ba009c24`; changelog commit `8f9123d00256d4cf84e4c8b9f6ef81a25d663a06`.
- Current open heads remain #298 `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` (207 ahead / 421 behind; 37 compared files), #302 `b37533d2c4a7930f6d138ddc7c150f63105609d7` (593 / 421; 51), and #305 `0a24773588e9f27931ad4626ae06b675a9392592` (369 / 421; 65). Compare counts describe divergent history, not missing capability.
- #298 and #302 retain coupled execution/lifecycle/transport changes. #305's alias routing and Markdown/plain-text extraction are represented on `main`, but its artifact registry/format-aware read-back integration is not complete there; its candidate executor can fail after mutation without rollback. Keep all three PRs open.
- #306 is complete for its reviewed bounded execution-response gate, regression cases and Desktop contract on `main`; the PR is already closed/merged into #305's non-main base. #299/#300/#301/#304 remain closed unmerged for their reviewed scopes. Source refs preserved; none deleted.
- No runtime changes, tests, formatters, analyzers, builds, CI or Desktop E2E in this pass. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Live branch migration status

- Latest live-head migration decisions are recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md` (commit `48ee59a7e9d60972d7a3cf63f83264f1fc8f54a4`); changelog checkpoint `c9e3c8e8c1ecdbf005051ac7e60de0497da6fa05`.
- Against audit baseline `1c35c7e2758d5052a2da8f3aca6a8d3daa3d1ae9`, #298 OPEN (207 ahead / 418 behind; 37 files), #302 OPEN (593 / 418; 51 files), and #305 OPEN (369 / 418; 65 files). These counts describe divergent history, not missing capabilities. All three retain cross-cutting changes; #305's artifact output path requires rollback-safe transaction semantics before a safe port.
- #299/#300/#301/#304 remain closed unmerged for reviewed superseded/reserved scopes. #306 remains closed; its bounded execution-response capability is present on `main`, but its historical source branch ref is preserved.
- No runtime code changed and no source refs were deleted in this pass. Static metadata/source inspection and document read-back only; no tests, formatters, analyzers, builds, CI or Desktop E2E. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final branch migration disposition

- Final live PR states and next actions are recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md` (commit `cc4dfb2f1d4b016da2cc64f347b7f425a4e57ebb`); corresponding changelog entry: `docs/history/CHANGELOG.md` (commit `5f313d82033392495c3ee41a1c8d355e02bf1c77`).
- Audit baseline: `main` `281cbe30f020712b231bf69673880bae8963dd99`. #298 OPEN (207 ahead / 415 behind; 37 files), #302 OPEN (593 / 415; 51 files), #305 OPEN (369 / 415; 65 files); their remaining changes are coupled and not safe for whole-branch merge. #299/#300/#301/#304 remain closed unmerged for reviewed superseded/reserved scopes. #306 remains closed; its bounded execution-response gate, regression cases and Desktop contract are represented on `main`, without deleting the source ref or claiming all branch history was merged.
- No runtime code changed in this pass; source branch refs were preserved. Static GitHub metadata/diff and documentation read-back only; no tests, formatters, analyzers, builds, CI or Desktop E2E. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Continued branch migration audit

- Latest authoritative Migration Register commit: `0b5dd3b60046f7c9c66af5a46bc94cb5ac73d60d`; changelog checkpoint: `ad899c99657d9972138c5e97ff5a41c932553ba9`.
- Compared #298/#302/#305 against main snapshot `4d6ef4373410c32b01d43f43d3ce747a5a693f0b`: #298 207 ahead / 412 behind (37 files); #302 593 / 412 (51 files); #305 369 / 412 (65 files). Existing admission, visibility verification and provider capability alias behaviors are already represented on main.
- #305's remaining artifact output integration is not safe to port unchanged because read-back failure currently does not restore a previous Workspace file. #298/#302 also retain coupled execution/lifecycle changes. All three remain open; #299/#300/#301/#304 remain closed unmerged for reviewed scopes; #306 remains closed/merged into a non-main base with its bounded gate on main. No branch refs deleted.
- Static source review/read-back only; no tests, analyzers, builds, CI or Desktop E2E. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Continued safe branch migration review

- Latest authoritative register commit: `d508424cf0d78f7dd9ea605a49296e0ffcfaf9e6`; changelog checkpoint: `362d7e2ec42a77f0d39fe8bab90df47f8e681487`.
- Open heads remain #298 (207 ahead / 409 behind; 37 files), #302 (593 / 409; 51 files), and #305 (369 / 409; 65 files) against audit-start main snapshot `41c5b339ee62f88013734512b1ae63100680d015`. Source review confirms some headline capabilities already exist on main; remaining differences are cross-cutting or dependency-coupled, so no new code slice was safely transplanted and these PRs stay open.
- #299/#300/#301/#304 remain closed unmerged for reviewed duplicate/superseded scopes. #306 remains closed/merged into a non-main base; its bounded response gate is independently on main. No branch refs deleted.
- Static inspection/read-back only; no tests, analyzers, builds, CI or Desktop E2E. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final live-head reconciliation for branch migration

- Authoritative register refreshed and read-back verified: `docs/history/BRANCH_MIGRATION_REGISTER.md` (latest reconciliation commit `29069b23d7a655198d425a08bca1e179d59250f6`); changelog checkpoint `811f5572617a2ca10f79ef42e118c0cc1df957ba`.
- Audit-start `main` comparison baseline: `292c2b30e716f1b3346df7541a2df59843fe8f86`. #298, #302 and #305 remain open because cross-cutting execution/admission, transport/lifecycle, and artifact-production capabilities are not fully transferred. #299/#300/#301/#304 remain closed unmerged for reviewed duplicate/superseded scopes. #306 is closed/merged into a non-main base; its bounded execution-response gate is independently present on main.
- No branch refs deleted and no tests, analyzers, builds, CI or Desktop E2E run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Branch migration final disposition refresh

- Live PR/head comparison and the final per-branch decisions are recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md` (register commit `1b1ff203d311b893b43f99cffaa6a8c63f248e4b`).
- #298, #302 and #305 remain open/unmerged because missing capabilities are coupled across execution, lifecycle/transport, or artifact-production/Workspace verification. #299, #300, #301 and #304 remain closed unmerged for their reviewed duplicate/superseded scopes. #306 is closed/merged into a non-main base; its bounded execution-response gate is now independently represented on `main`.
- No source branch refs were deleted. Static inspection only; no tests, analyzers, builds, CI or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Execution response gate migration checkpoint

- Ported the isolated PR #306 execution-response shape gate to `main` in `desktop/lib/services/webview_bridge_service.dart`, added unexecuted regression coverage, and documented the Desktop contract. This rejects invalid/incomplete execution response shapes before `execution_completed`; backend ActionProtocol/ActionValidator remains authoritative.
- Evidence and exact commits: `docs/history/BRANCH_MIGRATION_REGISTER.md` (latest register commit `ac17110e3548adcbb157ba5065a6b8cb8d8099cf`); implementation `c1e3aabaa7ddde1a0781dd02517a1113b4f48950`; tests `f6dee11fc79fe7c007bc3e7eaa324884a5cf7f2d`; contract `43b5ea9b68fd2b61ec959f7e4c419b097ce76800`. No tests/analyzers/build/CI/Desktop E2E were run; this is not acceptance evidence.
- Migration PR state: #298, #302 and #305 remain open/unmerged; #299, #300, #301 and #304 remain closed/unmerged; #306 is merged into its non-main base. Source branch refs remain intact. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Fresh migration audit: remaining heads are not safe to close

- Rechecked the current PR heads against `main`. #298 (`7b14f04bcd34ea92fc9ab8302512925cdf448ea4`), #302 (`b37533d2c4a7930f6d138ddc7c150f63105609d7`) and #305 (`0a24773588e9f27931ad4626ae06b675a9392592`) still contain coupled behavior not fully represented on `main`; none was merged or closed.
- #299, #300, #301 and #304 remain closed unmerged. Source branch refs were preserved.
- The exact compare evidence and transfer decisions are recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md`. Static inspection only; no tests, formatter, analyzer, build, CI or Desktop E2E were run.
- Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Closed superseded SSE cap PR #301

- Closed PR #301 without merging: its proposed 256 KiB capture cap is rejected in favor of the existing finite 1 MiB cap on `main`; its safe content-free diagnostics subset was already ported separately.
- The source branch was retained. PR #301 was read back as closed and unmerged. No tests or runtime validation were run.
- Remaining tracked migration PRs: #298 and #302 are blocked as coupled changes; #305's artifact-production work needs a cohesive architecture batch. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Closed fully reconciled migration PRs #299, #300 and #304

- Closed PR #299 without merging because its Workspace refresh scope is already represented on `main`; the current implementation retains stronger refresh race/load-generation protections. The source branch was retained.
- Closed PR #300 without merging because the semantic verification operation/allowlist and bounded provider-failure diagnostics are already represented on `main`. A separate test-strengthening observation remains follow-up work, not a missing capability. Its branch ref was retained because PRs #301/#302 still use it as their base.
- Closed PR #304 without merging because its Phase 28 acceptance contract, definition and roadmap content are already represented on `main`. Phase 28 remains RESERVED / NOT ACTIVE. The source branch was retained.
- The exact reviewed heads are recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md`; all three GitHub states (#299, #300, #304) were verified as closed and unmerged.
- No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final branch-migration disposition recorded

- Updated `docs/history/BRANCH_MIGRATION_REGISTER.md` with the authoritative final migration disposition for current heads #298, #299, #300, #301, #302, #304 and #305.
- Duplicate/already-present migration items are now closed for their exact reviewed source head; unchanged heads must not be re-reviewed or re-transferred absent a new concrete gap, changed contract, or source-head update. This closes migration bookkeeping only, not PRs or phase acceptance.
- #301's bounded diagnostic subset remains the only partial port in this set; #299/#300/#304 are closed as already represented on main; #298/#302 remain blocked from whole-PR/partial transfer; #305's artifact-production slice remains a cohesive future batch.
- No PR was merged/closed, no branch was created/deleted, and no code was changed. Static review/documentation only; no tests, formatter, analyzer, build, CI, link checker, or Desktop E2E were run.
- Phase 25.7: OPEN / NOT ACCEPTED. Phase 26: BLOCKED. Phase 28: RESERVED / NOT ACTIVE. See the migration register for exact head SHAs and reopen triggers.

---

## 2026-10-16 — Full live PR recheck and migration decision (no new code port)

- Re-read the canonical rules, root project context, and migration register from `main`. Live blob SHAs at inspection: rules `1bb0d39a04185b77b678b74cf1c6b26ba7dc0ba2`; root context `8dead9fe4aab4496f8201e8a7a2e2a8ee7ed4ee8`; migration register `4b0e93ddf084edd1cde7a0b6c618939ec54ba85d`.
- Re-fetched PR metadata for #298, #299, #300, #301, #302, #304, and #305. All seven remain OPEN / Draft / NOT MERGED. Current head SHA and base:
  - #298: `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`, base `main`, mergeable=false.
  - #299: `1d378bb4c699c5d94c5be7c15fd3705731ff8816`, base `fix/existing-workspace-task-admission`, mergeable=false.
  - #300: `18da74cae6436f1a354657f6683b8abc7e91a390`, base `fix/existing-workspace-task-admission`, mergeable=false.
  - #301: `d143a5f8dcb175b663663cf112fdc4e38510d9da`, base `fix/semantic-admission-verification-operations`, mergeable=true.
  - #302: `b37533d2c4a7930f6d138ddc7c150f63105609d7`, base `fix/semantic-admission-verification-operations`, mergeable=true.
  - #304: `a8d20e0de93765b55f1e00a144659ac84ed1549d`, base `main`, mergeable=false.
  - #305: `0a24773588e9f27931ad4626ae06b675a9392592`, base `main`, mergeable=false.
- GitHub's current open-PR search returned these same seven PRs; no additional open PR appeared in that search. Mergeability is metadata only and is not acceptance evidence.
- Compared each source head against current `main`. No new bounded code port was justified: #298/#299/#300/#302 remain entangled with execution admission, task lifecycle, cancellation, semantic freshness/correlation, and Workspace verification; #301's 256 KiB proposal remains below main's 1 MiB capture bound and its diagnostic source depends on capture semantics; #304's contract/docs must not be duplicated; #305's artifact capability registry, output format contract, Action binding, secure read-back, metadata/rollback and production executor form one cohesive multi-file batch. No tests or runtime validation were executed.
- No source PR was merged/closed, no source branch was deleted, and no new branch was created. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.
- Validation restrictions honored: no tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. This checkpoint is a static repository/PR review, not a PASS or acceptance result.

---

## 2026-10-16 — PR #301/#304 live recheck (no new code port)

- PR #301 remains OPEN / Draft / NOT MERGED. No code ported: its 256 KiB capture limit is lower than main's existing 1 MiB bound, and its diagnostic-source changes require capture-semantics evidence. PR #304's Phase 28 documentation is already on main; no duplicate port.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. Details: `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #300 / #302 follow-up checkpoint

- Confirmed PR #300 semantic NLU and PR #302 workspace scan endpoint are byte-identical to main. Retained main's stricter duplicate-path rejection and terminal-request guards in workspace visibility verification. Did not port native WebView exception-detail logging due unresolved sensitive-data risk.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. PR #300 and #302 remain OPEN / Draft / NOT MERGED. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #305 artifact production seam follow-up checkpoint

- Rechecked provider routing, capability aliases, Markdown extraction, output contracts, and artifact registration against PR #305. Alias matching/routing is already on main; main preserves fenced examples in Markdown/text artifacts, while the PR source unwraps them globally.
- Artifact capability registry, format IDs, canonical Action binding, Workspace read-back and hash checks, and ArtifactManager metadata/rollback form one coupled slice. No partial production code was transferred; binary output remains fail-closed.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. PR #305 remains OPEN / Draft / NOT MERGED. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #298 explicit-provider fallback review checkpoint

- PR #298 remaining patches introduce direct execution of pre-admitted StructuredIntent operations and an explicit-provider fallback on local semantic-resolution errors. The change crosses admission, execution routing and Action validation; its exception-text logging is not proven safe for sensitive data. Existing-workspace path checks also require confirmation against canonical workspace/symlink and UI-evidence boundaries.
- No code was transferred and no tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. PR #298 remains OPEN / Draft / NOT MERGED. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #298/#299/#305 dependency-boundary review checkpoint

- PR #299's Workspace refresh changes are already represented on main; the source Explorer is older and was not copied over current code.
- Reviewed remaining PR #298/#305 production execution and Batch 25.8 artifact-capability differences. They are coupled across admission, durable intent/outcome reconciliation, verification, output-contract format metadata, secure Workspace read-back, artifact registration and rollback. No safe independent hunk was identified.
- No code was transferred and no tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. PRs #298, #299 and #305 remain OPEN / Draft / NOT MERGED. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #298/#300/#301 residual review checkpoint

- Compared the remaining candidate files for PRs #298 and #300 against main: `backend/agent/actions/executor.py`, `backend/agent/domain/task_scheduler.py`, `backend/agent/semantic/intent_converter.py`, `backend/agent/semantic/nlu.py`, and `backend/agent/task_runner.py` were identical at the inspected refs. No duplicate code was transferred.
- PR #301's 128→256 KiB capture-cap change remains rejected because main already uses the bounded 1 MiB bridge foundation. Native WebKit exception details were not copied into logs without proof they exclude sensitive content.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. PRs #298, #300 and #301 remain OPEN / Draft / NOT MERGED. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 residual lifecycle review and PR #304 reconciliation

- Re-reviewed remaining PR #302 patches for execution-engine verification, API visibility evidence, semantic routing, deferred-run ownership/cancellation, and Desktop/WebView lifecycle. These cross request identity, cancellation, and UI-evidence boundaries; no additional safe isolated hunk was established. Main retains stricter duplicate normalized-path rejection.
- PR #304's Phase 28 documentation registration is already represented on main; no duplicate transfer or phase-status change.
- No code transferred and no tests, formatter, analyzer, build, link checker, CI, or Desktop E2E run. PRs #302 and #304 remain open/Draft/unmerged. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 remaining capture review checkpoint

- No additional code ported: remaining semantic fallback, freshness, cancellation, and SSE diagnostic changes are lifecycle-coupled and not established safe by static review alone.
- Main retains the 1 MiB capture limit and explicit [DONE] completion handling. No validation evidence added; PR #302 remains open/draft/unmerged.

## 2026-10-16 — PR #305 provider/artifact review checkpoint

- No code ported: selected execution/semantic files are already identical; planning retry/documentation contracts and Phase 25.8 artifact capability changes remain deferred. Source raw validation feedback is not adopted.
- No validation evidence added; PR #305 remains open/draft/unmerged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 workspace-verification review checkpoint

- Retained main's stricter duplicate-path validation and terminal-request guards; no code ported. Workspace UI/service files checked are already identical to source.
- No validation evidence added; PR #302 remains open/draft/unmerged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 cancellation-race review checkpoint

- Deferred early-cancellation and page-signal changes because request-ID reuse and lifecycle race safety are not established by static review.
- No code or validation evidence added; PR #302 remains open/draft/unmerged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 application-intent review checkpoint

- Deferred coupled semantic-routing and filesystem-action mapping changes from `application_intent_integration.py`; no safe independent hunk established.
- No code or validation evidence added; PR #302 remains open/draft/unmerged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 WebKit recovery review checkpoint

- WebKit termination recovery is a coupled multi-file lifecycle change and was not partially transferred. The bridge-server reason-string change remains deferred pending consumer compatibility evidence.
- No code or validation evidence added; PR #302 remains open/draft/unmerged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 UI/TaskRunner reconciliation checkpoint

- `desktop/lib/screens/workspace_explorer.dart` and `desktop/lib/services/workspace_service.dart` are byte-identical on main/source. The main.dart workspace-refresh difference was not transferred because replacement could alter current refresh behavior and combining both paths duplicates scans. TaskRunner source changes mix deferred cancellation, semantic-admission race handling, intent selection, and diagnostics; no safe independent hunk was established.
- No code or validation evidence added in this pass. PR #302 remains open/draft/unmerged; phase gates unchanged. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 SSE reconciliation checkpoint

- Current main already has the bounded explicit-`[DONE]` SSE path and terminal task-status compatibility. Adaptive 1–8 MiB capture, broader end-turn/status heuristics, and extra diagnostic logging were not ported in this pass; see `docs/history/BRANCH_MIGRATION_REGISTER.md`.
- PR #302 remains open/draft/unmerged. No tests or validation commands were run; phase gates unchanged.

## 2026-10-16 — PR #302 terminal admission-state polling compatibility (validation pending)

- Ported the narrow Desktop status-state fix to `desktop/lib/services/task_service.dart`: `intelligence_proposed`, `clarify`, and `rejected` are accepted by status validation and terminate polling, consistent with existing Backend TaskRunner responses.
- Target commit `ba9423a19227249fb9ed4d0363c6d97506b710a4`; source PR #302 head `b37533d2c4a7930f6d138ddc7c150f63105609d7`. Adaptive SSE cap and old diagnostic hunks were not ported; current main capture limits remain unchanged.
- PORTED — NOT VALIDATED. No tests, formatter, analyzer, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.
## 2026-10-16 — PR #304 Phase 28 acceptance contract and roadmap transferred (gated)

- Added the source contract `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md` and registered Phase 28 in `docs/roadmap/ROADMAP.md`; the definition file was already present on `main`.
- Source PR #304 branch `phase28-product-capability-correctness-acceptance`, head `a8d20e0de93765b55f1e00a144659ac84ed1549d`. Target contract commit `5e9e72844334cbbb1a002c27c68305a5e0cfd2cf`; roadmap commit `93b01b6349a53e29c1e645706878c30b13db95c7`.
- Documentation/planning only. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 28 remains RESERVED / NOT ACTIVE; Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED.

---

## 2026-10-16 — PR #302 workspace API scoped directory listing (validation pending)

- `backend/api/workspace.py` now accepts an optional workspace-relative `path` on `GET /api/v1/workspace/scan`, defaulting to `.`. Delegation remains through the existing secure `filesystem.scan(path)` implementation; path containment and symlink protections remain in that boundary.
- Target commit `10b047b6c3d65d0632724b8ffd0faf26f3ea4028`; source PR #302 head `b37533d2c4a7930f6d138ddc7c150f63105609d`.
- PORTED — NOT VALIDATED. No tests, formatter, analyzer, build or Desktop E2E were run. PR #302 remains unmerged and all phase gates remain unchanged.

## 2026-10-16 — PR #305 defensive provider capability metadata handling (validation pending)

- Added `_declared_provider_capabilities` to safely normalize optional provider capability metadata for ranking and prompt vocabulary generation. Missing/non-callable readers and malformed containers are treated as unavailable metadata; reader exceptions are not suppressed.
- Target commit: `68c717ac6bce33f6c351e6c8bc4b95148fe08616`; source PR #305 head `0a24773588e9f27931ad4626ae06b675a9392592`.
- This is a bounded defensive compatibility change, not validation evidence. No tests, formatter, analyzer, build or Desktop E2E were run; phase gates unchanged.

## 2026-10-16 — PR #304 Phase 28 acceptance definition transferred (gated)

- Added the documentation-only Phase 28 acceptance definition at `docs/history/PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md`.
- Target commit: `9c84ba24933fc6ab626350a002ed0383d4a5da4d`; source PR #304 head `a8d20e0de93765b55f1e00a144659ac84ed1549d`.
- Phase 28 remains RESERVED / NOT ACTIVE. This is not implementation, acceptance, or validation evidence. Phase gates remain unchanged; no tests or validation commands were run.

## 2026-10-16 — PR #305 guarded optional routing diagnostics (validation pending)

- Transferred the narrow defensive-logging change to `backend/agent/domain/project_execution_loop.py`; absent routing outcome/session/decision values no longer cause unsafe nested diagnostic access.
- Target commit: `b18efc2fdf4935c88dde6d4e06f0c1b33a049170`. Diagnostic-only change; no routing or execution semantics changed. Tests and validation commands were not run. Phase gates remain unchanged.

## 2026-10-16 — PR #300 WebView failure diagnostics transferred (validation pending)

- Added bounded native/non-native diagnostic details when ChatGPT semantic JavaScript observation fails. This is diagnostic hardening only, not a fix for WebKit content-process termination.
- Code commit: `5b2928262bb7448dfd6dbe07112217e24dfc2716`, correction `054704f1e22d6fc421d528259bca0ad441fe4a31`; full provenance and status are recorded in `docs/history/BRANCH_MIGRATION_REGISTER.md` and `docs/history/CHANGELOG.md`.
- Tests, formatter, analyzer, build and Desktop E2E were NOT run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — Workspace visibility verification transferred (validation pending)

- PR #302 Workspace Visibility Verification is now wired across Backend verifier/API/ExecutionEngine and Desktop WorkspaceService/Workspace Explorer/main request lifecycle. It requires request-correlated rendered-row evidence for every expected path and fails closed after a 25-second timeout; exact file-content read-back remains independent.
- Regression tests were added but not run. The implementation is PORTED — NOT VALIDATED; local backend/Flutter tests, formatter/analyzer and real Desktop E2E remain pending. The full file/commit ledger and known gaps are in `docs/history/BRANCH_MIGRATION_REGISTER.md`.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — Atomic no-replace move where supported (tests NOT RUN)

- `FileSystemManager.move_file` now uses Linux `renameat2(RENAME_NOREPLACE)` through libc when available, making the destination collision check atomic for files and directories on supporting filesystems.
- If the primitive is absent or the filesystem reports it unsupported, the implementation falls back to a descriptor-relative destination check followed by rename. That fallback preserves ordinary collision rejection but does not eliminate a concurrent destination-creation race.
- Added a regression test for the fallback path in addition to existing file/directory collision tests. Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN; validation remains pending.

## 2026-10-16 — Atomic write-file replacement (tests NOT RUN)

- `FileSystemManager.write_text` now stages replacement content in a same-directory temporary file, flushes and fsyncs it, then atomically replaces the destination. A failed write leaves an existing target untouched and removes the temporary name.
- Existing regular-file permission bits are preserved when replacing content; symlink targets are rejected and non-regular targets fail closed.
- Added regression coverage for fsync failure preserving original content and for preserving existing file mode. Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN; validation remains pending.

## 2026-10-16 — Atomic create-file cleanup and permissions (tests NOT RUN)

- `FileSystemManager.create_file` writes to a same-directory temporary file and publishes it only after flush/fsync; hard-link publication preserves exclusive-create behavior. Cleanup removes the temporary name when writing or publication fails.
- Restored the usual `0o644`-subject-to-umask creation mode for the temporary inode so the final hard-linked file does not unintentionally become owner-only.
- Added a regression test for publication-link failure cleanup and clarified the contract. Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN; validation remains pending.

## 2026-10-16 — ActionValidator create_file content contract aligned (tests NOT RUN)

- `ActionValidator` now rejects missing or null `create_file.content` before execution, matching `CreateFileAction`; explicit empty-string content remains valid.
- Added focused regression cases for missing and null content and clarified the requirement in `docs/protocols/ACTION_PROTOCOL.md`.
- Tests, analyzer, formatter, build, and Desktop E2E were NOT RUN. This is an implementation change with validation pending, not a PASS. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — Narrow Markdown/plain-text artifact extraction slice transferred to main (tests NOT RUN)

- Applied only the artifact-generation changes needed for `.md` and `.txt` provider outputs; no PR or branch was merged or closed.
- `.md` requests now receive a document-specific prompt; `.txt` requests receive a plain-text prompt. Extraction receives the requested path and original task, strips preface before a Markdown heading, validates requested heading/bullet structure, and rejects known refusal/error text for plain text.
- Added focused regression tests while preserving existing main-branch tests. These tests are NOT RUN.
- The canonical `create_file` Action and existing ActionProtocol/ActionValidator/ActionExecutor boundary remain in place.
- No tests, analyzer, formatter, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-15 — Targeted provider capability-alias slice transferred to main (tests NOT RUN)

- Applied a narrow, cohesive slice from PR #305 directly to `main`; no branch or PR was merged or closed.
- Added immutable alias mapping `code-generation → coding` and `matching_capability_confidence` in `backend/agent/providers/capabilities.py`. Routing now compares canonicalized capability IDs while leaving provider-declared metadata unchanged.
- Added focused regression cases in `backend/tests/test_provider_routing.py` for both alias directions and a negative case ensuring `code-execution` does not satisfy a `coding` requirement.
- Files changed: `backend/agent/providers/capabilities.py`, `backend/agent/providers/routing.py`, `backend/tests/test_provider_routing.py`. This is only the provider-routing alias slice; PR #305's artifact-generation changes were NOT transferred in this step because the execution call sites and current-main behavior need a separate end-to-end source review.
- Commits created directly on `main`: `c1b3a7d279327cd6d32c670f3f31110652343e5e`, `df0b7b55a684e02472da47f666d6df5f8c02193c`, `5951270b123c0326cf8417beb866bf5ed278478a`.
- Tests, analyzer, formatter, build and Desktop E2E were NOT RUN by instruction. The added tests are unexecuted and provide no validation result. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; Phase 28 remains RESERVED / NOT ACTIVE.

---

## 2026-10-15 — Refreshed branch consolidation audit (GitHub live state; no merge)

- Rechecked PRs #298–#305 against the live repository. Audit snapshot (before the documentation-only refresh commits) used `main` head `47c9ac652429ce71f83a3a2612f7dd0fb8804087`. PR #305 head: `0a24773588e9f27931ad4626ae06b675a9392592`; comparison at that snapshot was diverged, 369 commits ahead / 102 behind, merge base `e7b21f2c3861d96d501c3af6f8fcbf13b2c8f252`. GitHub reports #305 `mergeable=false`; do not merge wholesale.
- #305 contains #298's ancestry (the #298 head is an ancestor of #305), but not all sibling work. Against #305, #299 has 6 unique commits, #300 has 27, #301 has 29, and #302 has 517 according to GitHub compare results; these counts are ancestry metadata, not proof that every change is needed or absent from `main`.
- #299 has a distinct Desktop WorkspaceExplorer refresh-token change; #300 has semantic-admission diagnostics/verification handling; #302 has adaptive SSE capture/terminal handling, fallback extraction and Workspace visibility-verification changes. Their broad branches must be reviewed as architectural slices, not merged wholesale.
- #301's documented 256 KiB cap is stale against the 1 MiB cap recorded for current `main`; do not port that old limit over current behavior without source-level reconciliation.
- #304 is a separate documentation-only Phase 28 contract proposal. It is 7 commits ahead / 648 behind `main` by current compare metadata and GitHub reports it non-mergeable as-is. Preserve its unique contract/roadmap content for a targeted documentation reconciliation; Phase 28 remains RESERVED / NOT ACTIVE.
- Current PR states: #298–#305 remain open and draft; #301 and #302 show mergeable metadata against their declared non-main bases, which does not establish safety against `main`. No PR was merged or closed.
- Disposition: retain all PRs/branches. Next safe implementation slice is to compare #305's provider capability alias and extension-aware artifact extraction against current `main` at function/contract level, then transfer only the necessary cohesive changes and direct regressions. Reconcile #299/#300/#302 and #304 independently before any closure decision.
- Structural GitHub review only. No tests, analyzer, formatter, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-15 — Branch consolidation audit (no merge performed)

- Structural audit of PRs #298–#305 completed. PR #305 is a cumulative descendant of the #298 existing-workspace branch and adds provider capability alias routing plus extension-aware artifact generation, but GitHub reports it `mergeable=false`; its head is 369 commits ahead and 98 behind current `main`.
- The latest branch does not subsume all sibling work. PR #299 (Workspace UI refresh), #300 (semantic verification admission), and #302 (SSE capture/fallback diagnostics) contain distinct changes; bounded portions are already ported to `main`, while the broad PRs are not merged wholesale.
- PR #301's 256 KiB capture budget is stale versus the current 1 MiB `main` limit. PR #304 is a separate docs-only Phase 28 acceptance proposal and is non-mergeable as-is; Phase 28 remains gated.
- Safe disposition: no broad merge and no PR closure yet. Next, reconcile PR #305's unique architectural slice against current `main`, then confirm each sibling's unique features before closing redundant PRs.
- This was a Git ancestry/metadata audit only. No tests, formatters, analyzers, or real Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-15 — Semantic verification admission implementation transferred to main (validation pending)

- Commits: `8e88a7f873adb93cbed8691d757c4f02d3411d6a` (resolver) and `e741176a6a362a7f386bce30845519bb91e8f895` (focused tests); validation/changelog recorded in commits `693b82fd51b971daffa4f499c0650ce2ae6efc4a` and `808177c4265a2469917d2c10131608ccee7b4543`.
- Semantic admission recognizes read-back, exact-content verification, Workspace UI visibility, and verified-result reporting steps; dependency indexes emitted as non-negative JSON integers are normalized to strings. This is planning/canonicalization only, not execution evidence.
- Next: from `backend/`, run `python -m unittest tests.test_semantic_admission_verification_operations -v` plus relevant semantic resolver/provider regression tests. Tests have not been run here.
- Phase 25.7 remains OPEN / NOT ACCEPTED until real Desktop E2E proves both required files are created, read back exactly, and visible without restart. Phase 26 remains blocked.

---

## 2026-10-15 — ProviderBridge legacy signature compatibility checkpoint

- Latest developer-provided focused run: `python -m pytest tests/test_provider_action_validation_e2e.py tests/test_execution_engine_local_actions.py tests/test_task_scheduler.py -q` resulted in **1 failed, 11 passed**. The path-traversal test now proceeds past local semantic-resolution failure, but provider actions were empty.
- Main now contains a targeted compatibility change at `24696c226c4932b76eec2dd8543c9e628d4f8917`: `ProviderBridge` checks whether the provider's `send` signature supports `interaction_kind` before passing that keyword. Regression coverage was added at `ab076d671086ba1372631aca0b328b0c67fd7816`.
- These changes have **not yet been validated locally**. Rerun the focused provider/action/scheduler tests and `tests/test_provider_bridge.py`; do not claim success until the developer supplies actual output.
- Security invariant remains: the provider's `../escaped.txt` action must pass through ActionProtocol and ActionValidator and be rejected before Workspace write. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.
## 2026-10-11 — Phase 25.7 — repeated macOS reproduction
- A second developer-provided macOS run reproduces the 22,953-character installer evaluation failure (`FWFEvaluateJavaScriptError`) despite successful bridge smoke, preflight, and inert 4–32 KiB comment payloads. Post-failure state: `iframeCount=2`, `installerEntered=false`, `probePresent=false`, zero captured records, observer timeout, empty non-JSON response.
- The available host-engine parse of extracted installer source does not establish WebKit compatibility or byte-for-byte identity with the generated runtime string. Root cause remains unknown; no source fix is justified without complete native NSError details and the exact generated script from the current branch.
- Latest prompt again uses `PROJECT_EE_OK`, while acceptance requires exact `PROJECT_E2E_OK`. No successful execution or exact-content Workspace read-back is evidenced. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — macOS payload-size ladder results (NOT ACCEPTED)
- User's latest macOS log shows all inert comment-only WebKit evaluations (4, 8, 16, 24, 32 KiB) pass, while the generated 22,953-character Network Probe installer still fails with `FWFEvaluateJavaScriptError`.
- The small preflight and post-failure diagnostic pass, but `installerEntered=false`, `probePresent=false`, and records remain zero. This weakens a simple payload-size-limit hypothesis but does not distinguish installer-specific parse/evaluation failure from another WebKit error.
- No application-code change is justified from these results alone. Next discriminator is an exact-current-installer evaluation on the same developer Mac WebView with native error detail, followed by controlled section isolation if reproducible. Do not use `eval` or `new Function`.
- The request prompt used `PROJECT_EE_OK`, not the acceptance value `PROJECT_E2E_OK`; there is still no evidence of successful task execution or exact-content Workspace file read-back. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — inert WebKit payload-size diagnostic

Commit `2c1a0b7357498e367a15028f5171e4c3e9f84063` adds an inert comment-only payload-size ladder after a failed Network Probe installer evaluation (approximately 4, 8, 16, 24, and 32 KiB). It records bounded PASS/FAIL lines to help distinguish a general WebKit source-size limit from an installer-specific failure. This diagnostic does not execute or parse the installer and does not establish a root cause. No `eval` or `new Function` workaround was introduced. Local formatting, tests, analysis, macOS runtime, and acceptance are pending. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — direct WebKit preflight instrumentation (NOT ACCEPTED)
- Commit `7d5b9605437bda2a39f207d6a8688ba36c9eacec` adds a tiny `runJavaScriptReturningResult` preflight immediately before the generated ChatGPT Network Probe installer; follow-up commit `c6f5cbba14edebf60ecc228556f18a4be7429471` corrects whitespace normalization in its bounded error log. It logs `CHATGPT WEBKIT PREFLIGHT PASS` with a marker/readiness/fetch-type result, or `CHATGPT WEBKIT PREFLIGHT FAIL`.
- A preflight failure does not prevent the installer attempt. Compare preflight outcome with the installer error and post-failure diagnostic to distinguish general WebKit evaluation failure from an installer-specific failure.
- This is diagnostic instrumentation only; no root cause or fix is established. Remote source edit has not been locally formatted, analyzed, tested, or run on macOS. The next required evidence is a developer-Mac rerun on this branch.
- Phase 25.7 remains OPEN / NOT ACCEPTED; required Workspace files still need exact-content creation and read-back. PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — latest macOS installer failure evidence (NOT ACCEPTED)
- Developer run reports `script_chars=22953` and `FWFEvaluateJavaScriptError`; the immediate follow-up JavaScript diagnostic succeeds, but `installerEntered=false`, `probePresent=false`, and probe records remain `0`. This confirms the bridge can still execute the small diagnostic after the installer failure; it does not establish whether the cause is script syntax, WebKit evaluation limits, or another evaluation failure.
- The request text used `PROJECT_EE_OK`, which does not match the acceptance contract `PROJECT_E2E_OK`. No successful response or Workspace file read-back was shown. HTTP `POST /send` status 200 is not E2E acceptance evidence.
- No production-code change is justified by this log alone. Next diagnostic must isolate the generated installer failure without relying on CSP-blocked `eval`/`new Function`; then rerun on macOS with the exact acceptance contents and read back both files.
- Local validation was not run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — add bounded installer-size diagnostic (REMOTE SOURCE EDIT; LOCAL VALIDATION PENDING)
- Source commit `d07cc35f634ea20793915da9000ac94e65c7a1ab` adds the generated installer script character count to the existing bounded WebView evaluation-error log. This is a low-risk diagnostic to test whether installer size correlates with the native evaluation failure; it is not a fix or evidence of a root cause.
- The current source still directly evaluates `installerScript`. Supplied macOS evidence reports `FWFEvaluateJavaScriptError`, `installerEntered=false`, no install error metadata, and zero probe records; this does not identify the exact cause.
- This remote edit has not been locally formatted, analyzed, tested, or run on macOS. Do not treat CI as project validation. Local formatter/no-change check, focused Flutter tests, `flutter analyze`, and real Desktop E2E remain required.
- Next: inspect the new `script_chars` log from the developer Mac, then make a source change only when runtime evidence supports it. Acceptance task must use exact contents: `README.md` = `Batch 25.7 acceptance artifact.`; `acceptance.txt` = `PROJECT_E2E_OK`, then read back both files from the intended workspace. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

- Repository inspection at PR head `94d13f2fcf7953029b6722b940f7549a960f5276` found a mismatch: this context and validation log describe a guarded installer wrapper that returns bounded parse/evaluation errors, but the current `desktop/lib/services/webview_bridge_service.dart` still directly evaluates `installerScript` with `runJavaScriptReturningResult(installerScript)`. The claimed wrapper is therefore not present in the inspected source at this branch head.
- The current installer also contains existing stage markers, but the supplied macOS evidence still reports `installerEntered=false`, no install error metadata, and zero records. This remains consistent with a failure before the first JavaScript statement, but does not identify the cause.
- No production code fix is claimed in this update. Do not treat Node/static parsing, old 35/35 tests, analyzer output, or CI as proof of WebKit runtime success. The container has no repository checkout and cannot run macOS Flutter/WebKit, so local format/analyze/tests and real Desktop E2E remain required on the developer Mac.
- Next: reconcile the source implementation with the intended diagnostic design, validate locally, then run the exact acceptance request and read back both workspace files. Required content: `README.md` = `Batch 25.7 acceptance artifact.`; `acceptance.txt` = `PROJECT_E2E_OK`. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7: capture JavaScript parse/evaluation error from probe installer (REMOTE EDIT / LOCAL VALIDATION PENDING)
- The latest local run reports `installerEntered=false`, both inner/top-level installer errors are null, and the follow-up WebKit JavaScript evaluation succeeds. This narrows the observed failure to before the installer marker executes, but does not prove the exact cause.
- Source commit: `7626ee80d46ae94f55bf85ccb76d42cf4a8b49ef`. The installer source is now evaluated inside a small outer JavaScript wrapper so a caught parse/evaluation exception can be returned as bounded `error_name` / `error_message` metadata. Successful installation still requires the inner result to report `installed=true`.
- This is diagnostic instrumentation, not a confirmed fix. It has not been locally formatted, analyzed, tested, or run on macOS. No workspace file creation/read-back evidence exists. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7: top-level WebKit installer error capture (LOCAL VALIDATION PENDING)
- Latest developer-machine run: source formatting and no-change format check passed, focused semantic extraction tests passed **35/35**, and `flutter analyze` reported 62 info/warning diagnostics with no errors shown. The macOS app built, but the Network Probe install still throws `FWFEvaluateJavaScriptError`; follow-up JS evaluation succeeds, `probePresent=false`, and probe records remain zero.
- The task text used `PROJECT_EE_OK`; acceptance requires `PROJECT_E2E_OK`. No created-file/read-back evidence was supplied.
- Source commit: `d2f2fe168c08815262c8883fd35f409d7c6accaf`. Added a top-level installer-entry marker and bounded capture for exceptions thrown outside the inner per-window catch; the follow-up diagnostic exposes both. Remote source edit is not yet locally validated and is not claimed as a fix.
- Next: locally validate the latest branch revision, then repeat real macOS E2E with the exact acceptance task. Use `installerEntered`, `probeInstallError`, and `probeTopLevelError` to determine whether failure is parse/evaluation-level or a caught runtime exception. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7: swallowed probe installer exception instrumentation (LOCAL VALIDATION PENDING)

- Local focused WebView tests passed (35 tests). `flutter analyze` emitted 59 info/warning diagnostics in the supplied output, with no errors shown. The formatter reported the source file needs formatting; the developer must run `dart format lib/services/webview_bridge_service.dart` and repeat the no-change format check.
- The new runtime diagnostic proves JavaScript evaluation still works after the failed installer, browser APIs are available, there is one top-level iframe, and the root probe global is absent. The exact failure remains unknown because the installer catches and discards exceptions.
- Added stage labels and bounded error-name capture around the installer’s existing catch; the follow-up diagnostic includes the captured stage/name, without logging page or response content.
- Source commit: `f1bc733fb0be2e3f22b61c2e42e4174c51c9426b`. This remote source edit has not been locally validated; no GitHub Actions run is to be used as project test evidence.
- Next: pull the change, format locally, repeat format check, analyze and run focused tests, then repeat Desktop E2E with the exact `PROJECT_E2E_OK` task text. Acceptance is still pending until both expected files are created and read back from the intended workspace.

## 2026-10-11 — Phase 25.7: follow-up diagnostic based on developer-machine output (LOCAL VALIDATION PENDING)

- New developer-machine evidence supersedes the earlier absence of runtime output: the app builds, the basic JavaScript smoke probe passes, the network-probe evaluation throws `PlatformException(FWFEvaluateJavaScriptError)`, and a tiny post-failure evaluation succeeds. This suggests the WebView bridge remains responsive immediately after the failed installer evaluation, but does not identify the precise installer failure.
- Added a bounded post-failure metadata probe for document readiness, fetch/XHR/TextDecoder/URL availability, top-level iframe count, and whether the probe global exists. It excludes page and response content and does not claim to fix installation.
- Source commits: `db9258b4377c81ed62f6a37a7fc2c5d5e5f94e61` (diagnostic) and `2d49461d16921aadbe15719b3c879b5a4e7b3622` (whitespace normalization). Validation log commit: `be875b4e1461c7bd1ef145813f2e57240b8d91f7`.
- Local format/analyze/focused Flutter tests have not been run after this diagnostic; run them on the developer Mac before the next E2E attempt. Do not use GitHub Actions as project test/acceptance evidence.
- The shown task used `PROJECT_EE_OK`, but the acceptance contract requires exact `PROJECT_E2E_OK`. Correct the task text before the next run.
- No acceptance evidence exists yet for creating and reading back both expected files. PR #295 stays open/draft/unmerged; Phase 25.7 stays OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7: CI failed after bridge diagnostic (LOCAL VALIDATION REQUIRED)

- CI checked code head: `8ee06452621b0e5c5da10bf8cd612901be326947`. The subsequent documentation-only commits record the failure and validation gate; they do not represent code validation.
- GitHub Actions reports Desktop CI and Backend CI failed for code head `8ee06452621b0e5c5da10bf8cd612901be326947`; jobs completed unusually quickly (about 9 seconds and 2 seconds). Available connector output did not expose job steps or logs (`BlobNotFound`), so the actual failure cause is unknown.
- Do not infer these checks failed because of the Dart diagnostic change without the missing annotations/logs. Do not rerun blindly or add more code until the failure is understood.
- Next: obtain actual failed-step output, then run local `dart format`, `flutter analyze`, focused Flutter tests and backend tests; after that, rerun the real macOS Batch25Acceptance scenario.
- Phase 25.7 remains OPEN / NOT ACCEPTED, PR #295 remains open/draft/unmerged, and Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7: probe-failure follow-up bridge diagnostic (REMOTE EDIT / LOCAL VALIDATION PENDING)

- Static JavaScript syntax parsing passed for the current network-probe installer and response-snapshot scripts after resolving Dart interpolation; this does not establish WebKit runtime success.
- Added a tiny JavaScript bridge check immediately after a probe-install evaluation failure, with a two-second timeout. Its bounded log distinguishes a still-responsive bridge from a bridge that fails/unresponsive after installation failure.
- Source commit: `54dfb3dc4b4227ed8a7c714135953e47cd08bff3`; validation log commit: `50191c6cddae9dc1a20f83b0afec24bcebc613f6`.
- No local formatting, focused Flutter tests, or real macOS Desktop E2E has been run after this edit. Run formatting + the focused test, then the real Batch25Acceptance task and inspect both new and existing probe markers.
- Acceptance remains pending until the exact files are created and read back from the expected workspace. PR #295 remains open/draft/unmerged; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: bounded probe-install diagnostics

- Latest local validation evidence: Dart formatting completed and the focused semantic extraction suite passed all 35 tests, but the real macOS run still fails. Basic JS smoke passes; separate probe installation throws PlatformException; diagnostics remain at zero records; Flutter disconnects.
- Added a one-attempt-per-controller guard and bounded native/JS error logging (up to 240 characters, no page/response content) so the next local run can reveal the underlying error. This latest source change has not yet been locally formatted or tested.
- The latest task text used `PROJECT_EE_OK`; acceptance requires exact `PROJECT_E2E_OK`. PR #295 stays open/draft/unmerged, Phase 25.7 stays OPEN / NOT ACCEPTED, and Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: isolate network probe installation

- Latest local macOS evidence: the basic JS smoke check passes; the response snapshot still fails with a WebView JavaScript evaluation error; probe diagnostics report zero records; backend semantic admission rejects the provider response.
- The existing Fetch/XHR probe installer was moved into a separate evaluation before the DOM snapshot. This isolates probe setup from snapshot failure but does not prove the snapshot root cause is fixed.
- Source commit: 46873fdb28efe58bc806d5da31e2d75acf324dde. Local formatting, focused Flutter tests, and real macOS Desktop E2E remain pending. PR #295 stays open/draft/unmerged; Phase 25.7 stays OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: bounded WebView snapshot traversal

- Latest local log showed repeated `FWFEvaluateJavaScriptError` with `records=0`, before SSE extraction could run. The response snapshot was traversing the entire DOM repeatedly across candidate, marker, text-node, render-semantic, and topology diagnostics.
- Replaced that work with bounded selector-first candidate extraction (assistant message, conversation turn, and main selectors; up to 12 nodes each; iframe depth 1 and at most 3 frames). Existing bridge payload limits remain; no response file is introduced.
- This is a targeted workload reduction, not a confirmed root-cause resolution. Local formatting, focused Flutter tests, and real macOS Desktop E2E remain pending.
- PR #295 remains open/draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: compact ChatGPT SSE capture

- Updated the WebView network probe to preserve replayable assistant content/status/end-turn patch lines rather than only the raw stream's last 64 KiB, and to stop after a recognized terminal patch. The WebKit bridge payload remains bounded; no response file is created.
- Fixed JavaScript-side checks that used Dart-only `isNotEmpty`.
- Source edit committed remotely. Formatting, focused Flutter tests, and real macOS Desktop E2E are still pending; this is not acceptance evidence.
- PR #295 remains open/draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: nested SSE patch-batch extraction fix

- Updated the existing ChatGPT SSE extraction path to replay nested patch arrays in order even when the outer envelope operation is replace; covered both planning/execution response extraction and semantic JSON extraction.
- Added focused regression coverage for the nested-patch envelope shape. This source-level fix is consistent with the empty bridge response in the latest log, but its causal role is not confirmed until local validation.
- Dart formatting, focused Flutter tests, and real macOS Desktop E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED and Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: fail fast after WebKit JavaScript bridge failure

- Updated the ChatGPT SSE observation path to propagate a bounded failure reason when WebKit JavaScript evaluation fails. The observer now stops before attempting further DOM probes against a potentially terminated content process.
- This is a reliability mitigation based on the latest log, not a confirmed root-cause fix. Local Dart formatting, focused Flutter tests, and real macOS Desktop E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED and Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: metadata-only SSE capture trace

- Added metadata-only diagnostics around the captured ChatGPT SSE snapshot for planning and semantic admission. The trace records capture length and 64 KiB boundary status, completion/terminal markers, SSE line and JSON parse counts, final data payload length, line-boundary state, and extracted response length without logging response contents.
- Added a regression test that verifies the trace does not expose a sentinel response fragment. This is instrumentation only and does not change extraction decisions or write response data to a new file.
- Remote edit only: local formatting, focused Flutter tests, and real macOS Desktop E2E remain pending. PR #295 stays open/draft/unmerged; Phase 25.7 stays OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: wait for terminal SSE before extraction failure

- Fixed an observer timing flaw: a non-terminal SSE snapshot that cannot yet be parsed no longer immediately fails planning/semantic admission. The observer keeps polling while the stream is incomplete and only returns the extraction failure after the capture is marked complete.
- Implementation commit: `80b7830687a3c254ea6f1040379498b082120bfc`.
- Validation-log commit: `9d167c11560dd07b69d57d766e35a6d5dc0f4da6`.
- No local Flutter tests or real macOS Desktop E2E were run by the remote editor. Local validation remains pending.
- PR #295 remains open/draft/unmerged; Phase 25.7 remains **OPEN / NOT ACCEPTED**; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 — Nested ChatGPT planning patch extraction fix

- The latest real macOS log showed ChatGPT planning SSE events where `v` contained nested patch records but the outer event omitted its operation. The extractor has been updated to process the nested records and preserve their operation/path semantics.
- Added a focused regression test for complete planning JSON reconstruction from an operation-less outer patch-array event.
- Added fail-fast handling for a completed, non-empty planning stream that cannot be extracted, avoiding the full observer timeout and reporting `planning_extraction_failed`.
- Source and test changes are committed remotely; developer-machine Dart formatting, Flutter regression tests, and real macOS Desktop E2E remain **PENDING**. No test PASS or workspace mutation/read-back success is claimed.
- PR #295 remains open/draft and unmerged. Phase 25.7 remains **OPEN / NOT ACCEPTED** until real Desktop E2E and workspace file read-back evidence are supplied. Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 — WebKit bridge payload failure follow-up

- Latest macOS Desktop log showed repeated `FWFEvaluateJavaScriptError` during ChatGPT semantic/SSE and DOM snapshot reads, then an empty response after observer timeout.
- Remote branch bounds returned ChatGPT network/SSE payload fields to 64 KiB and page body text to 24 KiB. Flutter regression assertion and Desktop bridge documentation were added.
- Root-cause attribution is provisional: the local macOS Flutter test and real Desktop E2E must confirm the fix. No success, file creation, or read-back is claimed.
- PR #295 remains open/draft; Phase 25.7 remains **OPEN / NOT ACCEPTED**. Phase 26 remains blocked until Phase 25 is closed.

## 2026-10-08 — Phase 25.7 — Authoritative Remaining Work Snapshot

- Phase 25.7 remains **OPEN / NOT ACCEPTED**; PR #295 is open/draft and the canonical branch head after documentation synchronization is `d1a786556d71a96b71fd6ac8b38cdf3615bd5d15`. The last implementation fix is `6ad5e0d374fdadaf67145d565e0ec18e8ef5a093`.
- The current implementation composition includes provider-backed structured Architecture Plan handling, durable Documentation Intent round-trip, canonical Task Output Contract binding through the existing ActionExecutor, and the minimal `_ProjectTaskDispatcher._logger` fix.
- The pre-fix focused composition run produced **4 failed / 2 passed** because the local checkout exercised the missing `_logger`; the remote branch now contains the fix, but the post-fix suite has not yet been run locally.
- The required real developer-machine Desktop E2E has not yet been executed. No Phase 25.7 acceptance, completion, or Phase 25 closure is claimed.
- Remaining work is bounded to post-fix local validation, real Desktop E2E evidence, checkpoint/resume and duplicate-safety evidence where applicable, provider-isolation/domain-independence evidence, and the final acceptance audit.
- Phase 26 remains undefined until Phase 25 is fully closed.

## 2026-10-08 — Phase 25.7 — Durable Documentation Intent round-trip (partial)

- Added a negative composition regression test proving a prebound Action path that conflicts with the durable Task output contract is blocked before provider content generation; it asserts no provider call, no workspace output, and no Task verification. The test has not been run locally, and is not acceptance evidence.

- `ProjectControlPlaneMaterializer` now persists and restores Documentation Intent using the existing `ProjectManager` control-plane seam.
- Restore revalidates phase/batch/task ownership and the complete-file Task output contract path; structured architecture-plan selections and architecture rules are preserved too.
- `GenericProjectExecutionComposition` now optionally routes provider-produced Task content through the durable `TaskOutputContract` and existing `ActionExecutor`, while retaining the existing `ProjectExecutionLoop` as execution authority.
- A focused integration test asserts that the declared README path receives the content through `ActionExecutor`; the adapter explicitly implements `ProjectTaskExecutor`, checks Task/operation/routing/project identity before producing content, and rejects conflicting prebound action names/paths before provider invocation. The test has not been run locally. Checkpoint/resume acceptance and real Desktop E2E remain open. Phase 25.7 is not accepted or closed.

## 2026-10-08 — Phase 25.7 — Provider-backed structured architecture plan (implementation in progress)

- PR #295, branch `phase25-batch25-7-real-desktop-e2e-acceptance-2026-10-05`.
- Added optional structured `architecture_plan` normalization in `ProviderProjectPlanningAdapter`, reusing the canonical `ProjectArchitecturePlan` domain types and attaching the validated object to the existing `ProjectPlan`.
- Identity mismatch and conflicts with caller-supplied architecture plans/rules fail closed.
- Added focused provider-planning tests. They have not been run locally in this environment; no test PASS is claimed.
- Structured Documentation Intent, end-to-end durable binding, batch checkpoint/resume acceptance, and real Desktop E2E remain pending. Phase 25.7 is not accepted or closed.

## 2026-10-04 — Provider Management — Grok deterministic text-generation probe — LOCALLY VALIDATED

- PR #292 (`phase26-provider-catalog-recovery`) now has developer-machine acceptance evidence for the deterministic Grok `text-generation` probe.
- After relaunch, the Grok Capability Profile exposed **Run text-generation probe**.
- The probe submitted successfully, the runtime returned the exact required token **`CAPABILITY_PROBE_OK`**, execution completed, and backend `/send` returned **HTTP 200**.
- This verifies Grok **text-generation** only; other bundled catalog capabilities remain declaration-only until independently runtime-verified.
- The preceding stale/empty bundled Web catalog marker recovery was implemented in `d5e02c2572c934fdcb7ae465acdadde22e100ed9` and was confirmed working locally.
- No broad provider operational/readiness claim is made. This provider-management slice does not close Phase 25 or define/close Phase 26.

## 2026-10-03 — Provider Management — Real Gemini Web E2E + text-generation Probe — LOCALLY VALIDATED

- PR #292 (`phase26-provider-catalog-recovery`) current implementation head: `f99b92053ad76a176aec3a62e23ca7ab2707ec97`.
- Developer-machine regression: `flutter test test/webviews/ai_webview_manager_test.dart` — **6/6 PASS**.
- Real Gemini WebView loaded successfully at `https://gemini.google.com/` and finished at `https://gemini.google.com/app`.
- Real `Say hello` request: send succeeded, response stability reached **3/3**, Gemini response was extracted, execution completion event was sent, and backend `POST /send` returned **HTTP 200**.
- Real `text-generation` capability probe: probe request send succeeded, response stability reached **3/3**, Gemini response was observed, execution completion event was sent, and backend `POST /send` returned **HTTP 200**.
- The probe run did not produce the literal `CAPABILITY_PROBE_OK` token in the extracted response shown in the developer log, so this evidence establishes the real Gemini text-generation request/response path but does **not** claim deterministic probe-token verification for Gemini.
- This evidence is runtime evidence for Gemini **text-generation** only; other catalog capabilities remain declaration-only until capability-specific probes are implemented/exercised.
- The launch log included `Failed to foreground app; open returned 1`, but the WebView loaded and both requests completed successfully; it is not treated as a provider execution failure.
- No broad provider operational/readiness claim is made. This provider-management slice does not close Phase 25 or define/close Phase 26.

## 2026-10-03 — Provider Management — Real Claude Web E2E + text-generation Probe — LOCALLY VALIDATED

- PR #292 (`phase26-provider-catalog-recovery`) branch head at the time of this validation was `ac354093459c09005cdfcb1a9d72db695bc83b7f` before this documentation-only validation record.
- Developer-machine Claude WebView loaded successfully from `https://claude.ai/` to `https://claude.ai/new`.
- Real `say hello` request: SEND success, response stability **3/3**, Claude response extracted, execution completion event sent, backend `POST /send` returned **HTTP 200**.
- Real `text-generation` capability probe: response contained **`CAPABILITY_PROBE_OK`**, response stability **3/3**, execution completion event sent, backend `POST /send` returned **HTTP 200**.
- This is real external-provider runtime evidence for Claude **text-generation** only; other catalog capabilities remain declaration-only until capability-specific probes are implemented/exercised.
- Validation history: `docs/history/VALIDATION_LOG.md`.
- No broad provider operational/readiness claim is made. This provider-management slice does not close Phase 25 or define/close Phase 26.

## 2026-10-03 — Provider Management — Bundled Web Catalog v2 Reconciliation + Real ChatGPT Probe — LOCALLY VALIDATED

PR #292 (`phase26-provider-catalog-recovery`) is locally validated for the bounded catalog-reconciliation/probe slice at implementation head `38586507907a938d3f3aaee7c9c01f861e450473`.

- Existing Web providers with explicit `catalog_provider_id` and `catalog_schema_version < 2` are reconciled to the current bundled catalog v2 declarations.
- Reconciliation updates persisted provider capabilities and bundled capability-profile metadata only; it does not create runtime verification evidence.
- Developer-machine focused Desktop regression: **1/1 PASS** for the previously failing bundled-catalog provider-creation test.
- Developer-machine focused Desktop capability/catalog/provider/WebView suite: **28/28 PASS**.
- `git diff --check`: **PASS**.
- Real ChatGPT developer-machine probe: `flutter run -d macos`; ChatGPT WebView loaded, deterministic text-generation probe was sent, extracted response contained `CAPABILITY_PROBE_OK`, response stability reached **3/3**, execution completion event was sent, and backend `POST /send` returned **HTTP 200**.
- The real runtime evidence verifies `text-generation`; other catalog capabilities remain declaration-only until capability-specific runtime probes exist.
- Developer confirmed the restarted existing ChatGPT Capability Profile now exposes the bundled catalog v2 capabilities.
- Validation history: `docs/history/VALIDATION_LOG.md`.
- No broad provider operational/readiness claim is made. This provider-management slice does not close Phase 25 or define/close Phase 26.

## 2026-10-03 — Capability Probe Framework — LOCALLY VALIDATED

- PR #292 validated at implementation/test head `8d2a6e16e90ea558998ac65d3b8d25a6bf5eca0f`.
- Backend focused provider/capability suite: **37/37 PASS in 0.12s**.
- Desktop focused capability/catalog/provider/WebView suite: **26/26 PASS; 00:01 +26: All tests passed!**.
- `git diff --check`: **PASS** on both backend and Desktop validation runs.
- The validated slice covers the runtime `text-generation` probe boundary, capability-profile API/service behavior, ProviderBridge evidence recording, bundled Web catalog/provider-definition regressions, and Desktop probe/profile UI behavior.
- The focused tests do **not** constitute real external-provider probe evidence; a developer-machine real ChatGPT probe remains the next acceptance step.
- No broad provider operational/readiness claim is made, and this provider-management slice does not define or close Phase 25/26.

## 2026-10-03 — Capability Probe Framework — IMPLEMENTED, LOCAL VALIDATION PENDING

- Added a real runtime probe path for `text-generation` through `ProviderBridge.probe_capability()`.
- Added `POST /api/v1/provider-definitions/{provider_id}/capability-profile/probe` with explicit `capability` and `request_id`.
- Successful probes append `EvidenceSource.PROBE`; the normal execution path separately records the exercised `TASK_OUTCOME`.
- Unsupported capabilities return a controlled "No runtime probe is defined" result and cannot be marked verified.
- Desktop Capability Profile now exposes **Run text-generation probe**, calls the backend probe endpoint, refreshes the profile, and reports verification success.
- Desktop probe service/test coverage added.
- This is the extensible probe boundary for future `vision`, `file-analysis`, `web-browsing`, `image-generation`, voice, and other modality/tool probes. Those capabilities are **not** marked verified by the generic text probe.
- **Local Flutter/Python validation has not been executed in this environment**; no new PASS/closure claim is made.

## 2026-10-03 — Provider Capability Taxonomy / Catalog Expansion — IMPLEMENTED, LOCAL VALIDATION PENDING

- Bundled Web catalog schema advanced to **v2** and now carries provider-specific service-level capability declarations instead of a single `text-generation` capability.
- Added canonical capability taxonomy: `text-generation`, `reasoning`, `vision`, `image-input`, `file-input`, `file-analysis`, `web-browsing`, `deep-research`, `image-generation`, `video-generation`, `code-generation`, `code-execution`, `structured-output`, `voice-input`, `voice-output`, `multimodal-input`.
- Capability Profile UI now labels capabilities as **declared**, **verified**, **declared + verified**, or **manual** from the persisted evidence sources.
- ProviderBridge task-outcome evidence is explicitly constrained to the capability actually exercised by the current text-prompt bridge (`text-generation`); broad catalog declarations are not promoted to runtime evidence.
- ChatGPT's current bundled declaration includes its documented service-level multimodal/tool capabilities; this does not claim that the current generic Desktop WebView bridge can exercise every mode.
- Structural catalog validation through the repository connector passes: 16 providers, schema/profile version 2, unique capability lists, and exact top-level/profile capability parity.
- **Local Flutter/Python validation has not yet been executed in this environment**; no new PASS/closure claim is made.

## 2026-10-03 — Provider Management / Capability Evidence Runtime Validation

- Current PR head: `99985aad21614dd7b6ee4ae9e63ce04f9a0199d6`.
- Current implementation/test head: `83b141dcdd110e2c5cb07c7363670a428c27329b`; the later PR-head commit is documentation-only.
- Developer-machine focused backend provider/capability suite: **35/35 PASS** in `0.13s`.
- `git diff --check`: **PASS**.
- Scope now includes persisted capability-profile state, manual capability override/automatic-update controls, and task-outcome capability evidence recording in `ProviderBridge`.
- Runtime evidence recording is fail-open and does not establish broad provider operational/readiness status.
- Existing real ChatGPT WebView E2E evidence remains separately recorded; this update does not claim new manual E2E evidence.
- Phase 25 remains open and Phase 26 is not defined/closed by this provider-management slice.

## 2026-10-03 — Provider Management / ChatGPT Capability Validation Update

- Current branch validation head: `a9e7b40107f877364060b1f574ac7bf61054bfdc` (documentation sync after test commit `37f8afbeb2a7f57c17a90831d3bae31c7a2a4f95`).
- Developer-machine focused backend provider suite: **14/14 PASS** in `0.04s`.
- `git diff --check`: **PASS**.
- The ChatGPT capability/profile registry test now uses `ProviderAdapterRegistry.get()` because the adapter is intentionally non-ready; `require()` remains readiness-enforcing and production code was unchanged.
- Existing real ChatGPT WebView E2E evidence remains recorded: WebView load, `say hello` send, stable response `Hello! 👋`, execution completion, and `POST /send` HTTP 200.
- Acceptance remains bounded: no automatic runtime capability-evidence recording claim, no broad provider operational/readiness claim, and no Phase 25/26 closure claim.

## 2026-10-03 — Provider Management — Bundled Web Catalog Recovery — Locally Validated

PR #292 (`phase26-provider-catalog-recovery`) is locally validated at current implementation/test head `bcd409229f11a35bbacedf263a7a5169e1614f96`.

- Backend provider adapter regression: **12/12 PASS**.
- Desktop full suite: **187/187 PASS** via `cd desktop && flutter test`.
- `git diff --check`: **PASS**.
- Follow-up corrections removed the mandatory Web-provider login gate and stale authentication arguments from Desktop WebView/runtime call sites.
- Manual WebSocket client moved to `backend/scripts/ws_client.py` to keep it outside pytest collection.
- Validation record: `docs/history/PROVIDER_MANAGEMENT_WEB_CATALOG_RECOVERY_VALIDATION_2026-10-03.md`.
- Full repository `pytest` observation: **1474 passed, 4 skipped, 5 failed**; the five failures are outside the provider-catalog branch diff and are not treated as provider-catalog acceptance failures.
- No provider operational/readiness claim is made.
- This provider-management slice does not define or close Phase 26; the canonical Phase 25 roadmap still requires Phase 25 closure before Phase 26 is defined.

## 2026-10-03 — Phase 25 Batch A — Provider Adapter Foundation — CLOSED LOCALLY VALIDATED

Batch A is **CLOSED — LOCALLY VALIDATED** on the developer machine.

- Implementation commit: `ccc454325122fe592bcfa81ce9f64f5122d45916`.
- Scope: established the generic `ProviderRuntimeAdapter` contract and `ProviderAdapterRegistry` binding boundary, aligned the base provider lifecycle with the adapter contract, and added focused fail-closed regression coverage.
- Local validation:
  - `python -m unittest tests.test_provider_adapter_foundation -v`: **PASS — 6/6**.
  - `python -m compileall agent tests`: **PASS**.
  - `git diff --check`: **PASS**.
  - `git diff main...HEAD --check`: **PASS**.
  - `git status --short`: **clean**.
- No GitHub Actions/CI result is used as acceptance evidence.
- No provider is declared operational by this foundation batch; operational status still requires a dedicated provider adapter, matching capability profile, and real operational evidence.
- PR: #290. Dedicated ChatGPT implementation is the next bounded provider batch.

## 2026-09-29 — Phase 25.6 Closed — Batch 25.7 Ready

Batch 25.7 is **CLOSED — LOCALLY VALIDATED**. The domain-specific Flutter/Android Studio/counter recognizer is no longer a production generic Project admission dependency. Validation: 54 tests passed; compileall PASS; diff checks PASS; clean tree. Batch 25.7 — Real Desktop E2E Acceptance — is now the next implementation batch.

## 2026-09-29 — Phase 25.6 Implementation Started

Batch 25.6 is **CLOSED — LOCALLY VALIDATED** under Issue #275.

- Audit found the remaining domain-specific admission dependency in the synchronous `ApplicationIntentIntegrationBoundary.evaluate()` path.
- The default `DeterministicProjectWorkflowIntent` Flutter/Android Studio/counter recognizer is no longer consulted by production admission.
- Unprefixed natural-language Project admission remains on the canonical async semantic/provider-backed path.
- Explicit `project:` / `mission:` compatibility remains supported.
- Focused tests prove unrelated-domain admission, Flutter/counter content through generic semantics, legacy recognizer isolation and explicit-prefix compatibility.
- Local validation is complete: 54 focused/regression tests passed; compileall, diff checks and clean-tree validation passed.

## 2026-09-29 — Phase 25.5 Closed — Batch 25.6 Ready

Batch 25.5 is **CLOSED — LOCALLY VALIDATED** under Issue #273 / PR #274.

- Developer-machine validation: **91/91 tests PASS** across focused execution composition plus Project execution, restart/resume, materialization and routing regressions.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Working tree: clean.
- `GenericProjectExecutionComposition` now connects the durable generic Project plan to the existing `ProjectExecutionLoop` without introducing duplicate execution/scheduling/verification/recovery/mutation authority.
- Validation evidence: `docs/history/PHASE25_BATCH25_5_VALIDATION_2026-09-29.md`.
- Batch 25.6 is now the next bounded slice: remove/isolate remaining domain-specific production admission dependencies without removing generic capability.

## 2026-09-29 — Phase 25.5 Implementation Started

Batch 25.5 is now **IMPLEMENTED — LOCAL VALIDATION PENDING** under Issue #273 / PR #274.

- Added `GenericProjectExecutionComposition` as a thin durable Project → existing `ProjectExecutionLoop` composition seam.
- The seam loads the already-materialized plan through `ProjectControlPlaneMaterializer`, validates exact Project/Workspace/Plan identity and explicit `ProjectExecutableOperationBinding`, then delegates directly to the existing loop.
- Added focused acceptance coverage for successful execution, terminal re-entry protection, identity fail-closed behavior and missing durable Project behavior.
- No second scheduler, ProjectExecutionLoop, Task executor/verifier, recovery engine or Workspace mutation authority was introduced.
- Local validation is pending and has not been claimed.

## 2026-09-29 — Phase 25.4 Closed — Batch 25.5 Ready

Batch 25.4 is now **CLOSED — LOCALLY VALIDATED** after developer-machine acceptance.

- PR #269 implements the generic Project-plan-to-routing composition seam and is merged to `main` at `b9ea264112a356e2d2c34ed0ff26e9422e258f4c`.
- Validated implementation/test head: `e235b8e539ed62b5e532393d8f268f597989ed8f`.
- Focused + relevant routing/provider/Project execution validation: **91/91 PASS**.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Working tree: clean on the developer machine.
- Validation record: `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`.
- Canonical routing path remains `ValidatedProviderProjectPlan → GenericProjectTaskRoutingBoundary → Existing ProjectTaskCapabilityRoutingBoundary → Existing ProviderRoutingCoordinator / TaskRouter`.
- No second routing authority, scheduler, executor, ProjectExecutionLoop, ActionExecutor path or Workspace mutation authority was introduced.
- Documentation closure merged in PR #271 at `f69d04db6f0d7f4019db9b8c8cf5c222373667bd`.
- Issue #269 is closed as completed.
- Batch 25.5 — Generic Project Execution Composition — is now the next bounded Phase 25 slice.

## 2026-09-29 — Phase 25.3 Closed — Batch 25.4 Ready

Batch 25.3 is now **CLOSED — LOCALLY VALIDATED** after developer-machine acceptance.

- PR #268 merged to `main` at `85167d3c4d75349aab1bae76fa51d70fd5d25c45`.
- Issue #266 is closed as completed.
- Focused Batch 25.3 validation: **5/5 PASS**.
- Project lifecycle/preparation/restart-resume regressions: **36/36 PASS**.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Working tree: clean.
- Validation record: `docs/history/PHASE25_BATCH25_3_VALIDATION_2026-09-29.md`.
- Batch 25.4 is now **DEFINED — READY TO START** under Issue #269.
- Batch 25.4 boundary: Validated TaskGraph → Existing Task Routing → Provider Assignment.
- Phase 25 remains OPEN until Batches 25.4–25.7 are closed with local evidence and the required real unprefixed Desktop PROJECT E2E is recorded.

## 2026-09-29 — Phase 25.2 Reconciled — Batch 25.3 Ready

Batch 25.2 is now **CLOSED — LOCALLY VALIDATED** through 25.2A + 25.2B.

- PR #264 (25.2A) is merged to main and contains the provider-planning boundary.
- PR #265 (25.2B) is merged to main and composes the provider-backed planner into generic PROJECT production admission.
- 25.2A must not be treated as a separate pending merge or implementation branch for Phase 25 progression.
- Batch 25.3 is now **DEFINED — READY TO START** under Issue #266.
- Definition: docs/history/PHASE25_BATCH25_3_MATERIALIZATION_DEFINITION_2026-09-29.md
- Boundary: Validated Project Plan → Existing Project Control Plane → Durable Project State.
- Batch 25.3 must reuse existing durable Project/control-plane and execution-state authorities and must not introduce new execution, routing, verification, recovery or Workspace mutation authority.
- Phase 25 remains OPEN until Batches 25.3–25.7 are closed with local evidence and the required real unprefixed Desktop PROJECT E2E is recorded.

# Canonical Current State — 2026-09-29

## Phase 25 — Generic Autonomous Project Orchestration

**Current milestone: Batch 25.6 — Removal of Domain-specific Production Admission Dependencies — READY TO START.**

- Main merge commit containing Batch 25.8: `98db2e8e68e2ab6ba12fc7368806b9c80a9bccf5`.
- PR #258: merged on 2026-09-29.
- Batch 25.8 implementation head before merge: `e51eda88b217c20438d44fe9b973529ffcff54c7`.
- Local validation: **53/53 backend + 11/11 Desktop PASS (64/64 targeted tests total)**.
- Repository integrity: compileall PASS; `git diff --check` PASS; `git diff main...HEAD --check` PASS; working tree clean.
- Batch 25.8 is CLOSED and is a read-only Desktop presentation/observability slice. It does not add execution, verification, revision, workspace mutation, scheduler, or provider-routing authority.
- Phase 25 remains OPEN because Batches 25.5–25.7 are not yet closed and the required real unprefixed Desktop PROJECT E2E evidence is not recorded in the canonical Phase 25 history.
- Canonical presentation model: `Mission → Project → Plan → TaskGraph → Task Execution → Verification → Result`.
- Historical sections below remain historical records and are superseded by this canonical current-state section.
- Audit: `docs/history/PHASE25_FINAL_ACCEPTANCE_AUDIT_2026-09-29.md`.

## 2026-09-28 — Phase 25 Batch 25.8 Defined — Desktop Project-Orchestration UX & Lifecycle Observability

A fresh repository/code/UX audit after Phase 24.5 and the Phase 25 definition identified a bounded presentation gap: the backend now has generic Project intent/planning/materialization/routing/execution concepts, while the Desktop remains primarily task-oriented.

Batch 25.8 is now **DEFINED — READY TO IMPLEMENT**.

- Issue: #257
- Branch: `phase25-batch25-8-desktop-project-orchestration-ux`
- Definition: `docs/history/PHASE25_BATCH25_8_DEFINITION_2026-09-28.md`
- Presentation contract: `docs/desktop/PHASE25_BATCH25_8_PROJECT_ORCHESTRATION_UX_CONTRACT.md`
- ADR: ADR-044 in `docs/03_ARCHITECTURE_DECISIONS.md`
- Scope: Mission → Project → Plan/TaskGraph → Execution → Verification/Result presentation, provider/session observability, project-aware activity, adaptive/accessibility states and read-only presentation adapters.
- Boundary: Stable backend/API contracts → read-only presentation projection → Desktop screen models → design system → user interaction.
- No new ProjectExecutionLoop, scheduler, executor, verifier, recovery engine, Workspace mutation authority or provider authority.
- Local implementation validation has **not** yet been performed or claimed.

Phase 25 now contains Batches 25.1–25.8. Batch 25.8 is presentation-only and does not imply Phase 25 closure.

---

\n## 2026-09-28 — Phase 25 Defined — Generic Autonomous Project Orchestration & Provider-Backed Project Intake\n\nPhase 25 is now **DEFINED — READY TO START**. It addresses the remaining generic product/orchestration gap above the completed durable/revisable Project execution foundation.\n\nCanonical documents:\n- Roadmap: `docs/roadmap/PHASE25_GENERIC_AUTONOMOUS_PROJECT_ORCHESTRATION.md`\n- Architecture: `docs/backend/GENERIC_PROJECT_ORCHESTRATION_ARCHITECTURE.md`\n- Protocol: `docs/protocols/GENERIC_PROJECT_INTENT_AND_PLANNING_CONTRACT.md`\n- Definition: `docs/history/PHASE25_DEFINITION_2026-09-28.md`\n- Acceptance checklist: `docs/history/PHASE25_ACCEPTANCE_CHECKLIST_2026-09-28.md`\n\nPhase 25 Batches:\n25.1 Generic Intent Resolution → 25.2 Provider-backed Project Planning → 25.3 Durable Project Materialization → 25.4 Capability/Modality Routing → 25.5 Generic Project Execution Composition → 25.6 Removal of Domain-specific Admission Dependencies → 25.7 Real Desktop E2E Acceptance.\n\nArchitectural invariant: Provider remains reasoning/planning-only; ProjectExecutionLoop remains the sole Project execution authority; ActionProtocol → ActionValidator → ActionExecutor remains the sole Workspace mutation boundary; existing Verification/Recovery/Revision authorities remain unchanged.\n\nPhase 25 is not yet implementation-closed and no local validation result is claimed by this definition-only change.\n## 2026-09-28 — Canonical Current State — Phase 24.5 Final Acceptance

Phase 24 — **Project Revision Control Plane** remains active at the phase level, while **Phase 24.5 — Revision Verification, History & Arbitrary Editing Acceptance — is CLOSED**.

Final acceptance was completed through the existing execution/mutation/reconciliation/verification authorities.

- Branch: `phase24-batch24-5-revision-verification-history-arbitrary-editing`
- Final lifecycle acceptance: **40/40 PASS**.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Final acceptance history: `docs/history/PHASE24_5_FINAL_END_TO_END_LIFECYCLE_ACCEPTANCE_2026-09-28.md`.
- Final acceptance proves User Change → Resolve → Impact → Preview → Conflict → Transaction → Commit + History → Durable Activation → Workspace Mutation → TaskGraph Reconciliation → ProjectExecutionLoop → Verification → Revision-aware Verification.
- All nine canonical arbitrary-editing target kinds are covered by the dedicated planning acceptance suite.
- Persistent history, durable activation, operation outcome recovery and filesystem reconciliation are covered by dedicated acceptance suites.
- No second execution, workspace mutation, reconciliation or verification authority was introduced.

**Phase 24.5 is CLOSED.**

## 2026-09-28 — Previous Milestone — Phase 24.5.3.7

Batch 24.5.3.7 was the final pre-acceptance integration milestone and is closed. The subsequent final lifecycle acceptance is recorded above in the canonical current-state section.

## 2026-09-28 — Canonical Current State — Phase 24.5.3.5

Phase 24 — **Project Revision Control Plane** remains active.

Current milestone: **Batch 24.5.3.5 — Durable Revision Activation Integration with Existing Execution Persistence / ProjectExecutionLoop — CLOSED** after developer-machine validation.

- Branch: `phase24-batch24-5-revision-verification-history-arbitrary-editing`
- Validated implementation/test head: `0518c67a7b311bf0fe632899f085b516bfd53282`
- Local validation: **115/115 PASS; compileall PASS; git diff --check PASS; git diff main...HEAD --check PASS**
- Integrated committed-revision activation with the existing durable execution-state persistence path.
- Exact project/workspace/plan/model/version/revision/lineage and operation binding are enforced.
- Exact activation retry is idempotent; conflicting pending activation and stale current-version activation fail closed.
- Pending activation recovery is covered across a fresh execution-state store instance.
- The existing `ProjectExecutionLoop` consumes the durable activation and remains the sole execution authority.
- No parallel scheduler, task executor, verification executor or workspace mutation authority was introduced.
- Unrelated pre-existing working-tree changes remain untouched.
- History: `docs/history/PHASE24_BATCH24_5_3_5_DURABLE_REVISION_ACTIVATION_EXECUTION_PERSISTENCE_DEFINITION_2026-09-28.md`

**Next bounded slice: Batch 24.5.3.6 — Revision Workspace Mutation / Reconciliation Integration.**

---

## 2026-09-28 — Canonical Current State — Phase 24.5.3.4

Phase 24 — **Project Revision Control Plane** remains active.

Current milestone: **Batch 24.5.3.4 — Committed Revision → Execution Orchestration Contract — CLOSED** after developer-machine validation.

- Branch: `phase24-batch24-5-revision-verification-history-arbitrary-editing`
- Validated implementation/test head: `6f0af6455a38171822eba878b2b75f95063a3051`
- Local validation: **98/98 PASS; compileall PASS; git diff --check PASS; git diff main...HEAD --check PASS**
- Batch 24.5.3.4 added a side-effect-free orchestration boundary from COMMITTED revision state into the existing paused execution state.
- Exact project/workspace/plan/model/version/revision/lineage identity is enforced, including committed-parent-version continuity.
- Existing `ProjectExecutionLoop` remains the execution authority; no parallel scheduler, executor, workspace mutation or verification authority was introduced.
- Unrelated pre-existing working-tree changes remain untouched.
- History: `docs/history/PHASE24_BATCH24_5_3_4_COMMITTED_REVISION_EXECUTION_ORCHESTRATION_DEFINITION_2026-09-28.md`

**Next bounded slice: Batch 24.5.3.5 — Durable Revision Activation Integration with Existing Execution Persistence / ProjectExecutionLoop.**

---

## 2026-09-28 — Batch 24.5.3.3 Closed — Durable Revision Commit + Persistent Audit History

Batch 24.5.3.3 is **CLOSED** after final developer-machine validation and documentation synchronization.

Implemented:
- durable VERIFIED → COMMITTED revision commit;
- persistent append-only revision history;
- exact revision/change-request/project/workspace/version lineage binding;
- idempotent exact duplicate history retry and fail-closed conflicting duplicate handling;
- immutable version snapshot preservation and active-pointer ordering;
- stale current-version rejection;
- no workspace/filesystem mutation authority introduced.

Validation evidence:
- **91/91 tests PASS**;
- `python -m compileall agent tests` — PASS;
- `git diff --check` — PASS;
- `git diff main...HEAD --check` — PASS;
- unrelated pre-existing local working-tree changes preserved untouched.

Validated implementation head: `ed0357bb03cddf3928ed8346397db9a904845d4f`.

**Status: Phase 24 ACTIVE — Batch 24.5 ACTIVE; Batches 24.5.1, 24.5.2, 24.5.3.1, 24.5.3.2 and 24.5.3.3 CLOSED. Next: Batch 24.5.3.4 — Committed Revision → Execution Orchestration Contract.**

---

## 2026-09-28 — Batch 24.4 Closed — Transactional Revision & In-Execution Revision

Batch 24.4 — Transactional Revision & In-Execution Revision is **CLOSED** after final developer-machine validation and architecture audit.

Implemented and integrated:
- durable STAGED → APPLIED → VERIFIED → COMMITTED revision transaction;
- old active project state remains authoritative until commit;
- idempotent commit with partial-commit recovery;
- durable pending revised-execution activation and restart recovery;
- durable PAUSED lifecycle checkpoint requirement for in-execution revision;
- exact project version/revision binding and execution-lineage preservation across resume;
- integration with existing TaskGraph reconciliation and ProjectExecutionLoop/replan authority;
- selective task invalidation/replan composition without parallel execution authority;
- atomic state replacement directory fsync hardening.

Final validation:
- **91/91 PASS**;
- compileall PASS;
- git diff checks PASS;
- unrelated local working-tree changes preserved untouched.

Crash-recovery acceptance:
- activation interruption leaves a recoverable pending revision;
- partial commit retry completes the active pointer idempotently;
- revised execution resumes only against the exact committed project version/revision.

**Status: Phase 24 ACTIVE — Batch 24.4 CLOSED. Next: Batch 24.5 — Revision Verification, History & Arbitrary Editing Acceptance.**

---

## 2026-09-27 — Phase 24.2 Closed — Project Dependency Graph & Impact Planning

Batch 24.2 is **CLOSED** after developer-machine validation and documentation synchronization.

Implemented:
- independent ProjectDependencyGraph across canonical PROJECT/MISSION/ARCHITECTURE/PHASE/BATCH/TASK/ARTIFACT/FILE/VERIFICATION levels;
- deterministic semantic traversal and project/workspace/version boundary validation;
- bounded graph size and duplicate relationship protection;
- deterministic Impact Analysis and LOCAL/DOWNSTREAM/PROJECT scope;
- immutable RevisionPlan with exact Impact Analysis consistency;
- immutable pre-apply RevisionPreview;
- explicit preservation consequences for unaffected targets.

Validation:
- **60/60 PASS**;
- compileall PASS;
- git diff checks PASS;
- unrelated pre-existing local working-tree changes preserved untouched.

Validated head: `cc31d39070c12d0d8582fcb893d818ccd2bbf55d`.

History: `docs/history/PHASE24_BATCH24_2_PROJECT_DEPENDENCY_GRAPH_IMPACT_PLANNING_2026-09-27.md`.

**Next: Batch 24.3 — Versioning, Ownership & Conflict Control.**

---

## 2026-09-28 — Phase 24 Defined — Project Revision Control Plane

Phase 24 is now the canonical next implementation phase for the remaining project-level revision capabilities from the original 40-item Phase 23 contract.

Phase 23 is not being reopened. Existing Phase 23.1–23.7 capabilities remain authoritative, including durable preparation, resumable execution, durable task-level replan/revised execution, restart/resume identity invariants and crash-safe side-effect reconciliation.

The remaining bounded gap is the **Project Revision Control Plane**:
- ProjectChangeRequest and canonical target resolution;
- independent ProjectDependencyGraph;
- deterministic Impact Analysis / Revision Scope / Revision Plan / Revision Preview;
- Versioned Project State;
- user-owned Artifact Protection;
- Conflict Detection / Resolution;
- Transactional Revision;
- Revision During Execution;
- Selective Regeneration;
- Revision History / Audit Trail;
- Arbitrary-point Project Editing.

Existing selective task invalidation, replanning and revision-aware verification are reused and integrated rather than reimplemented as parallel authorities.

Canonical documents:
- Contract: docs/backend/PROJECT_REVISION_CONTROL_PLANE_CONTRACT.md
- Roadmap: docs/roadmap/PHASE24_PROJECT_REVISION_CONTROL_PLANE.md
- Definition: docs/history/PHASE24_PROJECT_REVISION_CONTROL_PLANE_DEFINITION_2026-09-28.md
- ADR: ADR-036 in docs/03_ARCHITECTURE_DECISIONS.md

Phase 24 batches:
1. Batch 24.1 — Change Request & Target Resolution
2. Batch 24.2 — Project Dependency Graph & Impact Planning
3. Batch 24.3 — Versioning, Ownership & Conflict Control
4. Batch 24.4 — Transactional Revision & In-Execution Revision
5. Batch 24.5 — Revision Verification, History & Arbitrary Editing Acceptance

A separate provider-routing architectural gap identified after Batch 228 remains outside Phase 24 and must not be mixed into these batches.

**Status: Phase 24 ACTIVE — Batch 24.1 CLOSED after local acceptance. Next: Batch 24.2 — Project Dependency Graph & Impact Planning.**

---

## 2026-09-28 — Batch 228 Closed — Post-Acceptance Repository / Architecture Audit

Batch 228 — Canonical Natural-Language Intent Resolution Integration is merged to `main` via PR #248 at `72d39e51cfd926de928285f5dbfe6f6a09de4250` and Issue #228 is completed.

Developer-machine MPA-05 acceptance passed through the real Desktop → provider/NLU → backend → canonical Action path:
- request ID: `2ccf171a-a11b-4945-86bb-01f510396679`;
- task terminal state: `completed`;
- canonical action: `create_file`;
- workspace: `/Users/milad/Documents/Develop/test`;
- artifact: `acceptance_probe.txt`;
- exact content verified: `MYAGENT_ACCEPTANCE_OK`.

A fresh post-closure inspection of the canonical project context, system architecture, roadmap/current-phase records, Batch 228 contract and the Phase 23.7 crash-recovery contracts confirms:
- the canonical mutation boundary remains `ActionProtocol → ActionValidator → ActionExecutor`;
- `ProjectExecutionLoop` remains the sole project orchestration authority;
- Batch 228 adds no execution/planner/scheduler/recovery authority;
- Phase 23.7 remains closed after Batch 23.7.7;
- no subsequent Phase is defined by the current roadmap/context;
- the next architectural Phase must not be invented until another bounded gap is established by fresh repository/code/contract evidence.

**Status: Batch 228 CLOSED. Phase 23.7 CLOSED. Next Phase: NOT DEFINED — bounded target selection requires a subsequent evidence-based audit.**

---

## 2026-09-27 — Batch 23.7.7 Closed — Command Filesystem-Effect Reconciliation

Batch 23.7.7 is implemented, locally validated and documentation-closed.

- Scope: `command: touch` and `command: mkdir` only.
- Durable absent-target preconditions are captured before execution.
- Authoritative filesystem evidence is observed through the existing `FileSystemManager`.
- `EFFECT_PRESENT` prevents duplicate execution; `EFFECT_ABSENT` follows existing bounded recovery policy; `EFFECT_UNKNOWN` remains fail-closed.
- Process actions and unsupported commands remain fail-closed.
- Validation: **42/42 PASS**; literal production command crash/recreation acceptance PASS; compileall PASS; diff checks PASS; clean working tree.
- Contract: `docs/backend/PROCESS_COMMAND_SIDE_EFFECT_RECONCILIATION_CONTRACT.md`.
- Definition: `docs/history/PHASE23_BATCH23_7_7_PROCESS_COMMAND_RECONCILIATION_DEFINITION_2026-09-27.md`.
- ADR: **ADR-040**.

**Status: CLOSED — Batch 23.7.7 complete; Phase 23.7 complete after closure of the post-audit bounded gap.**

---

## 2026-09-27 — Batch 23.7.7 Audit Narrowed

The implementation audit narrowed the previously defined process/command gap.

- ProcessAction (flutter/dart via ProcessManager): no authoritative durable historical postcondition exists after crash; generic process reconciliation remains EFFECT_UNKNOWN and fail-closed.
- CommandAction: the allow-list includes filesystem-mutating touch and mkdir. These are the only currently identified command effects whose postcondition can be authoritatively observed through FileSystemManager, provided an absent target precondition is durably captured before execution.

Therefore Batch 23.7.7 is narrowed to:
Command Filesystem-Effect Reconciliation & Production Crash Acceptance

Issue: #244
Definition: docs/history/PHASE23_BATCH23_7_7_PROCESS_COMMAND_RECONCILIATION_DEFINITION_2026-09-27.md
Contract: docs/backend/PROCESS_COMMAND_SIDE_EFFECT_RECONCILIATION_CONTRACT.md

All process actions and all command actions other than touch/mkdir remain fail-closed after crash unless a separate authoritative postcondition contract is later established.

Status: DEFINED — implementation pending.

## 2026-09-27 — Phase 23.7 Closure Audit — CLOSED

Fresh repository/code/contract audit completed after Batch 23.7.6 closure.

All six Phase 23.7 bounded batches are complete:
- 23.7.1 Durable Operation Intent & Identity — CLOSED
- 23.7.2 Action Side-Effect Classification — CLOSED
- 23.7.3 Durable Outcome & Crash Recovery Boundary — CLOSED
- 23.7.4 Filesystem / Process Side-Effect Reconciliation — CLOSED
- 23.7.5 Canonical ExecutionLoop Crash Recovery — CLOSED
- 23.7.6 Production Crash Acceptance — CLOSED

The Phase 23.7 scope defined in issue/PR #239 is therefore fully implemented and accepted. No open Phase 23.7 batch issue remains.

Final production acceptance evidence:
- literal spawned-process crash/recreation: **1/1 PASS**;
- focused + relevant regression: **42/42 PASS**;
- `python -m compileall agent tests`: **PASS**;
- `git diff --check`: **PASS**;
- `git diff main...HEAD --check`: **PASS**;
- developer-machine working tree: **clean**.

Architectural boundary achieved:
`real production application → durable IN_PROGRESS → real side effect → process crash → fresh process/application recreation → durable unresolved operation → authoritative side-effect reconciliation → canonical ProjectExecutionLoop → verification/terminal handling`.

Safety contract remains:
- `EFFECT_PRESENT` prevents duplicate execution;
- `EFFECT_ABSENT` follows existing bounded recovery policy;
- `EFFECT_UNKNOWN` fails closed;
- operation identity/attempt survive process recreation;
- reconciliation is evidence-only;
- no arbitrary exactly-once guarantee is claimed;
- no parallel recovery/executor/scheduler/verifier authority is introduced.

ADR-039 records the final production crash acceptance boundary.

**Status: CLOSED — Phase 23.7 complete.**

Next phase must begin only after a fresh repository/architecture audit establishes its bounded target.

---

## 2026-09-27 — Canonical Project State Updated — Batch 23.7.6 Closed

Phase 23.7.6 — Production Crash Acceptance is **CLOSED** on the current branch after local developer-machine acceptance.

- literal spawned-process crash/recreation acceptance: **1/1 PASS**;
- focused + relevant regression suite: **42/42 PASS**;
- `python -m compileall agent tests`: **PASS**;
- `git diff --check`: **PASS**;
- `git diff main...HEAD --check`: **PASS**;
- `git status --short`: **clean**.
- Closure evidence: real production filesystem mutation, durable `IN_PROGRESS`, literal process termination, fresh application recreation, unresolved-operation discovery, authoritative filesystem reconciliation and canonical `ProjectExecutionLoop` completion without duplicate execution.
- Architecture decision: **ADR-039** records the production crash acceptance boundary.

Current Phase: **Phase 23.7 — Crash-Safe & Side-Effect-Aware Autonomous Execution Recovery** remains active for a fresh repository/code/contract audit before the next bounded slice.

Batch 23.7.6 documents:
- `docs/backend/PRODUCTION_CRASH_ACCEPTANCE_CONTRACT.md`
- `docs/history/PHASE23_BATCH23_7_6_PRODUCTION_CRASH_ACCEPTANCE_DEFINITION_2026-09-27.md`
- `docs/history/PHASE23_BATCH23_7_6_IMPLEMENTATION_DESIGN_2026-09-27.md`
- `docs/history/VALIDATION_LOG.md`

---

## 2026-09-27 — Phase 23.7.5 Defined — Canonical ExecutionLoop Crash Recovery

Fresh repository/code/contract audit after Phase 23.7.4 merge confirmed the next bounded production gap.

Phase 23.7.3 durably records UNKNOWN and Phase 23.7.4 can classify filesystem/process side effects, but the canonical `ProjectExecutionLoop` currently stops unresolved operations as BLOCKED and does not compose the reconciliation boundary into its recovery path.

Bounded target:
`durable UNKNOWN → operation-specific reconciliation → recovery classification → canonical ProjectExecutionLoop continuation or fail-closed stop`

Definition: `docs/history/PHASE23_BATCH23_7_5_CANONICAL_EXECUTION_LOOP_CRASH_RECOVERY_DEFINITION_2026-09-27.md`.
Contract: `docs/backend/CANONICAL_EXECUTION_LOOP_CRASH_RECOVERY_CONTRACT.md`.

Constraints:
- `ProjectExecutionLoop` remains the sole orchestration authority.
- `ActionProtocol → ActionValidator → ActionExecutor` remains the mutation boundary.
- No new recovery engine, scheduler, executor or verifier.
- `EFFECT_PRESENT` must prevent duplicate execution.
- `EFFECT_ABSENT` may continue only under existing canonical policy without implicit identity reset.
- `EFFECT_UNKNOWN` remains fail-closed.
- Verification remains separate from reconciliation.
- Revision and execution-lineage identity must survive restart.

**Status: CLOSED — Batch 23.7.5 implementation and local validation complete.**

Implementation:
- canonical ProjectExecutionLoop consumption of durable UNKNOWN reconciliation;
- EFFECT_PRESENT duplicate-execution prevention;
- EFFECT_ABSENT routing through existing bounded recovery policy;
- EFFECT_UNKNOWN fail-closed handling;
- stale reconciliation identity rejection;
- single-pass reconciliation invocation coverage.

Validated local evidence on developer machine:
- **40/40 tests PASS** across durable operation execution, ProjectExecutionLoop, side-effect reconciliation, operation outcome and durable operation intent;
- `python -m compileall agent tests` — **PASS**;
- `git diff --check` — **PASS**;
- `git diff main...HEAD --check` — **PASS**;
- `git status --short` — **clean**;
- validated implementation/test head: `b47b02bd1a780509019594586ac07cfd53404396`.

Production crash acceptance and authoritative real-world side-effect evidence remain the explicit boundary of Batch 23.7.6.

**Status: CLOSED — Batch 23.7.5 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.4 Closed — Filesystem / Process Side-Effect Reconciliation

Batch 23.7.4 is implemented and locally validated.

Implementation:
- `backend/agent/domain/side_effect_reconciliation.py`
- `backend/tests/test_side_effect_reconciliation.py`

Validated local evidence:
- focused reconciliation + durable outcome suite: **15/15 PASS**;
- Phase 23.7 intent/classification/outcome/execution/loop/application regression: **51/51 PASS**;
- `python -m compileall agent tests` — **PASS**;
- `git diff --check` — **PASS**;
- `git diff main...HEAD --check` — **PASS**;
- `git status --short` — **clean**.

The reconciliation boundary is evidence-only and classifies unresolved filesystem/process side effects as `EFFECT_PRESENT`, `EFFECT_ABSENT` or `EFFECT_UNKNOWN`. Durable filesystem preconditions are required for attribution where final state alone is ambiguous. Process/command historical execution remains UNKNOWN without an explicit authoritative postcondition. Reconciliation does not execute, retry or mutate.

Validated implementation head: `eaf613ee9b591f25b5bad08e441c0ab2cb306169`.

**Status: CLOSED — Batch 23.7.4 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.4 Defined — Filesystem / Process Side-Effect Reconciliation

Fresh repository/code/contract audit was completed against `main` after Phase 23.7.3 merge `1a2712cd25a44179b02e3c60be0581aaf03d3011`.

Confirmed remaining bounded gap:
- `OperationOutcome.UNKNOWN` is durable and fail-closed, but it does not itself establish whether a filesystem or local-process side effect occurred.
- `FileSystemManager` exposes safe file metadata/content evidence, but current create/write/delete/move actions do not persist sufficient precondition evidence for unambiguous post-crash attribution in every case.
- `create_file` currently delegates to `write_text`, so reconciliation follows actual overwrite/create runtime semantics rather than the action name.
- `ProcessManager` keeps process objects only in memory; historical process execution is not durably reconstructable from PID/process-list state after process recreation.
- `ProjectLifecycleCheckpointStore` is not a side-effect evidence ledger.

Defined bounded target:
`Durable UNKNOWN → Operation-specific Evidence → EFFECT_PRESENT / EFFECT_ABSENT / EFFECT_UNKNOWN → existing recovery handling`

Definition: `docs/history/PHASE23_BATCH23_7_4_FILESYSTEM_PROCESS_RECONCILIATION_DEFINITION_2026-09-27.md`.
Contract: `docs/backend/FILESYSTEM_PROCESS_SIDE_EFFECT_RECONCILIATION_CONTRACT.md`.

The reconciler is evidence-only: it must not execute, retry, mutate, terminate processes, change OperationOutcome directly or create a new recovery/execution authority. Missing or conflicting evidence remains `EFFECT_UNKNOWN`.

**Status: CLOSED — Batch 23.7.4 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.3 Defined — Durable Outcome & Crash Recovery Boundary

Batch 23.7.3 is **DEFINED — implementation pending** after a fresh repository/code/contract audit.

- Definition: `docs/history/PHASE23_BATCH23_7_3_DURABLE_OUTCOME_CRASH_RECOVERY_DEFINITION_2026-09-27.md`.
- Contract: `docs/backend/DURABLE_OPERATION_OUTCOME_CRASH_RECOVERY_CONTRACT.md`.
- Boundary: `OperationIntent + SideEffectClassification → DurableOperationOutcome → RecoveryClassification → ProjectExecutionLoop`.
- `IN_PROGRESS` is durable before external side-effect execution.
- Restart never resets `IN_PROGRESS` to `NOT_STARTED`.
- Ambiguous execution becomes `UNKNOWN`; UNKNOWN is never silently retried.
- Batch 23.7.4 owns actual filesystem/process reconciliation.
- No new executor, scheduler, verifier, recovery engine or execution loop is introduced.

Validation: **5/5 production application tests + 39/39 relevant regression PASS; compileall PASS; diff-check PASS; working tree clean**.\n\n- Implementation: `docs/history/PHASE23_BATCH23_7_3_DURABLE_OUTCOME_CRASH_RECOVERY_IMPLEMENTATION_2026-09-27.md`.\n- Validated implementation head: `ac4d3323d829266c6ce65e6777e05f23fcb2b635`.\n- Actual filesystem/process reconciliation remains Batch 23.7.4.\n- No exactly-once arbitrary external execution claim is introduced.\n\n**Status: CLOSED — Batch 23.7.3 complete; Phase 23.7 remains active.**

---

## 2026-09-27 — Phase 23.7.2 Closed — Action Side-Effect Classification

Batch 23.7.2 is **implemented, locally validated and documentation-closed**.

- Classification: `backend/agent/side_effect_classification.py`.
- Tests: `backend/tests/test_action_side_effect_classification.py`.
- Contract: `docs/backend/ACTION_SIDE_EFFECT_CLASSIFICATION_CONTRACT.md`.
- Validation: **10/10 focused + 48/48 relevant regression PASS; compileall PASS; diff-check PASS; working tree clean**.
- Classification is deterministic and fail-closed for unknown canonical or nested actions.
- Policy flags cannot weaken the baseline safety classification.
- Batch 23.7.1 durable operation identity remains unchanged.
- Durable outcomes, UNKNOWN recovery and reconciliation remain later Phase 23.7 scope.

**Status: CLOSED — Batch 23.7.2 complete; Phase 23.7 remains active.**

Next: fresh repository/code/contract audit before defining Batch 23.7.3.

---

## 2026-09-27 — Phase 23.7.1 Closed — Durable Operation Intent & Identity

Batch 23.7.1 is **implemented, locally validated and documentation-closed**.

- Domain: `backend/agent/domain/operation_intent.py`.
- Persistence: `backend/agent/project/operation_intent_persistence.py`.
- Tests: `backend/tests/test_durable_operation_intent.py`.
- Contract: `docs/backend/DURABLE_OPERATION_INTENT_IDENTITY_CONTRACT.md`.
- Validation: **6/6 focused + 42/42 regression PASS; compileall PASS; diff-check PASS; working tree clean**.
- Scope remains limited to stable operation identity, immutable canonical parameter fingerprint and durable `INTENDED` evidence.
- Outcome, reconciliation and crash-recovery guarantees remain outside this Batch.

**Status: CLOSED — Batch 23.7.1 complete; Phase 23.7 remains active.**

---

## Next Batch — Phase 23.7.2

**Action Side-Effect Classification Contract — DEFINED**

Next step: fresh repository/code/contract audit against the canonical Action pipeline, then bounded implementation of deterministic side-effect classification. Durable outcome and crash recovery remain later Phase 23.7 slices.

---

## 2026-09-27 — Phase 23.7.1 Implementation Prepared — Validation Pending

Batch 23.7.1 implementation is now present on the Phase 23.7 branch.

- Domain: `backend/agent/domain/operation_intent.py`.
- Persistence: `backend/agent/project/operation_intent_persistence.py`.
- Tests: `backend/tests/test_durable_operation_intent.py`.
- Implementation history: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_IMPLEMENTATION_2026-09-27.md`.
- Scope remains limited to stable operation identity, immutable canonical parameter fingerprint and durable `INTENDED` evidence.
- No outcome, reconciliation or crash-recovery guarantee is claimed yet.
- Developer-machine validation is pending; no PASS is recorded until actual local output is supplied.

---

## 2026-09-27 — Phase 23.7.1 Defined — Durable Operation Intent & Identity Contract

Batch 23.7.1 is now **DEFINED — implementation pending**.

- Definition: `docs/history/PHASE23_BATCH23_7_1_DURABLE_OPERATION_INTENT_IDENTITY_DEFINITION_2026-09-27.md`.
- Contract: `docs/backend/DURABLE_OPERATION_INTENT_IDENTITY_CONTRACT.md`.
- Boundary: stable operation identity, immutable action payload fingerprint and durable `INTENDED` intent before side-effect execution.
- Conflict/stale identity must fail closed.
- Outcome states, reconciliation and crash injection remain outside this Batch.

---

## Current Phase — Phase 23.7

Phase 23.6.11 is the final validated slice of Durable Replan & Revisable Project Execution. A fresh repository/code/contract audit identified the next distinct architectural boundary: crash recovery when an external side effect may have occurred but its outcome is not durably known.

Phase 23.7 is **DEFINED** as the next architectural phase.

- Goal: durable operation intent/identity, explicit side-effect classification, durable outcome, crash recovery classification and bounded filesystem/process reconciliation.
- Canonical mutation boundary remains `ActionProtocol → ActionValidator → ActionExecutor`.
- `ProjectExecutionLoop` remains the sole project orchestration authority.
- Exactly-once for arbitrary external systems is not claimed; target is **no unsafe duplicate + explicit UNKNOWN + reconciliation/fail-closed**.
- Issue: #239.
- Definition: `docs/history/PHASE23_7_CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_DEFINITION_2026-09-27.md`.
- Contract: `docs/backend/CRASH_SAFE_SIDE_EFFECT_AWARE_EXECUTION_RECOVERY_CONTRACT.md`.
- Batches: 23.7.1 through 23.7.6.
- Implementation must begin only after the bounded contract for each batch is audited against the current repository.

---

## Phase 23.6.11 — Production Multi-Generation Revised Execution & Restart-Safe Replan Continuation — CLOSED

Batch 23.6.11 is implemented, locally validated and documentation-closed.

Target achieved:
durable active Revision N → production rehydration → canonical ProjectExecutionLoop → REPLAN → existing planner → revision admission/reconciliation → durable Revision N+1 activation → canonical ProjectExecutionLoop

Validated implementation head: `52794a84ce838c366fcc2ebc9f3ec4c1412bdfd1`.

Local validation:
- `python -m unittest tests.test_phase23_6_9_production_revised_execution_acceptance tests.test_phase23_6_11_production_multi_generation_restart_acceptance` — **9/9 PASS**
- `python -m compileall agent tests` — **PASS**
- `git diff main...HEAD --check` — **PASS**
- `git status --short` — **clean**

Acceptance proves real Revision 1 admission and durable activation, recreation of the application boundary from the durable Revision 1 checkpoint, rehydration of the active revised generation, REPLAN from that active generation, real Revision 2 admission/activation, canonical execution of newly admitted work, preservation of unaffected COMPLETED + VERIFIED evidence, and durable Revision 2 consistency.

The process-recreation boundary in the acceptance test is represented by a valid paused checkpoint derived from the actual durably activated Revision 1 state and a fresh application boundary. It does not claim literal crash-level checkpointing or step-level checkpointing, which remain outside this batch.

Implementation: `docs/history/PHASE23_BATCH23_6_11_PRODUCTION_MULTI_GENERATION_RESTART_SAFE_REPLAN_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — implementation, local acceptance and documentation closure complete.**

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.10 — Production Revised Execution Rehydration & Resume — CLOSED

Batch 23.6.10 is now implemented, locally validated and documentation-closed.

Target achieved:
persisted revised execution state + active revision → production rehydration → revised executable context → existing ProjectExecutionLoop

Validation:
- 8/8 focused tests PASS
- 38/38 restart/replan regression tests PASS
- 41/41 production/routing/Action regression tests PASS
- python -m compileall agent tests — PASS
- git diff main...HEAD --check — PASS
- git status --short — clean

Implementation: docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_IMPLEMENTATION_2026-09-26.md.

Status: CLOSED — implementation and local acceptance validated.

Next: perform a fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.10 — Production Revised Execution Rehydration & Resume — DEFINED

Post-23.6.9 fresh audit found a production restart gap: durable revised state and revision-aware canonical loop support exist, but the production application boundary still reconstructs from the original five-task plan and does not rehydrate a durably activated revised TaskGraph/model after process recreation.

Target: `persisted revised execution state + active revision → production rehydration → revised executable context → existing ProjectExecutionLoop`.

Definition: `docs/history/PHASE23_BATCH23_6_10_PRODUCTION_REVISED_EXECUTION_REHYDRATION_RESUME_DEFINITION_2026-09-26.md`.

Status: **DEFINED — implementation pending local validation**.

Phase 23.6.9 remains CLOSED; 23.6.10 is the active bounded slice.

---

## Phase 23.6.9 — Production Revised-Task Execution Binding — CLOSED

Batch 23.6.9 closes the production execution-binding gap for genuinely added or invalidated revised tasks.

Implemented:
- explicit canonical `ActionRequest` binding for revised `ACTION_EXECUTION` operations;
- deterministic resolver wiring through the existing operation composer and production application boundary;
- fail-closed missing/invalid Action binding;
- verification continuity from actual Action execution results;
- failure-atomic revised-state acceptance;
- restart/resume reconstruction of the executable binding;
- production-path acceptance through the canonical `ProjectExecutionLoop` and existing ActionExecutor.

Validation:
- **50/50 focused tests PASS**
- **68/68 regression tests PASS**
- `python -m compileall agent tests` — PASS
- `git diff main...HEAD --check` — PASS
- `git status --short` — clean

Definition: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_DEFINITION_2026-09-26.md`.
Implementation: `docs/history/PHASE23_BATCH23_6_9_PRODUCTION_REVISED_TASK_EXECUTION_BINDING_IMPLEMENTATION_2026-09-26.md`.

Status: **CLOSED — implementation and local acceptance validated**.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.
---

## Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — CLOSED

Phase 23.6.8 is implemented and locally validated. The production replan composition now wires the canonical `TaskReplanRequest` through the existing planner, admission, reconciliation, revised-state materialization/context activation and canonical `ProjectExecutionLoop` without introducing a second execution authority.

The durable execution-state store round-trips the complete active-revision lineage needed for restart-safe admission and preserves genuine legacy initial payload compatibility. Failed composition does not falsely advance the parent revised execution state.

Validation: **40/40 focused PASS; 55/55 regression PASS; compileall PASS; diff-check PASS; clean working tree**.

History: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_IMPLEMENTATION_2026-09-26.md`.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.8 — Production Replan Composition & Canonical Loop Wiring — DEFINED

Fresh audit after Phase 23.6.7 identified the next bounded gap: the repository contains the validated replan/revision/activation primitives and the canonical ProjectExecutionLoop handler contract, but production composition still needs one explicit boundary wiring the canonical TaskReplanRequest through those existing authorities.

Definition: `docs/history/PHASE23_BATCH23_6_8_PRODUCTION_REPLAN_COMPOSITION_CANONICAL_LOOP_WIRING_DEFINITION_2026-09-26.md`.

Scope: concrete production ProjectExecutionReplanHandler composition, durable activation ordering, exactly-once planner/admission/activation composition, real canonical-loop integration and production-path acceptance coverage.

No new planner, scheduler, executor, verifier, recovery engine or execution loop is permitted.

Status: **CLOSED — implementation and local acceptance validated**.

---

## Phase 23.6.7 — Domain Revised-Execution Identity Invariant Hardening — CLOSED

Phase 23.6.7 is implemented and locally validated. The domain execution-state model now requires explicit non-empty revision and execution-lineage identity whenever replan_attempts > 0, and revised matches_model() requires an explicit exact revision. Genuine legacy initial state remains backward-compatible.

Validation: **37/37 focused PASS; 52/52 regression PASS; compileall PASS; diff-check PASS; clean working tree**.

History: docs/history/PHASE23_BATCH23_6_7_DOMAIN_REVISED_EXECUTION_IDENTITY_INVARIANT_IMPLEMENTATION_2026-09-26.md.

Next: fresh repository/code/contract audit before defining the next bounded Phase 23.6 slice.

---

## Phase 23.6.6 — Durable Revised Execution-State Schema & Legacy Identity Hardening — CLOSED

Phase 23.6.6 is implemented and locally validated. Revised persisted execution state now requires explicit non-empty `plan_revision_id` and `execution_lineage_id`; malformed/null revised identity fails closed before execution. Initial/legacy state with `replan_attempts == 0` remains backward-compatible.

Validation: **32/32 focused PASS; 47/47 regression PASS; compileall PASS; diff-check PASS; final working tree clean**.

History: `docs/history/PHASE23_BATCH23_6_6_DURABLE_REVISED_EXECUTION_STATE_SCHEMA_IMPLEMENTATION_2026-09-26.md`.

Next: fresh repository/code/contract audit before the next bounded Phase 23.6 slice.

---

## Phase 23.6.5 — Durable Revised Execution Restart/Resume & Revision Identity Hardening — CLOSED

Batch 23.6.5 is implemented, locally validated and documentation-closed.

- Exact active plan_revision_id is required for revised restart/resume.
- Stale or missing revision identity fails closed before execution.
- Revised PAUSED resume requires exact revision identity.
- Old-plan restart/resume is rejected.
- Process-recreation regression proves continuation from persisted revised state through the canonical ProjectExecutionLoop.
- Validation: **58/58 directly reported tests PASS; compileall PASS; diff-check PASS; clean working tree in the supplied validation output**.
- History: docs/history/PHASE23_BATCH23_6_5_DURABLE_REVISED_EXECUTION_RESTART_RESUME_IMPLEMENTATION_2026-09-26.md.
- Next: fresh repository/code/contract audit before the next bounded Phase 23.6 slice.

---

## Current Phase — Phase 23.6

### Phase 23.6.4 — Durable Revised Execution-State Activation & Canonical Loop Integration — CLOSED

- Durable revised execution state is materialized and activated from admitted revision + reconciliation output.
- Execution lineage is preserved while new plan/revision identity becomes active.
- Replan budget consumption is persisted exactly once for the admitted revision.
- Unchanged completed+verified evidence is preserved; modified/dependency-changed work is invalidated; added work starts pending; removed work is not executable.
- Revised operation binding and routing requirements are validated before state persistence.
- Explicit TaskReplanRequest now returns control to the existing canonical ProjectExecutionLoop.
- Local validation: **53/53 directly reported tests PASS; compileall PASS; diff-check PASS; working tree clean**.
- History: `docs/history/PHASE23_BATCH23_6_4_DURABLE_REVISED_EXECUTION_STATE_ACTIVATION_IMPLEMENTATION_2026-09-26.md`.
- No second planner, scheduler, executor, verifier or recovery authority was introduced.

### Phase 23.6 completed slices

- 23.6.1 — CLOSED.
- 23.6.2 — CLOSED.
- 23.6.3 — CLOSED.
- 23.6.4 — CLOSED.

### Next architectural gate

Perform a fresh repository/code/contract audit before defining the next Phase 23.6 batch.

---

## Current Phase — Phase 23.6

Phase 23.5 is closed and merged. Phase 23.6 — **Durable Replan & Revisable Project Execution** is the active architectural phase.

### Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition — CLOSED

- Validated implementation head: `6be9b542ab24f081d8045a0e1dba750359bb2651`.
- Scope: explicit replan-request admission, existing-planner delegation, bounded candidate validation, immutable revision lineage and deterministic TaskGraph reconciliation.
- Local regression: **37/37 PASS**.
- `python -m compileall agent tests`: **PASS**.
- `git diff main...HEAD --check`: **PASS**.
- `git status --short`: **clean**.
- History: `docs/history/PHASE23_BATCH23_6_3_PLANNER_CANDIDATE_REVISION_ADMISSION_IMPLEMENTATION_2026-09-26.md`.
- Local developer-machine validation is authoritative; GitHub Actions is not acceptance evidence.
- No durable revised execution-state mutation or ProjectExecutionLoop revised-plan execution integration is included in this batch.

### Phase 23.6 completed slices

- 23.6.1 — Durable Plan Revision Identity & Lineage — CLOSED.
- 23.6.2 — Durable TaskGraph Revision Reconciliation — CLOSED.
- 23.6.3 — Planner Candidate Revision Admission & Replan Composition — CLOSED.

### Next architectural gate

Perform a fresh repository/code/contract audit before defining the next 23.6 batch. The audit must establish the bounded design for durable revised execution-state activation and canonical ProjectExecutionLoop re-entry against the admitted revision.

# MYAGENT Project Context — Canonical Entry Point

- Branch-to-main migration ledger: `docs/history/BRANCH_MIGRATION_REGISTER.md` — source PR/branch, transferred component, exact files/commits, validation state, known gaps and next migration order.

## Current Project State — Phase 23.6

Phase 23.6.1 — **Durable Plan Revision Identity & Lineage** is closed and locally validated.

Phase 23.6.2 — **Durable TaskGraph Revision Reconciliation** is closed and locally validated.

- Local validation: **7/7 PASS; compileall PASS; git diff-check PASS; working tree clean**.
- History: `docs/history/PHASE23_BATCH23_6_2_DURABLE_TASKGRAPH_REVISION_RECONCILIATION_IMPLEMENTATION_2026-09-26.md`.
- Next: **Phase 23.6.3 — Planner Candidate Revision Admission & Replan Composition**.
- GitHub Actions is not acceptance evidence.

## 2026-09-26 — Phase 23.6 Definition — Durable Replan & Revisable Project Execution

Phase 23.6 is now **defined**, following a fresh repository/code/contract inspection after the successful closure of Phase 23.5.

### Confirmed gap

The repository has:
- bounded `TaskReplanRequest` emission;
- `REPLAN` recovery decisions;
- bounded replan counters/policy;
- immutable ProjectPlan / ProjectExecutionModel / TaskGraph;
- durable ProjectExecutionState;
- canonical resumable ProjectExecutionLoop.

But it does not yet have:
- durable plan-revision identity/lineage;
- deterministic old/new TaskGraph reconciliation;
- durable admission of a revised plan;
- canonical continuation of execution against the revised plan.

### Phase 23.6 target

`Diagnosis/Recovery → TaskReplanRequest → Revision Admission → Durable Reconciliation → ProjectExecutionLoop`

Contract: `docs/backend/PROJECT_REPLAN_REVISION_CONTRACT.md`
ADR: `ADR-035 — Durable Replan & Revisable Project Execution`

**Status: ACTIVE — Batch 23.6.1 closed; Batch 23.6.2 next.**

### Phase 23.6.1 — Durable Plan Revision Identity & Lineage — CLOSED

The first implementation slice is complete and locally validated.

- Immutable `ProjectPlanRevision` with deterministic identity and explicit lineage.
- Mission/project/workspace/execution lineage preserved across revisions.
- Previous plan, parent revision, triggering task/request, revision number and replan attempt are explicit.
- `ProjectExecutionState` durably records `plan_revision_id` and `execution_lineage_id`.
- Persistence and focused regression coverage are in place.
- Final implementation head: `8099e707a4314124618d2f82647cecbfcfd30285`.
- Local validation: **17/17 PASS; compileall PASS; diff-check PASS; working tree clean**.
- History: `docs/history/PHASE23_BATCH23_6_1_DURABLE_PLAN_REVISION_IDENTITY_AND_LINEAGE_2026-09-26.md`.

### Next Batch — Phase 23.6.2 — Durable TaskGraph Revision Reconciliation

Before implementation, inspect the actual TaskGraph/task identity/dependency/evidence contracts and existing reconciliation-adjacent tests. The target is deterministic classification of unchanged, modified, removed, added and dependency-changed tasks, followed by explicit evidence preservation/invalidation semantics.

---

## 2026-09-26 — Phase 23.5 — Merge Closure

Phase 23.5 — **Resumable Project Execution Loop Composition** is **closed and merged to `main`**.

- PR #236 squash merge: `e685fa8c04b8ead35c26947c4b6f48a787cd857f`.
- Local validation: **92/92 tests PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_RESUME_CONTRACT.md`.
- ADR: **ADR-034 — Resumable Project Execution Loop Composition**.
- History: `docs/history/PHASE23_BATCH23_5_RESUMABLE_PROJECT_EXECUTION_LOOP_COMPOSITION_2026-09-26.md`.

**Phase 23 remains active. Batch 23.5 is closed. The next step is a fresh repository/code/contract inspection before defining Phase 23.6.**

# Phase 23.5 — Current Validated State — 2026-09-26

Phase 23.5 — **Resumable Project Execution Loop Composition** is locally validated and documentation-closed; PR #236 is ready for squash merge.

- PR #236.
- Validated implementation head: `8ca686622c4a66148b62ea92d0863e519b85a5a9`.
- Local validation: **92/92 tests PASS; compileall PASS; git diff-check PASS**.
- Fresh `INITIALIZED` execution remains unchanged.
- Durable `PAUSED` resume requires explicit `resume_task_id` and canonical next-runnable-task admission.
- Already `COMPLETED + VERIFIED` tasks are not re-executed.
- Resume bridges to the existing `ProjectExecutionRestartResumeComposer → ProjectLifecycleExecutor` path without introducing a second execution authority.
- Lifecycle operation and resume token are explicitly validated against the durable checkpoint before resumed process execution.
- Successful resume returns through the existing verification/recovery/terminal-admission path; cancellation retains durable `PAUSED` semantics.
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_RESUME_CONTRACT.md`.
- ADR: **ADR-034 — Resumable Project Execution Loop Composition**.
- History: `docs/history/PHASE23_BATCH23_5_RESUMABLE_PROJECT_EXECUTION_LOOP_COMPOSITION_2026-09-26.md`.
- Validation log: `docs/history/VALIDATION_LOG.md`.
- Changelog: `docs/history/CHANGELOG.md`.

## Canonical Current State — 2026-09-26

Phase 23 — **Resumable & Revisable Autonomous Project Lifecycle** is the active architectural phase.

Completed:
- Phase 23.1 — Project Preparation Transaction — merged.
- Phase 23.2 — Resumable Project Lifecycle Operation Execution — merged.
- Phase 23.3 — Durable Project Execution Restart & Resume Composition — merged.
- Phase 23.4 — Durable Execution-State Resume Integration — merged.
- Phase 23.5 — Resumable Project Execution Loop Composition — locally validated and documentation-closed; PR #236 ready for merge.

## 2026-09-26 — Phase 23.4 Current State — Durable Execution-State Resume Integration

- Batch 23.4 — **Durable Execution-State Resume Integration** is locally validated on the real developer machine, squash-merged to main, and documentation closed.
- Validated implementation head: `e1fbb78efeba542a6f481cbedf85e366e37a6053`.
- Local validation: **78/78 PASS; compileall PASS; git diff-check PASS**.
- Scope: durable ProjectExecutionState integration with restart/resume, explicit task binding, persisted RUNNING-before-execution, durable PAUSED/FAILED/READY outcomes and fail-closed required persistence.
- Contract: `docs/backend/PROJECT_EXECUTION_STATE_RESUME_INTEGRATION_CONTRACT.md`.
- ADR: **ADR-033 — Durable Project Execution-State Resume Integration**.
- History: `docs/history/PHASE23_BATCH23_4_DURABLE_EXECUTION_STATE_RESUME_INTEGRATION_2026-09-26.md`.
- PR #235 was squash-merged to main at `21feaf03b5f4020692b6ebb5c9a2ce68f7efef5e`.
- Batch 23.4 is closed; Phase 23 remains active.
- Next step: fresh repository/code/contract inspection before defining Batch 23.5.

## 2026-09-26 — Phase 23.3 Current State — Durable Project Execution Restart & Resume Composition

- Batch 23.3 — **Durable Project Execution Restart & Resume Composition** is locally validated on the real developer machine and merged to main.
- Validated implementation head: 51d534d56fa8664ac3e2483f55d87b7d0ca92837.
- Local validation: **73/73 PASS; compileall PASS; git diff-check PASS**.
- Contract: docs/backend/PROJECT_EXECUTION_RESTART_RESUME_CONTRACT.md.
- ADR: **ADR-032 — Durable Project Execution Restart & Resume Composition**.
- History: docs/history/PHASE23_BATCH23_3_DURABLE_PROJECT_EXECUTION_RESTART_RESUME_2026-09-26.md.
- PR #234 was squash-merged to main at 7b8c4c22146a4a03e2489e5da04d8bcfe03136fb.
- Batch 23.3 is closed; Phase 23 remains active.
- Next step: fresh repository/code/contract inspection and bounded definition of Batch 23.4.

## 2026-09-26 — Phase 23.2 Current State — Resumable Project Lifecycle Operation Execution

- Batch 23.2 — **Resumable Project Lifecycle Operation Execution** is locally validated on the real developer machine.
- Validated implementation head: `1e6fe400166d2be47da143004ccf13fd528bbd5a`.
- Local validation: **51/51 PASS; compileall PASS; git diff-check PASS**.
- Scope: checkpoint-aware bounded BUILD / TEST / LINT / FORMAT lifecycle execution with cancellation/interruption persistence and identity-safe resume.
- Contract: `docs/backend/PROJECT_LIFECYCLE_CONTRACT.md`.
- ADR: **ADR-031 — Resumable Project Lifecycle Operation Execution**.
- History: `docs/history/PHASE23_BATCH23_2_RESUMABLE_PROJECT_LIFECYCLE_OPERATION_2026-09-26.md`.
- PR #233 was squash-merged to `main` at `926972147da3d0804771dc89beb12bf07d835301`.
- Batch 23.2 is closed; Phase 23 remains active.
- Batch 23.2 does not claim full restart acceptance across higher-level ProjectExecutionState.
- Next step: fresh repository/code/contract inspection and bounded definition of Batch 23.3.

## 2026-09-26 — Phase 23.1 Current State — Project Preparation Transaction

- Phase 23 — **Resumable & Revisable Autonomous Project Lifecycle** is the active phase.
- Batch 23.1 — **Project Preparation Transaction** is implemented and locally validated on PR #231.
- Validated implementation head: `9d406ef4867ac509987d35238a7f0d5dfd30297c`.
- Local validation: **41/41 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_PREPARATION_TRANSACTION_CONTRACT.md`.
- ADR: **ADR-030 — Atomic Project Preparation Transaction**.
- History: `docs/history/PHASE23_BATCH23_1_PROJECT_PREPARATION_TRANSACTION_2026-09-26.md`.
- PR #231 was squash-merged to `main` at `11438574c2635b87ab34813812f78101957aed65`.
- Batch 23.1 is closed; Phase 23 remains active.
- Next step: fresh repository/code/contract inspection and bounded definition of Batch 23.2; GitHub Actions is not part of acceptance.
## 2026-09-24 — MPA-05 PASS / Batch #228 Ready for Closure

- Manual Product Acceptance MPA-05 is **PASS** on the real developer machine.
- Real Provider-backed natural-language execution was verified for English and Persian requests.
- Selected Workspace execution was verified with the Persian request producing `ai.txt` in the scanned Workspace `/Users/milad/Documents/Develop/test`.
- Task `f33483bd-7f15-4b0e-a130-db70f6503a47` reached terminal `completed` with successful `create_file` action: `Created file: ai.txt`.
- Workspace scan verified `acceptance_probe.txt`, `mxm.txt`, and `ai.txt` as real artifacts.
- Final local validation: **12/12 PASS** for semantic NLU, resolver, execution-engine routing and Provider-required coverage.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- PR #229 / Batch #228 is ready for merge; no further implementation changes are required for MPA-05.
- History: `docs/history/PHASE22_BATCH228_PROVIDER_NLU_MPA05_2026-09-24.md`.

## 2026-09-24 — Manual Product Acceptance MPA-05 / Batch #228 In Progress

- MPA-01..04 are PASS; MPA-05 exposed a semantic-resolution gap for natural-language literal-file requests.
- Batch #228 is a bounded architectural correction inside Phase 22 / Manual Product Acceptance; it does not create a new phase.
- Production natural-language understanding now uses the existing user-managed Provider system; no default NLU provider and no local Ollama/model sidecar are introduced.
- The provider-backed resolver accepts arbitrary language/wording and canonicalizes goal, entities, requirements, constraints, operations and dependencies.
- Provider output remains untrusted semantic data and must pass SemanticAnalyzer / IntentConverter and the existing ActionProtocol / Validator / Executor boundary.
- If no connected user-managed Provider exists, execution fails closed with an explicit Provider-required state.
- Contract: docs/backend/NATURAL_LANGUAGE_INTENT_RESOLUTION_CONTRACT.md.
- ADR: ADR-029 — Existing Provider-backed Natural-Language Understanding.
- Local validation and unchanged MPA-05 rerun are still required before this batch can be declared PASS.

## 2026-09-24 — Manual Product Acceptance MPA-03 PASS

- MPA-01 Startup: PASS from real backend health/info and Desktop launch evidence.
- MPA-02 Agent Shell: PASS; all eight operator checks passed.
- MPA-03 Provider Runtime initially exposed a real request identity contract defect: Backend used request.request_id while Desktop read request.id.
- PR #225 fixed the contract and squash-merged to main at 4b51f05511d6aff2ae623ab4d31a73a1faede7a7.
- Local validation: 25/25 provider service tests PASS; flutter analyze PASS; git diff-check PASS.
- Real OpenAI request returned a stable 532-character response across 3/3 samples; completion event sent; /send returned HTTP 200.
- MPA-03 is PASS. Manual Product Acceptance remains in progress; MPA-04 and subsequent gates are still required.
- History: docs/history/PHASE22_MPA03_PROVIDER_RUNTIME_2026-09-24.md.

## 2026-09-24 — Manual Product Acceptance Gate Added

- Backend Phase 22 acceptance remains CLOSED after Batch 22.4.
- A distinct post-closure Manual Product Acceptance Gate is now defined because Desktop/user-facing E2E has not yet been executed on the real developer machine.
- Gate scope includes Desktop startup, Provider WebView/Bridge, Workspace, real task lifecycle, Action execution, cancellation, failure/recovery, history/persistence, security boundary and a critical complex-project scenario.
- The complex-project scenario must test the product goal of accepting one user instruction and autonomously producing, executing and verifying a real software product. A silent fallback to the fixed counter workflow is a FAIL, not a passing simplification.
- Plan/evidence template: docs/history/PHASE22_MANUAL_PRODUCT_ACCEPTANCE_GATE_2026-09-24.md
- Phase 23 selection is blocked until this manual gate has real local evidence and any failure has been classified.

## 2026-09-24 — Phase 22 Closed — Full Product Acceptance

- Phase 22 is CLOSED after Batch 22.4.
- Batch 22.3 real product construction acceptance: 1/1 PASS; PR #221 merge f39a9a015e09b06660995e09cfd6f275dcda78ae.
- Batch 22.4 real verification/failure-recovery acceptance: 1/1 PASS; PR #222 merge cbea06d109f5f7633d2da91eda6b2d882af660ec.
- The supported production path now has real positive and deterministic negative acceptance evidence through the canonical task entry boundary.
- Local developer-machine validation is authoritative; GitHub Actions is not acceptance evidence.
- Closure record: docs/history/PHASE22_CLOSURE_2026-09-24.md.
- Next: fresh repository/code/contract inspection before defining Phase 23.

## 2026-09-24 — Phase 22.2 Production Composition Gap Closure

- Batch 22.2 completed and PR #220 squash-merged to `main` at `29913eab669af99e5b4f3c70784fa292557e802f`.
- Implementation head: `e862f2109ac31d6f07f900f063f947596c55b047`.
- Local focused validation: **5/5 PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- Production `TaskRunner` now composes the admitted project plan into the canonical ProjectExecutionLoop boundary with deterministic executable-operation binding, capability routing, real Action/Workspace/Process/IDE authorities, persistent ProjectExecutionState and verification.
- Batch 22.2 does not claim real developer-machine Flutter/Android Studio acceptance; that is Batch 22.3.
- GitHub Actions is not acceptance evidence; local developer-machine validation is authoritative.
- Next: **Batch 22.3 — Real Product Construction / Execution Acceptance**.

## 2026-09-23 — Phase 21.9 Verification / Recovery / Replan Integration

- Batch 21.9 local validation: **44/44 PASS; compileall PASS; git diff-check PASS**.
- PR #217 squash-merged to `main` at `f376d0108612d03b66f16044d394f964ef287d7a`.
- Validated implementation head before documentation closure: `8c42e4726165bcc55d12ae920c9274164b80b5de`.
- Scope: bounded integration of Verification → Diagnosis → Recovery/Replan into `ProjectExecutionLoop`.
- Retry re-enters the same Task execution boundary under the existing `RecoveryPolicy`.
- Recovery/replan counters persist in `ProjectExecutionState`, including successful terminal completion.
- Recovery-budget exhaustion emits the existing immutable `TaskReplanRequest`; planner replan execution remains outside Batch 21.9.
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_CONTRACT.md`.
- History: `docs/history/PHASE21_BATCH21_9_VERIFICATION_RECOVERY_REPLAN_2026-09-23.md`.
- Next: **Batch 21.10 — Real Product Construction Acceptance**.

## 2026-09-23 — Phase 21.8 Project Execution Loop

- Batch 21.8 local validation: **32/32 PASS; compileall PASS; git diff-check PASS**.
- PR #216 implementation head: `c290e41fa94d80a2cec612b1a221b5cbfb105c40`.
- PR #216 squash-merged to `main` at `21f535d89f799a88761ec561fe8405509c86bfc1`.
- Scope: bounded composition of deterministic scheduling, executable-operation binding, capability routing, injected execution, injected verification and persistent project execution state.
- Boundary: orchestration-only; provider/Action/Workspace/verification behavior remains injected.
- Safety constraint: requires TaskGraph `max_parallelism=1` until ProjectExecutionState supports multiple active tasks.
- Retry, recovery and replan remain Batch 21.9 scope.
- Contract: `docs/backend/PROJECT_EXECUTION_LOOP_CONTRACT.md`.
- History: `docs/history/PHASE21_BATCH21_8_PROJECT_EXECUTION_LOOP_2026-09-23.md`.

## 2026-09-23 — Phase 22.1 Runtime Probe & Acceptance Boundary Audit

- Phase 21 is closed after Batch 21.10 / PR #218 merge.
- Batch 22.1 audit completed without production code changes.- Production `POST /api/v1/task` currently reaches project mission/workspace initialization but does not invoke the canonical ProjectExecutionLoop / Software Factory application submission boundary.
- Persistent ProjectExecutionState, production project verification/recovery and terminal product completion are therefore not yet reachable from the real application entry path.
- The supported Flutter + Android Studio counter workflow also requires create/open/run semantics; the current concrete ProjectLifecycleExecutor implements build/test/analyze/format only.
- Audit: `docs/roadmap/PHASE22_FULL_PRODUCT_ACCEPTANCE.md`.
- History: `docs/history/PHASE22_BATCH22_1_RUNTIME_PROBE_2026-09-23.md`.
- Next: **Batch 22.2 — Production Composition Gap Closure**.

# MYAGENT Project Context — Canonical Entry Point

## Current Project State — Phase 22 Batch 22.1

Phase 21 Batch 21.10 — Real Product Construction Acceptance is **closed and merged to `main`**.

Phase 22 Batch 22.1 — Runtime Probe & Acceptance Boundary Audit is **completed on the current repository state**.

- Issue #218; branch: `phase21-batch21-10-real-product-construction-acceptance`.
- Validated implementation head: `8de72cbc5e7cd1951cb66aaef75f30a0398effa9`.
- Local validation: **45/45 PASS; compileall PASS; git diff-check PASS**.
- Acceptance traverses the canonical Phase 21 execution loop through real `WriteFileAction` / `FileSystemManager` execution, temporary project workspace verification and persisted `COMPLETED + VERIFIED` project state.
- PR #218 merged to `main` at `cb2d20e9ece46d278c697199bd459385db7118c5`.
- History: `docs/history/PHASE21_BATCH21_10_REAL_PRODUCT_CONSTRUCTION_ACCEPTANCE_2026-09-23.md`.

Batch 21.7 — Capability-based Task Routing remains **completed and merged**.

- PR #215: Phase 21.7 — Capability-based Task Routing.
- Merge commit: `ba53f4cd546e7573e78b072530d0d12e437b4a19`.
- Validated implementation head: `3f87045d6d927b034bcd5cc12464065f93df04dc`.
- Validation: **25/25 focused tests PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_TASK_CAPABILITY_ROUTING_CONTRACT.md`.
- History: `docs/history/PHASE21_BATCH21_7_CAPABILITY_TASK_ROUTING_2026-09-23.md`.
- Next: **Batch 21.8 — Project Execution Loop**.

## Canonical Current State — 2026-09-23

Phase 22 — **Full Product Acceptance** is the active implementation phase.

Current milestone: **Phase 22 Batch 22.1 COMPLETED — runtime acceptance boundary audit recorded; no production code changed.**

Phase 21 — **Autonomous Project Execution & Product Construction** is CLOSED after Batch 21.10 / PR #218 merge at `cb2d20e9ece46d278c697199bd459385db7118c5`.

- Batch 21.1 merged to `main` via PR #209 at `09e829ab037f4a1604f6658ddb92fe2638fd69bb`.
- Batch 21.2 squash-merged to `main` at `63bd14cd698a6debe83857adb6b4dd8ee4bbc5ab`.
- Batch 21.3 squash-merged to `main` at `d8002d1afdb712b3a23c89b17c2b79dee6713819`.
- Batch 21.4 squash-merged to `main` at `0ff315eef5cccc0c0a49c9e881ea6c9aa72d5d09`.
- Batch 21.5 squash-merged to `main` at `d1643a4fae80bead26e535dc6df40420993772d6`.
- Batch 21.6 squash-merged to `main` at `8bea74b540737a33791d3c7a039a676bda816c44`.
- Batch 21.7 squash-merged to `main` at `ba53f4cd546e7573e78b072530d0d12e437b4a19`.
- Batch 21.7 validated implementation head: `3f87045d6d927b034bcd5cc12464065f93df04dc`.
- Batch 21.7 local validation: **25/25 PASS; compileall PASS; git diff-check PASS**.
- Contract: `docs/backend/PROJECT_TASK_CAPABILITY_ROUTING_CONTRACT.md`.
- Batch 21.8 squash-merged to `main` at `21f535d89f799a88761ec561fe8405509c86bfc1`.
- Batch 21.9 squash-merged to `main` at `f376d0108612d03b66f16044d394f964ef287d7a`.
- Batch 21.10 validated implementation head: `8de72cbc5e7cd1951cb66aaef75f30a0398effa9`.
- Batch 21.10 local validation: **45/45 PASS; compileall PASS; git diff-check PASS**.
- Batch 21.10 acceptance history: `docs/history/PHASE21_BATCH21_10_REAL_PRODUCT_CONSTRUCTION_ACCEPTANCE_2026-09-23.md`.
- Phase 21 merge closure: PR #218 merged to `main` at `cb2d20e9ece46d278c697199bd459385db7118c5`.
- Phase 21 is now closed; next milestone: **Phase 22 planning / next bounded architectural gap**.
- Roadmap: `docs/roadmap/PHASE22_FULL_PRODUCT_ACCEPTANCE.md`.
- Phase 21 historical roadmap: `docs/roadmap/PHASE21_AUTONOMOUS_PROJECT_EXECUTION.md`.

## Phase 18 — Batch 33: Negative-Path Application E2E Acceptance — Completed

Batch 33 closes the negative-path acceptance gap left after Batch 32's happy-path integrated application E2E.

Acceptance coverage:
- provider execution failure remains terminal `failed` at `PROVIDER_EXECUTION` and produces no artifact/completion;
- blocked routing remains terminal `blocked` at `ROUTING` and does not enter provider/action/lifecycle/artifact/completion;
- recoverable verification enters bounded `RECOVERY` with diagnosis/recovery evidence and produces no artifact/completion.

Production composition was corrected only where negative TaskGraph outcomes were incorrectly forced into Mission/Project completion admission. Mission and Project E2E composition now short-circuit completion admission/finalization when the TaskGraph path is stopped, while completed-path semantics remain intact.

Validation:
- **34/34 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- PR #175 squash-merged at `ae23386291cab65953dfdd7b8d67cb14c491cc70`
- History: `docs/history/PHASE18_BATCH33_NEGATIVE_PATH_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 is formally CLOSED. Batch 33 was the final defined implementation/acceptance batch.**

Closure record: `docs/history/PHASE18_CLOSURE_2026-09-21.md`.

The Phase 18 roadmap terminated at Batch 33. Phase 19 was subsequently established as the bounded product/UI workstream under docs/roadmap/PHASE19_UI_UX.md and Issue #75.

## Phase 18 Closure — Completed

Phase 18 is formally closed after Batch 32 happy-path and Batch 33 negative-path integrated application E2E acceptance. Final closure evidence is recorded in `docs/history/PHASE18_CLOSURE_2026-09-21.md`.

## Phase 18 — Batch 32: Integrated Application E2E Acceptance — Completed

Batch 32 closes the integrated application acceptance gap with a test-only acceptance slice that traverses the canonical Software Factory application submission path from admitted Mission / Project / ProjectPlan / TaskGraph through terminal completion.

Acceptance path:
`Mission / Project / ProjectPlan / TaskGraph → TaskInputBinding → ApplicationSubmission → Preparation / Invocation / UseCase / Caller / EntryPoint → Runtime → Project E2E → Mission E2E → TaskGraph E2E → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion`.

Validation:
- **47/47 tests PASS**.
- `python -m compileall -q agent api core main.py`: **PASS**.
- `git diff --check`: **PASS**.
- PR #173 squash-merged at `0750f4fcb6775212effcb687505495176e612047`.
- Validated implementation head: `11fc1bbb0f360de35281eccf0126cd32c788f54`.
- History: `docs/history/PHASE18_BATCH32_INTEGRATED_APPLICATION_E2E_ACCEPTANCE_2026-09-21.md`.

The acceptance preserves Mission / ProjectPlan / task identity, verifies the ordered terminal stage sequence, and reaches terminal `completed`. External provider transport and deterministic lifecycle execution are test doubles; application/domain composition boundaries are real.

The initial test-only routing field mismatch was corrected from `capabilities` to the repository's canonical `required_capabilities`. No production code changed for the correction.

No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: **Phase 18 remains active; Batch 32 is closed. The next batch must be selected only after fresh repository/code/contract inspection.**

## Phase 18 — Batch 31: Application TaskGraph Input Binding — Completed

Batch 31 closes the application-to-runtime input binding gap by introducing one bounded Software Factory boundary that deterministically binds admitted TaskGraph tasks to canonical application runtime inputs before the existing submission path.

Implemented:
- `SoftwareFactoryApplicationTaskInputBindingBoundary`
- deterministic TaskGraph topological traversal
- exactly-once invocation of the supplied per-task input factory
- Mission / Project / ProjectPlan / Task identity preservation checks
- exact TaskGraph task-id coverage
- `SoftwareFactoryApplicationSubmissionBoundary.submit_project(...)`
- AgentContainer composition-root wiring
- focused binding, submission, and composition-root regression coverage

Canonical application path:
`Mission / Project / ProjectPlan / TaskGraph → SoftwareFactoryApplicationTaskInputBindingBoundary → SoftwareFactoryApplicationSubmissionBoundary.submit_project(...) → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → existing application invocation chain → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 31 + related Phase 18 application regression: **35/35 PASS**
- `python -m compileall -q agent api core main.py`: **PASS; no errors reported**
- `git diff --check`: **PASS; no errors reported**
- GitHub combined status for the implementation head had no registered status checks; local developer validation is the authoritative evidence.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_TASK_INPUT_BINDING_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH31_APPLICATION_TASK_INPUT_BINDING_2026-09-21.md`

Status: **implementation merged via PR #170 at `33b46435accb7861ad2a71b3fb0d8c93c3acbb79`. Documentation closure follows this implementation merge.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. Batch 31 is closed. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 30: Application Submission Boundary — Completed

Batch 30 closes the remaining application-facing consumer gap by exposing the existing Batch 29 preparation-to-invocation composition through one bounded Software Factory submission boundary.

Implemented:
- `SoftwareFactoryApplicationSubmissionBoundary`
- exactly-once delegation to the existing Batch 29 preparation/invocation composition
- preservation of Mission / Project / ProjectPlan and task-input propagation
- exact `SoftwareFactoryApplicationResult` identity preservation
- AgentContainer composition-root wiring
- focused submission and composition-root regression coverage

Canonical application path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationSubmissionBoundary → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Focused Batch 30 + related Phase 18 regression: **30/30 PASS**
- `python -m compileall -q agent api core main.py`: **no errors reported in supplied local validation output**
- `git diff --check`: **no errors reported in supplied local validation output**
- The supplied shell output included a harmless `cd backend` error because validation was already running from `backend`; the test suite then executed successfully.

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_SUBMISSION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH30_APPLICATION_SUBMISSION_2026-09-21.md`

Status: **merged via PR #168 at `c87094daad76a80d1156109848e7bc07d82d5d9b`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.
## Phase 18 — Batch 29: Preparation-to-Invocation Composition Boundary — Completed

Batch 29 adds the bounded composition seam that canonically composes Batch 28 evidence preparation with the existing Batch 27 application invocation adapter.

Implemented:
- `SoftwareFactoryApplicationPreparationInvocationBoundary`
- exactly-once preparation delegation
- fail-closed short-circuit when preparation fails
- canonical `SoftwareFactoryApplicationUseCaseInput` type enforcement
- exact prepared-input identity preservation into the invocation adapter
- exact invocation-result identity preservation
- AgentContainer composition-root wiring
- focused composition-boundary and composition-root regression coverage

Canonical path:
`Mission / Project / ProjectPlan / TaskGraph evidence → SoftwareFactoryApplicationPreparationInvocationBoundary → SoftwareFactoryApplicationPreparationBoundary → SoftwareFactoryApplicationUseCaseInput → SoftwareFactoryApplicationInvocationAdapter → SoftwareFactoryApplicationInvocationBoundary → SoftwareFactoryApplicationUseCase → SoftwareFactoryApplicationCaller → SoftwareFactoryApplicationEntryPoint → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E`.

Validation:
- Batch 29 focused + composition-root + preparation/invocation regression: **27/27 PASS**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**

Contract:
- `docs/backend/SOFTWARE_FACTORY_APPLICATION_PREPARATION_INVOCATION_CONTRACT.md`

History:
- `docs/history/PHASE18_BATCH29_PREPARATION_INVOCATION_2026-09-21.md`

Status: **merged via PR #166 at `9ac77edf53deb01aaf5ef0103f48a232306543cb`.**

The existing `/api/v1/task → TaskRunner → RequestWorker → ExecutionEngine` path remains unchanged. No new planner, raw-task interpreter, provider, Action, scheduler, retry/failover, verification, diagnosis, recovery, artifact, completion, persistence, Workspace, HTTP or Desktop authority was introduced.

Current state: Phase 18 remains active. The next batch must be selected only after fresh repository/code/contract inspection.

## Phase 18 — Batch 28 Current Validated State — 2026-09-21

Phase 18 Batch 28 — Application Input Preparation Boundary — is implemented, locally validated and merged to main.

- PR #163 squash-merged as `ff75d2c1103527b1dfb0bf660d338b46f55ca08d`.
- Focused Batch 28 tests: **7/7 PASS**.
- Phase 18 application preparation/invocation regression: **23/23 PASS**.

## 2026-09-27 — Phase 24 Batch 24.3: Versioning, Ownership & Conflict Control — Closed

- Developer-machine validation: **73/73 PASS**.
- `python -m compileall agent tests`: PASS.
- `git diff --check`: PASS.
- `git diff main...HEAD --check`: PASS.
- Implemented immutable versioned project-state/revision-lineage admission, stale-version and idempotency guards, user-owned artifact metadata/protection, deterministic conflict detection/resolution, and explicit production artifact ownership registration.
- Durable persistence and transactional activation remain Batch 24.4 scope.
- Final validated implementation head: `3b95d222c14f41be42d0b9995b7aa281ec3e9857`.
- History: `docs/history/PHASE24_BATCH24_3_VERSIONING_OWNERSHIP_CONFLICT_2026-09-27.md`.
- Batch 24.3 is closed and will be merged to `main` before Batch 24.4 starts.

## 2026-10-10 — Phase 25.7 follow-up: interaction-scoped WebKit SSE payload

- Follow-up inspection found that every poll serialized both ChatGPT SSE buffers even though only one is relevant for a given interaction. The bridge now returns only semantic SSE for semantic admission and latest-response SSE for planning/execution.
- Commit: `11cc27146b64103e50f9a8878052e5194d9b7a2c`.
- This is a payload-size mitigation, not a verified root-cause fix. Local focused Flutter test and real macOS Desktop E2E must be rerun. Phase 25.7 remains **OPEN / NOT ACCEPTED**; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 SSE completion follow-up

- The ChatGPT WebView bridge now derives stream completion from explicit terminal SSE markers (`[DONE]`, `/message/status = finished_successfully`, `/message/end_turn = true`) as well as Fetch reader completion.
- Four focused regression cases cover nested terminal patches, CRLF framing, false-positive avoidance, and extraction from an open SSE snapshot.
- Implementation/test commits: `cf6549a4736e81b8d838b5a86102a99c5bdf55f7`, `97f45091a7bd4d8121a1a0d0a773a1bb86500291`, `391b28f5a4ed7d0e96567cd0a0c1027cf622bd03`, `88b3ca65377eede7df6410537619ed6ac008dd82`, `499a3a30a3350d8f6290641cbc882bd1e2d44a03`.
- Validation-log update: `9993c2576ef9647340d71eba387efbcd5111ff0a`.
- Local formatting/focused Flutter tests and real macOS Desktop E2E have not yet been run after these changes. Phase 25.7 remains **OPEN / NOT ACCEPTED**; PR #295 remains draft and unmerged; Phase 26 remains blocked.

## 2026-10-10 — Phase 25.7 follow-up: provider SSE ownership boundary inspection

- Repository inspection confirms ChatGPT SSE is observed directly from the WebView's /backend-api/f/conversation Fetch response by desktop/lib/services/webview_bridge_service.dart. FastAPI's project and internal event routes do not generate this provider stream.
- The current WebView clone reader stops at 64 chunks or 256 KiB; only a 64 KiB tail is returned over the Dart bridge. The supplied log's missing terminal marker and 65,536-character capture are consistent with an incomplete Flutter/WebView observation, but do not conclusively prove the provider never emitted a terminal event.
- No FastAPI code change is warranted from current evidence. The next local Desktop trace should establish whether the WebView reader bound is reached before terminal SSE. Real E2E, workspace file read-back, and local regression validation remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED and Phase 26 remains blocked.

Latest Phase 25.7 diagnostic update (2026-10-10): local evidence still shows repeated WebKit JavaScript-evaluation errors and `records=0`. Commit `7212e0a6b065ec26f55d2fca49ab8d4392a2df31` bounds recursive iframe instrumentation. This has not been locally validated; real Desktop E2E and workspace file read-back remain required. Phase 25.7 is OPEN / NOT ACCEPTED and Phase 26 remains blocked.

### Phase 25.7 status update — 2026-10-11
- The user reported `flutter test` passing all 265 tests before the latest source edit.
- Commit `bedd76d2bc8cd0e35b59ca7c588686658562b1a4` restores bounded Network Probe installer-size logging with a variable declared outside the catch scope. This is a diagnostic change, not a confirmed fix, and local validation after the edit is pending.
- Acceptance remains OPEN / NOT ACCEPTED: the real Desktop path has not yet been shown creating and reading back `README.md` = `Batch 25.7 acceptance artifact.` and `acceptance.txt` = `PROJECT_E2E_OK`. PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 third reported macOS run

- New user-provided trace repeats the same unresolved installer boundary: `script_chars=22953` evaluation fails with `FWFEvaluateJavaScriptError`, while inert 4–32 KiB comment scripts, bridge smoke, and WebKit preflight pass.
- Diagnostics: `iframeCount=1`, installer entry/probe absent, zero network records, semantic-admission observer timeout, empty non-JSON bridge response. HTTP 200 on `/send` is not task-success evidence.
- The task prompt again has `PROJECT_EE_OK`, but acceptance requires exactly `PROJECT_E2E_OK`. Desktop-driven artifact creation plus exact-content read-back remains unproven.
- No code change or root-cause claim from this trace. Next diagnostic: capture the exact generated installer and complete native NSError details on the same live WebView, then isolate only if reproduced. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 — exact installer capture added (NOT ACCEPTED)
- Commit `f4e6f20548e85959201cb3700fc27ecf94eeb603` adds debug-only logging of the exact runtime-generated installer in indexed JSON-string chunks after evaluation failure, plus bounded structured Flutter `PlatformException` fields. This is intended to expose the actual input and native channel error for the next macOS reproduction; it does not prove a root cause.
- No local formatting, tests, analysis, build, or macOS runtime was available for this remote edit. The developer must run local validation and provide the native-error line and complete ordered source chunks before further code changes.
- Phase 25.7 remains OPEN / NOT ACCEPTED; exact Workspace artifact creation/read-back remains outstanding, PR #295 remains draft/unmerged, and Phase 26 remains blocked.

### Diagnostic follow-up
- Commit `680199a81c400f85d899dfa41ce218c20b9b1aa6` makes structured native error logging resilient to non-JSON platform detail objects. This remains an unvalidated diagnostic-only edit; Phase 25.7 acceptance status is unchanged.

### Compile-fix follow-up — installer source capture scope
- Developer macOS build reported `Undefined name 'installerScript'` in the catch block that emits diagnostic chunks. The variable had been declared inside the `try`, so it was out of scope in `catch`.
- Commit `ac87ff271e701869c76b67355c6500aaf2913b3d` declares the string before `try` and assigns the generated installer inside `try`, making the same value available to the failure logger. This fixes the reported scope error by source inspection only; formatting, analysis, tests, and a macOS build are still pending.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Workspace exact-content creation/read-back is still outstanding and Phase 26 remains blocked.

## 2026-10-11 — Phase 25.7 newline-escape defect identified (runtime confirmation pending)

- The latest macOS log fails at `FWFEvaluateJavaScriptError` before the installer-entry marker. Reviewing the exact installer template exposed three newline escapes inside a non-raw Dart triple-quoted string that were not doubled for Dart; Dart would turn them into physical line feeds inside JavaScript single-quoted literals, explaining the pre-entry syntax failure.
- Commit `ebc240d184ef99de929c6497697e0a2c7f048b51` corrects the two appended separators and the line-boundary lookup. This diagnosis is source-based and needs a new macOS run to confirm.
- Acceptance still requires desktop-driven creation in `Batch25Acceptance` and read-back verifying `README.md` exactly `Batch 25.7 acceptance artifact.` and `acceptance.txt` exactly `PROJECT_E2E_OK`. The prompt's `PROJECT_EE_OK` is incorrect. Phase 25.7 remains OPEN / NOT ACCEPTED; PR #295 remains draft/unmerged; Phase 26 remains blocked.

## 2026-10-15 — Current integration status on main

- PR #295 has been merged into `main` at `e0e741a635fe43942ef0eb925faf5a5aa2f1c339`; PR #296 at `3c915718e174e09205acd63853b836990883928e`; and PR #297 at `363da9171f109351c539104220d60f2c26972913`.
- These merges transfer implementation to `main` for continued work; they do **not** mean the code is accepted or validated.
- Phase 25.7 remains **OPEN / NOT ACCEPTED**. Real developer-machine Desktop E2E, exact Workspace artifact creation/read-back, local tests/format/analyze, and verification of UI freshness remain outstanding unless separately evidenced.
- PR #298 (existing-workspace task admission), #299 (Workspace UI refresh), #300 (semantic verification admission), #304 (Phase 28 acceptance definition), and #305 (provider routing/Markdown artifact generation) are not yet integrated into `main`. Current PR conflict/mergeability status must be rechecked before continuing. PR #301 and #302 are alternative SSE-capture approaches on the same file and must not be merged blindly together.
- Continue all new work directly on `main`; do not create new branches. Record each code-transfer checkpoint in `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`, keeping implementation transfer separate from validation/acceptance.

## 2026-10-15 — PR #299 Workspace refresh slice transferred to main (validation deferred)

- Transferred the independent Desktop refresh behavior and widget test directly to `main`, avoiding PR #299's diverged ancestry. Commits: `0d1e0abfe55ac1db651280b6135b675d0770fe88`, `2b335932a080b3c7e729c3290f76885d96208ad1`, `19bcfbef4977793658170154ee25e260160b885a`.
- No tests were run, by current user direction. PR #299 is not considered fully integrated; the main execution path and remaining branch differences still need reconciliation. Branch transfer is not acceptance.

## 2026-10-15 — PR #298 provider-planning correction slice transferred to main (validation deferred)

- Added one bounded correction attempt for malformed Provider Project Planning response shape, retaining strict normalization and content-safe lifecycle logs; added focused regression cases. Commits: `0961ada8955a8c4094c36cc3c0dfc4c8633ad7c3`, `e3eeb56d1905f17e147937d29617337e8ad67dbb`.
- Tests intentionally not run. This is an isolated transfer, not a merge of PR #298. Existing-workspace task admission/routing remains the next dependency slice; branch transfer is not acceptance.

## 2026-10-15 — PR #298 existing-workspace task routing slice transferred to main (validation deferred)

- Added canonical `execution_intent` adaptation for supported local NLU operations and bounded routing for existing-workspace artifact tasks; TaskRunner now prefers this canonical intent when submitting the request. Focused integration regression cases were added.
- Commits: `bb9c18abcfada900a0a23afe9879cb04b06e3e4f`, `abbd9d8dcc0d8fc53aaffcafb60f7fd30f0b3a48`, `d883855b7cfd298178700c5d1982c510a3e308ca`. Tests intentionally not run. PR #298 remains partially transferred, not merged/accepted.

## 2026-10-15 — PR #298 canonical execution path slice transferred to main (validation deferred)

- `ExecutionEngine` now routes a pre-admitted canonical `StructuredIntent` through the local `ActionMapper` and existing `_execute_actions` boundary before attempting new NLU/provider planning. Explanation-only provider results remain non-executable for non-coding capabilities, while coding capability keeps its artifact path.
- `IntentConverter` now preserves explicitly supplied canonical file paths and content (including empty content) instead of overwriting them with raw-text heuristics. Project artifact verification path matching now normalizes separators and avoids duplicating the project directory prefix. Added a focused test for routing a pre-admitted intent through the local action boundary.
- Commits: `1ebe6b9df1ae83af731775d4f2ca1f8bd9504009`, `3071b2daf5bb5e85bd453ea3c318fb0c103ded17`, `79df10c6dae633125f65ae4d8a5c5222b62540dd`, `29f7fc2e2437e195714cf3a6a856b98741736a84`.
- Tests intentionally not run per user direction. This remains an isolated transfer from open PR #298; no acceptance is implied.

## 2026-10-15 — PR #298 multi-file semantic parameter regression coverage transferred (validation deferred)

- Added a focused regression test proving explicit paths/content for two file operations survive `IntentConverter` and `ActionMapper` unchanged when the user request contains a version-like token (`25.7`). This protects the canonical-parameter precedence fix transferred in the prior slice.
- Commit: `4a9d7b9344c22878a2441c2f14fd7571bedd274e`.
- Tests intentionally not run per user direction. PR #298 remains open and only partially transferred; Desktop SSE/capture changes are deferred until comparison with overlapping PRs #301/#302 to avoid merging competing approaches.

## 2026-10-15 — PR #298 fixture correction and SSE comparison

- `backend/tests/test_project_execution_application.py` now registers `CreateFileAction(FileSystemManager(execution_workspace))` in the test registry, matching the production action boundary. Commit: `b4ba8dc85fc65d3add6a15a8041f448178fc3d0c`.
- Compared PR #301 (small 128→256 KiB capture limit adjustment) and PR #302 (adaptive capture budget, terminal-marker detection, and DOM/body-delta fallback). Main does not yet include the PR #298 bridge foundation, so neither patch is a safe standalone transfer. Defer SSE changes until the dependency slice is ported and reviewed; tests not run, Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-15 — PR #298 bounded ChatGPT SSE bridge foundation transferred

- Ported the Desktop WebView bridge foundation from PR #298 directly to `main`: bounded 1 MiB ChatGPT conversation-stream capture, generation-scoped capture to avoid mixing requests, bounded chunked WebKit-to-Dart transfer, explicit incomplete-transfer rejection, terminal-stream checks, and strict planning-envelope extraction before normal backend validation. The bridge remains a transport boundary; this does not accept provider output or bypass backend validation.
- Removed the branch's raw semantic-candidate diagnostic before transfer; logs retain bounded metadata rather than printing provider response content.
- Commit: `88ce5f8ad12a909cfecc739de3bb88e8fec1ea65`.
- Tests/analyzer/formatting and real Desktop E2E were not run per user direction. This is an unvalidated code transfer only; Phase 25.7 remains OPEN / NOT ACCEPTED and Phase 26 remains blocked.

## 2026-10-15 — WebView SSE regression tests transferred (validation deferred)

- Ported the PR #298 bridge test coverage matching the newly transferred implementation: bounded capture/chunk-transfer diagnostics without leaking provider content; planning SSE reconstruction and terminal detection; strict versioned planning-envelope extraction, malformed/ambiguous candidate rejection, and forwarding of complete invalid planning candidates to backend correction only when the stream is complete.
- Commits: semantic extraction tests `00a9a7be58a434cf37c4edc1dca25e6c380c1c18`; WebView bridge service tests `74bfbd4d40e59d04041170609908404e2f00eeab`.
- Tests, formatter, analyzer, and real Desktop E2E were not run per user direction. These are transferred regression assertions, not evidence that they pass. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-15 — Fresh Semantic DOM/body-delta fallback isolated from PR #302 (validation deferred)

- Ported a narrow part of PR #302's semantic fallback to `main`: when a complete ChatGPT SSE stream has no extractable semantic payload, the observer now checks the current assistant DOM response and body delta rather than immediately failing. A candidate is considered only if it passes the existing semantic JSON/template checks, a new assistant message is observed, and the candidate differs from the submitted prompt and any non-empty baseline response. DOM is preferred over body delta. No adaptive 4 MiB capture-budget change or broad PR #302 merge was taken.
- Commits: bridge implementation `b76bcbadc16e0abd47cdc7c578934a260b8f5d65`; focused regression tests `efa9a76a4440858f225dbf1ab114fa940173175a`.
- Tests, formatter, analyzer, and real Desktop E2E were not run per user direction. This is not evidence of passing tests or Phase 25.7 acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-15 — Explicit ChatGPT SSE terminal marker handling (validation deferred)

- Ported a narrow, request-safe part of PR #302's stream-terminal handling to `main`: while capturing the cloned ChatGPT conversation stream, an explicit SSE `data: [DONE]` marker now marks the capture complete and requests reader cancellation, even if the cloned reader otherwise stays open. State publication remains generation-scoped; the existing byte cap remains in force. Did not port status/end-turn patch heuristics because this capture hook does not currently establish request-scoped proof that such events belong to the current assistant response.
- Commit: `5e44cb51dcc0afcfc499bdd805f133c358fa6202`.
- Tests, formatter, analyzer, and real Desktop E2E were not run per user direction. This does not establish test success or Phase 25.7 acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-16 — PR #298 residual-slice reconciliation (no duplicate code)

- Compared source head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` with current `main` for `application_intent_integration.py` and `execution_engine.py`. The canonical intent adaptation, existing-workspace routing, and guarded local ActionProtocol path are already present on `main`; no duplicate code transfer was needed.
- Updated the migration register and changelog. PR #298 remains open/Draft and the flow remains unaccepted. No tests, formatter, analyzer, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #300 residual-slice reconciliation (no duplicate code)

- Rechecked open Draft PR #300 at source head `18da74cae6436f1a354657f6683b8abc7e91a390`. The remaining semantic resolver diagnostics, provider failure metadata, verification-operation vocabulary, regression test, and bounded WebView native-error logging are already present on `main`; no additional code change was warranted.
- PR #300 remains open/Draft/unmerged. This comparison does not establish validation. No tests, formatter, analyzer, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #305 artifact-capability cluster safely deferred

- Reconciled PR #305 at source head `0a24773588e9f27931ad4626ae06b675a9392592` against main. Previously ported routing aliases, Markdown/plain-text extraction, defensive routing/provider diagnostics and bounded provider-planning correction are already present; no duplicate changes were copied.
- The remaining Batch 25.8 artifact-capability registry is coupled to output contract fields, production execution, secure Workspace read-back, ArtifactManager registration/rollback and tests. Because the registry module is not on main, this cluster was deferred rather than partially transferred. Binary production remains fail-closed pending canonical binary read-back.
- No tests, formatter, analyzer, build, or Desktop E2E were run. PR #305 remains open/Draft/unmerged. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #299 and #301 residual reconciliation (no stale overwrite)

- Compared PR #299 source head 1d378bb4c699c5d94c5be7c15fd3705731ff8816 against current main. Workspace refresh-token handling and desktop/test/screens/workspace_explorer_refresh_test.dart already exist on main; the test file is byte-identical. The current WorkspaceExplorer is substantially evolved beyond the source branch, so the older file was not copied over it.
- Compared PR #301 source head d143a5f8dcb175b663663cf112fdc4e38510d9da. Its 256 KiB SSE capture cap is stale: current main keeps a 1 MiB bounded capture cap, 12 KiB transfer chunks, and a separate 64 KiB network/WebKit payload limit. The PR's diagnostic changes target an older bridge shape; no partial transplant was justified without reconciling current request-generation isolation, completeness checks, and diagnostic flow.
- PR #299 and PR #301 remain OPEN / Draft / NOT MERGED. No tests, formatter, analyzer, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #305 Markdown extraction review checkpoint

- Main already has the PR's Markdown/plain-text generation checks and adds a literal-content-request guard plus preservation of fenced examples in document artifacts. The PR source globally strips fences, so no code was ported.
- Selected scheduler/execution/semantic files are identical between main and source. No tests or validation commands were run. PR #305 remains open/draft/unmerged; Phase 25.7 OPEN / NOT ACCEPTED, Phase 26 BLOCKED, Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #305 provider capability-reader review checkpoint

- Did not port the source's missing/malformed capability-reader fallback in semantic NLU: it can mask a provider contract failure and still select the provider. Capability alias matching is already on main.
- No tests or validation commands were run. PR #305 remains open/Draft/unmerged; Phase 25.7 OPEN / NOT ACCEPTED, Phase 26 BLOCKED, Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298/#299 live residual review checkpoint

- Re-read the project rules, canonical root context, migration register, and live PR metadata from `main`. PR #298 remains OPEN / Draft / NOT MERGED at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; PR #299 remains OPEN / Draft / NOT MERGED at `1d378bb4c699c5d94c5be7c15fd3705731ff8816`.
- PR #299's Workspace refresh-token flow and widget regression test are already present on main. Its older WorkspaceExplorer file was not copied over the evolved implementation.
- PR #298's remaining changes cross semantic admission, explicit-provider fallback, provider planning, canonical Action execution, secure Workspace path boundaries, and verification evidence. Exception-text logging is not established as privacy-safe. No isolated code hunk was justified and no code was transferred.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #304/#305 final residual review

- Rechecked the live open Draft PR inventory: #298, #299, #300, #301, #302, #304 and #305; none was merged at the checked heads.
- PR #304's Phase 28 contract, definition, roadmap registration and NOT RUN validation entry are already on main; no duplicate documentation was copied. Phase 28 remains RESERVED / NOT ACTIVE.
- PR #305's remaining artifact-capability cluster spans registry, output format contract, production executor, secure Workspace read-back/hash checks, artifact metadata/rollback and regression tests. No isolated complete safe slice was established. Main's Markdown/text artifact handling preserves fenced examples; the source's global fence removal remains unsuitable.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See docs/history/BRANCH_MIGRATION_REGISTER.md.

## 2026-10-16 — PR #302 terminal-status and SSE boundary recheck

- Re-read canonical project rules/context and migration register from main and reviewed the live PR #302 patch at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`; PR remains OPEN / Draft / NOT MERGED.
- Main already recognizes `intelligence_proposed`, `clarify`, and `rejected` terminal request states. Main's WebView bridge already uses a bounded 1 MiB capture limit and explicit SSE `[DONE]` detection. No duplicate changes were copied.
- Adaptive capture/terminal heuristics and cancellation-reason rename were deferred because request-generation correlation, cancellation, late-result handling and consumer compatibility remain coupled. No additional code hunk was transferred.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298 scheduler and provider-planning residual audit

- Re-read canonical project rules/context and migration register from main and refreshed live PR #298 metadata/patch. PR #298 remains OPEN / Draft / NOT MERGED at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; GitHub currently reports it non-mergeable.
- `backend/agent/domain/task_scheduler.py` and `backend/tests/test_task_scheduler.py` are byte-identical between main and the PR source head; scheduler resume/checkpoint behavior is already present on main.
- Did not port the remaining provider-planning correction, broad explicit-provider fallback, admitted-intent execution or semantic path/content changes. The correction forwards raw exception text (bounded to 240 characters) to the provider, and the fallback logs exception text; neither is proven free of sensitive/user content. The other changes cross semantic admission, Action validation, Workspace boundaries and verification.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #300/#301 semantic diagnostics and capture-cap audit

- Re-read canonical project rules/context and migration register from main, then refreshed live PR #300/#301 metadata and patches. Both remain OPEN / Draft / NOT MERGED.
- `backend/agent/semantic/nlu.py` is byte-identical on main and PR #300; the semantic admission/verification operation names and the regression-test path already exist on main.
- Did not port PR #300's native `PlatformException` details logging because code/message/details are not proven free of sensitive or page-derived content. Did not port PR #301's 256 KiB capture cap because main already has a 1 MiB cap and explicit `[DONE]` detection.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302/#305 bounded residual review

- Re-read project rules/context/register from `main` and refreshed live PR #302/#305 metadata and patches. Both remain OPEN / Draft / NOT MERGED; GitHub reports #305 non-mergeable at its checked head.
- PR #302's residual changes remain coupled across deferred task lifecycle/cancellation, semantic admission, Workspace verification evidence, terminal-state guards and WebView lifecycle. No additional isolated safe hunk was justified; previously ported defensive behavior must not be overwritten.
- PR #305's artifact-capability work remains a cross-file implementation spanning registry, output contract, production executor, canonical Workspace read-back/hash verification, artifact registration/rollback and regression coverage. No partial transfer was made; binary production remains fail-closed and fenced Markdown literals remain protected.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #299/#304 refresh-path and Phase 28 audit

- Re-read canonical rules/context/register from main and refreshed live PR #299/#304 metadata and patches. Both remain OPEN / Draft / NOT MERGED; GitHub reports both non-mergeable at the checked heads.
- PR #299's `desktop/test/screens/workspace_explorer_refresh_test.dart` is byte-identical on main and source (SHA `e5fb59b1bf287d4feae159de86e8c0df4d91643f`). Main already has the refresh-token path and additional WorkspaceExplorer load-generation/race protections; no older source file was copied over it.
- PR #304's Phase 28 contract and definition are already byte-identical on main. No duplicate docs were copied; Phase 28 remains RESERVED / NOT ACTIVE.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #298/#300 execution and semantic-boundary audit

- Re-read canonical rules/context/register from main and refreshed live PR #298/#300 metadata and patches. Both remain OPEN / Draft / NOT MERGED; GitHub reports both non-mergeable at their checked heads.
- PR #298 scheduler and scheduler test are byte-identical on main (`bf933a8212c7560bf87468b9df8cdc2d3714f7f3`, `fa03845916e43942e222f8821189afc8d63d00dd`); ActionExecutor's defensive validation log is also identical on main (`6eb9dec55382d7b7d94b8e49eec73695d43dec90`). Main's provider-planning correction only passes bounded exception-type metadata, not raw exception text. Remaining semantic execution/path/action changes are coupled to admission, Action validation, Workspace boundaries and verification, so no partial code port was made.
- PR #300's semantic verification operation guidance is already on main. Native WebKit `PlatformException` details were not ported because code/message/details are not proven free of sensitive/page-derived data; this is not a demonstrated process-termination fix.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 WebKit process-recovery follow-up

- Compared live PR #302 with `main`: main has no `webContentProcessTerminated` recovery handler. PR #302's proposed recovery spans `ai_webview.dart`, `ai_webview_manager.dart`, and `provider_runtime.dart`, using controller identity plus lifecycle generation to avoid invalidating a replacement controller.
- Follow-up static tracing resolves the earlier initial-load concern: `buildView()` synchronously marks the provider created before returning the view and does not notify listeners on ordinary initial loading. The remaining gap is missing full ProviderRuntime/widget lifecycle and real WebKit recovery evidence; local Flutter validation remains pending, so no code port was accepted.
- Deferred backend cancellation and SSE/semantic fallback remain coupled changes. No PR merge/closure, branch creation/deletion, or destructive Git operation was performed.
- Migration register updated and read back: `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `d0c39940b7deeaaaf16deeff2a44561713c29fdb`, blob SHA `7dd7d82adc47c60c7e5c849425adae4db42343d7`.
- No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #301 safe SSE diagnostic subset port

- Compared PR #301 with main. Kept main's 1 MiB SSE capture limit; did not port the PR's 256 KiB cap. Ported the bounded diagnostics correction only: semantic-admission diagnostics use `semantic_sse` plus `semantic_sse_complete`, and the summary now reports `at_capture_limit`.
- Commits on main: implementation `5a2986e6c37dad4b5d59c25df2bb3b5c4e97074b`; regression assertion `193c10fb5978ad19534c60554e53445eb1b5628a`; migration-register entry `a1bc6e80a3e8965ec0d9d0288b9f8ba365a9eef7`.
- Files were read back from main and the expected markers/blobs were confirmed. Static review only: the new assertion and all other tests remain NOT RUN; no formatter, analyzer, build, CI, or Desktop E2E was run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE. See `docs/history/BRANCH_MIGRATION_REGISTER.md`.

## 2026-10-16 — PR #302 cancellation response contract mismatch

Static review found that PR #302 renames the inactive-request response reason for `POST /cancel` from `request_not_active` to `cancellation_not_registered`, while the current Desktop WebView Bridge contract still specifies `request_not_active`. The one-line change was not ported because changing the wire-level reason without reconciling the contract and consumers would be inconsistent. No code was changed for this finding. Static inspection only; no tests, formatter, analyzer, build, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — Live branch migration reconciliation

- Current audit baseline before documentation updates: `b7cb344ae728605ca6436a41cbf4a24096af394a`. Fresh GitHub comparisons: #298 207 ahead / 490 behind, #302 593 / 490 (stacked on a non-main base), #305 369 / 490. These counts measure history divergence, not capability completion.
- #298/#302/#305 remain OPEN, Partially migrated / Unresolved. Candidate tests inspected depend on runtime contract or request-lifecycle changes not independently present on main; no additional safe slice was transferred and no whole branch was merged.
- #306 is merged into #305's branch, not proven merged into main. #307/#308/#309/#310 are merged to main for bounded slices only. #299/#300/#301/#304 are closed/unmerged per live metadata; #301's merge SHA metadata is inconsistent with `merged=false` and needs ancestry/content proof before classification.
- Migration Register refreshed and committed: `81dc236a662ecbf538865f34af434ee4596af9aa`. Changelog refreshed in commit `7b3e830d682258de68a47bc618604bf53f7fc840`.
- No runtime code changed, no open PR closed, and no branch ref deleted. Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, and Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — Final branch migration disposition

- The canonical feature-level status is in `docs/history/BRANCH_MIGRATION_REGISTER.md`; latest reconciliation commit: `6b459b2f20a67cb4f1143b28d4a42b11af4bd43e`. Changelog follow-up: `4174961e1bfa368e8db6e3d1484dcf13e1adf2eb`.
- Keep PRs #298, #302 and #305 open: the remaining feature scopes are coupled and not proven fully transferred/superseded. Do not merge divergent branch histories wholesale.
- PR-specific #306 behavior is confirmed present on main by source-content inspection (canonical Action envelope validation, DOM fallback guard, and equivalent regression test); this does not imply its merge commit is an ancestor of main. #299 and #304 are superseded at their scoped feature/documentation level. #301's diagnostic slice is present but its 256 KiB limit was not adopted. See the register for the exact per-PR evidence and limitations.
- No runtime code changed in this reconciliation; no branch ref deletion is claimed. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — Follow-up source/blob audit

- Latest Migration Register follow-up: `docs/history/BRANCH_MIGRATION_REGISTER.md`, commit `95f3f38a667e827a627de3b3d344a18dd273c2f2`; changelog follow-up commit `086473e700f09f346d2049082e7282c3bae2957f`.
- #298 scheduler code/tests and semantic intent converter are byte-identical between the live PR head and main; bounded planning correction and execution-intent handoff are also already represented on main. Main retains a safer exception-type-only correction feedback policy. Remaining execution/application changes are divergent and not safe to replace.
- #302's DOM canonical-response guard is on main; remaining SSE/request-lifecycle/bridge changes are coupled. #305's capability alias mapping is already on main, but its format-aware executor/read-back/registration changes are not equivalent and complete transaction safety remains unproven.
- Keep #298, #302 and #305 open. No new runtime code was transferred because the independent safe slices are already present and remaining changes are not proven safe as isolated patches. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration status update — 2026-10-16 (artifact publication source review; NOT VALIDATED)

Re-read the canonical Provider, Request Lifecycle, Action Protocol and ADR contracts, then compared the open PR heads and execution-response branches with current main. No safe missing runtime/test slice was established: the branch capability-registry module is identical to main, and branch task-output/artifact-boundary code is older or duplicates current centralized checks without solving transactional publication. No broad transplant was made.

Current main already performs registered-text format validation and exact Workspace read-back (content, byte size, SHA-256, format) in production and generic Task-output paths; `ArtifactManager.register` centralizes registered-format validation. These are source-level findings only, not runtime acceptance. Remaining P0 gaps are expected-prior-state/ownership-aware Workspace publication and automatic ArtifactManager registration after exact read-back in production and generic paths. Never blindly roll back concurrent user edits.

Live PR disposition remains #298 OPEN / PARTIALLY MIGRATED / NOT ACCEPTED; #302 OPEN / PARTIALLY MIGRATED / NOT ACCEPTED (retain ADR-048's fixed 1 MiB capture cap); #305 OPEN / PARTIALLY MIGRATED / NOT ACCEPTED. No PR qualifies for closure; remote branch deletion is unavailable. The Migration Register contains the branch-by-branch evidence and updated implementation-first queue.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — Consolidated disposition of remaining capabilities in open PRs #298, #302 and #305

- Live source comparison found no safe isolated runtime/test slice to transfer from the three current heads in this pass; do not wholesale merge any diverged branch.
- #298: scheduler checkpoint/resume code is byte-identical to main; do not transfer raw `str(first_error)` correction feedback because it can disclose untrusted provider/user content. Keep the remaining admission → provider → canonical Action → exact Workspace read-back chain open for real Desktop acceptance.
- #302: reject adaptive 1–8 MiB SSE capture because ADR-048 fixes the cap at 1 MiB. Verification-operation adaptation and Workspace UI visibility evidence remain coupled to freshness/correlation, operation outcomes, lifecycle terminal state and cancellation; require real Desktop evidence.
- #305: `artifact_capability.py` is byte-identical to main; its TaskOutputContractExecutor snapshot is weaker than main's WorkspaceManager identity/constructor guards. The branch-only SoftwareFactory read-back checks do not make mutation/read-back/registration transactional.
- P0: implement expected-prior-state/ownership-safe Workspace publication and reconciliation; then wire verified Artifact registration through the existing ArtifactManager only after exact secure read-back, preserving request/project/task/operation identity.
- All three PRs remain OPEN / DRAFT / PARTIALLY MIGRATED / NOT ACCEPTED. No closure or remote branch deletion is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.
Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).

## Migration continuation — 2026-10-16 (source verified; NOT VALIDATED)

A bounded lifecycle-safety improvement from open PR #302 is now on `main` at commit `3e03d00fa84a1c5879176c30c707703b40e5c5ae`: initial Provider response snapshot acquisition is inside the Desktop Bridge request `try/finally`, ensuring the existing request cleanup runs if snapshot acquisition throws. The fetched `desktop/lib/services/webview_bridge_service.dart` blob is `ca31565320335a5743a8ffd2c8e1e61269da2a1f`; the fixed 1 MiB SSE cap remains. Migration Register source verification was finalized in commit `3b138d88d7c0791124154dacec6c19b453203f0b`.

Open PRs #298, #302 and #305 remain PARTIAL / NOT ACCEPTED; no branch is eligible for closure. First implementation priorities remain ownership/expected-prior-state-safe Workspace publication and verified ArtifactManager registration only after exact secure read-back. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration continuation — 2026-10-16 (closure-gate refresh; NOT VALIDATED)

Re-read main's TaskOutputContractExecutor and PR #305's branch snapshot. The branch snapshot does not preserve main's ActionExecutor/WorkspaceManager identity guards and does not close the ownership-safe publication or post-read-back ArtifactManager registration gaps. No additional runtime slice was transferred. The Migration Register records the source blob SHAs and explicit closure decisions for #298/#302/#305.

All three PRs remain OPEN / PARTIALLY MIGRATED / NOT ACCEPTED. No branch qualifies for closure while unresolved capabilities remain; no remote branch deletion was performed or claimed. First implementation work remains ownership/expected-prior-state-safe Workspace publication, then ArtifactManager registration only after exact secure read-back, followed by the outstanding Desktop acceptance and request lifecycle evidence. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration continuation — 2026-10-16 (standalone branch audit; NOT VALIDATED)

Compared four standalone migration branches with current main. The scoped files in `migration/existing-workspace-real-action-readback-test-2026-10-16`, `migration/phase25-7-visibility-verifier-regressions-2026-10-16`, and `migration/phase25-7-webkit-process-recovery-2026-10-16` are already byte-identical to main. `migration/provider-planning-repair-regression-tests-2026-10-16` contains an older test-file snapshot than main and was not copied over it. The Migration Register records exact blob SHAs and dispositions.

These four refs do not have open PRs in the current search results and are classified ALREADY IN MAIN / SUPERSEDED or SUPERSEDED BY MAIN / NO TRANSFER. They are eligible for remote deletion after maintainer confirmation, but the connected GitHub actions in this session do not expose branch-ref deletion, so no deletion is claimed. Open PRs #298, #302 and #305 remain PARTIAL / NOT ACCEPTED. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration continuation — 2026-10-16 (execution-response/SSE branch audit; NOT VALIDATED)

A source-only audit classified fix/execution-response-success-contract, fix/provider-bridge-preserve-provider-failure-reason, and fix/phase25-7-semantic-sse-capture-main as SUPERSEDED BY MAIN / ALREADY IN MAIN with no transfer needed. Their branch refs remain present because remote branch deletion is not exposed by the connected GitHub operations. fix/phase25-7-semantic-sse-capture-limit and the two broad execution-response branches remain preserved as NEEDS EVIDENCE because their cross-layer capability inventory is incomplete. See docs/history/BRANCH_MIGRATION_REGISTER.md.

No runtime code changed. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration continuation — 2026-10-16 (artifact-production definition transfer; NOT VALIDATED)

Transferred the normative Phase 25 Batch 25.8 general artifact-production definition from `fix/execution-response-contract-2026-10-15` into `docs/history/PHASE25_BATCH25_8_GENERAL_ARTIFACT_PRODUCTION_CAPABILITY_DEFINITION_2026-10-15.md`. Only the target contract, architecture, non-goals, and acceptance criteria were transferred; branch implementation-progress claims were excluded. This is a design-specification transfer, not evidence that the capability is complete.

The next main implementation priorities remain: (1) ownership- and expected-prior-state-safe Workspace publication/reconciliation, (2) automatic ArtifactManager registration only after exact secure read-back, preserving request/operation identity and failure semantics, and (3) keep binary artifact production fail-closed until a byte-oriented canonical Action and verification path exists. Active-provider cancellation in PR #302 remains unproven; the 1 MiB SSE cap and ADR-048 bounded fallback are preserved. PRs #298, #302 and #305 remain open because their unique capabilities are unresolved. Remote branch deletion is unavailable through the connected GitHub operations; no refs were deleted. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration continuation — 2026-10-16 (literal-content routing hunk; NOT VALIDATED)

A narrow literal-content extraction improvement from `fix/mpa05-literal-file-content-routing` was transferred into the current `IntentConverter` and `ActionMapper`: English requests phrased as `containing exactly the text ...` or `with the text ...` now have a dedicated extraction pattern. Two focused regression test files were added. Main's newer decomposer and execution-engine implementations were preserved; older branch snapshots were not copied. The existing Persian file-content test was already in main. This is a parsing-only improvement, marked `TRANSFERRED — INCOMPLETE`; tests and canonical Workspace execution were not validated.

The request-identity branch's scoped contract/tests were already present in main. The command-recovery branch was an older snapshot than main. Provider runtime lifecycle branches remain `NEEDS EVIDENCE`. See `docs/history/BRANCH_MIGRATION_REGISTER.md` for branch-by-branch disposition. PRs #298, #302, and #305 remain open and unresolved. Remote branch deletion is unavailable through the connected GitHub operations. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration follow-up — 2026-10-16 (literal-content and Desktop provider-runtime branches; SOURCE-ONLY)

Current main was compared against the remaining literal-content/Persian-content, command-recovery, provider-identity and Desktop provider-runtime branches. Main already contains the inspected literal-content behavior and regression coverage, while the provider-runtime branches are older than the current lifecycle-generation, disposal and controller-reconciliation implementation. No further independent safe code hunk was accepted; broad branch history was not merged.

See [Migration Register](docs/history/BRANCH_MIGRATION_REGISTER.md) for scoped disposition and limitations. Branch refs were not deleted because the available GitHub connector has no remote branch-ref deletion action; no PR was closed in this pass. No tests, formatter, analyzer, linter, build, link checker, CI or Desktop E2E were run.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Migration disposition follow-up — PRs #298 / #302 / #305 (2026-10-16; source-only)

The four-step live review refreshed project rules/context/contracts and PR metadata, compared changed-file scope against main, defined acceptance evidence, and recorded the disposition. PR #298 remains open/draft for existing-workspace Desktop acceptance; PR #302 remains open/draft and stacked on #300 for freshness/correlation and active-provider cancellation evidence; PR #305 remains open/draft for safe Workspace publication and ArtifactManager registration after exact secure read-back. Per-PR action comments were posted (IDs 6230638018, 6230638328, 6230638827). None was closed or merged. The main 1 MiB SSE cap and ADR-048 bounded fallback remain protected. See [Migration Register](docs/history/BRANCH_MIGRATION_REGISTER.md) for the detailed capability matrix and required evidence.

No tests, formatter, analyzer, linter, build, link checker, CI, or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-17 — Owner clarified universal portability target for ADR-049

The product owner requires support for Linux, Windows, and macOS, any filesystem type, and any deployment environment; external Workspace editing must remain permitted. This requirement is recorded in [Issue #311](https://github.com/MiladShzDev/workflow/issues/311#issuecomment-6233527286). It is a target, not evidence that every combination supports atomic expected-SHA-256 replacement. Existing-target replacement remains fail-closed wherever CAS cannot be proven; never replace that guarantee with hash-then-replace, advisory locks, or post-write read-back. New-file no-replace is a separate capability with environment-specific limits. Runtime code unchanged; tests and validation NOT RUN; ADR-049 remains BLOCKED / NOT ACCEPTED.

## 2026-10-17 — Portable conditional-publication adapter feasibility gate

The source review found that a portable adapter could standardize provider selection and explicit unsupported results, but cannot create the missing atomic expected-SHA-256 replacement primitive. Existing FileSystemManager.publish_text intentionally fails closed for existing targets even when the prior digest matches. With external editing permitted, only a concrete provider whose documented operation is atomic against non-cooperating writers may enable replacement for a validated target environment; ordinary hash-then-replace, advisory locks, and read-back are not substitutes. No interface-only runtime refactor was made. Existing-target replacement remains fail-closed; tests and validation NOT RUN; ADR-049 remains BLOCKED / NOT ACCEPTED. See docs/03_ARCHITECTURE_DECISIONS.md.

## 2026-10-17 — Native primitive feasibility check (OFFICIAL API DOCS; BLOCKED)

**Question checked:** is there a concrete standard OS primitive to atomically replace a pathname only if the target's current bytes hash to an expected SHA-256, while arbitrary external writers remain permitted?

**Evidence reviewed:**

- Linux `renameat2(2)`: the documented `RENAME_NOREPLACE` rejects an already-existing destination and requires support from the underlying filesystem; `RENAME_EXCHANGE` swaps two existing pathnames. Neither operation accepts an expected content digest or conditionally replaces based on bytes. [Linux man-pages: rename(2)](https://man7.org/linux/man-pages/man2/renameat2.2.html)
- macOS: Apple's documented volume capability flags describe support for exclusive rename (`RENAME_EXCL`) and swap rename (`RENAME_SWAP`), i.e. destination existence or path swapping, not expected-content comparison. [Apple: volumeSupportsExclusiveRenaming](https://developer.apple.com/documentation/foundation/urlresourcevalues/volumesupportsexclusiverenaming) · [Apple: volumeSupportsSwapRenaming](https://developer.apple.com/documentation/foundation/urlresourcevalues/volumesupportsswaprenaming)
- Windows `ReplaceFileW`: the documented operation replaces one file with another and preserves selected metadata; its documented parameters do not include an expected prior digest or a content-conditioned precondition. [Microsoft Learn: ReplaceFileW](https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-replacefilew)
- Repository dependency inspection: `backend/requirements.txt` does not declare a specialized conditional-replacement provider. The project implements a Linux `renameat2(RENAME_NOREPLACE)` path for no-replace rename, but that is not content CAS; the fallback is not a general cross-process atomic no-replace guarantee.

**Result / scope:** no concrete standard OS primitive or existing project dependency was found that satisfies the required content-CAS contract across Linux, Windows, macOS and arbitrary filesystem/mount/deployment types. This is a bounded API/dependency review, not proof that no specialized storage server or filesystem-specific extension could ever offer conditional updates. No such provider is currently identified or evidenced in this repository.

**Decision:** do not add a nominal adapter or enable replacement without a real provider. Existing-target replacement remains fail-closed. A future provider must identify the actual storage backend and prove linearizable expected-digest comparison and publication against non-cooperating writers, plus target identity, crash/durability and failure semantics. Any unknown/unverified backend must return unsupported. The owner's universal portability target remains recorded; it cannot be interpreted as universal availability of every mutation capability.

No runtime code changed. Tests, formatter, analyzer, linter, build, link checker, CI and Desktop E2E were NOT RUN. ADR-049 remains BLOCKED / NOT ACCEPTED.

## 2026-10-17 — Conditional object-storage provider research (RESEARCH ONLY; NOT VALIDATED)

Reviewed official conditional-write documentation for S3, Google Cloud Storage, and Azure Blob Storage. These APIs provide conditional mutations within the service boundary, but do not protect local files changed directly by external editors or establish CAS across arbitrary filesystems/deployments. No runtime adapter was added; an interface alone cannot create atomic CAS. Existing-target replacement remains fail-closed; unknown backends must report `UNSUPPORTED_ATOMIC_CAS`. No tests or runtime validation were run. ADR-049 remains BLOCKED / NOT ACCEPTED. See `docs/03_ARCHITECTURE_DECISIONS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Execution-engine regression test updates (NOT VALIDATED)

User-local run: `tests.test_execution_engine_coding_routing` passed (1 test). The broader `test_execution_engine*` group ran 39 tests with 2 failures (37 passed): one false-positive coding-response test used legacy router setup and reached `no_provider_available`; one NLU test expected the old three-argument bridge call and omitted `interaction_kind="execution"`. Updated those test fixtures/assertions only; production code unchanged. Re-run targeted tests and the grouped suite before claiming validation. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Execution-engine regression validation (PASS)

User-local evidence: both targeted regression tests passed (`Ran 2 tests in 0.006s`, `OK`); `python -m unittest discover -s tests -p 'test_execution_engine*'` passed all 39 tests (`Ran 39 tests in 0.339s`, `OK`). This validates the execution-engine test group only, not the full backend suite. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Provider project planning output-contract validation (PASS)

User-local evidence: `python -m unittest tests.test_provider_project_planning` passed all 44 tests (`Ran 44 tests in 0.005s`, `OK`). Provider output-contract normalization now preserves `expected_prior_sha256`, the response shape and planning guidance include the field, and the bounded repair prompt matches the regression assertion. This validates only the provider project planning module, not the entire backend suite. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Generic project routing and execution composition validation (PASS)

User-local evidence from the backend directory: `python -m unittest tests.test_generic_project_task_routing` passed 6 tests, and `python -m unittest tests.test_generic_project_execution_composition` passed 7 tests. The batch aligns test fixtures with the current validated-plan output-contract fields and the filesystem manager required for secure read-back; production runtime code was unchanged. This is module-scoped validation only, not a full backend-suite pass. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Phase 23.6.9 production revised-execution acceptance (PASS)

User-local evidence: from `backend`, `python -m unittest tests.test_phase23_6_9_production_revised_execution_acceptance` passed all 4 tests (`Ran 4 tests in 0.086s`, `OK`). This confirms only that acceptance module; the full backend suite remains unverified. No runtime code changed in this step. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Combined production execution lifecycle acceptance (PASS)

User-local evidence from `backend`: `python -m unittest tests.test_project_execution_application tests.test_phase23_6_9_production_revised_execution_acceptance` passed 21 tests in 0.537s (`OK`). This jointly validates the project execution application module and Phase 23.6.9 revised-execution acceptance module only; it does not establish full backend-suite success. No runtime code changed in this step. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Project execution test discovery (PASS)

User-local evidence from `backend`: `python -m unittest discover -s tests -p 'test_project_execution*'` passed 81 tests in 0.566s (`OK`). This covers the test files matching `test_project_execution*`, not the entire backend suite. No runtime code changed in this step. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Targeted project materialization and execution validation (PASS)

User-local validation passed for the 12-module regression command covering natural-language intent resolution, project mission initialization, Phase 25 materialization, project artifacts, actions, application intent integration, execution flow, Phase 25 intent resolution, provider project execution, provider text-result lifecycle, request-worker engine failure handling, and task-runner composition. Result: `Ran 98 tests in 0.325s`, `OK`, on macOS / Python 3.14.6. Local `main` and `origin/main` were both at `48ba651b`, and pull reported up to date. The two previously reported failures were not reproduced after commits `479473ec397fba1344254aa9a9acb78f78e18141` and `48ba651b444d4f46a5796139c92d258bed85458d`. This is targeted 12-module evidence only, not a full backend-suite pass; broader backend validation remains outstanding. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-17 — Coding execution regression and full backend suite (PASS)

User-local validation on macOS / Python 3.14.6 passed all three focused coding-routing/completion regression tests (`Ran 3 tests in 0.005s`, `OK`) and the full discovered backend unittest suite: `python -m unittest discover -s tests -p "test*.py"` — `Ran 1606 tests in 6.262s`, `OK (skipped=4)`. Commit `268a2999aa374d938686efc3e471a7d46903e069` distinguishes genuine coding-artifact requests from legacy coding-capability explanation-only requests. The discovered backend unittest suite is PASS; formatter, analyzer, linter, build, Desktop E2E and other platform environments were not validated here. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-10-17 — Desktop Workspace Explorer corrections (IMPLEMENTED; NOT VALIDATED)

Current main includes flexible header sizing, a corrected parent-directory widget assertion, batched visibility evidence for rows confirmed to intersect the viewport, and a production-visible Task terminal-status predicate. Local Flutter validation and real Desktop E2E have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED. Details are recorded in docs/00_PROJECT_CONTEXT.md and docs/history/VALIDATION_LOG.md.

## 2026-10-17 — Desktop validation feedback and follow-up (NOT VALIDATED)

User-local targeted Flutter tests failed on a duplicate directory-label assertion; `flutter analyze` reported 61 issues. The assertion was corrected in commit `45b952d8895de258eb72ec48a4f6c92497088002`; local rerun is pending. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.
## 2026-10-17 — Desktop targeted validation result

User-local rerun passed all 37 tests across `test/services/task_service_test.dart` and `test/screens/workspace_explorer_test.dart`. The parent-navigation assertion failure is resolved. `flutter analyze` still reports 60 issues (infos/warnings), including actionable diagnostics in `workspace_explorer.dart`; analyzer is not clean. This is targeted test evidence only, not full Desktop or real Desktop E2E acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.
## 2026-10-17 — Desktop analyzer follow-up (NOT VALIDATED)

Applied narrow fixes for the Workspace Explorer async mounted guard and unnecessary null check, replaced deprecated `withOpacity` calls with `withValues`, and removed an unused private diagnostic helper. These edits were made after the last local run, so the earlier 37-test PASS / 60 analyzer findings does not validate this new revision. Re-run targeted tests and `flutter analyze`; real Desktop E2E remains outstanding. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-17 — Desktop context guard compile regression

User-local validation failed to compile because `ScrollContext.mounted` is undefined. Corrected the guard to use the owning State's `mounted` check and active request predicate before accessing the storage context. Fix commit: `140fb58a9582503f10ebec132d5dacfdabfb50fe`. Local validation of the correction is pending. Phase 25.7 remains OPEN / NOT ACCEPTED; real Desktop E2E evidence remains outstanding.

## 2026-10-18 — Desktop targeted validation result

User-local targeted Flutter tests passed all 37 tests in `task_service_test.dart` and `workspace_explorer_test.dart`, confirming the `ScrollContext.mounted` compile regression is resolved for this tested revision. `flutter analyze` completed with 54 info/warning findings and no errors; two unnecessary-cast warnings remain and the analyzer is not clean. Full Desktop and real Desktop E2E acceptance remain outstanding. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-18 — Desktop targeted re-validation

User-local validation after commit `a27617f9fdb82b537173ac5ac54158530fcd3b77` passed all 37 tests across `task_service_test.dart` and `workspace_explorer_test.dart`. The subsequent `flutter analyze` output contains 52 info-level diagnostics and shows no errors or warnings; the analyzer is not clean. This is targeted validation only, not a full Desktop suite, build/format validation, or real Desktop E2E acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## Desktop validation update — 2026-10-18

The user reran the targeted Flutter suite after the ChatGPT SSE capture limit was restored to 1 MiB in commit `c74b757f721a8a49f9c3916508c3200f2766c17a`. All tests passed across `task_service_test.dart`, `workspace_explorer_test.dart`, and `webview_bridge_service_semantic_extraction_test.dart` (80 tests reported). `flutter analyze` completed with 35 info-level diagnostics and no errors or warnings shown; analyzer is still not clean. This does not establish full Desktop acceptance or the required real Desktop E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Canonical plan-first Project Creation contract recorded (DOCUMENTED; IMPLEMENTATION CONFORMANCE NOT YET AUDITED)

The user-visible target is now explicitly documented: a generic natural-language PROJECT request must produce a durable, reviewable plan under `myagentworkspace` and stop at `PLANNING_REVIEW_REQUIRED`; implementation begins only after explicit **Resume Build**. The plan separates MYAGENT control-plane records from technology-specific implementation roots, records phases/batches/tasks/dependencies and verification criteria, and routes eligible tasks by evidenced provider capabilities through the existing `ProjectExecutionLoop → ActionProtocol → ActionValidator → ActionExecutor → Workspace` path. Desktop must reflect durable state.

Canonical documents:
- `docs/01_PRODUCT_VISION.md` — product requirement.
- `docs/02_SYSTEM_ARCHITECTURE.md` — component ownership, lifecycle, data boundaries and architecture conformance gate.
- `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md` — normative plan-first, review/resume, routing, idempotency and acceptance contract.

**Important status boundary:** these commits record the target contract only. The source-to-contract gap audit and implementation work are still pending; this is not evidence that the runtime already follows the desired behavior. Phase 25.7 remains OPEN / NOT ACCEPTED until real Desktop/provider E2E evidence is recorded. The implementation sequence is: source audit and gap matrix → durable schemas/state transitions → plan-only materialization → Desktop review gate → explicit dependency-aware Resume Build → capability-aware routing → independent artifact/state/UI verification → regression and real Desktop acceptance.

## 2026-10-18 — Plan-first Project Creation implementation checkpoint (SOURCE IMPLEMENTED; NOT VALIDATED)

The generic provider-backed natural-language PROJECT path now has a plan-review barrier: after initialization, the validated plan and review files are materialized under the configured project Workspace and the request ends at `planning_review_required`; implementation execution is delegated only after explicit Resume Build. The project control plane and `.myagent/state/project-lifecycle.json` persist lifecycle, and the Project API/Desktop expose plan phases, batches, tasks, dependencies and execution state. Resume validates review files against the canonical plan and delegates to the existing ProjectExecutionApplication; no parallel executor was added.

Implementation commits are on `main`; see `docs/history/CHANGELOG.md` and `docs/history/PROJECT_CREATION_CONFORMANCE_AUDIT_2026-10-18.md`. New tests exist but tests/format/analyze/Desktop E2E have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED. This is not acceptance evidence.

## 2026-10-18 — Provider planning correction feedback (implemented; local validation pending)

- Provider planning retry now receives bounded, allowlisted structural feedback for known validation failures; unknown failures receive a generic instruction. Raw provider payloads and dynamic validation details are not echoed into correction feedback.
- Added regression assertions for the correction feedback and for suppressing private error details.
- Implementation commits on `main`: `70747b1e7c0dbbbaff64594f22f9a8206b9ad870`, `ece703c29d068b2b387328241cc0c9c75e5b8c90`.
- Local test suite and Desktop/provider E2E have not been run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED pending local validation and diagnosis of the real provider response shape.

## 2026-10-18 — Desktop ChatGPT SSE capture budget alignment (IMPLEMENTED; NOT VALIDATED)

- The real Desktop failure log showed `response_capture_limit` at the 1 MiB threshold before provider planning could proceed. Aligned `chatGPTSseCaptureByteLimit` to the existing 4 MiB bounded capture contract already described by the page-side observer.
- Updated focused Flutter regression coverage and Validation Log/Changelog. Incomplete streams still fail closed; no terminal inference or unbounded buffering was introduced.
- Commits on `main`: implementation `d46b600248f6dedde4a08282f52e348f4f7fa807`, test `b578cd123e86f324b340d1d5553efc5b56a44cd7`, Validation Log `270332e6ebb57ade85a080ae99ac3891e7a5bf6e`, Changelog `268789ecc9a0d3a751ecff5c04d338c31d558008`.
- Assistant could not run Flutter tests or real Desktop E2E. Required next step: `cd desktop && flutter test test/webviews/webview_bridge_service_semantic_extraction_test.dart`, then reproduce the real PROJECT request. If the capture again reaches 4 MiB, investigate stream size/terminal framing from privacy-safe diagnostics rather than increasing the cap blindly. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Root-cause correction after Desktop E2E log review

- The latest log disproved the earlier 1 MiB capture-limit diagnosis as the active failure: semantic admission completed at 540,294 characters; planning then timed out with a 1,783,087-character latest SSE snapshot marked incomplete, below the 4 MiB cap. Backend received an empty response and emitted `response_not_object` twice after its bounded correction attempt.
- Commit `75ec70b87ae36ea4b7bd3fc574e905d0a78e3adb` updates the WebView SSE reader to recognize structured terminal status/end-turn events, consistent with the existing Dart terminal parser, rather than waiting solely for `[DONE]`/EOF. This is a targeted hypothesis-driven fix, not yet validated.
- Local Flutter and real Desktop E2E tests remain required. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Typed provider transport boundary implementation (VALIDATION PENDING)

- Runtime commit 317be5f8a55b17194d6aba676b4e92b04eeb9cc6 adds ProviderTransportOutcome, ProviderTransportResult and ProviderTransportError. ProviderProjectPlanningAdapter rejects typed stale request IDs, non-completed outcomes and completed responses without payload before normalization.
- Test commit a9982e7ddd1a0303ec9e377445b01a938b6948b1 adds coverage for completed, incomplete and stale typed transport results.
- Contract/docs commits: 09a039c3db8f1a9f66f65efa76d313f143c474db, e454aaeffb0fc64b25a4673ce773cf9c3ccf42eb, 193ac5850fb8e0a51b801af75b0d699e81d09027.
- Legacy raw payloads remain accepted temporarily; this first slice does not yet enforce typed outcomes on all provider adapters. Tests have NOT been run by the assistant. Durable plan lifecycle, alternative API transport and Desktop E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — Current ChatGPT SSE terminal-detection follow-up (IMPLEMENTED; VALIDATION PENDING)

- Latest user-provided E2E log shows 14,174 captured characters / 12 valid SSE data events, `terminal_marker_seen=true`, `done_marker_count=0`, and zero extracted semantic response characters. The captured tail contains context envelopes rather than a current assistant answer; backend correctly rejected the missing semantic payload and no Workspace plan was persisted.
- Updated terminal detection so generic `status` / `end_turn` metadata only completes the stream at the event root or direct `message` envelope; explicit terminal patch paths still work when nested in patch batches. Added a regression test for historical context metadata.
- Commits: source `1611cb791e6678974df5cfb7cef7aaceb34a6d2c`, test `a66d257742ca215afdb12ed4ae9e6e385318d42d`. Flutter test and live Desktop E2E are not yet validated. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-18 — SSE wrapped assistant event regression correction (VALIDATION PENDING)

- User-reported focused Flutter test failure exposed an unreachable condition: the current assistant message is wrapped as `v.message` in a top-level `p: ''`, `o: 'add'` event.
- The detector now recognizes that explicit event shape, while generic terminal metadata remains restricted to known current-event/message paths; recursive context traversal only recognizes explicit terminal patch paths. SSE line framing handles both LF and CRLF.
- Source commits: `af5c396387926dda5cec8aab74109a09a2a8c6b2`, `dda347235590ad40a95775905231ba751b22d468`; validation record: `8b85085d26b790a93a24c82eddb12dd917b1b3e3`.
- Focused Flutter test and real Desktop E2E have not yet been rerun. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Resume Build interrupted-state recovery (implemented; validation pending)

Resume Build can re-enter execution from persisted `building` or `verifying` lifecycle states after interruption, using the existing durable execution recovery path. The `verifying → building` lifecycle transition is now allowed. Tests have NOT RUN; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Resume Build duplicate-request guard (implemented; validation pending)

Duplicate Resume Build requests for the same project are rejected while an in-process worker is queued or running. The guard is not distributed across multiple backend processes. Tests have NOT RUN; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — ChatGPT WebView send fallback hardening (VALIDATION PENDING)

The latest user-provided Desktop trace showed 10 send-button lookup attempts followed by synthetic Enter, no captured conversation SSE, and a response timeout. On `main`, the send fallback now tries the composer form's native `requestSubmit()` before synthetic Enter and records privacy-safe form/input/send-target diagnostics. Commit: `3aeef9e1d65de61ee9f23897c97fa1cd6e00414e`. Source was re-fetched after commit. Flutter tests and real macOS Desktop E2E have not been run by the assistant; the fix is provisional until the developer's local CHAT retest. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT composer detection follow-up (VALIDATION PENDING)

The developer reports the focused Flutter bridge and conversation endpoint tests passed (17 and 1 tests respectively), but Desktop CHAT failed immediately with backend `input_not_found`. The bridge now uses ChatGPT-specific composer selectors and emits bounded diagnostic metadata if no visible composer is found. Commit: `00119c68475cde5401388ae4d0bd0b9e7d41866e`, source re-fetched and verified. Tests were not rerun after this latest commit; real Desktop E2E remains unaccepted. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT WebView composer still absent (DIAGNOSTICS PENDING)

The latest user-provided Desktop trace shows that ChatGPT's expected composer selectors do not match an actual usable input. The sole contenteditable candidate has zero width and an implausible height (80,522 px), so it is correctly rejected as invisible. The request fails at `input_not_found` before provider submission. A diagnostic-only source update adds WebView visibility/focus/viewport and candidate computed-layout metadata while deliberately avoiding prompt or body-text logging. Source commit: `19dff21e5557356f6143cea12bf5628beea53078`. Local Flutter validation and Desktop retest remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — CHAT/QUESTION response-only lifecycle contract (IMPLEMENTED; VALIDATION PENDING)

The observed `Invalid execution response` came from a lifecycle contract mismatch: ExecutionEngine correctly emits `response_completed` for a successful response-only CHAT/QUESTION, while RequestStateManager accepted only execution-oriented terminal statuses. The manager now accepts this status only with a successful nested provider response, non-empty text, `actions: []`, and explicit `chat`/`question` interaction kind; it maps the outer request state to `completed` and preserves the text response. Added regression tests for valid CHAT/QUESTION and malformed/action-bearing envelopes. Commits: `9fbad95601458b573409c4b7f11ac5fe19cbd0ec`, `5074ce7194d58559c0f9f531004b7f19b366e0a6`. Local tests and real macOS Desktop retest are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Desktop CHAT result display fix (IMPLEMENTED; VALIDATION PENDING)

The user-provided macOS trace confirms the CHAT response was captured (23 bytes) and accepted, while the UI reached `completed` without showing the answer. The response was stored in the backend request envelope at `data.response.result`; TaskExecutionViewer had only checked `data.execution.result` and `data.result`. The viewer now supports the response-only envelope and a widget regression test covers the `response_completed` shape with empty Actions. Commits: `77d5b91541b8d9d7a4a68740149c02d2a80b3428`, `e754d7e87bc77b3119d05bc87bab8134174a4c0d`. Local Flutter validation and a real macOS display retest are pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT composer submit confirmation follow-up (IMPLEMENTED; VALIDATION PENDING)

The latest user-provided Desktop trace shows semantic admission succeeds, but the separate CHAT submission is not confirmed. The bridge reports `CHATGPT SEND NOT CONFIRMED`, attempts keyboard Enter fallback, and receives an empty response (`response_length: 0`). This is a provider-send failure, not evidence of a viewer-rendering failure; the focused viewer widget test passing does not prove live WebView send behavior.

On `main`, commit `d68634c9eb1a27e08cb890fd8c930a7ccc4ab8fd` expands composer submit selectors, captures bounded composer-form button diagnostics without prompt/response content, and moves the conversation request baseline before `form.requestSubmit()` to avoid missing a synchronously created request. The new change has not been tested by the assistant. Re-run focused bridge tests and real macOS CHAT E2E; require a non-empty captured provider response and visible UI result. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT macOS CHAT retest succeeds (USER-REPORTED; PHASE ACCEPTANCE OPEN)

The developer reports 17 bridge tests and 11 TaskExecutionViewer tests passed, and the real macOS Desktop returned the expected Persian answer for «یک جمله در مورد هوش مصنوعی بگو». Request `602ed98c-02d7-4b91-bc3a-f0617b475b5e` shows successful CHAT semantic admission (fa, confidence 0.99, ops=0), completed network response capture (`sseLength=6876`, extracted=true, 81 response bytes), and HTTP 200 on `POST /send`. The assistant did not run the tests or app; this evidence is user-reported. Phase 25.7 remains OPEN / NOT ACCEPTED pending all acceptance criteria. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-10-19 — Rich provider response rendering (IMPLEMENTED IN SOURCE; VALIDATION PENDING)

Desktop now uses `RichResponseRenderer` for Markdown/HTML-bearing results, with allowlisted HTML, blocked active content, safe URL handling, HTTP(S) images and readable fallbacks for unresolved provider-specific tags. Plain text remains selectable. Focused tests were added but not run by the assistant; `desktop/pubspec.lock` must be regenerated with `flutter pub get`, and focused tests plus macOS E2E remain pending. See ADR-051 and `docs/history/VALIDATION_LOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Rich renderer compile-error follow-up (IMPLEMENTED; RETEST REQUIRED)

User-local test output found an Object-key typing error in `RichResponseRenderer` and a missing `matches` method inside `flutter_html 3.0.0`. The key conversion was corrected and `html` was pinned to `0.15.6` pending compatibility verification. Commits: `dc94dd1964a56f7d24d87b5d4b3287c67175da6d`, `a059a34ebb31a98d6a26764c4e0d19cb0392b088`. The reported focused tests failed to compile before these fixes; no post-fix test evidence exists. Run `flutter pub get`, focused tests, analyzer, and macOS rich-response E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — DIL layout response normalization (IMPLEMENTED IN SOURCE; VALIDATION PENDING)

A user-reported live answer exposed custom DIL wrappers such as `<box flex="1" gap={1}>` despite the rich renderer. The renderer now removes a narrow allowlist of known presentation wrappers before Markdown conversion, preserving their children, and omits icon metadata tags. Regression coverage was added using the reported response shape. This does not resolve image-search query components into real images or identify orphan image-description/dimension text. Local tests, analyzer and macOS E2E are still required; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — ChatGPT composer diagnostics (IMPLEMENTED; LOCAL RETEST PENDING)

The latest user-provided macOS trace shows provider submission failed before any conversation SSE was captured: no usable send target, no form, and an empty response after timeout. The bridge now records privacy-safe composer state and geometry, input length and requested-text match as a boolean, disabled candidate count, form metadata, and page visibility/focus. This is diagnostic-only; no send-safety checks are bypassed. Source commit: 9a403347c3768d171c8c88bd4b9cf613bd38182d. User-local macOS retest is required. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — Rich response DIL normalization (validation pending)

Updated the Desktop rich-response renderer to convert the observed DIL ingredient/checklist pattern into readable Markdown without executing provider-generated code, remove residual known DIL syntax, normalize escaped newlines, and suppress orphaned image aspect-ratio/size metadata. Added focused widget regression tests. This is not validated yet: local Flutter tests, `dart format`, `flutter analyze`, and real macOS E2E remain pending. `AsyncImage query` is still a descriptive fallback unless an image resolver is available. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-19 — CHAT response envelope fallback guard (validation pending)

Added a fail-closed guard to prevent invalid semantic-admission payloads from reappearing through the legacy `execution.result` fallback in TaskExecutionViewer. Focused Flutter tests, formatting/analyzer, and real macOS E2E remain pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Rich renderer focused validation update (USER-REPORTED)

The developer reports successful local runs of `flutter test test/widgets/rich_response_renderer_test.dart` (7 tests) and `flutter test test/screens/task_execution_viewer_test.dart` (13 tests). The formatter changed the renderer file. `flutter analyze` reports 41 remaining issues (1 warning, 40 info diagnostics); this is not a clean analysis. Real macOS E2E for live rich responses and actual image resolution remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED; details are in `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — ChatGPT placeholder rejection and focused validation (USER-REPORTED PASS)

The response-only validator now rejects the composer placeholder `Please enter your message` as transient UI state. The developer reports the targeted regression test passes, `webview_bridge_service_semantic_extraction_test.dart` passes (57 tests), and `webview_bridge_service_test.dart` passes (18 tests). These focused tests do not prove live macOS rich-response E2E or actual image-query resolution. Phase 25.7 remains OPEN / NOT ACCEPTED. Details: docs/history/VALIDATION_LOG.md.

## 2026-10-20 — Semantic admission capture isolation (VALIDATION PENDING)

The Desktop WebView capture now promotes only ChatGPT streams containing both semantic contract markers (intent_class, operations), preventing context-only events and image metadata from overwriting/finishing semantic admission. Regression coverage was added for context-only SSE. Local focused tests and real macOS E2E have not been run by the assistant. Phase 25.7 remains OPEN / NOT ACCEPTED. Details: docs/history/VALIDATION_LOG.md.

## 2026-10-20 — Rich response image-query resolution (LOCAL VALIDATION PENDING)

`RichResponseRenderer` now attempts bounded Wikimedia Commons image lookup for DIL `AsyncImage` and `AsyncImageGroup` query terms, renders resolved HTTPS image URLs, and preserves a readable fallback for lookup failures. An injectable resolver and regression test were added. Flutter tests, formatting/analyzer, and real macOS E2E have not been run for this change. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Semantic-admission SSE fallback (LOCAL VALIDATION PENDING)

The ChatGPT bridge now falls back to the completed generic `latest_sse` buffer when the dedicated semantic buffer is empty, including bounded chunk transfer, so completed streams can be inspected instead of ending in a generic timeout. Semantic schema validation remains fail-closed; ordinary prose cannot authorize execution. A regression test was added. Flutter tests, formatter/analyzer and real macOS E2E have not run for this change. It is not yet established that the intended NLU prompt was received or that the recipe request succeeds. Phase 25.7 remains OPEN / NOT ACCEPTED; see `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Generic SSE test fixture correction (LOCAL VALIDATION PENDING)

The generic-SSE semantic extraction regression now uses real newline separators and a trailing newline; its prior literal `\\n` separators did not represent valid SSE framing. This is a test-fixture correction only. Focused Flutter validation and live macOS E2E remain pending; Phase 25.7 is OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Generic SSE completion fallback (LOCAL VALIDATION PENDING)

The semantic observer now derives semantic stream completion from `latest_sse` when the dedicated semantic buffer is empty, and emits diagnostics from the same fallback capture. This aligns completion tracking with extraction. No local Flutter test or live macOS E2E result is claimed; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Generic SSE fallback focused validation (USER-REPORTED PASS)

User-reported macOS validation: semantic extraction suite passed (58 tests), bridge service suite passed (18 tests), and `dart format` completed for the two targeted Dart files. `flutter analyze` still reports 52 warning/info diagnostics, so static analysis is not clean. These focused results do not establish live provider success, real image resolution, or full macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — CHAT SSE diagnostics fixture correction

The CHAT SSE diagnostics test fixture was corrected to use actual newline delimiters instead of literal `\\n`. The user must rerun focused local Flutter tests and macOS E2E; no validation pass is claimed. See `docs/00_PROJECT_CONTEXT.md`, `docs/history/CHANGELOG.md`, and `docs/history/VALIDATION_LOG.md`. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Provider composer verification guard (LOCAL RETEST REQUIRED)

Implemented a fail-closed composer check in desktop/lib/services/webview_bridge_service.dart: set composer text through the native input setter where applicable, dispatch composed input/change events, verify the exact prompt before sending, and attempt bounded repair if state diverges. This responds to user-reported E2E evidence that semantic admission classified the recipe request as CHAT but the subsequent CHAT candidate was only 25 characters and rejected. The candidate text was not logged, so the placeholder explanation remains a hypothesis. No local validation was run for this change. Phase 25.7 remains OPEN / NOT ACCEPTED; details are in docs/history/VALIDATION_LOG.md.

## 2026-10-20 — Composer repair control-flow correction (LOCAL RETEST REQUIRED)

User-provided macOS diagnostics show `composer_matches_requested_text=true` with equal composer/requested lengths (3349), but the bridge timed out with `composer-text-mismatch-timeout` and captured no conversation SSE. The previous branch unconditionally returned even when `writeComposerText()` confirmed successful repair. Commit `3de8515ed05c1b982ad3e396b2a8575b30441588` now continues to provider-idle/send checks after successful repair. The user-reported focused tests passed before this latest change; formatting reported three files need formatting. No post-fix tests, formatter, analyzer, or live E2E have run. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Project Creation admission regressions (USER-REPORTED PASS)

User ran the focused backend test file from `backend/` with `python -m unittest discover -s tests -p 'test_project_creation_admission.py' -v`. All 3 tests passed (0.013s): durable plan/control-plane and review-required gate, idempotent identical retry, and compensation after injected materialization failure. This is focused validation only; it does not close Phase 25.7. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Full local backend suite (USER-REPORTED PASS)

The user provided the complete terminal output for `python -m unittest discover -s tests -v` from `backend/`: 1,651 tests ran in 5.620s, `OK (skipped=4)`, with no failures/errors in the output. The reasons for the four skips are not included. This is backend unit/integration test evidence only and does not independently prove Desktop E2E acceptance or close Phase 25.7.

## 2026-10-20 — Live CHAT E2E failure (USER-REPORTED; FIX PENDING)

The macOS test reached semantic admission (`CHAT`, confidence 0.99) and completed SSE capture, but the subsequent CHAT submission did not create a new conversation request (`request_count=0`, no SSE response). The composer contained the exact requested prompt, but the Send button was disabled/not visible after 10 attempts. The semantic `goal` unexpectedly described a chocolate-cake recipe/image rather than the simple greeting test, so prompt/context isolation also needs investigation. This is a failure before provider response extraction, not evidence of an extractor bug. No fix or validation pass is claimed; Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — CHAT one-character response regression guard (FIX ADDED; VALIDATION PENDING)

Latest user-reported macOS E2E: semantic admission correctly described the Persian acknowledgment, and CHAT SSE capture completed, but response extraction yielded only one punctuation character. The UI nevertheless showed completed. Added a source guard in `desktop/lib/services/webview_bridge_service.dart` to reject punctuation-only answers and a regression test in `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`. The source/test changes have not yet been run locally. Next: run the targeted Flutter test and rerun the same live CHAT prompt; verify that punctuation-only fragments fail rather than complete and a real answer is displayed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Follow-up fix for punctuation-only CHAT response test (VALIDATION PENDING)

User-reported focused Flutter test failed because the main `isAcceptableChatGPTNetworkResponse` method still accepted `.`; the earlier guard was present only in other candidate-validation paths. Added the missing check to the main validator, committed as `ff66902be39650fe4cfb247bbe0b541d6a9502f6`. Rerun the targeted test, then repeat the live CHAT prompt and verify actual answer text rather than a punctuation fragment. No test pass is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Arabic question mark false positive fixed in response guard (VALIDATION PENDING)

The targeted Flutter test still failed for `؟`; the broad Arabic block included U+061F, incorrectly treating punctuation as answer text. Refined `_containsUserVisibleAnswerText` to exclude Arabic punctuation before checking for letters/digits. Commit `72f2a1790ee96565d9ea2bba4a823229502a56ad`. Rerun focused test and then live CHAT E2E. No pass is claimed; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Latest user-reported Desktop validation and unresolved semantic mismatch

The user reports Dart formatting completed and both focused Flutter suites passed: `webview_bridge_service_semantic_extraction_test.dart` (59 tests) and `webview_bridge_service_test.dart` (19 tests). The subsequent macOS run successfully captured complete terminal SSE for semantic admission and CHAT, but the semantic goal was a chocolate-cake recipe unrelated to the user's simple acknowledgement request. CHAT extraction returned 1,476 characters; because CHAT is plain text, `json_parseable=false` is not automatically a failure. The unresolved acceptance issue is whether the captured answer and semantic classification correspond to the current user request rather than stale provider conversation context. Investigate request/context isolation and correlation next; defer HTML/CSS rendering cleanup to UI/UX. This is user-reported evidence, not assistant-run validation. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Semantic admission context-isolation follow-up (IMPLEMENTED; LOCAL VALIDATION REQUIRED)

The semantic NLU prompt now explicitly scopes classification to the current request only, tells the provider to ignore prior conversation/history/context, and encodes the request using `json.dumps(..., ensure_ascii=False)` rather than raw interpolation. Added `backend/tests/test_semantic_prompt_isolation.py` with regression checks for context isolation and safe data encoding. This targets the latest live mismatch (simple request classified as an unrelated cake recipe), but provider behavior is not proven until local tests and a fresh macOS E2E pass. No assistant-run tests are claimed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Preserve CHAT/QUESTION provider response content (LOCAL VALIDATION REQUIRED)

TaskExecutionViewer now avoids normalizing response-only CHAT/QUESTION strings, and RichResponseRenderer has a `preserveProviderContent` mode that skips DIL-specific rewriting and image-query resolution. Markdown is rendered for presentation and HTML is sanitized for safety; active content is not executed. Added regression tests for exact response-string preservation. Local Flutter tests, formatter/analyzer, and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Semantic-admission session isolation (VALIDATION PENDING)

`WebViewBridgeService` now requests a fresh ChatGPT conversation before the next user-facing CHAT/QUESTION after semantic admission. It fails closed if the New Chat control/composer cannot be confirmed. This is a UI-dependent mitigation pending Flutter validation and live macOS E2E; it is not yet accepted as the root-cause fix. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-20 — Full Flutter regression retest (USER-REPORTED PASS)

User pulled the latest `main`, formatted the WebView manager test, bridge server test, and bridge server source, then ran both focused tests and the complete Flutter suite. Results: `ai_webview_manager_test.dart` passed 12 tests; `bridge_server_test.dart` passed 12 tests; full `flutter test` ended at `+339: All tests passed!`. Expected diagnostic logs from negative-path tests and some workspace HTTP 400 logs appeared without failing tests. This is local user-reported test evidence; it does not establish live provider/chat E2E correctness, and earlier analyzer findings have not been rechecked. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — Live CHAT returned malformed image-prompt tail (GUARD ADDED; NOT VALIDATED)

User-reported macOS E2E captured complete terminal SSE for semantic admission and CHAT, but the visible response was only `{", appetizing, elegant, uncluttered composition, no text, no letters, no watermark."}`. The bridge accepted this 86-character fragment. Added a targeted fail-closed validator and regression test in commits `683df81c09aea8655c5b3208e6ab2cf084bb23d8` and `e43d2dad67589b26a2575a8aac56f893884f9c2d`. The trace proves transport completion but not answer correctness; it does not establish why the extractor produced the fragment. Run focused Flutter suites and repeat live macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-20 — CHAT SSE extraction remains incorrect; diagnostics added (VALIDATION PENDING)

User reports the semantic extraction suite passed 60 tests and the bridge service suite passed 19 tests. In live macOS E2E, semantic admission extracted a 1,141-character candidate, but the subsequent completed CHAT stream (16,011 characters; 24 valid JSON data lines) yielded only a 93-character response. The bridge now rejects this candidate and returns an empty response; the recipe request remains unsatisfied. Added metadata-only event/patch diagnostics for CHAT/QUESTION and a test that ensures provider text is not leaked by those diagnostics. Commits: 23eb09698663d99f9053ffa55fc463b952c05001, b9ce14b29e0a13ae6aff408212aae31315935fb4, 35c5396c972126a96144544a657db07c47c003f6. New local validation and another live E2E are pending. Root cause is not established. Phase 25.7 remains OPEN / NOT ACCEPTED.

## Semantic-admission completion fallback — 2026-10-20

The latest user-provided macOS run failed in `semantic_admission`: the observer waited for stream completion, extracted no response, and returned `response_timeout` with `response_length: 0`. The final timeout diagnostic showed `latest_sse_length: 2143` and `latest_sse_complete: true`, but did not expose semantic-buffer completion metadata. Code review found that semantic admission preferred a non-empty semantic-specific buffer even when only the generic request buffer had reached completion, which can leave the observer waiting on the wrong completion flag. Updated stream selection to prefer the completed generic SSE in that case and added a focused decision-contract test. Commits: `0c04dd919a1fad000c8745a51a7057a48b226d03`, `ca127fe36f6bb66883738d8b5b72b70acc00c402`, `11f88cf4f35c7368cf6fba4534320e12e370ed1c`, `26b52bb8ef39e2c0af8df09cfb0ddb3afe5ff685`. Formatter, focused tests, broader tests, and a new live macOS E2E run remain required. Phase 25.7 remains OPEN / NOT ACCEPTED.

## Framed semantic test fixture correction — 2026-10-21

The user reported the focused bridge test suite had 70 passing tests and one failure: `accepts framed semantic JSON while preserving request markers`. Inspection showed the fixture used literal backslash-`n` text where the framing contract requires actual newline characters. Both framed fixtures were corrected in commit `7767cd2d013ff0752b8bc87c68b7ab7e47aee08c`. No post-fix test run has been observed. Re-run formatting and the focused Flutter test, then validate with live macOS E2E. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-22 — Informational-request classification rejection (PROMPT FIX; VALIDATION PENDING)

Task API evidence for request `44057bb2-a1fd-4eb9-b4ea-1c5eb15dc1fb` confirms backend semantic admission rejected a clear Persian information request as `Natural-language intent is ambiguous or below the admission confidence threshold`. The Desktop semantic frame was accepted, but the user-facing response-only interaction was not reached. The generic classifier prompt now distinguishes intent certainty from factual freshness and has a topic-neutral regression test. Commits: `bd5ddc8651393ba39fa667b78d2059ec1533ee57` and `27d9cc723139e9f84eeb4b2f9fd2397cf63696f3`. Focused backend test, broader validation, and live macOS E2E are pending. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

### Latest update — 2026-10-22

- User-reported focused backend tests on commit `894273c8b35c5a9c019430bbc0f28e6c42cf1323`: 42 passed, 3 failed, and 3 subtests passed. Failures exposed prompt/test contract mismatches.
- On `main`, clarified that first-stage CHAT/QUESTION classifications require an empty operations array unless a concrete operation is explicitly requested; updated the related assertions to match the intended prompt contract.
- Follow-up commits: `4960c5114b72614d6f7be4b702008ec58019c0ef` and `51f46ee20b92b1218c439f43e58235d5e1e5e44c`.
- Validation is pending a fresh local run. Do not claim the Tesla E2E is fixed; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-22 — Backend focused validation update

User-reported local command `python -m pytest -q tests/test_semantic_prompt_isolation.py tests/test_application_intent_integration.py` passed: 48 tests and 3 subtests in 0.33s. Flutter's full local test suite was also reported passing earlier in this conversation (372 tests). These results do not establish successful live macOS Desktop/Provider E2E or full Phase 25.7 acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED pending the live Stage A → Stage B informational-request flow and remaining checklist.

## 2026-10-22 — Desktop shell responsive navigation UX (IMPLEMENTED / VALIDATION PENDING)

The shell navigation now uses compact icon-only controls on narrow windows, retains labels at larger widths, and uses a shared route guard to prevent competing navigation pushes between Projects, Providers and Task History. Added a narrow-window widget regression test. Implementation commit: `ef85794bfa880803de80b80e6f7666feda238369`; test commit: `03ee822f750683c0ed8224058f4737697e37e309`. Flutter formatting, focused widget tests, analyzer and visual desktop acceptance are not yet run. This bounded UI-only change does not validate or alter Provider implementation. Phase 25.7 remains OPEN / NOT ACCEPTED; Provider-backed E2E is deferred until Provider integration is implemented and validated.

## 2026-10-23 — Native inference focused regression (USER-REPORTED PASS)

The user reran the eight focused backend unittest modules after fixing the macOS shell fixture: **62 tests passed in 2.716s**. This is focused regression evidence only, not real GGUF inference, runtime package installation/rollback, or Desktop/Provider E2E acceptance. See `docs/history/VALIDATION_LOG.md`; native inference acceptance and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Native inference focused regression update

User-reported local command from `backend/`:
```bash
python -m unittest \
  tests.test_native_inference_foundation \
  tests.test_intelligence_runtime_contracts \
  tests.test_runtime_packages \
  tests.test_runtime_manifest_loader \
  tests.test_runtime_manifest_signatures \
  tests.test_runtime_manifest_trust
```
Reported result: **59 tests in 0.026s — OK**. This is user-reported local evidence, not independently executed by the assistant. It covers only the six named test modules; real llama.cpp/GGUF generation, accelerator behavior, runtime acquisition/activation/rollback, and Desktop/Provider E2E remain unvalidated. Native Inference acceptance and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Runtime updater path-symlink security review (VALIDATION PENDING)

The explicit runtime updater now fails closed for a symlinked `.staging` directory and for symlink/non-directory existing version targets; the staging path must resolve inside the managed install root. Two focused regression tests were added. The developer must run `python -m unittest tests.test_runtime_update` from `backend/`; no PASS is claimed. Production downloader, redirect/time/streaming controls, product consent UI, trust-root provisioning and rollback E2E remain outstanding. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Bounded runtime downloader (VALIDATION PENDING)

A new explicit downloader primitive enforces HTTPS, refuses redirects, uses a finite timeout, validates Content-Length when present, and caps reads to the exact expected package size. Regression tests were authored; run the command recorded in `docs/history/VALIDATION_LOG.md` from `backend/`. The component is not wired into acquisition or startup. Production trust-root provisioning, artifact provenance, consent UI and install/rollback E2E remain outstanding; runtime acquisition stays disabled and Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-23 — Focused native inference regression result recorded

The developer reports the four-module llama.cpp/GGUF regression command passed locally: 29 tests in 2.006s, OK (skipped=1). This is user-reported evidence; the skipped test's reason was not included. The result is focused unit-test evidence, not proof of real-model generation, accelerator support, runtime acquisition/rollback, or Desktop/Provider E2E. See docs/history/VALIDATION_LOG.md and docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md. Next: identify the skip reason and run the opt-in real-runtime smoke test when explicit local runtime/model inputs are available. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED; no startup download/install was enabled.

## 2026-10-23 — Local AI readiness UI implementation (VALIDATION PENDING)

The Settings screen now has a Local AI setup route backed by the existing read-only `GET /api/v1/native-inference/status` endpoint. It displays runtime resolution, OS/architecture/RAM facts, and the backend's generation/acquisition flags; a typed HTTP client and focused tests were added. It intentionally does not claim that runtime/model setup is complete: trusted production runtime catalog, trust-root provisioning, candidate-bound consent, model catalog/download, activation/rollback, and Provider Router integration remain outstanding. No Flutter tests or analyzer were run by the assistant. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and the appended entry in `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Explicit trusted runtime catalog check (VALIDATION PENDING)

Added a user-triggered FastAPI endpoint to fetch and verify a configured signed runtime manifest, require an existing private application state root and durable replay checkpoint, and return compatible runtime candidates with an immutable SHA-256 fingerprint. The endpoint does not provision anti-replay state, download/install artifacts, or activate runtimes. Missing configuration/state fails closed. Added focused endpoint tests and a Dart HTTP client method; Flutter action wiring is not yet complete. No tests were run by the assistant. See docs/desktop/LOCAL_AI_SETUP_SCREEN.md and docs/history/VALIDATION_LOG.md. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-23 — Runtime candidate review UI (SOURCE IMPLEMENTED; VALIDATION PENDING)

The Local AI setup screen now displays the verified manifest sequence and digest plus each compatible runtime candidate's ID, version, platform target, declared size, minimum app version, package SHA-256, and candidate fingerprint. Candidate metadata is rendered only after the explicit catalog check returns a valid response; the Flutter client now validates manifest and candidate identity fields before exposing the result. This is review-only: no consent, download, install, or activation action is available. Those remain blocked until license/provenance metadata, exact fingerprint-bound consent, and the staging/health-check/rollback lifecycle are implemented. No tests, Flutter analysis, or builds were run by the assistant. Runtime acquisition remains disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/roadmap/NATIVE_INFERENCE_DELIVERY_PLAN.md`.

## 2026-10-24 — Runtime candidate license/provenance review metadata (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added optional signed runtime package metadata for license identifier, upstream source, provenance reference, and source revision. The backend includes these fields in the candidate fingerprint and the Local AI screen displays them or flags missing values. This does not approve a candidate or enable download/install; production trust/endpoint configuration, replay-state lifecycle, candidate-bound consent, and updater health-check integration remain open. Focused tests were authored but not run by the assistant. Details: `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Candidate-bound runtime consent contract (SOURCE IMPLEMENTED; VALIDATION PENDING)

The backend runtime updater now requires an explicit consent value bound to the verified manifest sequence/digest and exact candidate fingerprint. Candidate review metadata is required; mismatched consent fails closed before download and decline performs no download/install-root creation. Regression tests were authored but not run by the assistant. This does not yet connect Flutter consent UI to the updater or enable acquisition. Production trust/endpoint config, app-owned replay-state lifecycle, fresh manifest revalidation, and executable health-check policy remain open. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Post-consent candidate revalidation guard (SOURCE IMPLEMENTED; VALIDATION PENDING)

The runtime updater now requires a fresh trusted-manifest callback after explicit approval and before download, and rejects refresh failure or any candidate-fingerprint change. Regression tests were authored but not run by the assistant. The callback is not yet wired into a live endpoint or Flutter approval flow, and runtime acquisition remains disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, and `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — macOS Debug backend state-root handoff (SOURCE/TESTS COMMITTED; VALIDATION PENDING)

Debug `AppDelegate` now discovers the backend in a source checkout and launches its existing `.venv/bin/python`/uvicorn process with explicit app-managed state, runtime and model roots. XCTest coverage was added for checkout discovery and unsafe/missing Python targets. The assistant did not run local macOS/XCTest/Flutter validation. This does not enable runtime acquisition or model installation/generation acceptance; Windows launcher integration remains open. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Local AI provider UX slice (USER-REPORTED FLUTTER PASS; DESKTOP E2E OPEN)

Local AI setup covers model/runtime management and selection, not full Native Inference acceptance. Settings → Providers includes `Add Local AI Providers` for detected Ollama models, downloaded GGUF files inventoried through a read-only managed-store endpoint, and user-selected GGUF files. The main chat composer lists enabled provider definitions; selected Web provider IDs flow through the existing task request contract, while Local selections use the existing Ollama/GGUF generation APIs. Local user/assistant messages use the conversation-store API. The developer reports the focused provider-selector test and full Flutter suite (395 tests) passed. `flutter analyze` reports 116 issues, mostly informational, including one `unused_shown_name` warning; analyzer is not clean. These are user-reported local results, not assistant-executed. Real Desktop/provider inference E2E remains unverified; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Native model review consent invalidation (VALIDATION PENDING)

Editing the Hugging Face repository ID, pinned revision, or filename now invalidates the displayed review and download consent; those fields are locked during active review/download requests. This is a UI consent-state correction only and does not enable Runtime installation or model generation. Source commit: d99837e5770e7cffc1ef9e930cfc8f8837bb2905; local Flutter validation remains pending. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Details: docs/desktop/LOCAL_AI_SETUP_SCREEN.md; evidence status: docs/history/VALIDATION_LOG.md.

## 2026-10-24 — Runtime v2/catalog focused tests (USER-REPORTED PASS)

The developer reports 6 runtime catalog API tests and 4 trusted manifest v2 loader tests passed locally; backend inference compilation and `git diff --check` also completed without reported errors. The catalog regression verifies dependency/rollback metadata is preserved while candidates remain non-installable; loader acceptance is mocked in that API test, with separate loader tests for signature, replay and host validation. This does not close production trust configuration, replay-state packaging, installer lifecycle, activation/rollback, or real-model inference. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Strict Runtime Manifest schema dispatch (VALIDATION PENDING)

Runtime catalog JSON dispatch now rejects duplicate keys and non-finite numbers before choosing the v1/v2 trust loader. Added a regression test that duplicate `schema_version` values are rejected before either loader runs. Source commit: `351994afaf68fba8f4caca632121c4d79673e835`; test commit: `d92102c72bf7ad09ffc36c129963cf10f6ed4c94`. Local validation is pending; installer lifecycle and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Strict Runtime Manifest dispatch validation (USER-REPORTED PASS)

The developer reports 7/7 runtime catalog API tests and 4/4 trusted manifest v2 loader tests passed locally, with backend inference compilation and `git diff --check` also clean. The new duplicate-schema-key regression is covered. Production release trust, runtime installer lifecycle, activation/rollback and real inference remain unverified; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Runtime install-root symlink guard (VALIDATION PENDING)

RuntimeUpdateCoordinator now rejects a symlink at the configured install-root leaf before resolving the path, and rejects an existing non-directory root. Added test_symlinked_install_root_is_rejected_at_construction. Validation has not yet been run by the assistant. This does not address every ancestor-path race and does not enable runtime acquisition. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED; see docs/history/VALIDATION_LOG.md.

## 2026-10-24 — Runtime install-root guard validation (USER-REPORTED PASS)

The developer reports all 16 runtime updater tests passed, including the new symlinked-install-root regression; backend inference compilation and `git diff --check` also completed without reported errors. This is focused unit validation, not packaged runtime acceptance. Production trust, full path-race hardening, consent UI integration and real inference remain open. Evidence: docs/history/VALIDATION_LOG.md.

## 2026-10-24 — Runtime install directory permissions (VALIDATION PENDING)

Runtime updater source now rejects POSIX install-root and staging directories writable by group/other users and requests mode 0700 for a newly created install root. Added two permission regression tests. Source commit: 6c28e0081005090408162be0d8246c32288bca21; test commit: a252ead29ffc2dd6da1016b915a6a65f7d3c3e0c. Tests were not run by the assistant; developer validation is pending. Windows ACLs and all path TOCTOU risks are not covered. Production trust configuration, UI consent integration, runtime acquisition/rollback E2E and Native Inference / Phase 25.7 acceptance remain OPEN / NOT ACCEPTED. See docs/history/VALIDATION_LOG.md.

## 2026-10-24 — Runtime directory permission hardening validation (USER-REPORTED PASS)

The developer reports 18/18 runtime updater tests passed, including new shared-writable install-root and staging-directory regressions; backend inference compilation and `git diff --check` also completed without reported errors. Attribution is user-reported, not assistant-executed. This does not validate Windows ACLs, eliminate all path TOCTOU risks, enable runtime acquisition, or establish real inference. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Runtime catalog-to-installer boundary re-confirmed

Source audit recorded in `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`: the catalog-check endpoint verifies/reviews a configured signed manifest but is not an install endpoint; the traced Flutter service does not submit runtime-specific consent or invoke the updater; Hugging Face model artifact consent is a separate contract. The packaged runtime acquisition config remains `{}`. No acquisition was enabled and no tests were run by the assistant for this source-only audit. Details and attribution are in `docs/history/VALIDATION_LOG.md`. Runtime acquisition and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Runtime consent malformed-identity regression coverage (VALIDATION PENDING)

Expanded `backend/tests/test_runtime_update.py` to reject malformed consent identity fields (boolean/zero/float sequence, malformed or uppercase digests, and non-boolean approval). Test commit: `699c4a6b57fa189997f6752c598b04380ac6364a`. Validation remains pending: no local checkout was available and no associated GitHub workflow/status checks were found for the current HEAD. See `docs/history/VALIDATION_LOG.md` for exact commands and limits. Runtime acquisition remains disabled; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Runtime consent malformed-identity regression validation (USER-REPORTED PASS)

The developer reports 19/19 tests passed with `python -m unittest tests.test_runtime_update -v`; `python -m compileall -q api agent/inference tests` and `git diff --check` also completed without errors in the pasted terminal session. This is user-reported local evidence, not independently executed by the assistant. Production trust provisioning, consent UI integration, packaged runtime install/rollback E2E and real inference remain unvalidated. Runtime acquisition stays disabled; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-24 — Runtime install consent API contract (DESIGN ONLY)

Added `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md` defining the proposed typed consent request, exact manifest/candidate identity binding, fail-closed backend orchestration, response semantics, and implementation sequence for backend and Flutter. This is documentation only; no API route, consent UI, installer invocation, or runtime acquisition was implemented or enabled. Release-owned trust/replay lifecycle, shared fingerprint canonicalization, schema-v2 installer lifecycle, executable health-check/rollback policy, and packaged E2E remain open. No tests/builds were run for this documentation change. Runtime acquisition remains disabled; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — Full backend suite reported passing

Developer-provided local output reports `python -m unittest discover -s tests -v` completed with 2,000 tests run in 8.886 seconds and `OK (skipped=6)`. The developer also reports `python -m compileall -q api agent/inference tests` and `git diff --check` completed without output or reported errors. This is user-reported evidence, not a test run independently executed by the assistant. It validates the reported backend suite only; production runtime trust configuration remains empty/fail-closed, and real runtime acquisition, install/activation/rollback, Desktop integration, and GGUF generation through the Provider Router remain unproven. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — Runtime install operation persistence/cancellation validation (USER-REPORTED PASS)

The developer reports `tests.test_runtime_install_operations` passed 9/9 (including cross-manager persisted cancellation) and `tests.test_native_inference_api` passed 35/35. The developer also issued `python -m compileall -q api agent/inference tests` and `git diff --check`, with no errors shown/reported in the pasted terminal session. This is user-reported local evidence, not independently executed by the assistant. It does not establish crash-resume, UI restoration after navigation/relaunch, production trust provisioning, packaged runtime installation/activation/rollback, or real GGUF generation through the Provider Router. Runtime acquisition remains disabled by the empty/fail-closed trust config; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — Desktop runtime operation navigation recovery (VALIDATION PENDING)

The Native Inference service retains the active runtime-install operation UUID for the app process, and the screen attempts to reconnect to that operation after navigation/recreation. A service regression was added; Flutter tests and analyzer are pending. This does not restore operation state across full app restart, resume backend work after a crash, or enable runtime acquisition. Trust config remains empty/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — llama.cpp release-tooling focused validation (USER-REPORTED PASS)

The developer reports the focused suite for `test_audit_llama_cpp_build`, `test_inspect_runtime_artifact`, `test_prepare_runtime_manifest_v2`, and `test_sign_runtime_manifest_v2` passed: 13 tests in 0.337s, `OK`. This is user-reported local unit-test evidence. It does not establish reproducible builds, binary-to-source linkage, upstream provenance, real GGUF inference, or packaged runtime install/rollback. Runtime acquisition remains disabled/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

## 2026-10-25 — llama.cpp native runtime packager added (VALIDATION PENDING)

Added `backend/scripts/build_llama_cpp_runtime.py` and focused tests. The builder checks exact source revision, official origin, clean working tree and submodule state before a native CMake/Ninja Release build; it normalizes TAR.GZ metadata and refuses to overwrite existing output. It does not yet pin CMake/Ninja/compiler/SDK versions and therefore does not claim bit-for-bit reproducible binaries. Cross-compilation and Linux targets are not implemented. The assistant has not run the new tests or a native build; the required local command is in `docs/history/VALIDATION_LOG.md`. Source linkage, upstream provenance and runtime trust remain unverified; runtime acquisition remains fail-closed and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-25 — llama.cpp packager validation update (USER-REPORTED PASS)

The developer reports the focused packager/release-tooling suite passed: 18 tests in 0.928s, `OK`; syntax compilation and `git diff --check` completed without reported errors. This is local test evidence only; build-command tests use mocks and do not prove an actual native build. Toolchain versions, reproducible binaries, real GGUF inference, install/rollback E2E, source linkage, upstream provenance and runtime trust remain unverified. Runtime acquisition remains disabled/fail-closed; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. Details are in `docs/history/VALIDATION_LOG.md`.

## Provider credential regression validation — 2026-10-26

- Developer-reported local validation: 14/14 tests passed for `tests.test_provider_credential_resolver` and `tests.test_provider_secrets`; `compileall` and `git diff --check` reportedly completed without errors.
- The assistant did not execute the commands. This evidence is limited to the focused regression suite and does not prove all logs/telemetry are secret-safe.
- Continue from `docs/history/PROJECT_TASK_REGRESSION_LOG.md`; the Project/Task plan persistence audit remains open.

## Project restart recovery assertion — 2026-10-26 (VALIDATION PENDING)

- Replaced a tautological self-comparison with an expected initial-state assertion in `backend/tests/test_project_execution_restart_resume.py`.
- Commit: `d65f3b2d83d41858a2831f4c6fe7c171bb6e37bc`.
- Local focused tests, compileall, and `git diff --check` have not been run for this correction. Project/Task lifecycle acceptance remains open; see `docs/history/PROJECT_TASK_REGRESSION_LOG.md` and `docs/history/VALIDATION_LOG.md`.

## Project restart recovery validation — 2026-10-26 (USER-REPORTED PASS)

- Developer-reported local result: 24 focused tests passed in 0.041s for `tests.test_project_execution_restart_resume` and `tests.test_project_lifecycle_persistence`; targeted `compileall` and `git diff --check` returned without errors.
- The assistant did not independently execute the commands. This is unit-level evidence only; Project/Task API integration and real process-restart E2E remain open.
- Details: `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

## Project plan projection corruption regression — implementation committed, local validation pending — 2026-10-26

Added `backend/tests/test_project_creation_admission.py::test_reconciliation_replaces_corrupt_plan_projection_from_durable_control_plane`. It simulates a truncated JSON projection and checks that the existing reconciliation method restores the projection from durable Control Plane state without mutating the durable record. No production runtime code changed. Test commit: c1b10b2b2b189c1ddb86011df9bbdfaec88cffa5. Local unittest/compile/diff validation is pending; and Project/Task lifecycle acceptance remains OPEN.

## Project-plan reconciliation symlink boundary — focused test passed; broader checks pending — 2026-10-26

Added `backend/tests/test_project_creation_admission.py::test_reconciliation_rejects_symlinked_plan_projection_without_touching_target` on `main`. Developer-provided local output confirms `python -m unittest tests.test_project_creation_admission -v` passed 7/7 tests in 0.033s, `OK`; the assistant did not independently execute it. The six-module Project/Task suite, targeted `compileall`, and `git diff --check` remain pending for this revision. This is test-only; the existing WorkspaceManager guard is reused. and Project/Task lifecycle acceptance stays OPEN. Commit: `cd58bf58263e818f70d7ecf5b01045200d9d7058`. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

Added `backend/tests/test_project_creation_admission.py::test_reconciliation_rejects_symlinked_plan_projection_without_touching_target` on `main`. It verifies reconciliation rejects a symlinked `project-plan.json` and leaves the outside target unchanged. This is test-only; the existing WorkspaceManager guard is reused. Commit: `cd58bf58263e818f70d7ecf5b01045200d9d7058`. Local validation remains pending; and Project/Task lifecycle acceptance stays OPEN. See `docs/history/VALIDATION_LOG.md` and `docs/history/PROJECT_TASK_REGRESSION_LOG.md`.

## 2026-10-26 — Native runtime target profile integration (PARTIAL IMPLEMENTATION)

Runtime target detection now consumes the unified OS/CPU system profile in the v2 catalog path and reports normalized target dimensions from native-inference status. Added focused tests for macOS/Apple Silicon, macOS/Intel, Windows/x86-64, invalid profiles, and conservative CPU backend selection. This source change is committed, but local validation has not been run.

**Still blocked:** automatic compatible-version retrieval and managed installation are not enabled. The packaged runtime acquisition configuration remains empty, and no release-owned endpoint, production public signing key/trust domain, signed runtime manifest, or reviewed platform artifacts are provisioned. These are required to safely connect the existing v2 updater; no trust material or artifact URLs were fabricated. Native Inference remains OPEN / NOT ACCEPTED.


## 2026-10-26 — Durable Native Inference Runtime checklist added

Created [`docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`](docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md) as the persistent step-by-step checklist for runtime release/catalog/signing, secure backend configuration, installer lifecycle and recovery, engine discovery, model management, device/OS compatibility, and macOS Apple Silicon end-to-end acceptance. The checklist distinguishes implemented foundations from production prerequisites and developer-reported test evidence. Current status remains OPEN / NOT ACCEPTED: packaged acquisition config is empty and production trust inputs/artifacts plus clean-machine installation-to-inference evidence are still missing.


## 2026-10-26 — Runtime release runbook added (implementation step)

Added `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` with repository-specific steps for pinned llama.cpp source/build, artifact audit, unsigned manifest drafting, human review, Ed25519 signing, controlled publication, trust configuration, and release evidence. This documents the existing tools and explicitly preserves fail-closed behavior. No real build, signing, upload, production trust provisioning, or installation was executed; runtime release remains OPEN / BLOCKED on release-owned inputs.


## 2026-10-26 — macOS 15 Sequoia minimum support selected

The product decision is to support macOS 15 Sequoia and newer. The Xcode deployment target is explicitly set to 15.0 across all 12 build-configuration settings; the app's `LSMinimumSystemVersion` derives from that build setting. Validation of the permanent configuration is pending. The prior developer-reported 12/12 XCTest pass used a temporary 12.0 override and must not be counted as validation of the 15.0 target.


## 2026-10-26 — Desktop WebView string-lint cleanup (VALIDATION PENDING)

Targeted string-composition lint edits were committed directly to `main` in the two WebView bridge test files. Commits: `c95052bcc032c70e71de93c6acee3cd351f93cae`, `da55c0271acda6d1b53359c6f4e897006632e989`. The developer-reported 414/414 test pass and 23 analyzer info findings were from before these latest edits. Local validation is pending; rerun `flutter analyze --no-pub` and `flutter test` from `desktop/`. The four embedded-JavaScript escape findings remain untouched pending careful review.


## 2026-10-26 — WebView test lint validation update

The latest developer-provided local output reports 17 analyzer info findings (down from 23) and 414/414 Flutter tests passing. Remaining findings are four embedded-JavaScript string escape lints in `webview_bridge_service.dart` and thirteen string-composition lints in the semantic extraction test. These are user-reported results, not assistant-run validation. The terminal's `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false` messages have not been diagnosed.


## 2026-10-27 — Local-only Runtime distribution mode (SOURCE UPDATED; VALIDATION PENDING)

- User clarified the intended behavior: MYAGENT's runtime catalog downloads selected inference engines and installs them locally on the user's own computer. Local means install/execution destination, not offline-only operation.
- Status reports `runtime_distribution.mode=catalog_download_local_install` and `install_scope=user_device`. The intended catalog flow still fails closed until a trusted catalog endpoint/configuration is provisioned.
- The earlier `local_only` interpretation and offline-only setup guidance were incorrect and have been superseded. No runtime download/install or target-machine generation has been validated; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Embedded official runtime source catalog

Added an internal source policy for llama.cpp, a bounded read-only official release discovery module, and a native-inference endpoint for current-target candidate discovery. All discovered assets remain non-installable until independently represented in the trusted signed runtime manifest. Added focused unit-test source and discovery/trust-boundary documentation. Local validation has not been run by the assistant and is required. No production trust root, reviewed signed runtime artifact, or real install-to-generation evidence was provisioned; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Runtime discovery API tests and target-device validation gate

Added `backend/tests/test_official_runtime_discovery_api.py` and documented focused local test commands plus the pinned-source build, artifact inspection, signed-manifest publication, local install, and real GGUF generation acceptance gate. Tests were not executed: the assistant environment could not resolve `github.com` during a clone attempt. Developer-run tests and actual target-device E2E evidence remain required; Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — Developer-reported validation result

The developer ran the documented focused suite on macOS: 38 tests passed; `compileall` and `git diff --check` completed cleanly. Record this as developer-reported evidence, not assistant-run validation. Actual artifact build, signed release provisioning, clean-device installation, Metal execution and GGUF generation remain unverified. Continue by connecting reviewed source/release selection to signed-manifest preparation without weakening fail-closed trust. Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-10-27 — Current Mac toolchain assessment added (validation open)

- Added a read-only toolchain evaluation script that reports current Xcode/SDK and build-tool versions against the pinned candidate baseline without changing it.
- Developer-reported environment differs from the lock and lacks CMake/Ninja. The script has not been run by the assistant; this is not independent local validation.
- No engine build, CoreML/Metal smoke test, app packaging, signature or readiness acceptance is claimed. All engines remain `not_packaged`; Phase 25.7 remains OPEN / NOT ACCEPTED.
- Next: run the report on the target Mac, then build and smoke-test each pinned engine under a reviewed candidate toolchain. Do not promote the baseline before all gates pass.


## 2026-10-27 — GGUF execution gate hardened (validation pending)

- The GGUF generation API now fails closed with `BUNDLED_RUNTIME_NOT_VERIFIED` until app-bundle provenance, signature/digest verification, and real generation evidence are available to the backend.
- Added regression tests for the adapter not being invoked and request-shape validation. Ollama remains independent and unchanged.
- Implementation commit: `7bb5adc22902a4560f70946634b9697927c0a5ea`; test commit: `c56423c72732f607c110165fc15b1f1126a22627`.
- Local tests were not run. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.


## 2026-10-27 — ممیزی fail-closed بستهٔ macOS اضافه شد (اجرای محلی باز)

- اسکریپت read-only `desktop/macos/InferenceEngines/scripts/verify-bundle.sh` برای ممیزی یک فایل `.app` ساخته‌شده اضافه شد.
- اسکریپت وجود شواهد داخل bundle، تطابق inventory و source revision، digestهای واقعی، پرچم‌های پذیرش، امضای کدهای تو‌در‌تو، معماری arm64 و وابستگی‌های آشکار Homebrew را کنترل می‌کند؛ readiness را تغییر نمی‌دهد.
- اسکریپت روی مک اجرا نشده و ساخت/staging چهار موتور همچنان پیاده‌سازی/اعتبارسنجی نشده است. انتظار fail تا زمانی که artifactهای واقعی و شواهد smoke test موجود شوند عمدی است.
- Native Inference / Phase 25.7 همچنان OPEN / NOT ACCEPTED؛ جزئیات در `desktop/macos/InferenceEngines/README.md` و `docs/history/VALIDATION_LOG.md`.

## 2026-10-28 — قرارداد Local AI Setup برای handoff پیاده‌سازی

- قرارداد canonical با جزئیات کامل در `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md` ثبت شد؛ برای scope، رفتار دقیق UI، providerها، دانلود/cancellation، امنیت و acceptance criteria این سند باید پیش از implementation خوانده شود.
- مرجع UI: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`. Project Context و Validation/Changelog نیز sync شده‌اند.
- وضعیت: CONTRACT RECORDED; IMPLEMENTATION NOT STARTED; Phase 25.7 OPEN / NOT ACCEPTED.



## 2026-10-28 — Local GGUF import source implementation

- Added streamed local GGUF import from the desktop file picker to the managed model store, including bounded size, GGUF metadata inspection, hash reporting, temporary cleanup, and no-overwrite publication.
- Source commit: `2fe375dec54bde272ba9f12934512b6ca45f1a49`. Local backend/Flutter validation remains pending. Phase 25.7 remains OPEN / NOT ACCEPTED. See `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`.

## 2026-10-29 — Ollama public discovery endpoint correction (SOURCE UPDATED; VALIDATION PENDING)

- Local diagnostics provided by the developer showed the original `ollama.com/search` endpoint returning HTTP 403, while `registry.ollama.com/search` returned HTTP 200 with an HTML search page.
- Updated `OllamaPublicCatalog` to fetch from the accessible registry host and added a regression test for the configured endpoint. Canonical model detail links remain `ollama.com/library/...`.
- Backend tests and live API pagination/search have not yet been run after this change. Status remains PARTIAL / NOT ACCEPTED until local validation confirms non-empty catalog results.


## 2026-10-29 — Ollama public catalog API validation (focused PASS)

- Developer-reported focused backend suite passed: 35 tests across `tests.test_model_catalog` and `tests.test_native_inference_api`.
- Live local API requests returned HTTP 200 with eight results each for `q=llama`, `limit=8`, `offset=0` and `offset=8`; the second page contained distinct results.
- Both pages retain `download_started=false` and `generation_enabled=false`.
- Status for this slice: focused catalog/API validation passed based on developer-provided output. Overall Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED pending broader lifecycle and real in-app inference evidence.


## 2026-10-29 — Model download UI feedback fixes

- Hugging Face discovery cards now clearly expose the `Review & download` action while preserving mandatory artifact metadata review and explicit consent before download.
- Ollama discovery now displays in-progress, success, and error feedback beside the download action. This improves observability but does not by itself prove that the local Ollama daemon is reachable or that a model pull succeeds.
- Source commits: `39b30f70bd395077290e16318fc906da591e656c`, `d474b3b745c6a09ae12b20dc82d4835bc3af540a`.
- Validation: PENDING local Flutter tests/analyze/build and real Ollama pull smoke test. Overall Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-10-30 — Hugging Face package lifecycle source update

- Package download now verifies every GGUF artifact's bounded metadata before publishing the completion marker; inventory exposes parsed metadata without claiming runtime readiness.
- Per-package task journals persist task state. Backend restart restores active tasks as interrupted and leaves partial bytes available for a retry.
- Added restart-recovery regression source. Local tests/build/integration were not run; status remains PARTIAL / NOT ACCEPTED.
- Canonical detail: docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md; validation gate: docs/history/VALIDATION_LOG.md.


## وضعیت نهایی این نوبت — 2026-10-30

- آخرین تغییرات package lifecycle مستقیماً روی main ثبت شده‌اند؛ head پیش از این sync مستندات: a48742ef3cf8705c83e00ab13803a8321c59058d.
- تکمیل package اکنون به SHA-256/size verification و GGUF metadata parsing محدودشده وابسته است؛ inventory متادیتای parseشده را نشان می‌دهد اما Ready/generation را فعال نمی‌کند.
- task journal پایدار و bounded است؛ recovery پس از restart، ورودی‌ها و symlinkها را validate می‌کند و taskهای فعال را به حالت interrupted برمی‌گرداند، با حفظ partial bytes برای retry.
- آزمون‌ها و validation محلی برای این batch اجرا نشده‌اند. وضعیت PARTIAL / NOT ACCEPTED است. UI/Flutter integration، تست‌های API و E2E واقعی چندفایلی و real generation هنوز نیازمند validation هستند.


## 2026-10-30 — Local AI Setup header refinement

- All five destination titles are displayed in the top header row alongside the icon-only back control; Discovery retains its provider filter at the trailing edge. Local Flutter validation and visual verification remain pending.


## 2026-10-30 — Local AI Setup sidebar styling

- Local AI Setup navigation now follows the home AgentSidebar button dimensions, spacing, active/inactive color treatment, and glow. Five section-specific icons and the same top brand/divider treatment were added. Local Flutter validation remains pending.


## 2026-10-30 — Local AI Setup sidebar icon and alignment refinement

- Discovery Models now uses the `travel_explore_rounded` icon; Downloaded Models uses `inventory_2_rounded` to better communicate model catalog discovery and the local model inventory.
- Removed the Local AI Setup rail's top `M` mark and divider; vertically centered all five navigation buttons while preserving sizing, spacing, colors, tooltips and selection behavior.
- Source commits: `1d96485f2810d83825cd7e7d71d658b2aa08cfd8`, `875abcd8a199b9e927fd6b095da6d1621d2ea630`.
- Local formatting, analyzer, tests, macOS build and visual verification are pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-10-30 — Local AI Setup sidebar icon reference correction

- Discovery Models uses a magnifying-glass search icon with a small sparkle overlay; Downloaded Models uses a circular download-arrow icon, reflecting the supplied visual references. Existing rail alignment, button sizing, colors and navigation behavior are preserved.
- Source commit: `3744cf7457fc1e89cad70f81410fe1e4d7bca6e8`.
- Dart formatting, Flutter analyzer/tests, macOS build and visual verification remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-10-30 — Compact inference-engine inventory

- Bundled inference-engine cards are now smaller and displayed in a responsive wrapping grid rather than a nested horizontal scroller. The grid uses shrink-wrap layout and does not scroll independently; the overall page retains its normal vertical scrolling where content requires it.
- Engine inventory and readiness/verification semantics are unchanged. Source commits: `de2f0c07925cfc46ec5b2cd3066cc035c76bead7`, `661d1ce6cfcb84381be0eb999a6e80529abfe13a`.
- Local formatting, analyzer, tests, macOS build and visual verification remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-10-30 — Inference-engine card detail and truthful lifecycle status

- Increased bundled engine card dimensions to provide readable descriptions and metadata in the responsive grid. Cards show purpose, pinned version, acceleration backend, signature/digest verification, smoke-test state and any manifest note.
- Status labels now reflect the actual lifecycle (currently `NOT PACKAGED`) instead of implying every engine has merely failed a generic verification check. No Ready state is fabricated; the bundled manifest still declares no packaged artifacts and no completed verification/smoke test.
- Source commit: `4d2c7d69864fad4fee04fa45cfec08906b6e6a55`. Formatting, analyzer, tests, macOS build and visual verification remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-10-30 — Discovery Models search toolbar compacted

- Discovery search field now occupies 25% of the available toolbar width. Search catalog and Recommend for this device are compact icon-only outlined actions alongside it, with tooltips and existing loading/disabled behavior retained. Enter still submits search.
- Source commit: `15e917999061b7abcee429b0ea6112e932608626`.
- Dart formatting, analyzer, tests, macOS build and visual verification remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-10-30 — Discovery search field height alignment

- Discovery Models search field now has a 40 px height matching both adjacent 40×40 icon buttons; text is vertically centered. The quarter-width layout and callbacks remain unchanged.
- Source commit: `12a2471ac2f7108dcbb290dde3ceb48bd1737d73`.
- Formatting, analyzer, tests, macOS build and visual verification remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-10-30 — Discovery search field visual sizing correction

- Corrected the overly thin search input by restoring 10 px vertical padding and setting its outer height to 44 px. Adjacent icon buttons are now 44×44 px. The search input remains 25% of available toolbar width.
- Source commit: `f0122bfd33c66a761fbfc450e023eec5f23419e6`. Formatting, analyzer, tests, macOS build and visual verification remain pending.

## 2026-10-30 — Discovery search controls enlarged

- Discovery Models search field outer height and both adjacent icon buttons are now 52 px; vertical input padding is 14 px. Search width remains 25% and behavior is unchanged.
- Source commit: `914ba99af32712fb348a1971e4bb2fa599853375`. Formatting, analyzer, tests, desktop build and visual verification remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-10-30 — Discovery model cards glass treatment

- Discovery Models and its recommendation-filter grid now use frosted-glass model cards: translucent layered gradient, subtle highlight and 14 px backdrop blur.
- The shared grid exposes an explicit style flag; Downloaded Models retains its previous opaque surface. Card data, compatibility indicators, actions and pagination are unchanged.
- Source commit: `cce6db954d4f02e0e5bdbd629cd83080aa8ed840`. Local Dart formatting, Flutter analyzer/tests, macOS build and desktop visual verification remain pending; status is SOURCE UPDATED / VALIDATION PENDING.

## 2026-10-30 — Downloaded Models glass card treatment

- Downloaded Models now opts into the same shared frosted-glass model-card treatment as Discovery Models: translucent layered gradient, subtle highlight and 14 px backdrop blur.
- Inventory content, selection behavior, compatibility indicators and pagination are unchanged.
- Source commit: `20f9bb0c8296d0314338c16b69dbe094a7624cd5`. Local Dart formatting, Flutter analyzer/tests, macOS build and visual verification remain pending.



## 2026-10-30 — Discovery task label solid-color refinement

- Discovery model task labels use an opaque darkened fill from the semantic task color, near-white same-hue text, rounded corners and compact padding; border and translucent/glass treatment are removed.
- Added regression assertions for opaque fill and text contrast. Dart formatting, Flutter tests/analyzer, macOS build and visual verification have not yet been run. Status: SOURCE UPDATED / VALIDATION PENDING.

## 2026-10-30 — Discovery task labels: compact jelly treatment

- Discovery task labels now wrap their text rather than stretching across the card, with compact padding on every side. Their semantic colors are more vivid and use an opaque two-stop glossy/jelly gradient plus a restrained colored shadow; text is less white and more hue-matched. No border is used.
- Regression assertions cover the opaque gradient and text contrast. Dart formatting, Flutter tests/analyzer, macOS build and visual verification remain pending. Status: SOURCE UPDATED / VALIDATION PENDING.


## 2026-10-31 — Discovery card hardware compatibility indicator (SOURCE UPDATED; VALIDATION PENDING)

- Discovery model cards now show Compatible in green or Not compatible in red instead of Unknown compatibility. Device-match results reuse backend RAM/storage fit metadata; regular catalog cards check the supported desktop OS and compare estimated model memory requirements with the host's reported RAM budget.
- Source commit: `4499608dfef2e534726bfaa65603a8ce178a8527`.
- Local Dart formatting, Flutter tests/analyzer, macOS build, and visual verification remain pending.


## 2026-10-31 — Neon compatibility label refinement

- Discovery cards retain neutral borders; compatibility is communicated only by the Compatible / Not compatible text, in vivid neon green/red with glow styling. The status icon was removed.
- Source commit: `980c0c5dabe6980fa9af188ab2805d7b92ded69d`; validation pending.


## 2026-10-31 — Three-level Discovery hardware compatibility (SOURCE UPDATED; VALIDATION PENDING)

- Discovery model cards now distinguish Compatible, Difficult to run, and Not compatible. Difficult to run means the estimated requirement exceeds the normal RAM budget but is within a 1.5× physical-memory pressure ceiling; startup may rely on swap and can be very slow or fail.
- Processor/CPU and GPU/Metal capabilities are acknowledged as performance factors, not extra memory capacity. Chip-specific performance scoring is deferred until reliable benchmark/profile data is available.
- Source change: `desktop/lib/screens/native_inference_screen.dart`. Flutter validation and visual verification are pending.


## 2026-10-31 — Settings hub navigation (SOURCE UPDATED; VALIDATION PENDING)

- The Settings sidebar action now opens a dedicated hub with a centered portrait-oriented card and three icon-led destinations: Providers, Local AI Setup, and Workspace Location.
- Added a dedicated Workspace Location screen using the existing WorkspaceService configuration and folder-picker operations. ProviderPanel is now focused on provider management.
- Source commits: route `03e6f4f5923538cb6dae57e2d70285032cc4582f`; Settings hub `4f8102c4f595c527446a71b7648663d8cc995a66`; ProviderPanel cleanup `e1688a7d078670f783558188dd9aaeb7f4ce84b5`.
- Local Flutter formatting, tests, analyzer, macOS build, and visual verification remain pending.


## 2026-10-31 — Correct Providers screen navigation title (SOURCE UPDATED; VALIDATION PENDING)

- Changed only the nested Providers screen AppBar title from `Settings` to `Providers`. The Settings hub title and the existing `Navigator.maybePop` back action are unchanged.
- Source commit on `main`: `d6a70bf481259476bc6a738234ea4fd3ba574b03` (`desktop/lib/screens/provider_panel.dart`).
- Flutter formatting, focused/widget tests, analyzer, macOS build, and visual verification have not been run in this environment.


## 2026-10-31 — Remove Try a local model from Downloaded Models (SOURCE UPDATED; VALIDATION PENDING)

- Removed the entire `Try a local model` section from the Downloaded Models page. The page now renders only the downloaded-model inventory; other Local AI Setup destinations and the model inventory actions are unchanged.
- Source commit on `main`: `75aba0158ee7f9d5e9618ab7627ee439f0661075` (`desktop/lib/screens/native_inference_screen.dart`).
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and desktop visual verification have not been run in this environment.


## 2026-10-31 — Refine main chat composer model controls (SOURCE UPDATED; VALIDATION PENDING)

- Reduced the black prompt composer width relative to its surrounding glass frame and reduced its default/maximum text-entry height and vertical padding.
- Moved the active provider/model dropdown into the black composer control row beside Computer Use. Removed the provider refresh button and its unused callback from the AgentHome UI contract.
- Replaced the bolt-row caption with `Chat with powerful cloud and local ai models`.
- Provider labels now omit common model artifact extensions (`.gguf`, `.ggml`, `.bin`, `.safetensors`, `.onnx`, `.pt`, `.pth`) and known library/format suffixes/prefixes while retaining the provider ID for routing.
- Source commits: main chat UI `5c6b92c5df3d9e8279eb9847195be7c5c3c194d1`, label normalization `1c8489af86707a67a34fc410bacc9655f844b7e2`, responsive selector placement `a2d59d1e0d3fc8af1016269ab4c2b9bb6a2162d9`; widget test `bc2900f4f75db79c92dd245a7c300ed37c7df09a`.
- Flutter formatting, focused widget tests, analyzer, full tests, macOS build, and live desktop visual verification have not been run. Status: SOURCE UPDATED; VALIDATION PENDING.


## 2026-10-31 — Remove home header connection controls (SOURCE UPDATED; VALIDATION PENDING)

- Removed the Connected/Offline status and adjacent refresh button from the home screen header; the MYAGENT brand remains.
- Removed the now-unused header health-check state/method and HTTP import. Existing backend request, task, and conversation error handling is unchanged.
- Source commit: `c13372eda7eb23b95248ce26428df58664d66e57`; focused widget test commit: `25e810c86b5ddae8c31dd7030ea33ff3d479e569`.
- Local Dart formatting, focused/full Flutter tests, analyzer, macOS build, and visual QA have not been run; validation remains pending.

## 2026-10-31 — CU-01 — Chat Composer and Backend request-intent wiring

- Composer Computer Use state is now owned by AgentShell and controlled by AgentHome; the web-search toggle retains its prior local behavior.
- Provider-backed Chat sends the explicit `computer_use_enabled` boolean (default `false`) with the selected provider and conversation ID. The one-turn value is captured and reset after submission; new/opened conversations reset it as well.
- When the selected provider is Local and Computer Use is enabled, Chat refuses the send with an explanatory message. The Local inference path is intentionally not modified in CU-01.
- Backend rejects non-boolean values and requires exactly one selected provider when enabled. The flag is stored in RequestState and propagated through deferred TaskRunner execution. No proposal, approval, OS action, or Workspace execution path is invoked by this batch.
- Workspace non-regression is binding: this change adds a Chat request path only; no Workspace Computer Use runtime, adapter, policy, or execution code was changed.
- Source commits: `23b067ff9c05fc674fbabde8779f21a8476ef2e9`, `df5f98c31e9091646a8f221d6a2e275945d9bd1b`, `1f0a57093fef914576a402b7402434914eec6c35`, `2341dab6445b64a898639da041158c14c5736f63`, `b2f226278f933f5f69cda0f17ff213844501a39e`, `b1c58f824d18afbee9d98b26cda6852c47766435`, `fa73d95ba32843f28b1a4890e6838f8181bec095`, `1af590883ff0c06e6fc087afcdec5b50f47f3a96`, `f6d4b9703abb5f9ecd642af95df8278155f83ee5`, `557f29f1f1a0284853cbeb97ebb35f2898d50fff`, `223c9e36903e06b14d9996d43acfcd44a8d94582`.
- Local validation: NOT RUN. Focused Backend/Flutter tests, full suites, analyzer, macOS build and explicit Workspace Computer Use regression checks remain required. No PASS is claimed.
- Canonical contract: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; ADR-069 remains the architecture decision.

## 2026-11-01 — CU-04C focused validation update

- Cancellation/admission Backend tests: **18/18 PASS** (developer-reported); `python -m compileall agent api tests` completed without errors.
- Auth-aware BackendSupervisor Flutter tests: **3/3 PASS** (developer-reported) after test fix commit `d2320fc631aa1451207a7d6b152011b5a0c48999`.
- Full Flutter suite must be rerun; previous full-suite failures in this test file predate the fix. macOS acceptance and cooperative OS cancellation remain open. CU-04C is PARTIAL / NOT ACCEPTED; OS execution remains disabled.
- Details: `docs/history/VALIDATION_LOG.md`; next gates: `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`.


## 2026-11-01 — Computer Use focused Backend regression validation (USER-REPORTED PASS)

- Developer-reported local commands from `backend/`: `python -m unittest tests.test_computer_use_approval_api -v` (**13/13 PASS**) and `python -m unittest tests.test_native_inference_api.LocalComputerUseEnvelopeApiTests -v` (**6/6 PASS**); 19/19 focused tests passed in total.
- Regression fixture fixes are on `main`: `caf28671e5ebf96b58ad87fe5939f4589d6f9885` and `9feb551221dd9fa29c8a08a175ad52cb728a57a3`. Production security and OS execution boundaries were not weakened.
- This is focused Backend validation only; full Backend validation, compileall, model-backed E2E, Flutter/macOS acceptance, and Workspace non-regression are not established by these commands. Computer Use OS execution remains disabled and CU-04C remains PARTIAL / NOT ACCEPTED.
- Details: `docs/history/VALIDATION_LOG.md`; change summary: `docs/history/CHANGELOG.md`.


## 2026-11-01 — Computer Use / Native Inference integrated regression validation (USER-REPORTED PASS)

- Developer-reported integrated test command from `backend/` covered:
  `tests.test_agent_container_computer_use_composition`,
  `tests.test_computer_use_contract`,
  `tests.test_macos_computer_use_adapter`,
  `tests.test_computer_use_execution_use_case`,
  `tests.test_computer_use_approval_api`,
  `tests.test_native_inference_api`, and
  `tests.test_request_state_persistence`.
- Result: **98/98 PASS**, unittest `OK`, elapsed **2.946s**.
- This is an integrated Computer Use / Native Inference regression batch, not the full Backend suite or product acceptance. OS Action execution remains disabled; CU-04C remains PARTIAL / NOT ACCEPTED.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Request lifecycle / TaskRunner focused validation

- Developer-reported isolated Backend regression batch: **49/49 PASS** across TaskRunner composition, Request Lifecycle, response contract, RequestWorker lifecycle and reliability (1.432s). The test runner used a temporary RequestStore to avoid collisions with persistent local request data.
- Developer-reported `python -m compileall agent api` completed without errors. This is focused subsystem validation only; full Backend/product acceptance remain outstanding. Details: `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Integrated Computer Use / Native Inference / Request Lifecycle validation (USER-REPORTED PASS)

- Developer-reported integrated Backend test run covered 12 modules spanning Computer Use composition/contracts, macOS adapter boundaries, execution use case, approval API, Native Inference API, request persistence, TaskRunner composition, request lifecycle/response contracts, and RequestWorker lifecycle/reliability.
- Result: **147/147 PASS**, unittest `OK`, elapsed **4.445s**. The test runner patched the default RequestStore path to a fresh temporary directory to avoid collisions with persistent local request data.
- Test-only fixture correction commit: `36f53fdd1ca6637e1cda8ca37320d92fa447a470` transitions the relevant request to `queued` before testing cancellation.
- Developer-reported `python -m compileall agent api` completed without errors.
- This is integrated focused Backend validation only; full Backend/product acceptance, Flutter/macOS acceptance, model-backed E2E, and Workspace non-regression are not established. Computer Use OS execution remains disabled; CU-04C remains PARTIAL / NOT ACCEPTED.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-01 — Batch 2 cancellation integration local validation

- Developer-reported Backend focused tests: **41/41 PASS** across `test_local_inference_cancellation`, `test_task_api_cancellation`, and `test_native_inference_api`; `python -m compileall agent api tests` completed without reported errors.
- Developer-reported Flutter focused tests: **63/63 PASS** across `native_inference_service_test.dart` (26), `task_service_test.dart` (35), and `agent_home_cancellation_test.dart` (2).
- `flutter analyze`: 34 warning/info findings; analyzer follow-up remains open. No clean analyzer result is claimed.
- Evidence source is developer-provided terminal output; no local commands were run by the assistant. Full-suite/macOS/device acceptance and Workspace regression are not established. Computer Use OS execution remains disabled.
- Detailed validation record: `docs/history/VALIDATION_LOG.md`.


## 2026-11-02 — llama.cpp Dolphin model-backed generation locally exercised (USER-REPORTED PASS)

- The pinned macOS candidate `llama-cli` loaded the developer's existing `~/.myagent/models/dolphin3-ollama.gguf` (GGUF v3, 292 tensors, 77 metadata entries, 4.58 GiB; runtime `Q4_K - Medium`) and generated non-empty text. A separate interactive session also handled a second prompt.
- Developer-supplied verbose output shows MTL0 KV-cache placement, MTL0 compute allocation, and Metal kernels compiled/loaded; reported generation throughput was about 19.9–20.2 tokens/s. Exact model weight-layer offload count is not established by the excerpt.
- This is a focused user-reported model-backed smoke test, not full performance/quality validation or product acceptance. Candidate remains NOT ACCEPTED; app staging/signing/notarization and readiness promotion remain open. Qwen 27B NVFP4 remains untested. Details: `docs/history/VALIDATION_LOG.md` and `docs/protocols/MACOS_INFERENCE_ENGINE_BUILD_AUDIT.md`.


### Supplemental result — Dolphin 33/33 GPU-layer offload confirmed (2026-11-02, USER-REPORTED)

- Follow-up verbose-log lines explicitly report `offloaded 33/33 layers to GPU`, including 31 repeating layers and the output layer. The same log reports a 4403.50 MiB MTL0-mapped model buffer and a 281.82 MiB CPU-mapped model buffer.
- This confirms full model-layer offload to Metal for the tested Dolphin run on the Apple M4 candidate. It does not imply all runtime allocations are GPU-resident or establish support for Qwen NVFP4. Candidate remains NOT ACCEPTED pending remaining product acceptance gates. See the validation log and macOS inference build audit.


## 2026-11-02 — macOS Xcode candidate staging path audited; packaged-app test is next

- Repository source already wires `Stage Inference Engine Candidates` into `Runner.xcodeproj` after Python Backend packaging and before outer-app signing. The stage script verifies and signs the three current candidate executables, creates an interim inventory with readiness false, and refuses to overwrite an existing payload. README documentation was corrected; no code behavior change was needed for this step.
- The Xcode phase must receive the exact candidate path via `MYAGENT_ENGINE_CANDIDATE_ROOT` because more than one local candidate may exist. Release fails closed without a candidate; Debug may proceed without one but keeps Native Inference unavailable.
- Packaged Backend receives the actual app bundle path; bootstrap resolves only the bundled `llama-cli`, and the GGUF API verifies the staged inventory, source pin, digest, signatures and arm64 before execution. Native Inference UI supports importing an existing GGUF into managed storage without moving/deleting the original.
- Next local validation: build into a fresh isolated output directory with the exact candidate path; inspect the staged payload and outer/nested signatures; launch that fresh app; import the existing Dolphin GGUF and generate a short response from the Native Inference screen. This source audit is not build/test evidence. The two-engine candidate remains NOT ACCEPTED, and the four-engine release audit/readiness remain open.


## 2026-11-02 — Batch 3 Execution Result & Observation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Batch 3 source commits on `main`: `b0eef5163da0820708bfdd5d861705c4405538cf`, `1daec73e336581a4331770067a51a9894065c828`, `5ef99609bd51ade3b0391cdd45541c64058befff`, `548779ed1a15f7e2ab47ddc1fbed44002ffeda70`, and `2bc5ae8c8708c29b346997aaa717520d3fca9f40`.
- Successful Action result data is durably persisted with execution-ID fencing and a 9 MiB canonical JSON bound. Authenticated Execute/Status responses include execution ID, result data and execution timestamps. Desktop proposal cards render structured result fields and bounded PNG READ_SCREEN observations.
- Approval Store tests were added for persistence round-trip and invalid/oversized result data. Local tests, compileall, Flutter format/tests/analyzer, macOS permission/capture checks and Workspace regression have NOT been run for this batch.
- Execution API remains explicitly disabled (`enabled=False`). Batch 3 is **SOURCE UPDATED / VALIDATION PENDING**, not accepted.
- Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/roadmap/CU-04C_EXECUTION_RUNTIME.md`, and `docs/history/VALIDATION_LOG.md`.


## 2026-11-03 — CU-BD-03B capability-matrix test correction (LOCAL REVALIDATION PENDING)

- Corrected `backend/tests/test_computer_use_adapter_hardening.py` to include `ComputerUseAction.IMPORT_PAYLOAD` in the macOS supported-capability expectation, matching the adapter's implemented capability.
- Test-only change; no production behavior or activation flag changed.
- Commit: `75d02ac42179835d20a3b3656ce7ed09478a9523`.
- The developer-reported pre-fix full Backend run had 2,266 tests, 1 failure and 10 skipped; the only failure was this stale expected-set mismatch. Post-fix focused/full tests, compileall and diff-check remain pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-03 — CU-BD-03B Preview visual confirmation (USER-REPORTED PASS)

- Developer confirmed the real Preview window opened and visibly rendered the red-and-blue checkerboard PNG fixture. The earlier visual-confirmation item is now closed.
- Combined developer-reported evidence: focused Backend tests **57/57 PASS**, `python -m compileall agent api tests` and `git diff --check` clean; real macOS Preview smoke **1/1 PASS** (0.294s), managed staged bytes matched the fixture, Preview registered the PNG document, and the developer visually saw the image.
- Evidence is developer-supplied; no local execution is claimed by the assistant.
- Scope: this confirms the tested PNG-to-Preview path only. CU-BD-03B remains PARTIAL / NOT ACCEPTED pending payload lifecycle/terminal cleanup integration, post-capability-matrix-fix full Backend regression, and Workspace non-regression. Computer Use flags remain `enabled=False`, `execution_enabled=False`.
- Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-03 — CU-BD-03B terminal source-payload cleanup integration (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- The developer visually confirmed the earlier Preview smoke: the real Preview window opened and rendered the red-and-blue checkerboard. This closes that smoke's human visual-confirmation sub-gate only.
- Source is committed directly to `main`. `RequestStateManager` now invokes an injected cleanup callback after durable terminal transitions for opted-in Computer Use requests; the callback runs outside the admission/cancellation lock. AgentContainer binds it to source-payload cleanup, 
- Staged target-application copies are deliberately retained until the 300-second TTL because `open -a` completion does not prove asynchronous app consumption is finished. The existing 30-second expiry sweep removes expired staged copies. Source payload bytes are removed at request terminal.
- Failed unlink operations keep their records available for in-process retry; the existing 30-second sweep retries failed terminal cleanup callbacks. Expired source payload references fail closed. Payload records and temporary roots are process-local, so abrupt-crash orphan discovery across process restarts remains open. Callback errors are logged and do not roll back terminal Request state.
- Added regression tests for completion/failure/cancellation, interrupted-request recovery, cleanup callback failure, composition wiring, request isolation, unlink retry and TTL expiry behavior.
- **LOCAL VALIDATION PENDING:** focused lifecycle/payload/transfer/composition/request-worker tests, `python -m compileall agent api tests`, `git diff --check`, full Backend discovery, and a rerun of the real Preview smoke against this branch. No PASS is claimed for the new source batch.
- CU-BD-03B remains **PARTIAL / NOT ACCEPTED**. Keep `enabled=False` and `execution_enabled=False`.
- Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-03 — CU-BD-04 Desktop ingress source update

Local Ollama Chat now connects the request-bound macOS selected-window capture flow to the explicit disclosure approval boundary. Flutter carries opaque references only; image bytes remain in Backend. GGUF, WebView/remote Provider and file-picker ingress are not supported in this slice. Source implementation is committed on main; all local validation and macOS permission checks remain pending. Feature gates remain disabled.


## 2026-11-03 — CU-BD-04 file ingress source update

Desktop Chat can now use an explicitly selected PNG/JPEG file or selected macOS application window as inbound Computer Use data. Both paths stage opaque request-bound payloads and require explicit disclosure approval before Local Ollama receives the image reference. Backend streams and bounds file uploads to 8 MiB and validates MIME/signature and exact destination. GGUF and remote/WebView Providers remain unsupported. Tests are added but not run; feature gates remain disabled.


## 2026-11-04 — ADR-073 Batch 6 full Backend regression validation PASS (DEVELOPER-REPORTED)

- Full Backend discovery from `backend/`: **2,354 tests passed, 11 skipped, 0 failures/errors** (12.370s), reported by the developer.
- `python -m compileall agent api tests` completed successfully; `git diff --check` produced no reported errors.
- This confirms the full Backend regression rerun after correcting stale image-era test assumptions and retired screenshot-module expectations. No runtime media ingress or feature gate was re-enabled.
- Scope remains limited to Backend regression validation. Flutter format follow-up, packaged macOS build/TCC permissions and live Local Ollama E2E remain open; do not mark Batch 6 or ADR-073 fully accepted. Keep `enabled=False` and `execution_enabled=False`.


## 2026-11-04 — Desktop Dart formatting alignment

- Developer ran `dart format lib/main.dart` in the `desktop/` directory and reported **Formatted 1 file (0 changed)**.
- The local diff supplied for review contained only the formatter's line-wrap change to the fallback backend-startup error message. Applied the exact line-wrap to canonical `desktop/lib/main.dart` on `main`: `c7b676fcf4250c63238bc6347d37f03eb70114db`.
- No runtime behavior changed. The developer's local modified/untracked `backend/data/` files are preserved runtime/test artifacts; do not remove/reset/stage them indiscriminately.
- This resolves the identified formatting discrepancy, not overall Batch 6 acceptance. Packaged macOS/TCC validation and live Local Ollama E2E remain outstanding; feature gates stay disabled.


## 2026-11-05 — ADR-075 FOCUS_APPLICATION / OBSERVE_UI_TEXT targeted validation PASS

- Developer pulled `main` at `49ecab793077973d6dd3f0fb63b5e4318a1e1cf3` and reported **82/82 PASS** across the application-intent, approval API and macOS adapter unittest suites from `backend/`.
- `python -m compileall agent api tests` and `git diff --check` completed without reported errors.
- `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` was unset. This is targeted validation of FOCUS_APPLICATION and OBSERVE_UI_TEXT only; ADR-075 remains in progress and no live Computer Use or full ADR-073 acceptance is claimed.
- Full evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-05 — ADR-075 OBSERVE_UI_TEXT snapshot integration (LOCAL VALIDATION PENDING)

- Connected successful macOS Accessibility observations to the shared request-scoped Snapshot Registry. The result returns an opaque `observation_ref` bound to the active request and exact app/focused window.
- Added optional AX geometry (`bounds`) and explicit `editable` metadata. Missing geometry is unknown, never guessed; secure fields remain redacted/non-editable. Snapshot storage remains bounded, in-memory and short-lived.
- Added tests for observer schema, geometry/editability and adapter handoff; local Python/Swift validation remains pending.
- Architecture clarification (superseded by the 2026-11-05 ADR-075 scope decision): `OBSERVE_UI_TEXT` is not the universal local evidence API. IDE, filesystem/workspace, terminal/process and local-application sources need dedicated adapters and a common provenance-bearing evidence contract. Browser and website information remain outside Computer Use and belong to Web Search. Keep Computer Use gates disabled.


## 2026-11-05 — ADR-075 live macOS Accessibility smoke

- Developer-reported opt-in TextEdit smoke: **14/14 observer tests PASS**, including live macOS Accessibility observation; 0 failures/errors (2.084s). Text-only observation returned at least one element; no image/screenshot payload was produced.
- This validates the TextEdit observer smoke only. No UI action dispatch, approval-to-dispatch path, packaged-app TCC acceptance or ADR-073 E2E acceptance is implied. Computer Use execution gates remain disabled.
- Exact evidence and command: `docs/history/VALIDATION_LOG.md`. Preserve local `backend/data/` artifacts.


### Batch 2D validation correction (2026-11-05)
- Developer-reported focused validation at `72daecb4958c278fb1b047dbb78b6ced530dc7d8`: 70 tests, 4 errors, all caused by missing `time` import in ProcessManager TTL cleanup.
- Added the missing `time` import on `main`; no behavior/policy change intended. Revalidation on resulting HEAD is pending; do not claim PASS.


## 2026-11-07 — ADR-075 Batch 2G Action Outcome Verification (BACKEND IMPLEMENTATION AND LOCAL VALIDATION COMPLETE; DEVELOPER-REPORTED)

- Added the post-dispatch outcome verification contract and integrated it into the existing ActionExecutor-only path. Dispatch/ActionResult success is no longer sufficient for SUCCEEDED.
- The verifier binds request, execution, action, exact application target, approved parameter digest and allowlisted action-specific postcondition. Evidence must come from an exact registered READ_ONLY capability and pass request ownership, completeness, provenance, digest and freshness checks.
- Confirmed postcondition = SUCCEEDED; confirmed postcondition miss = FAILED; absent/invalid proof = UNVERIFIED; ambiguous dispatch = UNKNOWN. Uncertain outcomes remain non-replayable.
- The existing macOS System Events post-action process-state receipt is accepted only for LAUNCH_APPLICATION and FOCUS_APPLICATION with exact action/application/request binding and fresh timestamps. CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD remain UNVERIFIED after dispatch until a reviewed action-specific verifier is injected. This batch does not enable execution.
- Protocol: docs/protocols/COMPUTER_USE_ACTION_OUTCOME_VERIFICATION.md. Developer-reported focused suite (72), full Backend suite (2,525; 11 skipped), compileall and post-pull scoped diff-check are PASS. Exact source SHA for tests/compile was not supplied. Backend Batch 2G validation is complete; live macOS/TCC and ADR-073 E2E remain open. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset; preserve backend/data/.

## 2026-11-07 — ADR-075 Batch 2H initial implementation (PARTIAL / LOCAL VALIDATION PENDING)

- Added the developer-invoked macOS TCC preflight diagnostic and strict output contract. Default mode is read-only/no-prompt; Accessibility prompt requires an explicit CLI flag. Apple Events permission is intentionally not checked.
- The probe reports the Swift helper PID/path and parent process metadata; it does not establish macOS responsible-code identity or grant permission.
- Focused test source added. Isolated copied Python harness passed 9 tests in the tool sandbox, but repository-local tests, Swift type-check and live macOS validation remain pending.
- Canonical contract: `docs/backend/COMPUTER_USE_MACOS_TCC_PREFLIGHT.md`; acceptance runbook: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`.
- Batch 2H remains open for local validation, live Debug TCC, real approved application-control and ADR-073 E2E acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.

## 2026-11-07 — ADR-075 Batch 2H Swift helper correction (RETEST PENDING)

- Developer-reported Python focused tests passed 9/9 and compileall/diff-check completed at checkout `0fcd9ef10f4a9608954e52cf54df79f8c272e030`.
- Developer-reported Swift compile failed: missing AppKit import for `NSRunningApplication`, and `PROC_PIDPATHINFO_MAXSIZE` is unavailable to Swift. Fixed source by importing AppKit and using a bounded 4,096-byte `proc_pidpath` buffer; commit `9f0fb750dbb35922e1db66d66d91116a5f13549e`.
- Retest `swiftc -typecheck` and direct helper execution on updated main is pending. TCC/Automation and ADR-073 E2E remain open. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

## 2026-11-07 — ADR-075 Batch 2H Swift preflight validation (DEVELOPER-REPORTED PASS; TCC ACCEPTANCE OPEN)

- At checkout 80f283fda75940afe8fc1c71d78dccf0f4a8e062, developer reported /usr/bin/swiftc -typecheck agent/computer_use/macos_tcc_preflight.swift, direct /usr/bin/swift agent/computer_use/macos_tcc_preflight.swift, and python -m agent.computer_use.macos_tcc_preflight all exited successfully.
- Both helper and wrapper returned valid output with accessibility_trusted=false, prompt_requested=false, automation_status=not_checked. This confirms helper build/invocation only; Accessibility trust has not been granted/confirmed and Automation was not probed.
- Next explicit opt-in: python -m agent.computer_use.macos_tcc_preflight --request-accessibility, followed by review of macOS's responsible-app prompt/System Settings and a default no-prompt recheck. Live Automation and ADR-073 E2E acceptance remain open.
- Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve backend/data/. Evidence: docs/history/VALIDATION_LOG.md.

## 2026-11-07 — ADR-075 Batch 2H Accessibility helper trust (DEVELOPER-REPORTED; APP ATTRIBUTION OPEN)

- Developer-reported opt-in preflight returned `accessibility_trusted=true`; subsequent default no-prompt preflight remained true. Earlier opt-in attempt returned false before the later successful result.
- The preflight process is `swift-frontend`, launched by the Python 3.14 `Python.app`; `parent_bundle_identifier` is null. This helper-only signal is not proof that MyAgent Debug is the responsible TCC client or that its packaged identity has Accessibility consent.
- Automation remains `not_checked`. Next: inspect actual Debug app bundle identity/signing/entitlements and exercise a harmless explicitly approved launch/focus operation from that app, observing macOS's exact responsible-app prompt. Batch 2H and ADR-073 E2E remain open.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-08 — ADR-075 Batch 2H explicit Automation permission probe (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added a MyAgent Settings action that performs one fixed, read-only Apple Event to System Events (get name) from the native Runner process. This is a user-triggered TCC probe only; no arbitrary AppleScript, provider-controlled target/event, shell subprocess, automatic prompt, or application mutation is exposed.
- Flutter reports authorized only when System Events returns its exact application name; denied, unavailable, and error remain distinct non-granted outcomes. Focused Flutter tests were added but not yet run locally; native macOS build and live Automation TCC attribution remain pending.
- Batch 2H and ADR-073 E2E acceptance remain OPEN. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset and preserve backend/data/. Canonical runbook and evidence: docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md, docs/history/VALIDATION_LOG.md.


## 2026-11-09 — Computer Use admitted-request restart recovery correction (LOCAL VALIDATION PENDING)

- Developer-reported post-pull focused Backend run: 145 tests, one failure in `test_restart_recovers_admitted_request_and_execution_as_non_replayable`; `recover_interrupted_requests()` returned 0 instead of 1. Developer-reported `python -m compileall agent api tests` completed successfully. No test PASS is inferred from this run.
- Root cause: the durable Computer Use admission fence is persisted while the parent request remains in `awaiting_computer_use`. Startup recovery previously considered only `queued` and `running`, so it left a request with `computer_use_execution_admitted=true` resumable even though the corresponding approval claim is recovered as `unknown` and must never be replayed.
- Updated `RequestStateManager.recover_interrupted_requests()` to fail closed only for `awaiting_computer_use` requests whose durable admission fence is exactly `true`. Idle awaiting sessions (missing/false fence) remain resumable. Added a persistence regression test covering both cases. The admitted request is marked failed; the approval store's independent recovery keeps the claimed action unknown/non-replayable.
- Source commits: `8016c42d6bcbd4296913c04ddf89e83ae4653295`; regression-test commit: `c244406314c742f4591dc87d99719c000a367d02`. Documentation is being synchronized on `main`.
- Required local retest from `backend/`: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v`; then rerun the prior integrated 145-test command, `python -m compileall agent api tests`, and `git diff --check`. Exact post-fix local evidence is pending; no PASS is claimed. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.


## 2026-11-09 — Computer Use admitted-request recovery validation

- Evidence classification: **developer-reported local validation** (captured from the developer's terminal output; not executed by the assistant).
- Tested source checkout: `e9b0ac6e8e36965a84c7d7bcc9170e95be74c20c` (pulled from `origin/main` immediately before the run).
- Focused command: `python -m unittest tests.test_request_state_persistence tests.test_computer_use_execution_use_case -v` — **35 tests, OK**.
- Integrated command: `python -m unittest tests.test_request_state_persistence tests.test_native_inference_api tests.test_computer_use_approval_api tests.test_computer_use_approval_store tests.test_computer_use_execution_use_case tests.test_agent_container_computer_use_composition -v` — **146 tests, OK**.
- `python -m compileall agent api tests` — completed successfully (all listed packages compiled).
- `git diff --check` — completed with no output/errors.
- Regression specifically confirmed: `test_restart_recovers_admitted_request_and_execution_as_non_replayable` passed. The separate persistence regression `test_restart_recovers_only_admitted_computer_use_sessions` also passed.
- Scope: restart recovery for durably admitted Computer Use requests; idle `awaiting_computer_use` sessions remain resumable, while admitted interrupted sessions fail closed and are not replayed.
- Status: **PASS for the reported local Backend validation scope**. This does not constitute full Backend-suite or macOS end-to-end acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.


## 2026-11-09 — Full Backend regression follow-up: approval projection and payload fixture

- Evidence classification: **developer-reported local validation before correction**. At checkout `c58aaf5673a7807947402acf3b9d2baec74ec21e`, `python -m unittest discover -s tests -v` ran **2,548 tests, 2 failures, 11 skipped**. `python -m compileall agent api tests` completed successfully and `git diff --check` reported no errors.
- Failure 1, `test_approved_proposal_can_be_claimed_only_once`: the approval store's public projection exposed the internal `execution_id`. The claim result already returns this ID directly to the trusted execution caller; ordinary `get()`/conversation-list projections must not expose it. Updated `_public()` to omit both `idempotency_key` and `execution_id`, preserving the one-time claim result contract.
- Failure 2, `test_approved_payload_uses_canonical_action_path_and_remains_unverified`: its injected parent-request fixture reported `running`, but the current execution lifecycle requires `awaiting_computer_use` before admission. Updated the fixture to the active Computer Use session state; production admission checks remain unchanged.
- Source commit: `dbe94e98238dcada7d77c23833605931da9dded0`. Fixture commit: `d20b0c7141f772ba85f6b316cea7c7ab11505ad3`.
- Required retest: run the two focused modules first, then the full Backend discovery suite, compileall and diff-check on the corrected checkout. **Post-fix local validation is pending; no PASS is claimed for either corrected test or the full Backend suite.** Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all local `backend/data/` artifacts.

## 2026-11-09 — Full Backend regression validation PASS

- Developer-reported local full Backend suite: **2,557 tests in 13.522s; OK (11 skipped)** using `python -m unittest discover -s tests -v` from `backend/`.
- Focused Computer Use validation also passed: 143 integrated tests (one optional macOS smoke skipped) and 48 macOS adapter tests. `python -m compileall -q .` and repository-root `git diff --check` completed without reported errors.
- The exact checkout SHA for the full suite was not supplied; it is not inferred. Detailed evidence is in `docs/history/VALIDATION_LOG.md`.
- This is Backend regression acceptance only. ADR-075 Batch 2H live Debug TCC/application-control and ADR-073 E2E remain open. Keep the Computer Use execution gate unset/off, keep `RUN_PROCESS` disabled, and preserve local `backend/data/`.

## 2026-11-09 — Approval API execution_enabled projection alignment (SOURCE UPDATED; LOCAL RETEST PENDING)

- Clarified that the approval API's `execution_enabled` field reports the composed platform/runtime capability gate, not whether an individual proposal is currently eligible for execution.
- macOS default-on therefore reports `true` on proposal creation, decision, cancellation and execution responses even when a particular request is cancelled or an execution attempt returns a typed disabled result. Per-request lifecycle, approval and action validation remain independent.
- Updated three stale API regression expectations and the execute endpoint docstring; production execution policy and approval flow were not weakened by this correction.
- Source commits: `51c1c14126ed4b7f411e2bf9a994e7ba3bfec220` (API contract wording), `45119e6e04f839a68c8c94bb27669f8cacc967ce` (regression assertions).
- Developer-reported integrated discovery before correction: 406 tests, 3 failures, 1 skipped; all three failures were stale `execution_enabled=False` assertions. Corrected local retest is pending.


## 2026-11-09 — B1B trusted identity and API foundation (PARTIAL; VALIDATION PENDING)

- Backend Workspace identity is generated as an opaque UUID and persisted in the existing user workspace configuration, keyed by canonical workspace path. It survives process restarts and workspace selection changes; a path move creates a new identity and invalidates prior Operation scope.
- ComputerUsePolicy exposes a deterministic fingerprint over all declared policy fields. ComputerUseEngine's effective policy version also binds trusted adapter platform and supported Action capabilities. The resulting version is included in Operation canonical digest generation.
- Added authenticated Operation create/list/get/decision API routes. Backend derives request/conversation/Provider/model identity from trusted request state and injects Workspace identity and effective policy version. Requested Action scope is checked against effective policy/capabilities.
- Completing an idle Computer Use session cancels unconsumed Operation records.
- Added Workspace identity and policy fingerprint regression tests; NOT RUN. No PASS claim.
- B1B remains partial until durable constituent Action admission, Operation-level cancellation/admission fencing and concurrency/recovery validation are implemented. Legacy per-Action API and execution gate remain unchanged.


## 2026-11-09 — B1B durable Action ledger and Request admission fence (PARTIAL; VALIDATION PENDING)

- Added sequential durable Action ledger admission under the canonical Operation digest, with backend-generated Action IDs, per-Operation idempotency and digest integrity validation.
- Enforced approved Action/effect/path/application/content scope, count/deadline bounds and verified-success ordering. Failed/unknown outcomes block dependent admissions; restart marks in-flight ledger entries and Operations unknown without replay.
- Added RequestStateManager's operation-bound admission fence under the request cancellation lock, exact Action-token release and restart fail-closed behavior.
- Added focused store and RequestStateManager tests; NOT RUN. No PASS claim.
- Public HTTP Action admission is intentionally deferred until ActionProtocol, policy and fresh-target checks produce one trusted Backend descriptor. Executor outcome integration, terminal Operation closure and API/race tests remain open. B1B PARTIAL; execution gates unchanged.

 
## 2026-11-09 — B1B terminal Operation success boundary (PARTIAL / VALIDATION PENDING)

- Added internal Operation terminal-success finalization, requiring every Action to be durably verified successful and every canonical Operation success condition to be attested exactly.
- Persisted verifier identity, opaque local evidence reference, verified conditions, verification timestamp, attestation digest and terminal timestamp. Same-attestation retry is idempotent; conflicting attestation and post-terminal Action admission fail closed.
- The finalizer is not a Provider/client endpoint. Independent local Operation verifier and executor integration remain required.
- Regression tests added; NOT RUN. B1B remains partial; execution gates unchanged.

- **Latest B1B terminal-success source commit:** `8ca362a7822f231ede837d7398d88f23c99a361a`; validation pending, tests NOT RUN.


## 2026-11-11 — ADR-076 Batch 5 Extensible durable Action runtime (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Batch 5 source commits: `750ca83b3c4d0139552398eafdd728c1b163354b`, `cb0bb3f1d3a24cba44106864e7dacd242504963c`, `22580f9081f25b0b43761c488bbf0156feb942b0`, `9bac9622355c735ac4a698e9a358725dcd3e714c`, `5a5b1e8eb065e835efdd8eed2370adf9944fb781`, `71a01efc96553a57fdb599c470be523f9c37d355`, and verifier-dispatch correction `232a12d168c9ff83ed397018ef4f5ac5da211ba7`.
- Runtime enforcement is spec-driven and extensible: trusted Action specs resolve immutable runtime bindings for policy authorization, live target revalidation, adapter dispatch and independent outcome verification. The verifier callback resolves the service method dynamically at invocation time.
- Developer-reported local validation on source baseline `232a12d168c9ff83ed397018ef4f5ac5da211ba7`: **57 passed, 23 subtests passed** across the five focused Backend suites; the unavailable-verifier regression also passed independently (1/1). An earlier grouped run had one transient failure that did not reproduce in the isolated or final grouped rerun.
- No new production Action was enabled; the default catalogue remains limited to Launch/Focus. Native Input is not wired into durable Operation execution. Live CGEvent/TCC, UI side-effect verification and end-to-end acceptance remain Batch 7 gates.
- Evidence and exact commands: `docs/history/VALIDATION_LOG.md`. Preserve all `backend/data/` artifacts.


## 2026-11-11 — Batch 7 semantic Native Input receipt regression validation

- Developer-confirmed local checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65` (confirmed by `git rev-parse HEAD`).
- Developer-run focused command from `backend/`: `pytest -q tests/test_computer_use_macos_native_input.py` — **23 passed, 7 subtests passed in 0.11s**.
- This validates the focused Native Input adapter/receipt contract tests, including immutable semantic target locator handoff and TYPE_TEXT safety/revalidation fixtures. It does not prove live Quartz/CGEvent side effects, TCC attribution, durable CLICK/PRESS_KEY execution or independent verifiers, cancellation under live dispatch, Desktop E2E, or Batch 7 acceptance.
- No Action catalogue entry was enabled. No tests or other validation were run by the assistant. Preserve `backend/data/`.

## 2026-11-12 — ADR-076 Batch 7 Native Input runtime composition (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- The trusted Native Input adapter's ui.native.input capability and medium risk declaration are composed into the durable Operation runtime via AgentContainer and OperationActionExecutionUseCase.
- Engine policy authorization remains an independent boundary; runtime capability availability does not authorize or dispatch a candidate Action. The production default durable catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled.
- Developer-confirmed checkout 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d; focused Backend validation returned 38 passed, 5 subtests passed in 0.25s across the runtime, Operation Action execution and AgentContainer composition modules.
- The final correction was test-only and aligned the restart regression with the Native Input adapter's actual _resolver attribute. Full command, provenance and limitations are recorded in docs/history/VALIDATION_LOG.md.
- Live Quartz/CGEvent effects, TCC attribution, live cancellation/deadline, packaged-app behavior, Desktop/macOS E2E and overall Batch 7 acceptance remain open. This documentation-only update was not tested.


## 2026-11-12 — ADR-076 Batch 7 durable native-input/verifier integration regression validation (FOCUSED PASS; DEVELOPER-REPORTED)

- Validated local checkout reported immediately before the test command: `01a94ce9c6f443e882db63b09b53f8400020fc80`.
- From repository root, the developer ran:
  ```bash
  pytest -q \
    backend/tests/test_computer_use_action_descriptor_builder.py \
    backend/tests/test_computer_use_operation_action_admission.py \
    backend/tests/test_computer_use_operation_action_execution.py \
    backend/tests/test_computer_use_action_integration.py
  ```
- Result: **59 passed in 0.23s**.
- This validates only the four named Backend regression modules covering descriptor capability composition, durable Operation admission, execution/fencing/recovery behavior and Action integration. The checkout SHA was confirmed immediately before the run; no separate post-run `git rev-parse HEAD` was included.
- No formatter, analyzer, compile, build, smoke test, full suite, live Quartz/CGEvent, TCC attribution, live cancellation/deadline or Desktop/macOS E2E validation was run or evidenced.
- The production default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. Batch 7 remains incomplete. Preserve `backend/data/`.
- Documentation-only synchronization follows this evidence; no tests or validation commands are run for the docs commit.


## 2026-11-12 — ADR-076 Batch 7 successful-helper malformed-receipt regression (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Source commit: `04baedb302526b30c40de0dc4c845350f13594b1`.
- In `MacOSNativeInputAdapter._invoke`, a helper process that reports successful completion but returns a non-string `stdout` is now classified as `NativeInputDispatchUnknown`. Successful process completion does not prove that native input was not dispatched; the durable Operation path must preserve its uncertainty/fence rather than treating this as a definite pre-dispatch rejection.
- Added a direct regression for `success=True` with `stdout=None`; the malformed JSON receipt test now asserts the precise unknown-dispatch exception type.
- Developer-confirmed local checkout: `04baedb302526b30c40de0dc4c845350f13594b1`.
- Developer-run command from repository root: `pytest -q backend/tests/test_computer_use_macos_native_input.py`.
- Result: **30 passed, 7 subtests passed in 0.08s**.
- Evidence provenance: command output and checkout SHA were supplied by the developer. The assistant did not execute tests or other validation.
- Acceptance boundary: focused Native Input adapter regression suite only. This does not establish live Quartz/CGEvent effects, TCC responsible-process attribution, live cancellation/deadline behavior, packaged-app behavior, Desktop/macOS E2E or overall Batch 7 acceptance. The default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled.
- This documentation synchronization is a separate docs-only commit and is not tested. Preserve `backend/data/`.


## 2026-11-12 — ADR-076 Batch 7 cancellation/deadline fencing focused validation

- Source commit `f837fa1196049880d31cdda0a8aa2a2ff098f094` implements request-scoped cancellation tombstones, synchronized helper spawn/cancellation, active child termination, durable Operation Action cancellation with retained Action fencing, final Operation/deadline revalidation and Swift pre-event deadline checks.
- Regression correction commit: `87093266442336c7de321c90e35d01cd0c3f80d3` makes RequestWorker cancellation latching idempotent and rejects release of a cancelled Operation scope.
- Developer-confirmed local checkout: `87093266442336c7de321c90e35d01cd0c3f80d3`. Five focused Backend modules passed **95 tests and 7 subtests in 2.94s**. Exact command and provenance: `docs/history/VALIDATION_LOG.md`.
- The earlier run had two failures (duplicate latch and cancelled scope release); both were corrected before the passing rerun.
- Validation is limited to focused Backend unit/regression tests. Live Quartz/CGEvent, TCC responsible-process attribution, live macOS cancellation/deadline, packaged-app behavior and Desktop/macOS E2E remain open. Default durable catalogue remains Launch/Focus only; CLICK/PRESS_KEY/TYPE_TEXT remain disabled. Batch 7 is incomplete.
- This documentation-only commit is not tested. Preserve `backend/data/`.


## 2026-11-12 — ADR-076 Batch 7 candidate-only Visual CLICK AX binding regression validation

- Visual CLICK candidate implementation: `f69b7bd1308986b9de760019d989fa025dcb70b0`; trusted-request regression fixture correction: `a719858316eb0ae26cab535fc770d143f76a61c6`.
- Developer-reported local focused validation: **139 passed, 38 subtests passed in 0.33s** across eight Backend modules. Exact command, failure/correction history, evidence provenance and acceptance limits: `docs/history/VALIDATION_LOG.md`.
- Candidate path binds fresh AX identity to visual evidence, requires a unique enabled checkbox, routes through dedicated native visual dispatch and uses independent AX state-toggle verification.
- **Do not enable Visual CLICK:** capture-time window frame is not bound into visual evidence; current CGWindow frame is used at dispatch, so window movement/resizing can shift pixel mapping. Default durable Action catalogue remains Launch/Focus only; CLICK/PRESS_KEY/TYPE_TEXT remain disabled.
- Live Quartz/CGEvent, TCC attribution, live cancellation/deadline, packaged-app behavior and Desktop/macOS E2E remain open. **Batch 7 remains OPEN.** No process-wide gate or `backend/data/` changes. This docs-only synchronization is not tested.


## 2026-11-13 — ADR-079 Desktop one-shot visual acquisition ledger focused validation

- Source/test commits: `e88ab8faa454940c18c323848a8762d27273d8f2`, `408427f5d9db6de126ec2a90ad8b089810c58eac`, `7f6937b9d617beb22e155f91fea522f627394bcc`, `01be8d329ea62c0d97d9387b130f7c937a00d61a`.
- Desktop now tracks at most one native visual capture attempt per Operation. It retains only the opaque Backend evidence reference, rejects conflicting references, and clears state at terminal cleanup. Semantic target-resolution checks the Operation deadline before capture; final observation reuses existing evidence rather than starting a second capture.
- Developer-confirmed exact checkout: `01be8d329ea62c0d97d9387b130f7c937a00d61a`. From `desktop/`, `flutter test test/services/computer_use_visual_capture_ledger_test.dart` returned **5 passed**.
- Evidence is limited to the focused ledger unit tests. Live ScreenCaptureKit capture, macOS TCC responsible-process attribution, cancellation during capture, packaged-app execution, full Desktop/macOS E2E and overall ADR-079 acceptance remain open. No production Action was enabled.
- Preserve all `backend/data/` artifacts. Exact validation provenance and limits are in `docs/history/VALIDATION_LOG.md`. This documentation-only synchronization was not tested.

## 2026-11-14 — ADR-080 CU-A Session completion trust boundary

- Source checkout: 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c (main).
- The Session completion API now rejects client-asserted completion with trusted_completion_evidence_required. It does not terminalize Request state or cancel/clear pending Approval, Operation or request-scoped observation/visual Evidence.
- Developer-run command: pytest -q backend/tests/test_computer_use_operation_api.py — **23 passed, 6 subtests passed in 0.56s**.
- Evidence is developer-reported and scoped to this one API regression module. The assistant did not run tests.
- Backend-owned Task completion attestation, successful Session finalization and Desktop handling of cancellation/rejection/failure remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Exact validation provenance and acceptance limits are recorded in docs/history/VALIDATION_LOG.md. This documentation-only synchronization is not tested. Preserve all local backend/data/ and data/ artifacts.

## 2026-11-14 — ADR-080 CU-A Backend-owned Task completion trigger

- The local-authenticated Desktop completion route is now only a trigger for Backend-owned postcondition Evidence capture and independent verification. It requires an awaiting_computer_use Request and exact Request/Session/Conversation binding.
- A persisted attestation is required before RequestStateManager serializes SessionCompleted and Request completion. Unverified Evidence leaves the Request open; invalid parent state or Session identity is rejected before capture.
- Source/test commits: 70dcf98d2cb347244a02005cc4717a3828884151, 294c93e047f8c4a386390d739ccbe04647aad97c, aa348239c702c11eca36690f80619ee96f9d8142, a0fbd3df52f2169f29099a4dede0861f2e928790. Backend validation is pending; exact command and evidence limits are in docs/history/VALIDATION_LOG.md.
- Developer-reported Desktop test: 47 passed; formatter check: 3 files, 0 changed on the prior synchronized checkout. This does not prove the new Backend endpoint or live macOS/TCC.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local backend/data/ and data/ artifacts.

- Completion response hardening checks persisted RequestState after the serialized commit and returns success only for completed. Regression coverage prevents a failed Session commit from being reported as success. Commits: 7a0190f83432722489a123607a24e9853a89dfb3 and a44901990c0b091159a19f14c48dc2b4fe0ee9fb. Backend validation pending.

## 2026-11-14 — ADR-080 CU-A Backend completion verification focused validation

Exact developer-confirmed local checkout: `b36ec43bafe97c3ba8d7023c80c7c5f42a69f69a` on `main`. Developer-reported focused Backend validation: **95 passed, 15 subtests passed in 1.11s** across the nine completion API/finalizer/evidence/lifecycle modules. Command: `pytest -q backend/tests/test_computer_use_operation_api.py backend/tests/test_task_completion_finalizer.py backend/tests/test_task_postcondition_evidence_capture.py backend/tests/test_task_postcondition_verifier.py backend/tests/test_task_completion_evidence_store.py backend/tests/test_task_completion_attestation_store.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_worker_task_completion_preparation.py`. Also, `python -m compileall -q backend/agent/computer_use backend/api backend/core backend/tests` completed without reported errors. Evidence provenance: local Mac terminal output supplied by the developer; the assistant did not execute these checks. Full Backend suite, live macOS/TCC and Desktop/macOS E2E were not run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.

The full Backend suite and live macOS/TCC/Desktop E2E remain unvalidated. Do not infer overall ADR-080 acceptance from this focused result.


## 2026-11-15 — ADR-080 macOS capture registry termination API correction

- Developer-reported Xcode build on the preceding checkout failed during Swift compilation because AppDelegate still called the former dictionary API (`values`, `removeAll`) on `OperationVisualCaptureTaskRegistry`. XCTest did not run; this is a build failure, not a test assertion failure.
- Source correction: `b649978059b775598888f6f8a0d8521de7ddd9ac`. The registry now exposes `cancelAll()`, which signals all outstanding Tasks without clearing reservations; each reservation is still released only by its Task's `defer` via `finish`.
- Local Xcode retest is pending. No macOS build or XCTest PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.


## 2026-11-15 — ADR-080 macOS Runner XCTest result

- Developer supplied a successful local Xcode Runner test result: **10 reported RunnerTests passed**, including `testCancelledVisualCaptureRemainsReservedUntilTaskFinishes()`; Xcode ended with `** TEST SUCCEEDED **`.
- This validates the Runner test-target build and the reported XCTest cases only. The output did not include the local checkout SHA, so the exact tested commit is not independently confirmed.
- Debug Runner launch, live ScreenCaptureKit/TCC attribution, packaged-app behavior and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.


## 2026-11-15 — ADR-080 Debug Runner launch correction (SOURCE COMMITTED; LOCAL RETEST PENDING)

- Removed the redundant AppDelegate.applicationDidFinishLaunching override after the developer's Debug launch raised NSInvalidArgumentException for the selector. The override only called a superclass method unavailable at runtime.
- Documented the shared Debug MYAGENT_LOCAL_CLIENT_TOKEN requirement for the external Backend and Xcode Runner process.
- Local retest is pending; no Xcode/Backend/runtime PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED. See docs/desktop/BACKEND_SUPERVISOR.md and docs/history/VALIDATION_LOG.md.

## 2026-11-14 — ADR-080 global application inventory correction (LOCAL FLUTTER PASS)

- Global running-app/window-title inventory is routed to the target-free Backend Action `observe_running_applications`; Desktop now treats it as terminal and does not ask the model for a follow-up proposal that could launch an unrelated app.
- Source commits: `750d8f882a6f926bf9726fba524ed8e305877a02`, `9f567c51a30003e37ed9bb021847a16d2ed5e9cd`, `e544d1e0451b3569d8aa6b3e6f6881a14f04b59d`, `53f826e6c266cab62a37b6e17cb9ddd59e593b5b`.
- Developer-reported local validation at `53f826e6c266cab62a37b6e17cb9ddd59e593b5b`: `flutter test test/native_inference_service_test.dart` — **49 passed**; formatter clean rerun — **3 files, 0 changed**. A developer-supplied macOS result card reports `running_application_inventory_captured_untrusted`, status `complete`.
- Captured inventory remains untrusted local content. This focused regression does not satisfy overall ADR-080 acceptance; CU-A remains PARTIAL and CU-B remains BLOCKED.
- See [Desktop approval UI](docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md), [Implementation State](docs/implementation/IMPLEMENTATION_STATE.md), [Current Phase](docs/roadmap/CURRENT_PHASE.md), [Validation Log](docs/history/VALIDATION_LOG.md) and [Changelog](docs/history/CHANGELOG.md).

## 2026-11-15 — Named-app read-only UI observation routing guard (LOCAL FLUTTER PASS)

- Strict read-only visible UI text requests for a named, already-running application now route to Backend `observe_ui_text` with the exact user-supplied or trusted-inventory bundle identifier. Model-authored Completion before Backend observation evidence is prohibited; Launch/Focus/mutating actions are not permitted.
- Source commits: `d9904f1201439f61b941cc526e800f09bf68f9d3`, `cde033c98fecb459ea936b4343068384237f8fa9`, `1fb7a330aa6785d0ea93d633fb7208f12926ad48`.
- Developer-reported local validation at checkout `1fb7a330aa6785d0ea93d633fb7208f12926ad48`: `flutter test test/native_inference_service_test.dart` — **49 passed**; formatter clean rerun — **2 files, 0 changed**.
- The VS Code observation attempt was rejected and does not establish an actual UI capture. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — VS Code read-only observation intent binding correction (BACKEND FOCUSED PASS)

- The correctly shaped observe_ui_text Action for com.microsoft.VSCode was rejected because intent matching did not recognize the “currently visible UI text” phrase, lacked the VS Code bundle-ID mapping, and evaluated the whole multi-paragraph prompt as one directive.
- Corrected observation-intent parsing to recognize the phrase and exact bundle ID and bind the leading explicit observation directive while preserving exact-target fail-closed checks.
- Added unit regressions for the exact full prompt and wrong-target rejection, plus API proposal-admission coverage.
- Source commits: 2ba95ee55b82e6c5d3df0f91ea517fb02f4dca3c, 1f9928545d1cf1d9a0ac87906f6d82678c32a775, 92ac0c5d017ff082a5717477aabcf6930bf64630, befd066f8a52cc37dabe3e49310912bf38c3b715, 4ca61a819e8d8af6cab11f71db37a204452f4362.
- Developer-reported validation at the local checkout: pytest -q backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_approval_api.py — **79 passed, 27 subtests passed in 0.85s**.
- This confirms intent binding and proposal API admission only. Actual macOS observation without activation/focus remains unverified; CU-A remains PARTIAL and CU-B remains BLOCKED.


## 2026-11-15 — Latest live VS Code observation checkpoint

- Developer-reported `observe_ui_text` execution for exact bundle ID `com.microsoft.VSCode` succeeded with Backend status `complete` and result `ui_observation_captured_untrusted`.
- Captured window title/ID was `myagent`; the only returned text was `myagent` twice. The AX tree exposed groups and unlabeled buttons, but no editor/document text. Therefore target-bound live capture is demonstrated, while meaningful/full visible-text extraction is still incomplete.
- Source inspection confirms the observer resolves the exact bundle process and reads its own focused window without app activation/focus calls; returned elements are `focused=false`. Content remains untrusted.
- CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`, `docs/implementation/IMPLEMENTATION_STATE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-15 — VS Code Accessibility traversal failure reporting

- The macOS AX observer previously treated any failed AXChildren query or malformed child value as an ordinary leaf, potentially returning complete after a partial traversal. It now treats .noValue as a normal leaf and marks other AXChildren errors/malformed values as truncated.
- Source commit: a1ac289f1ac857ef3c88f2d51d93b99761947e3; regression guard: 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-reported local validation from backend/: pytest -q tests/test_macos_accessibility_observer.py — 15 passed, 1 skipped; swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift — completed without reported errors.
- The earlier sparse VS Code result did not include per-node AX status codes, so the exact cause remains unconfirmed. No focus, activation, click, typing or app-setting mutation was performed; AXEnhancedUserInterface was not enabled.
- Next step: repeat the same read-only VS Code observation and inspect status/content. Focused tests/type-check do not prove editor-text extraction or full Computer Use acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 Desktop strict read-only observation terminal guard

- Root cause: after a successful strict read-only `observe_ui_text`, Desktop resumed model inference. The model proposed the same Action again, causing a second approval and a second live observation.
- Fix: detect strict read-only visible-UI-text requests from the original prompt and treat only their `observe_ui_text` Action as terminal. Desktop shows final feedback and returns without a second model call. Global inventory remains terminal; ordinary observation and compound launch/interact workflows retain their continuation behavior.
- Source commits: `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7`, `5c970c2acc0690401baedb92ae0991fd3f89b3fb`; regression test: `1b6606651520f10bddb848ba3346322ca773dc28`.
- Developer-reported local test: `flutter test test/native_inference_service_test.dart` — **49 passed**. The subsequent formatter invocation changed all three specified files; rerun the test after formatting before treating that formatted working tree as validated. No checkout SHA was supplied.
- Duplicate Action prevention is separate from the still-sparse VS Code AX content. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve all local formatter changes and runtime data.


## 2026-11-15 — Post-format Flutter regression rerun (DEVELOPER-REPORTED PASS)

- After the formatter changed the three specified Desktop files, the developer reran `flutter test test/native_inference_service_test.dart` from `desktop/`.
- Supplied terminal result: `00:00 +49: All tests passed!`
- This closes the previously noted post-format focused Flutter-test rerun. The formatter's three local file changes are preserved. No exact checkout SHA was supplied, and this remains focused unit/regression evidence rather than Desktop/macOS E2E or live VS Code AX-content acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code strict read-only observation attempt failed before content capture (DEVELOPER-REPORTED)

- The developer submitted the exact strict read-only request for `com.microsoft.VSCode`. Desktop displayed a Computer Use proposal for `observe_ui_text`, followed by **Execution failed** and **Execution cannot be automatically repeated**.
- No captured UI text, Backend result code, observer status, AX tree, or execution log was included in the supplied output. This is a failed/undetermined execution attempt, not an observation result and not evidence that the app was activated or focused.
- Source inspection: `MacOSComputerAdapter.execute` converts caught Accessibility observer exceptions into an unsuccessful adapter result; `ComputerUseExecutionUseCase` maps an unsuccessful or invalid observation result to `ui_observation_unavailable_or_invalid`. The supplied Desktop card does not expose the underlying exception or this result code, so the specific failure cause cannot be diagnosed from this evidence.
- Do not automatically replay the proposal: the UI explicitly marks execution as non-repeatable, and the durable execution outcome must be treated conservatively. Do not launch, activate, focus, switch windows, or otherwise interact with VS Code to recover.
- Next diagnostic gate: inspect the correlated Backend log/result for the original request and proposal, including the safe failure/result code and observer helper stderr/timeout classification if present. Only after the failure is classified should a new, separately approved read-only observation be considered.
- Scope: no captured content; no claim of observer regression, TCC failure, process identity failure, or VS Code Accessibility failure. CU-A remains PARTIAL; CU-B remains BLOCKED.



## 2026-11-15 — ADR-080 CU-A Desktop completion trigger boundary

A typed ComputerUseSessionCompletionTrigger is now required by the Desktop completion Service; non-completion triggers are blocked before HTTP dispatch. Regression coverage is committed, while local Flutter and formatter validation remain pending. CU-A remains PARTIAL. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.


## 2026-11-15 — ADR-080 CU-A Desktop completion-trigger guard validation checkpoint

- Developer-reported `flutter test test/native_inference_service_test.dart`: **50 passed** before formatting.
- The following Dart formatter invocation changed the three target files. Clean formatter verification and a post-format Flutter test rerun remain pending.
- This is focused Service-boundary evidence only; CU-A remains PARTIAL and CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Desktop completion-trigger guard post-format validation

- Developer-reported `dart format --set-exit-if-changed` result: **3 files, 0 changed**.
- Developer-reported post-format `flutter test test/native_inference_service_test.dart`: **50 passed**.
- The focused completion-trigger guard validation is closed. This does not complete CU-A; CU-A remains PARTIAL and CU-B remains BLOCKED.

## 2026-11-15 — CU-A Provider-interaction recovery deferral validation

- Backend recovery now defers (without mutating) an Operation-proposed Session while its Provider interaction remains active, and reports the count via `deferred_provider_interactions`.
- Regression coverage asserts exact Session snapshot and event-sequence preservation. Commits: `4f20e89489414ba44bb5d2dc4c8299a6e295e53f` and `83fd3ee5175b03232851a97fe1f7605d98b86c59`.
- Developer-reported local validation: **37 passed** across three focused Backend suites; targeted `compileall` completed without reported error. No local checkout SHA supplied. This is not full CU-A acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A active Request reconciliation after Operation-scope release

The Backend reconciliation guard now permits a still-active Computer Use Request whose transient Request-side Operation binding has already been released to reconcile the matching durable terminal Operation. This does not authorize an Operation by itself: the Session reconciliation callback must still validate immutable Request/Session identity and the exact durable active Operation binding while holding the Request admission/cancellation lock. A conflicting Request Operation binding and in-flight Action admission remain rejected. Regression tests and contract documentation are committed; focused local pytest validation is pending. CU-A remains PARTIAL; CU-B remains BLOCKED. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-15 — ADR-080 active Request reconciliation after Operation-scope release: focused local validation closed

- The developer supplied local macOS terminal evidence from `backend/`: the focused four-suite pytest command completed with **63 passed in 0.66s**.
- The subsequent targeted `compileall` command for `agent/core/request_state.py`, `agent/computer_use/operation_terminal_verification.py`, `agent/computer_use/session_lifecycle.py` and `core/agent_container.py` returned without reported errors.
- Record this as developer-reported focused local PASS only. The exact local checkout SHA was not supplied, and the assistant did not execute the commands.
- The regression slice covering released transient Request-side Operation scope, conflicting Operation binding rejection and durable terminal Operation reconciliation is locally validated. Do not infer full Backend-suite, live macOS/TCC, Desktop/macOS E2E or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.
- Canonical evidence: `docs/history/VALIDATION_LOG.md`; summary: `docs/history/CHANGELOG.md`.


## 2026-11-15 — ADR-080 CU-A Task postcondition evidence validation checkpoint

- Developer-reported local validation at checkout `77e18d4413eb35c0b87bede4036c16131e81565e` on `main`: focused Backend suite **88 passed, 1 skipped, 19 subtests passed**; Swift Accessibility helper type-check, targeted Python compileall and `git diff --check` completed without reported errors.
- This closes focused local validation for Task postcondition evidence provenance and process-instance binding. It does not establish live Debug helper TCC responsible-process attribution or Desktop/macOS E2E.
- **Current status:** CU-A PARTIAL; CU-B BLOCKED. Next intermediate work is focused non-E2E implementation validation. Bounded TCC attribution diagnostics are permitted, but defer the Backend-owned Task-completion E2E workflow until the final ADR-080 acceptance gate. Do not start CU-B or enable new Actions before CU-A acceptance.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`; implementation status: `docs/implementation/IMPLEMENTATION_STATE.md`; next work: `docs/roadmap/CURRENT_PHASE.md`.


## 2026-11-15 — ADR-080 E2E sequencing rule

Product-owner direction: run **all ADR-080 E2E tests only after the complete ADR-080 contract implementation is finished**. Do not run E2E workflows during intermediate development batches. Use focused unit/regression tests, static analysis, type-checks, compilation and contract checks while implementing. Any bounded TCC/platform diagnostics are technical checks, not E2E acceptance. The complete E2E matrix is the final acceptance gate; until it passes, do not claim overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

### CU-A durable evidence batch recovery — focused validation

- Developer-reported focused Backend validation: 45 passed, 14 subtests passed; targeted compileall for the evidence store and capture modules completed without reported errors.
- Durable batch journal recovery regression slice is locally validated. CU-A remains PARTIAL; CU-B remains BLOCKED.
- ADR-080 E2E remains deferred until the complete contract implementation is finished. See `docs/history/VALIDATION_LOG.md` for exact commands and scope.

### CU-A evidence rollback-journal retention hardening

- Failed batch publication now keeps its durable recovery marker if rollback cannot remove all newly published records; startup recovery can retry cleanup.
- Added regression coverage for publication failure combined with rollback cleanup failure. Commits: `3e09db30062cc2c783a929d576e990ebe73ed287`, `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- Latest focused local validation is pending; the prior 45-test result predates this hardening. CU-A remains PARTIAL and CU-B BLOCKED.

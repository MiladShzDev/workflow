## 2026-11-15 — ADR-080 CU-A fail-closed postcondition exception boundary

- Task postcondition capture and the macOS adapter now fail closed on unexpected ordinary exceptions at observation and persistence boundaries; no partial evidence IDs are returned.
- Added regressions for adapter and persistence exception paths.
- Source/test commits: `2081345bcd56df2f728051f325dc7e287333ea8a`, `24910545bcd39382e69ca220a26c7f8b2cee2a44`, `f0a858b0adae50ab2389a17104ef190080dbef35`.
- Local validation pending. This is an additional CU-A reliability slice, not full acceptance.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store reader serialization validated

- Developer-reported focused Backend validation: **47 tests passed, 14 subtests passed in 0.32s**; targeted Evidence Store/capture `compileall` completed without reported errors.
- This validates the shared-lock read/publication regression only; it does not establish full CU-A acceptance.
- Live macOS/TCC attribution and final E2E acceptance remain outstanding.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store read/publication serialization

- `read_observation` now shares the Evidence Store lock with batch writes and startup recovery, preventing concurrent reads of intermediate batch state.
- Added a threaded regression for read/write overlap during batch publication.
- Source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Local validation pending; no PASS is claimed for this change.

---

## 2026-11-15 — ADR-080 CU-A evidence batch rollback recovery hardening

- Batch rollback now preserves its durable transaction journal whenever immediate deletion of a published record fails, allowing a later Store initialization to finish recovery.
- Added a regression for publication failure followed by rollback failure and subsequent startup recovery.
- Developer-reported local validation: focused Backend suite **46 passed, 14 subtests passed in 0.24s**; targeted `compileall` completed without reported errors. Exact commands and provenance are in `docs/history/VALIDATION_LOG.md`.
- This validates the bounded evidence persistence/recovery slice, not full CU-A. Live macOS/TCC attribution and final E2E acceptance remain outstanding.

---

## 2026-11-15 — ADR-080 CU-A Task evidence batch persistence

- TaskCompletionEvidenceStore now supports a bounded multi-record write path. Validation, capacity checks and idempotency checks happen before publication; records are staged and fsynced before rename. A durable transaction marker supports startup rollback after interrupted publication and cleanup of abandoned staging files; runtime publication failures also roll back newly published files. The existing single-record API is preserved.
- TaskPostconditionEvidenceCapture submits all captured postconditions as one batch and exposes no partial evidence map on failure.
- Added Store and capture regression tests. Local validation is pending; this does not resolve helper-process TCC attribution or overall CU-A acceptance.

---

## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding

- Corrected Task completion evidence capture to use the trusted read-only Swift Accessibility helper instead of the osascript / System Events process query. The helper requires Accessibility trust, resolves the exact bundle ID, reads the AX application role, and for application_focused cross-checks NSWorkspace.frontmostApplication with the target application's AX focused window. It does not activate or focus the target.
- Capture now emits a versioned schema_version=1 observation and binds PID and launch-date-derived process-instance identity, re-resolves the bundle ID after observation, and fails closed if the process instance changes. The independent Task verifier requires the exact process-instance field in the persisted evidence.
- The public evidence provenance remains macos.accessibility / ui.accessibility, now aligned with the actual capture mechanism. Operation-level System Events paths are unchanged.
- Source commits: Swift helper a6da902751c849a812267c8c412552dc6436ec1e, Python observer 3a80209b97a8d287f6da51c607f61b519980c6bf, adapter d1bb727f36f0b23781d1d313e69396a176504890 and strict validation 1c233de5fd6ff2a5196072292c117e7c89e5def1, evidence capture/verifier b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80 and 17d504c4ea7ee65be6d66fbb57aedb5297831799; regression commits are recorded in the Validation Log.
- Local validation pending: focused Backend pytest modules, Swift helper type-check and compileall must be run on the developer Mac. No test/build PASS is claimed. Live helper TCC responsible-process attribution and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.
## 2026-11-15 — Desktop terminal Request prompt cleanup regression validation

- Developer-reported local Flutter results from `desktop/`: `task_service_test.dart` **36 passed** and `native_inference_service_test.dart` **53 passed**.
- Dart formatting: the first check modified all five requested files; a subsequent `dart format` reported **0 changed**, confirming the files are formatted. The test runs preceded that final formatting pass; no post-format test rerun is claimed.
- These are focused unit/regression results, not macOS/TCC/E2E acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop terminal Request prompt cleanup race

- The Local Computer Use failure/rejection cleanup path now handles a cancellation race: if explicit cancellation is not confirmed, it performs an exact Request status lookup and releases the prompt only when Backend confirms that same Request is terminal. Live, unknown, unavailable or mismatched status retains context.
- Source: `abb54002d8f920d03b9800a2eefa511211401c0e`; TaskService identity regression: `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`.
- Local Flutter tests and clean Dart formatter validation are pending. This does not establish macOS/TCC/E2E acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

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

## 2026-11-15 — CU-A Desktop Request-context lifecycle bound (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added ComputerUseRequestPromptRegistry with a configurable positive capacity (default 32), refresh-on-reinsert and explicit removal. The initial FIFO eviction policy was superseded by the 2026-11-15 prompt-capacity fence below: a full registry now refuses new Task admission without evicting an active Request context.
- Replaced the Local-only ad hoc map cap with the shared registry, so API Provider Session prompts are bounded too. Confirmed parent Task cancellation removes the exact Request's retained prompt; Operation cancellation deliberately leaves parent Session context intact.
- The original registry regression was subsequently revised to cover fail-closed capacity refusal, slot reuse after exact removal, refresh/removal and invalid inputs. No Backend authority, Session event, Operation approval or OS capability changed.
- Source/test commits: `0342c650eae0ed37399484db7595b4675e5daa67`, `3d7fedcb38ca0e745df457edb55bbf0c91602cf3`, `4f5d4ad203cd4e93d027cff2d65db387a796a093`, `8335cd7ba55de7b90bd3ebf237a7ce04184a3402`, followed by the capacity-fence commits recorded above.
- Validation for the initial registry and its capacity-fence correction remains pending from desktop/: flutter test test/native_inference_service_test.dart and dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart. No PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- Developer ran the seven-file focused Backend test suite from `backend/`: **71 passed, 12 subtests passed in 0.62s**.
- The suite covers TaskCompletionFinalizer, SessionStore, completion attestation store, Request completion guard/state, worker completion preparation and AgentContainer composition.
- The immutable Request/Session binding fence is therefore focused-test validated. This result does not claim full CU-A acceptance, live macOS/TCC success or end-to-end acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED until CU-A acceptance criteria are all evidenced.

---

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- The TaskCompletionFinalizer now compares RequestState with the durable Session's immutable request_id, conversation_id, Provider ID, Computer Use Provider ID, Model ID and Provider fingerprint before evidence capture, after capture, and before finalization.
- SessionStore repeats the binding validation inside the Request completion guard and its persistence lock immediately before the attestation-backed Session completion CAS. Request identity drift between preparation and commit therefore fails closed at both the orchestration and durable persistence boundaries.
- Added regressions for each immutable Request binding field, drift after attestation preparation, and persistence-boundary revalidation.
- Source commits: 980727c187605d8a46215ee979e6fc1526da82d5, f095976f552f579cc80acf2710787ebc3a8a387f; tests: 5b408e182c850eae26f6346225dfa4cf8ba64975.
- Validation pending: from backend/, run the focused suite recorded in docs/history/VALIDATION_LOG.md. No PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — VS Code/Electron title-only AX result fails closed

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- A successful `AXChildren` traversal that yields only the focused-window title/native chrome is no longer surfaced as `status=complete` UI-text evidence. The Backend now downgrades that result to `unsupported` and clears text/elements while retaining the exact window/process identity.
- Added a regression for the observed `myagent`-only tree and a guard that the Swift observer never writes `AXManualAccessibility` or any other target-app AX attribute.
- This is deliberately read-only. Electron documents that its Chromium accessibility tree may be disabled until assistive technology is detected or accessibility is manually enabled; the manual `AXManualAccessibility` path is a write and is excluded from this request. See https://www.electronjs.org/docs/latest/tutorial/accessibility.
- **Validation pending:** run from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py` and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. No local test, Swift type-check, or live VS Code extraction PASS is claimed. A complete VS Code editor-text result remains unproven; CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 macOS Runner test-target compile correction (SOURCE COMMITTED; LOCAL RETEST PENDING)

- The attached local `xcodebuild test` log failed compiling `RunnerTests.swift` because three legacy tests referenced `DevelopmentBackendLocator`, a type absent from the tracked source tree and unused by current production startup.
- Removed those orphaned tests; the Debug Runner continues to require the source-checkout backend to be started externally. No production behavior changed.
- The additional short-form report about registry `values`/`removeAll` members is not present in the attached full log. Current registry keeps its dictionary private and exposes `contains`, `register`, `cancel`, `finish` and `cancelAll`; no current call site invokes `values` or `removeAll` on the registry object.
- **Retest required:** macOS Runner build/XCTest on the developer Mac. The assistant did not run Xcode; no Swift PASS is claimed. Live TCC and Desktop E2E remain unverified. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 Swift actor-isolation compile correction (SOURCE COMMITTED; LOCAL RETEST PENDING)

- Developer reported the Runner test build failed at Swift module emission because the `@MainActor` registry initializer was called by AppDelegate's synchronous stored-property initializer.
- Corrected in `39ccbfe3821d41d11b2a6f60490eca660ac66ac3`: removed global actor isolation from the small registry type. Every production access remains inside explicit `Task { @MainActor ... }` handlers; the XCTest is also main-actor isolated. Thus construction is synchronous while task registry operations remain confined to main-actor call sites.
- The previous build failed before tests ran. **Retest required** on macOS; no Swift build/test PASS is claimed. Live TCC and Desktop E2E remain unverified. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation (SOURCE + SWIFT REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- Source commit: `c7b1a2721a0323e34cb491e37e98f3a9b7b9bd28`; regression-test refinement: `21b45f99c4e7067fba646ae87e18108800df59e0`.
- The Runner's per-Operation capture reservation is retained after cancellation until the original ScreenCaptureKit Task exits. This prevents same-Operation overlapping captures while a cancelled system call is still unwinding and prevents stale Task cleanup from clearing a later reservation.
- `OperationVisualCaptureTaskRegistry` owns reservation/cancellation/finish semantics. `RunnerTests.testCancelledVisualCaptureRemainsReservedUntilTaskFinishes` awaits the cancelled Task and verifies that the reservation is released by its completion defer.
- No capture scope, TCC behavior, consent policy, image retention, Provider disclosure, or Backend authority was changed.
- **Validation pending:** macOS Runner XCTest and Debug Runner launch/build on the developer Mac. No Swift build/test or live TCC PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation (SOURCE + SWIFT REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- Fixed an Operation-scoped native capture race in the macOS Runner. Cancelling a capture no longer removes its task reservation before the ScreenCaptureKit Task exits; the reservation is released only by the Task's completion defer.
- This prevents a second capture for the same Operation from starting while the cancelled system capture is still unwinding, and prevents an older Task's defer from removing a newer capture's reservation.
- Added `OperationVisualCaptureTaskRegistry` and `RunnerTests.testCancelledVisualCaptureRemainsReservedUntilTaskFinishes`.
- No capture scope, TCC behavior, consent policy, image retention, Provider disclosure, or Backend authority was changed.
- **Validation pending:** run the macOS Runner XCTest target and launch the Debug Runner locally. No Swift build/test or live TCC PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — Latest ADR-080 Backend regression status

- The completion endpoint regression now uses a valid active Request and exact Session binding and asserts fail-closed behavior when trusted Task postcondition Evidence is missing.
- Exact developer-confirmed checkout: `ca618128e7eed3e8c611794236d420c579ea6e77` on `main`.
- Local Mac validation reported: focused API regression **1 passed**; complete approval API module **48 passed, 2 subtests passed**; full Backend suite **3,083 passed, 11 skipped, 522 subtests passed**, zero failures.
- This correction changed the regression test only; the Backend completion/finalizer production path was not modified.
- Remaining acceptance gates: Desktop completion lifecycle validation at the current checkout; native macOS/TCC evidence capture and packaged-app process attribution; Desktop/macOS end-to-end acceptance. CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A terminal Request reconciliation must not emit Provider feedback (SOURCE + REGRESSION TEST COMMITTED; VALIDATION PENDING)

- Corrected `reconcile_terminal_operation_session` so terminal parent Requests, cancelled Sessions, and elapsed Session deadlines can durably reconcile an Operation fence without constructing or persisting a Provider feedback projection. Feedback is built only while the parent Request and Session remain eligible to continue.
- This preserves strict digest/evidence requirements for resumable Provider feedback; it does not weaken `operation_feedback.py` or synthesize missing Operation digests for legacy/minimal terminal records.
- Regression: `test_rejected_request_waits_for_unknown_operation_reconciliation` now asserts the `Reconciled` event contains no feedback before the parent rejection is applied.
- **Prior full-suite evidence (developer-reported, exact checkout `93a9253fbc73d6262d4103bb3dff43383d5f51f9`):** `pytest -q backend/tests` reported **3,078 passed, 11 skipped, 522 subtests passed, 1 failed**. The single failure was this lifecycle regression; traceback showed `build_operation_feedback` rejected the legacy/minimal fixture because `operation_digest` was absent.
- **Validation pending after correction:** `pytest -q backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_session_store.py`, followed by `pytest -q backend/tests`. The assistant did not execute these tests. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A durable verified Operation feedback handoff (FOCUSED LOCAL REGRESSION VALIDATION PASS; DEVELOPER-REPORTED)

- Added `backend/agent/computer_use/operation_feedback.py`: a bounded, versioned feedback projection built only from terminal Operation records and independently verified Action/evidence metadata. It binds the exact Session, Request, Conversation, Provider, Model, Operation ID and Operation digest, including the Session's Provider and policy fingerprints.
- Success feedback requires the trusted terminal-verifier digest and exact success-condition coverage. Failure feedback distinguishes independently verified postcondition mismatch from independently verified Action failure. Unknown outcomes produce no feedback and remain in reconciliation.
- `session_lifecycle.py` attaches the projection to durable `OperationVerified` / `Reconciled` Session events. Session event replay validates the projection schema, identity binding, evidence references and feedback digest. Legacy events without this optional projection remain replay-compatible.
- The projection excludes raw UI text, screenshots, prompts, Provider output and evidence contents. This is a durable handoff primitive only; it does not enable Provider dispatch, Tool authorization or replanning.
- Added `backend/tests/test_operation_feedback.py` and extended terminal-verification integration assertions.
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
- Source: `backend/agent/computer_use/provider_tool_contract.py`; regression tests: `backend/tests/test_provider_tool_contract.py`.
- Source commits: `f726528b2f9977cbd1ef5aca50e9f3afa8717cfa`, `b95947514493009b6f03b5bc418dd981fbf25a99`; test commit: `7d76cfc63ad7ac4c8826420ea33b2aa759b8abe7`.
- Exact developer-confirmed local Mac checkout: `f6c558a2092c4a08150a5140b9c1e565a70112e3` on `main`.
- `pytest -q backend/tests/test_provider_tool_contract.py`: **11 passed, 30 subtests passed in 0.08s**; zero failures.
- Evidence is developer-reported local Mac terminal output; the assistant did not execute the tests. The full Backend suite was not run for this batch.
- **Focused envelope regression batch: PASS.** No Tool registry, capability negotiation, Provider interaction persistence, dispatch, OS execution or Workspace access is added. CU-A remains PARTIAL; CU-B remains BLOCKED.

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

## 2026-11-14 — ADR-080 CU-A distinct rejected Task Session terminal outcome (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- `SessionStatus.REJECTED` and durable `SessionRejected` event distinguish explicit parent Request rejection from execution failure.
- Operation approval rejection remains operation-scoped and leaves the Task Session ACTIVE for replanning.
- An executing or unknown native Operation remains fenced in `RECONCILIATION_REQUIRED` until independent terminal reconciliation.
- Developer-reported focused validation: **49 passed in 0.55s**. Full `pytest -q backend/tests` validation: **3,022 passed, 11 skipped, 460 subtests passed in 16.63s**, zero failures.
- The supplied output did not include `git rev-parse HEAD`; the exact tested checkout SHA is not established. See `docs/history/VALIDATION_LOG.md`.
- **Status:** rejection-state Backend regression slice PASS; CU-A remains PARTIAL and CU-B remains BLOCKED. Live macOS/TCC and Desktop/macOS E2E remain open.

---


## 2026-11-14 — ADR-080 CU-A durable Task completion attestation and finalizer (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `task_completion_attestation_store.py`: one immutable, digest-checked, fsynced completion attestation per Session, bound to Request, Session, Conversation, the exact Session revision at verification, Task and Manifest identities. Conflicting replacement is rejected.
- Added `task_completion_finalizer.py`: reuses an existing durable attestation after a crash, or runs the independent Task verifier and persists its candidate before asking SessionStore to terminalize the Session.
- SessionStore now binds the attestation ledger and exposes `record_completed_event`. Generic `record_event(..., event_type="SessionCompleted")` is rejected. RequestWorker offloads native observation capture and Task verification to a worker thread; RequestStateManager prepares outside the cancellation lock so cancellation can win while evidence is being collected. It then invokes the bounded Session commit callback under the same Request cancellation/admission lock before persisting a successful parent Request terminal transition. SessionStore rechecks active Request identity/no in-flight execution admission, applies CAS/revision/deadline/cancellation/no-active-work checks and appends the terminal event idempotently.
- Session domain completion validation additionally requires exact non-empty coverage of the immutable Task Manifest and an attestation revision equal to the Session revision being completed; stale attestations are rejected. On startup, Request recovery attempts only an idempotent commit from an already persisted attestation before marking an interrupted active Computer Use Request failed; it never performs fresh OS capture during recovery. AgentContainer binds the attestation store before Session event replay and Request recovery.
- Added `backend/tests/test_task_completion_attestation_store.py`, `backend/tests/test_task_completion_finalizer.py`, `backend/tests/test_task_postcondition_evidence_capture.py`, `backend/tests/test_macos_task_postcondition_capture.py`, `backend/tests/test_request_completion_guard.py`, `backend/tests/test_request_state_computer_use_completion.py` and `backend/tests/test_request_worker_task_completion_preparation.py` for native-adapter capture, preterminal Request gating, cancellation during capture, crash recovery and fail-closed identity checks; expanded AgentContainer composition regression.
- **Trust boundary:** source wiring now connects `TaskPostconditionEvidenceCapture` to the trusted `MacOSComputerAdapter.capture_task_postcondition` method and persists exact observations. Capture fails closed when the host adapter cannot obtain a unique process state. Live macOS/TCC behavior has not yet been validated locally, and the evidence source is not cryptographically signed. No public completion endpoint or Provider Tool Interface is added.
- **Latest developer-reported validation attempt:** checkout `2eb8ad663010b2468f670fddeb51a16ccde3ad81` produced **3 failed, 80 passed, 14 subtests passed** across the requested focused modules. The failures exposed missing Session `revision` in verifier/capture fixtures (the verifier previously raised `KeyError` instead of failing closed) and a RequestWorker path that did not explicitly downgrade a rejected preparation result. Corrections are committed in `48f13fb86d06b127c51f174bb4118d41e6ece863`, `fa00fba38cb20960364984070fb89351a723ad1a`, `2dc661f8a1753ece4f4a8806afdb6088b2fbb790` and `cb61f2c5a98277767cd45b8395c564eb109ce0ee`. Developer-reported full Backend validation on checkout `94c1a20d3ace853d06c24c667f494a683b0f5b31` subsequently passed 3,019 tests, 11 skipped and 460 subtests with zero failures; this supersedes the pending Backend-regression status for the corrected finalizer/capture slice. The dedicated focused command was not run separately. Live macOS/TCC remains unvalidated.
- **Local validation commands required on Mac (from repository root):**
  ```bash
  pytest -q \
    backend/tests/test_task_completion_attestation_store.py \
    backend/tests/test_task_completion_finalizer.py \
    backend/tests/test_task_postcondition_evidence_capture.py \
    backend/tests/test_macos_task_postcondition_capture.py \
    backend/tests/test_request_completion_guard.py \
    backend/tests/test_request_state_computer_use_completion.py \
    backend/tests/test_request_worker_task_completion_preparation.py \
    backend/tests/test_task_completion_evidence_store.py \
    backend/tests/test_task_postcondition_verifier.py \
    backend/tests/test_computer_use_session_store.py \
    backend/tests/test_agent_container_computer_use_composition.py
  ```
  ```bash
  pytest -q \
    backend/tests/test_task_completion_finalizer.py \
    backend/tests/test_task_postcondition_evidence_capture.py \
    backend/tests/test_macos_task_postcondition_capture.py \
    backend/tests/test_request_completion_guard.py \
    backend/tests/test_request_state_computer_use_completion.py \
    backend/tests/test_request_worker_task_completion_preparation.py \
    backend/tests/test_task_completion_evidence_store.py \
    backend/tests/test_task_postcondition_verifier.py \
    backend/tests/test_task_runner_computer_use_session_admission.py \
    backend/tests/test_computer_use_session_store.py \
    backend/tests/test_api_task_request_identity.py \
    backend/tests/test_request_state_persistence.py \
    backend/tests/test_computer_use_approval_api.py \
    backend/tests/test_computer_use_operation_terminal_verification.py \
    backend/tests/test_agent_container_computer_use_composition.py
  ```
  If both focused runs pass: `pytest -q backend/tests`.
- No PASS is claimed until the developer supplies the actual terminal output.
- **Status:** Backend regression coverage for the finalizer/capture slice is PASS on the stated checkout; live macOS/TCC behavior and Desktop/macOS E2E remain open. `SessionCompleted` is reachable only through the dedicated Backend finalizer and persisted attestation path. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A durable Task evidence store and verifier primitives (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `backend/agent/computer_use/task_completion_evidence_store.py`. It stores bounded immutable JSON evidence records with atomic replace/fsync, POSIX file locking, restrictive permissions, content SHA-256, and exact Request/Session/Conversation/Task/Manifest/application/condition binding. Same Task/Session idempotency-key reuse with changed content or metadata conflicts.
- Added `backend/agent/computer_use/task_postcondition_verifier.py`. It validates the immutable Task Manifest, exact evidence coverage, identity binding, evidence source/verifier metadata, strict observation schema, positive PID, true postcondition and a 30-second freshness window (2-second future skew). It emits only an attestation candidate.
- AgentContainer composes both services. The store is durable; the verifier is read-only. Neither changes Session state. The attestation candidate is not persisted and cannot authorize `SessionCompleted`.
- Added focused tests in `backend/tests/test_task_completion_evidence_store.py` and `backend/tests/test_task_postcondition_verifier.py`.
- Source/test commits: `8567c6f2883e445ce804213f013b2568f5749afa`, `16de8cfcbb594737cf755a629322d05981433d7f`, `975e2bd6aae5e5ac715521fef20386c6d842f418`, `733b327a8c84e7b0c4ab480e1d03e0b7959f7a33`, `b02217e7bcbc6ee8541b13462199c9d346ab47e1`, `e136303a2cde41f3dc87ed505ef893ba27b0f9e2`, `db00beb86888284dfe49bef7b591fdf3e4ee8527`, `29ac91bf39c2d32337885b8ad0a68636f099d4d6`.
- **Known boundary:** native macOS observation capture has not yet been wired to `store_observation`; the new module is a Backend-owned persistence/verification primitive, not proof of a live macOS state. No finalizer, durable attestation ledger, or completion transition is enabled.
- **Validation:** pending local execution. Do not mark PASS until the developer runs the new tests, ADR-080 focused regressions and full `backend/tests` on the exact resulting checkout.
- **Status:** CU-A PARTIAL; CU-B BLOCKED.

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
## 2026-11-14 — ADR-080 CU-A immutable Request/Session identity fence (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Added `assert_request_session_binding` to validate Request ID, Conversation ID, canonical Provider ID, Computer Use Provider ID, Model ID, Provider fingerprint and `computer_use_enabled` against the durable Session before terminal Request or Operation-to-Session reconciliation.
- Read-only Operation terminal recovery additionally requires Session Request ID equality and equality between persisted Session policy fingerprint and the current Backend policy fingerprint. Mismatch fails closed before terminal verifier invocation.
- Regression tests cover Provider ID/fingerprint drift and policy fingerprint drift; mismatch paths must not mutate Session or call the verifier.
- Exact validated checkout: `43e0d6cf8374b4bc819451879121d2718c13d54d`; focused nine-module result: **134 passed, 11 subtests passed**; full `backend/tests`: **2,959 passed, 11 skipped, 451 subtests passed**. Full evidence is in `docs/history/VALIDATION_LOG.md`.
- Source/test commits: 2323f6ed258e3ca894f54feb3af16f47c12118e8, 30aa17edd8500518e1a2018175c5a2506eaf54c2, f2d81391ab2104cdb86d5fb2c2402b22a7f1d3f6, aad9cdd00c410cb634ac2a26202b5ba96d46cc03, 623c5bedcfcbfc0df4c04903954bce5cc5cc26bb, 43e0d6cf8374b4bc819451879121d2718c13d54d.
- Validation is developer-reported. The docs-only sync itself is not tested.
- **Status:** this identity-fence slice is validated. CU-A remains PARTIAL; CU-B remains BLOCKED. No new Action type or dispatch capability was enabled; preserve local `backend/data/` and `data/`.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal verification recovery and Session reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Reused OperationTerminalVerificationUseCase; no parallel verifier was introduced. Its recovery entry accepts only unknown/verifying Operations carrying operation_terminal_verification_required or terminal_verification_unknown, and only with a durable Session whose active Operation and immutable Request/Conversation/Provider/Model binding match.
- The Store permits the read-only verification claim after Operation deadline only for that recovery state; the deadline continues to block new Action dispatch. All Actions must be succeeded, independently verified and backed by durable Action Evidence before whole-Operation verification begins.
- Recovery bypasses the volatile Request scope guard only after the durable Session binding is validated; it can resume after that scope is released even if the parent Request is still awaiting Computer Use. A conflicting non-null Request Operation binding is rejected. Normal non-recovery verification retains the existing Request scope guard.
- After Operation terminal persistence, reconcile_terminal_operation_session advances the Session via revision/CAS and idempotent OperationVerified / Reconciled events. It then applies cancellation, failure or expiry from the parent Request. A completed Request without Session completion Evidence fails closed.
- Operation restart recovery preserves terminal-verification eligibility only if every Action is already independently succeeded with durable Evidence; otherwise interrupted Actions remain unknown and fenced. Terminal Operation replay retries Session reconciliation, repairing a crash between the Operation Store and Session Store. Verifier-unavailable recovery remains retryable; native Action dispatch is never repeated.
- Regression tests cover terminal Request recovery, verifier-unavailable retry, mismatched Session binding, verified Operation failure feedback, cross-store crash repair, read-only verification after Operation deadline and terminal Request reconciliation after Session feedback resumes.
- Commits: d5f9df742f40f89f63648ca3ed87d2d8a97cbb73, dd7afc6fa8de7bcb71c301dcbb81c4189cc77eb2, c4c4337f500f14b7fa61c7f8685692319c5f8e22, b7936a2baf8178ae98e15215a0f1d1041f3d1253, 9e4d0612164d446282c37772fcce7e2ca1f84ccc, f7ea26873ce22fcebacf559891b9e368234c2b60, f6d5867cc8b63fa8a59024cc1fa2f781824271f7, 06270959b733ec4e5f2f3249e41fe418275e0438, 7cd78e3e441b82bb7275a927b4610cbc3a2f90ea, 339b5f06dc117b511b05c13f0aac332fe79f7681, 13e79e8ab44d4cbb3163779f1a262b4e076b7508, d3fc299e4c1ff5993cc7f17f56423661d76fe79d, 2c7a1efb249ddc2fa14f971d79b5d9f2b118bcd6, 091fcd143130e9d7d0f0f87d8638ae95f750ba17, aff3cdfe914a547bd4c63f512555634aa5ae94fd, cb21d2d1d3a9a5aac5d3b0eb5c0cd2f067a877d2, 750fdadc7e4d179f6ce8dcf145332d4b8ad0ac09, ac7807b8b52863ee4c2e4f595105f3023b386b70.
- Developer-reported validation on exact checkout `0ff03dce9b5206be18b155bc399b255073fe5d68`: focused Computer Use regression command **129 passed, 11 subtests passed in 1.20s**; full `pytest -q backend/tests` **2,954 passed, 11 skipped, 451 subtests passed in 17.86s**; zero failures. Full commands and provenance: `docs/history/VALIDATION_LOG.md`.
- **Status:** this Operation terminal recovery and Session reconciliation slice is locally validated. CU-A remains PARTIAL; CU-B remains blocked. Documentation-only synchronization is not tested.

## 2026-11-13 — ADR-080 CU-A Action-level unknown outcome reconciliation (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- The bounded Action reconciliation implementation and regression tests are committed. The follow-up test correction is `97fb00e4a93fcfa672e6132bd88ffe0e7aa89762`.
- Developer-reported focused validation: **68 passed, 6 subtests passed in 0.80s** for Action execution, Operation API, Operation Store and startup recovery.
- Developer-reported full Backend suite: **2,945 passed, 11 skipped, 451 subtests passed in 16.65s**, zero failures.
- The test correction preserves the Store invariant: a terminal Action outcome cannot be rewritten to a conflicting outcome; only an identical outcome/Evidence replay is idempotent.
- Validation evidence and checkout-identity limitation are recorded in `docs/history/VALIDATION_LOG.md`.
- **Status:** Action-level Launch/Focus reconciliation is locally validated. CU-A remains PARTIAL because independent whole-Operation goal verification, Session finalization from `RECONCILIATION_REQUIRED`, other Action target-receipt recovery and full E2E acceptance remain open. CU-B remains blocked.

## 2026-11-13 — ADR-080 CU-A Action-level unknown outcome reconciliation (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- `ComputerUseApprovalStore.mark_operation_action_dispatch_started` persists a UTC dispatch marker against the exact Operation and Action digest before native dispatch. It is single-use, checks the Operation deadline, and prevents execution replay if a marker already exists.
- `OperationActionExecutionUseCase.reconcile_unknown_action` is read-only. It currently supports only catalogue-backed Launch/Focus Actions, verifies fresh post-dispatch application state through the existing trusted runtime verifier, persists bound Action Evidence, and uses a Store CAS to resolve the unknown Action.
- Unknown Actions lacking a durable dispatch marker, unsupported Action types, invalid/stale evidence, or mismatched identity remain unknown. No Action dispatch occurs during reconciliation.
- The API exposes the operation through the authenticated local Desktop route `/operations/{operation_id}/actions/{action_id}/reconcile`.
- A verified Action success deliberately leaves the parent Operation unknown with `operation_terminal_verification_required`; a verified Action failure makes the Operation failed. This batch does not independently verify the whole Operation goal or transition its Session out of `RECONCILIATION_REQUIRED`.
- Tests authored for dispatch-marker single-use, restart recovery preservation, successful/failed read-only reconciliation, pre-dispatch rejection and API identity mismatch. No local test execution is claimed.
- Commits: `252cdfb135d3445bdc18bf1f6ff0e7ec8fdfa9be`, `2a5b4ddc7d2d20c5d3c536deb889d7c789c8af45`, `425f9d99f89204bdb0fe0272c5328247897279e8`, `b938d710130f8188c758192c412eb28ff0ea5d9b`, `204310b72fcaf9d3a989e6e551d6d2e858840ee6`, `4eb5dd19d0c3356db0320a3ca9a0b1ff67b630bc`, `7ab658e685ad7a74b25dddeb76a3b56eab07b011`, `6c8f5627d6544d52f2f5d6b3861280152897e3d9`, `762b4990efb13fc446519636d19b2849e03fbdf4`, `49d3e51678d7ca12827db52977ae9bea4020361b`, `e62109ce8fc0febb7f4ce8845675a3a25bc64aca`, `46bde8100a30a595f3859b2c4fccf95f8db23aed`, `cf9436e8fa3ab4c1511abaabdc69891a5e054ce5`, `3006cc7ab08774e45cd778cd9c9d3116f5b6ee1f`.
- **Status:** source + regression tests committed; local validation pending. CU-A remains PARTIAL. CU-B remains blocked.

## 2026-11-13 — ADR-080 CU-A Request/Session lifecycle reconciliation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `session_lifecycle.py` to reconcile terminal Request states with the durable Task Session using revision/CAS and idempotent events.
- Cancellation of a Session without an in-flight native Operation records `SessionCancellationRequested` and `SessionCancelled`. If an Operation is executing or already has unknown outcome, the Session is kept in `RECONCILIATION_REQUIRED`; the active Operation is retained and never replayed or falsely terminalized.
- Request `completed` does not automatically complete the Session: the contract requires trusted completion Evidence. Without it, the Session fails closed. Unknown native outcomes remain fenced for independent reconciliation.
- AgentContainer now runs Session recovery before Request recovery and reconciles existing terminal Requests at startup. Request terminal callback retries are supported by RequestStateManager. Callback I/O runs outside the admission lock.
- SessionStore permits safety-critical reconciliation/cancellation events after deadline, fixing the expiry-vs-unknown-outcome fence.
- Regression tests cover idle cancellation/idempotency, missing completion Evidence, in-flight Operation cancellation/failure, restart fence preservation and startup callback retry.
- New batch local validation is pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 CU-A durable Task Session admission (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- `TaskRunner` now creates a durable Session after the RequestState has persisted the immutable Conversation/Provider/Model/fingerprint binding. The Session Store is injected from `AgentContainer` through the Task API composition.
- Session identity is independently generated; Request ID is the idempotent ownership key. Session deadline is bounded by the persisted absolute Request deadline and the 900-second Session maximum. Missing Store or failed durable admission fails the Task closed before deferred execution/Provider work is queued.
- Regression coverage added for successful Request-to-Session binding and fail-closed behavior when the Store is unavailable.
- Local validation has not been run by the assistant. See `docs/history/VALIDATION_LOG.md`; cancellation/terminal reconciliation and restart recovery remain open.

> **Historical record notice (2026-11-13):** Older entries below may refer to standalone Operation v1 / Observation-Target contracts or to the former process-wide execution gate. Those contract files are retired and their current rules are consolidated into [ADR-080](../03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract) and [COMPUTER_USE_SESSION_CONTRACT.md](../protocols/COMPUTER_USE_SESSION_CONTRACT.md). Historical statements about a global default-off gate are not current requirements; do not reintroduce a process-wide gate. Preserve the dated implementation and validation evidence as historical records.

## 2026-11-13 — ADR-080 CU-A absolute Request deadline (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Task RequestState persists a Backend-generated absolute UTC `deadline_at` at Request creation for Computer Use. Duration comes from the configured RequestWorker timeout; non-finite/non-positive durations are rejected.
- TaskRunner supplies the configured timeout when creating the Request. Deferred execution checks and reuses the original Request identity and does not create a fresh deadline.
- RequestWorker accounts for semaphore queue wait, validates deadline timezone/format, limits the Provider execution timeout to remaining wall-clock budget, and fails closed on missing/malformed/expired deadlines before engine dispatch. Non-Computer-Use timeout semantics remain unchanged.
- Source commits: `2aa4416a4fe2cb5b5e50292e2ea123dc607ac90b`, `d685c1227d6a06991b7b2ad0d44651430e209567`, `bf0828e245dc7f8800b7a5024b5d27600b75b956`, `36ae7b8c87be4bce39f047344084192ed9402010`, `770fc75421c301aa2bd869f09a20589059027c19`, `387e48f2c03bb02877f8683651eec96e8b729d1d` plus finite-duration and RequestWorker configuration hardening commits `62b6459c619ad764483bce8ce9d664b361c3a83e` and `5926899376a0070e1def1e68e06e0e869d48f880`.
- Regression tests: `3034dec8ee1c94f3db7a940db3f26677d6cc8438` and `95ae703581e40ae7bd955aa855014b756ded30a5`, `45fce5348269942e2208e6b3037396b595bfc1b6` and `0fd9e17fe1a4ebfb747052f39583952441cff640`.
- Local validation has not been run. Do not infer PASS from authored tests or GitHub commits. See `docs/history/VALIDATION_LOG.md`.
- This is Request deadline infrastructure only; it does not create a durable Task-level Session or resolve cancellation/reconciliation/restart recovery. CU-A remains PARTIAL.

## 2026-11-13 — ADR-080 CU-A domain/store and Task admission identity binding (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- ADR-080 and the unified Session Contract are the current Computer Use architecture/contract authorities.
- `backend/agent/computer_use/session_domain.py` implements Session identity validation, state machine, event transitions and Provider/policy fingerprints; `session_store.py` implements durable snapshots, append-only event ledger, revision/idempotency checks, snapshot repair and base recovery.
- Task API now requires an existing Conversation and one enabled API/Local Provider with one unambiguous model for `computer_use_enabled=true`. It computes the Provider fingerprint from trusted registry configuration. WebView Providers are rejected for Task-level Computer Use.
- RequestState now persists the Conversation ID, Provider ID, exact Model ID and Provider fingerprint; TaskRunner verifies that binding remains unchanged through deferred execution.
- Source commits: `594a14cfbe53e1a6af483640f376684cb9cd2d06`, `518e135779c20c7cbc47ca88877f9b1142b46644`, `fe6c1968b5d84cfb0b35e5dab70645c56a97a2b6`. Regression test commits: `d2bdf6cdb3000f32ab6874a0196db94f5918a82a`, `487f70e0a7a874ed5f03b6cb9a82455686df8238`.
- **Developer-reported local validation PASS** on checkout `3d23c9d72`: focused Task API identity + RequestState persistence suites returned 28 passed and 23 subtests passed; full Backend `pytest -q backend/tests` returned 2,921 passed, 11 skipped and 448 subtests passed. Exact commands/provenance are in `docs/history/VALIDATION_LOG.md`.
- Task API/TaskRunner still do not create or manage durable Task-level Sessions. The existing `POST /api/v1/computer-use/sessions` remains Request-bound ingress/bootstrap, not the Task-level Session Orchestrator.
- The generic ProviderBridge path remains text-oriented; no unified Provider Tool Interface, generic Tool dispatch or replanning loop is present.
- Default durable Action catalogue remains `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; candidate CLICK/PRESS_KEY/TYPE_TEXT descriptors are not production authorization.
- CU-A remains PARTIAL pending durable Session creation, absolute Request deadline integration, cancellation/terminal reconciliation/restart recovery and local validation. CU-B through CU-H remain open.


## 2026-11-13 — ADR-079 Batch 2 Local Ollama Vision image-egress fence (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- **Source:** `08dfb483dc2b967d2f68e4d6922775a544041af2`; **test correction:** `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`.
- Local Ollama image inference now requires Operation/request/deadline/consent/evidence revalidation before evidence access and again after model capability discovery immediately before image egress. The adapter rejects image requests without a callable final authorization hook.
- **Developer validation on exact checkout `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`:** `pytest -q backend/tests/test_native_inference_api.py` — 45 passed, 18 subtests; `pytest -q backend/tests/test_ollama_inference.py` — 7 passed, 3 subtests.
- Scope is limited to the two named Backend modules. Live Ollama image transport, macOS capture/TCC, Desktop E2E, remote API visual disclosure and overall ADR-079 acceptance remain open. No production Action is enabled.
- The developer's existing modified/untracked `backend/data/` runtime artifacts were preserved. The docs-only synchronization is not tested.

---

## 2026-11-13 — ADR-079 API Vision deadline and cancellation fences (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Source implementation commits: `3c2e38e780b528d776475879b71c8a941e3595ca` adds fail-closed Operation deadline validation, RequestState revalidation before evidence access and immediately before remote image disclosure, and durable Operation identity/status/deadline revalidation before the typed API Vision adapter. Test commit: `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1` adds expired-deadline, cancellation-race and exact-destination success regressions.
- The earlier active-RequestState guard remains in force: only `awaiting_computer_use` requests bound to the exact Operation/provider/model may proceed. Invalid or expired Operation deadlines are rejected before Provider lookup or evidence access. Cancellation or a changed/terminal Operation detected during preparation is rejected before image egress.
- Developer-run command from repository root: `pytest -q backend/tests/test_computer_use_operation_api.py`.
- Result supplied by the developer: **20 passed, 6 subtests passed in 0.49s**; zero failures.
- Evidence provenance: terminal output and `git status --short --branch` were supplied by the developer. The branch reported `main...origin/main` with no ahead/behind marker; the output did not include `git rev-parse HEAD`, so the exact local checkout SHA at test time is not independently proven. Remote `main` was verified at `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1`.
- Acceptance boundary: PASS for the named Backend API test module only. This does not establish full Backend/Desktop regression, live API image delivery/privacy, Local-model vision delivery, live Debug macOS/TCC attribution, native UI effects or end-to-end observe/act/verify acceptance. ADR-079 remains in progress; no production Action is enabled by this increment.
- No `backend/data/` files were changed. Preserve the developer's local runtime artifacts.
---

## 2026-11-12 — ADR-076 Batch 7 semantic CLICK/PRESS_KEY receipt target handoff (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- **Source:** commit `0de90668e1ae2bfaaa50788dfc096c020a40fd37` updates `macos_native_input.py` so semantic CLICK and PRESS_KEY dispatch receipts carry a MappingProxyType target locator from the trusted `SemanticOperationTarget`.
- **Bound identity:** source observation reference, application/window/element IDs, process ID/instance ID, AX role, label and AX identifier. No raw event payload, Provider-supplied locator or approved text is included.
- **Regression source:** `test_computer_use_macos_native_input.py` asserts exact locator projection and immutability for both action primitives.
- **Validation:** NOT RUN for this increment, per ADR-076 Amendment C. Do not infer PASS from authored tests or GitHub commit creation.
- **Not accepted:** this is not durable Operation CLICK/PRESS_KEY integration or an independent verifier. Catalogue remains closed; actual Quartz/CGEvent side effects, TCC responsible-process attribution, live cancellation/deadline and Desktop E2E remain open. Preserve `backend/data/`.

---

## 2026-11-11 — ADR-076 Batch 7 TYPE_TEXT integration and verifier (SOURCE IMPLEMENTED; FOCUSED VALIDATION PASS; BATCH OPEN)

- **Source state:** OperationApprovedTextResolver is composed with AgentContainer and the active payload-store lifecycle; it validates the approved Operation digest, request/conversation identity, admitted Action ledger, executing state and exact TYPE_TEXT-only Operation scope. The local authenticated content-preview API and Desktop approval UI require exact content review before approval.
- **Execution:** TYPE_TEXT dispatch flows through the durable Operation Action execution context and fixed-purpose native adapter. The dispatch receipt carries exact semantic target identity, not approved plaintext.
- **Verification:** a fresh request-owned AX baseline and current target/process identity are required. The independent verifier rejects secure/sensitive fields, hashes the trusted approved text, performs fresh AX read-back, compares exact hash/UTF-8 byte length and refuses to claim success if the value pre-existed. Evidence contains hashes/lengths only.
- **Validation:** developer-reported focused Backend command passed **47 tests** across four modules. The terminal output omitted the exact checkout SHA; see `docs/history/VALIDATION_LOG.md`.
- **Not accepted:** CLICK/PRESS_KEY verifier and complete paths, live Quartz/CGEvent side effects, macOS TCC responsible-process attribution, live cancellation/deadline, Desktop E2E and full Batch 7 acceptance remain open. No Action catalogue entry is enabled. Preserve `backend/data/`.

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

## 2026-11-10 — ADR-078 Amendment A source implementation (VALIDATION PENDING)

- Implemented `RunningApplicationDiagnosticService` as a separate local-only read-only service.
- Added `POST /api/v1/computer-use/diagnostics/running-applications` under a dedicated authenticated diagnostics router; registered in `backend/main.py`.
- Backend owns timeout (10s), diagnostic request identity, one-active-request limit, 2s cooldown, response schema/size validation and diagnostic SHA-256.
- Added Desktop client and Settings → Running Applications Diagnostic screen; result is view-memory-only and labelled diagnostic-only.
- Added `backend/tests/test_computer_use_running_application_diagnostic.py` and `desktop/test/computer_use_running_application_diagnostic_service_test.dart`.
- No call into ComputerUseExecutionUseCase/Engine, approval/Operation stores or TrustedCapabilityRegistry. No Provider egress, inventory persistence, Action catalogue change, Execution Gate change, TCC change or `backend/data/` change.
- **Validation:** tests authored, NOT RUN locally; no PASS claim. Live macOS observer/TCC and Product Chat E2E remain open.

---

## 2026-11-10 — ADR-078 Amendment A diagnostic architecture accepted (SOURCE NOT IMPLEMENTED)

- Approved a dedicated local-Desktop-authenticated, read-only inventory diagnostic endpoint under a separate router.
- Canonical endpoint: `POST /api/v1/computer-use/diagnostics/running-applications`.
- Existing dependencies confirmed: `MacOSAccessibilityObserver.discover_running_applications`; `ProcessManager.set_request_id/reset_request_id/current_request_id` and bounded managed subprocess lifecycle; `require_local_desktop_client`; separate FastAPI router registration in `backend/main.py`.
- Security separation: no ComputerUseExecutionUseCase/Engine execution, no approval/Operation state, no TrustedCapabilityRegistry product evidence, no Provider egress, no inventory persistence or ordinary log payloads.
- Fixed policy: empty request, Backend-owned maximum 10-second timeout, generated diagnostic ID, one concurrent request, short cooldown, bounded response, diagnostic-only canonical SHA-256 checksum.
- No source code, route, UI, test, execution gate, Action allowlist, Operation catalogue, TCC or `backend/data/` change was made in this design-recording step.
- **Validation:** architecture/source inspection only; tests NOT RUN. Implementation and local validation remain pending. Product-path acceptance remains OPEN.

---

## 2026-11-10 — ADR-078 global AX inventory (BACKEND LOCAL VALIDATION PASS; LIVE ACCEPTANCE OPEN)

- Tested Backend source checkout: `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`.
- Developer-reported Backend adapter module: **52/52 PASS**; full Backend discovery: **2,666 tests, 0 failures, 11 skipped**.
- Developer-reported `python -m compileall -q .` and `git show --check --oneline HEAD`: no errors reported.
- Developer-reported Swift type-check: observer, TCC preflight and Unicode input helpers **3/3 PASS**.
- Desktop: Accessibility permission focused tests **9/9 PASS**; Flutter analyzer has **17 info-level lints**, no reported errors/warnings. Debug Runner launched and exposed VM Service, with a non-fatal/unresolved “Failed to foreground app; open returned 1” message.
- MyAgent Runner's in-app permissions screen reports Accessibility Granted, Screen Recording Granted to MyAgent Runner, and Automation confirmed because System Events responded.
- This closes the reported local source/test and in-app permission checks only. No successful live `observe_running_applications` output or its request-bound evidence has been supplied; global inventory and ADR-073 live E2E acceptance remain OPEN.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset/default-off. Do not use Screen Recording to introduce screenshot fallback; preserve `backend/data/`.
- Safe-validation review: no supported independent product-path invocation exists in the current contract while the process gate is default-off. Direct helper execution is diagnostic only and does not establish Backend request/approval/evidence binding. Live inventory acceptance remains blocked pending an explicitly approved validation design; do not bypass the gate.

---

## 2026-11-10 — ADR-078 global macOS AX inventory (HISTORICAL STATUS; SUPERSEDED BY LOCAL VALIDATION PASS)

- Backend Chat Computer Use now has a target-free `observe_running_applications` action for explicit global running-app/window-title requests.
- Legacy `observe_ui_text` output is canonicalized only for a matching global User turn; its model-selected app ID is discarded. App-specific intent binding is unchanged.
- Discovery uses the existing Swift Accessibility helper, NSWorkspace and AXUIElement; output is limited to bundle ID, app name and bounded window-title strings with request-bound desktop evidence.
- At the time of this entry, focused tests had not yet been run locally. Subsequent developer-reported adapter/full-suite and Swift validation PASS is recorded above. ADR-073 live inventory/E2E acceptance remains open. Execution Gate remains default-off.

---

## 2026-11-10 — B1B full Backend validation PASS; platform acceptance handoff

- Tested source: `main` at `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported command from `backend/`: `python -m unittest discover -s tests -v`.
- Result: **2,649 tests; 0 failures/errors; 11 skipped; 12.605 seconds**.
- The sole failure in the preceding run was test isolation: two independently generated Operation IDs were compared in the mapping-order test. The test-only fix holds the Backend-generated ID constant; production identity generation and digest construction are unchanged.
- B1B authenticated Operation lifecycle API and full Backend unit-test gate are PASS. Formatter and live macOS/TCC / ADR-073 acceptance remain open.
- **Next:** Batch 2H local Debug macOS acceptance per `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`. Verify actual Runner responsible-process identity and explicit Accessibility/Automation behavior before harmless approved application-control checks. The diagnostic helper alone is not acceptance evidence.
- Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; preserve local `backend/data/`.

---

## 2026-11-10 — B1B Full Backend regression validation PASS

- Tested source: `main` at `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`.
- Developer-reported command from `backend/`: `python -m unittest discover -s tests -v`.
- Result: **2,649 tests; 0 failures/errors; 11 skipped; 12.605 seconds**.
- The preceding 2,649-test run had one failure in `test_canonical_digest_is_stable_for_mapping_order`; the test-only correction holds the Backend-generated Operation ID constant so the assertion isolates canonical mapping order. Production ID generation and digest construction remain unchanged.
- Status: **FULL BACKEND UNIT-TEST SUITE PASS**. Formatter and packaged macOS/TCC/live OS action acceptance remain open. Keep the Computer Use Execution Gate default-off and preserve `backend/data/`.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

- Implementation commit: `c615bc6ba84ef2af6350d3c43414bb8d69e91108`; API gate-test hardening: `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`.
- Developer-reported current-HEAD Operation API tests: **7/7 PASS**. Related regression suites on immediate predecessor `f64467d28c27489d1c9567c7e805e63c624d434b`: **99/99 PASS** across Action admission/execution, terminal verification, Operation store, AgentContainer composition and approval API.
- Current-HEAD `compileall -q agent core tests` and repository-root diff-check completed without reported errors.
- This is focused Backend validation, not full-suite or platform acceptance. Full Backend suite, formatter, packaged macOS/TCC and live OS acceptance remain open. Execution Gate remains default-off; do not set `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED`; preserve `backend/data/`.

---

## 2026-11-10 — B1B authenticated Operation Action lifecycle API (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added local-Desktop-authenticated routes for constituent Action admission, execution and Operation terminal verification:
  - `POST /api/v1/computer-use/operations/{operation_id}/actions`
  - `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/execute`
  - `POST /api/v1/computer-use/operations/{operation_id}/finalize`
- Admission accepts only the Action name and parameters plus the exact Operation/request/approval identity and idempotency key. The API constructs the fixed Backend-owned Computer Use Action envelope (30-second timeout; non-destructive flags false); the trusted descriptor builder and atomic RequestStateManager admission coordinator remain authoritative.
- Execution consumes only the durable admitted Action ID and exact identity tuple through the existing OperationActionExecutionUseCase. Finalization delegates to the independent OperationTerminalVerificationUseCase.
- The process execution gate is checked before Action admission/execution; a disabled gate creates no durable Action claim. Every route inherits the router's local Desktop bearer authentication. No Provider-facing route or caller-supplied descriptor/attestation was added.
- Scope remains exactly `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; no Action allowlist expansion, OS input dispatch, TCC change or `backend/data/` modification.
- Added `backend/tests/test_computer_use_operation_api.py` for fixed Action envelope construction, gate-off admission, exact identity handoff, finalization handoff and local-client authentication.
- **Validation:** new API tests and related regression suites have NOT YET been run locally. Status: SOURCE UPDATED — LOCAL VALIDATION PENDING. Preserve local `backend/data/`; keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.

---

## 2026-11-10 — B1B Operation terminal verification (FOCUSED LOCAL VALIDATION PASS; BROADER ACCEPTANCE OPEN)

**Base main HEAD:** 965187bd3834cecb51b5f85fc914beffd1ddc2ed
**Implementation commit:** `5b326d5b8f94b4f4608145ea04bd18787af94a23`
**Scope:** internal Operation terminal verification, durable Operation-scope evidence and atomic terminal finalization.
**B1B validation evidence reported by developer after pulling the base commit:**
- OperationEvidenceStore focused tests: 5/5 passed.
- Integration selection: 74/74 passed.
- The five previously failing Action execution/admission tests were also rerun individually and passed; those five are included in the 74-test selection.
- 79 distinct tests; 84 total executions including the five individual reruns. Exact command strings were not supplied.
- Full Backend suite, compileall, formatter, git diff-check and live macOS/TCC acceptance were not reported.

**Files added:**
- backend/agent/computer_use/operation_terminal_verification.py
- backend/tests/test_computer_use_operation_terminal_verification.py

**Files modified:**
- backend/agent/computer_use/approval_store.py — atomic executing→verifying claim, fail/unknown terminal outcomes, immutable failure-evidence attestation and success finalization only from verifying.
- backend/agent/computer_use/macos_adapter.py — independent read-only verification for the exact application_running/application_focused condition set.
- backend/agent/core/request_state.py — active Operation-scope guard that serializes short durable terminal writes against cancellation.
- backend/core/agent_container.py — shared per-path OperationEvidenceStore and disabled-by-default terminal-verification factory.
- backend/tests/test_computer_use_operation_store.py
- backend/tests/test_computer_use_operation_action_admission.py
- backend/tests/test_agent_container_computer_use_composition.py
- docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md
- docs/backend/COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md
- docs/03_ARCHITECTURE_DECISIONS.md (ADR-077 amendment)
- project context, roadmap, validation log and changelog.

**Implemented boundary:** re-read and re-hash every verified Action evidence record against the exact durable ledger binding; close further Action admission by atomically entering verifying; run the independent read-only Operation verifier outside the request lock; check trusted capability, exact approved target, complete canonical condition coverage, provenance, digest and freshness; persist Operation evidence; then atomically persist succeeded or failed. Unavailable/invalid evidence or a cancellation race produces unknown. The request Operation scope is released only after durable terminal state. Terminal replay is read-only.

**Limits:** exactly one approved application target; only application_running and application_focused conditions. Internal only; no HTTP route or Provider surface. No OS input dispatch, Action allowlist expansion, process-gate enablement or backend/data/ modification. Both Action execution and terminal verification remain disabled by default. Single Backend process only.

**Next source-backed gap:** the authenticated API exposes Operation create/list/get/decision but not constituent Action admission, Action execution or terminal finalization. The trusted descriptor builder, admission coordinator, Action executor and terminal verifier exist as internal components. A bounded local-Desktop API integration is the next candidate; it must retain the exact request/Operation/Action fence, process gate, local-client authentication and current two-Action allowlist. No Provider-facing route is permitted.

**Validation (developer-reported local):** terminal verification 9/9, Action admission 7/7 and AgentContainer composition 15/15 passed at `9bbe087f8e4e0502b2e6ec0d914f60cf901f6ac3`; `python -m compileall -q agent core tests` completed without reported errors at that checkout. After pulling `f64467d28c27489d1c9567c7e805e63c624d434b`, the corrected Operation store suite passed 16/16 and the repository diff-check was clean. The intervening commit changes only the test fixture and documentation whitespace, not production code. Formatter, full Backend suite and live macOS/TCC acceptance were not run. **Status: FOCUSED LOCAL VALIDATION PASS; BROADER B1B / PLATFORM ACCEPTANCE OPEN.**

---

## 2026-11-09 — B1B Durable Operation Evidence Store (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch:** B1B-DURABLE-OPERATION-EVIDENCE-01
**Base HEAD:** a0ef32b9bfef91d7a2087e1591e3c32da210a4b9
**Source commits:** b86444541f7878b2891a6836a8f27d1ba0721180, f4b46cae4d7efca5fa61f8dad2998c40dbbc0e6b, 21e1690f681c70f5cd283576b8b2f924fb72aec7, 237f48dc6650bd9d5f70348a3af12a678ec59320, 840777627deb26d696b30e1718ed47a0ac5a591e, e938cdbefb48cb7e6846b77d938fe2483916eb24, 8c8f1bf35668d3cd1e95fd566618a0729c03ae83, 487862961674be989634f706922c7705c454f04c, 3b57bf9d4f77bb6dab9300c298d26cd4ee09a9cf, 12afc7885966c7e6d1c309685b2ccb8c956551c3, 58db53e6d04965c44d9472cbf57548efcfcb4b6c, 86680191f9f8c662fa49663737a62f280e79883f, 5d0cf3aa2f41b9b3310cafdc87bf9823baf7366a, 424ad1f51bff8035004ce7c80c5e4ab90da51e4b, 5ac4e8288d287dc8681c82553f88453187221b81, 0e7a16b930f891d8118d747580249b84455ee407, cdfb772b209bdea2e985e799bb465002ae24ae04, 1a10e4f429dba7a00e5664497247410e5a181c37, 6f354b467073a1c7b3758d928f946be8b3c493a4, ee3da443ea2a153549293286543a321588cb5237, d5459b529b861190718a0087281631469f8f8b68, 4e239293d97534bfb53cafb347ba3b776c3c8fb2.

**Files added:**
- backend/agent/computer_use/operation_evidence_store.py
- backend/tests/test_computer_use_operation_evidence_store.py
- docs/backend/COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md

**Files modified:** Operation Action executor, approval store ledger schema validation, AgentContainer composition, focused Operation Action tests, Operation protocol, Backend execution/approval lifecycle contracts, ADR register, project context, changelog and validation log.

**Implemented:** immutable per-Operation evidence records; Action and future Operation scopes; exact Operation/request/conversation/Action/digest binding; bounded payload/capacity; atomic file write and fsync; read-time content digest verification; durable Action evidence persistence before verified ledger outcome; opaque evidence ID stored in Action ledger. Evidence read or persistence uncertainty is recorded as Action unknown.

**Not implemented:** Operation terminal verifier/finalizer orchestration, API exposure, HTTP routes, cross-process writer coordination, evidence retention/deletion policy, OS dispatch changes.

**Validation:** tests, compile, formatter, runtime, diff-check and OS commands NOT RUN under the standing no-validation instruction. No PASS claim. Status: SOURCE UPDATED — LOCAL VALIDATION PENDING.

**Follow-up commits:** `a5e005c7821c2ba5997d5b9a5f909ec9cb7e5b9f` moves terminal ledger replay ahead of active-fence validation so completed/failed/unknown Action retries are read-only and never redispatch; `254d26ad2f333cf7da5e555db9139e5a9424429c` adds its regression case. The Operation protocol and Backend execution lifecycle contracts now document this replay rule. Validation remains NOT RUN.

## 2026-11-09 — B1B trusted Operation Action executor and independent outcome verification (SOURCE UPDATED; LOCAL VALIDATION NOT RUN)

**Batch / task:** B1B-OPERATION-ACTION-EXECUTION-01
**Base:** `main` / `55ada8955da6308fe0f60708830551c4fead7144`
**Source commits:**
- `1133cb87142ea830b6b9d6ef632bddfe5d29c031` — trusted macOS application-state evidence verifier.
- `3e174a50ab0a784e256d67bdd00deb2ed740d63a` — Operation Action executor and independent outcome verification flow.
- `22bf8df5df72d51d6bb7b5aa72214d3bc0b00894` — AgentContainer composition factory.
- `794db213edec98ea302463d44ede7ceb08c26139` — opaque evidence target identity for application names containing spaces.
- `9006852fb6c8c11d3487eb785c7ae1cceac199e7` — retain cancellation fence on unexpected executor unwind.
- `2fd6e48301691c8173e172ef39d89066d1ab984f`, `207a3f509908be3a246af0653f4e4925b0c94479`, `0fa7d72eb435bae45f9ad968c35baff6269089d8`, `fa3c03915b04bc2cd478c0adbeb9df05b2822678`, `fd28e3a110aa3cdd77aa366afc9c4e8e0204fa99` — focused execution, verifier and composition regression tests.

**Files added:**
- `backend/agent/computer_use/operation_action_execution.py`
- `backend/tests/test_computer_use_operation_action_execution.py`

**Files modified:**
- `backend/agent/computer_use/macos_adapter.py`
- `backend/core/agent_container.py`
- `backend/tests/test_macos_computer_use_verification.py`
- `backend/tests/test_agent_container_computer_use_composition.py`

**Implemented boundary:** the internal Operation Action executor requires an existing admitted ledger entry and the exact persisted request/Operation/Action fence. It re-derives the descriptor from the durable Operation and request-owned latest User intent, compares the full canonical descriptor to the stored ledger entry, then dispatches exactly one canonical `ActionRequest` through `ActionExecutor` → `ComputerUseEngine` → the registered adapter. A bounded single-slot execution coordinator is used; Action timeout is fixed at 30 seconds for this initial application-only slice.

After dispatch, the macOS adapter independently re-queries System Events for the exact application state and stores a bounded request-owned evidence envelope in `TrustedCapabilityRegistry`. `ActionOutcomeVerificationService` checks the exact request/action/target/parameter-digest/postcondition binding, trusted read-only capability registration, evidence digest, completeness, provenance and freshness. Only then can the ledger receive verified `succeeded` or `failed`; absent/invalid evidence becomes `unknown`.

The exact Action request fence is released only after the terminal ledger write succeeds. A confirmed failed/unknown Operation releases its Operation scope after the action fence is safely released. If ActionExecutor unexpectedly raises, the ledger is marked `unknown` but the request cancellation fence is retained because worker/OS termination cannot be established. If outcome persistence or fence release fails, the remaining fence is retained. A successful Action leaves the parent Operation in `executing`; Operation-level success attestation is a separate pending step.

**Deliberate non-exposure:** no HTTP route was added and no API/client can invoke this executor in this batch. AgentContainer exposes only a trusted composition factory; its gate defaults to `false`. No invocation or OS Action was performed during this source update. The macOS verifier supports only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`; other Action types remain unmapped/denied for Operation execution.

**Validation:** NOT RUN under the standing project instruction. No test, compile, formatter, runtime, diff-check or OS execution command was run. No PASS/FAIL claim is made. Regression tests were added for gate-off behavior, exact fence binding, verified success, confirmed postcondition miss, unavailable verifier and unexpected executor exception/fence retention, plus macOS evidence capture and container composition.
**Status:** B1B PARTIAL — INTERNAL ACTION EXECUTOR + ACTION-LEVEL OUTCOME VERIFIER SOURCE UPDATED / LOCAL VALIDATION PENDING. HTTP admission/execution API, Operation-level terminal verifier/attestation orchestration, cancellation/restart race validation, and live macOS/TCC acceptance remain open. Execution Gate remains default-off and requires explicit local macOS opt-in; `RUN_PROCESS`, `CLOSE_APPLICATION` and `READ_SCREEN` remain unavailable; `backend/data/` untouched.

---

# Computer Use Implementation — Continuity & Control State

**Status:** ACTIVE CONTROL RECORD — repository-grounded; no runtime batch is declared complete by this record.
**Repository:** `MiladShzDev/workflow`
**Required branch:** `main` only
**Baseline HEAD inspected:** `7b4d840bc8798084480aa8682b6ad66bbe3be24b`
**Project rules blob SHA:** `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`
**Last state inspection:** 2026-11-09
**Execution policy for B1A:** runtime source and focused tests updated; tests/validation NOT RUN by user instruction.

> This file is the durable handoff for the Computer Use redesign. On every continuation, re-read the current Project Rules, verify `main` and HEAD, read this file, then reconcile the stated status with the live source tree and validation evidence. This file never overrides code, accepted ADRs, contracts, or actual validation evidence.

## 1. Canonical source of truth

Read in this order before making implementation changes:

1. [Project Rules](../../MYAGENT_PROJECT_RULES.md) — mandatory workflow, security, Git and validation rules.
2. [Root project context index](../../MYAGENT_PROJECT_CONTEXT_UPDATED.md) — canonical repository entrypoint.
3. [Project context](../00_PROJECT_CONTEXT.md) and [system architecture](../02_SYSTEM_ARCHITECTURE.md).
4. [Architecture decisions](../03_ARCHITECTURE_DECISIONS.md), especially ADR-073, ADR-075 and ADR-076.
5. [Computer Use Session Contract](../protocols/COMPUTER_USE_SESSION_CONTRACT.md).
6. [Unified Computer Use Session Contract](../protocols/COMPUTER_USE_SESSION_CONTRACT.md).
7. [Computer Use redesign and Batch plan](../computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md).
8. [Current Phase](../roadmap/CURRENT_PHASE.md), relevant runtime source and focused tests.
9. [Validation Log](../history/VALIDATION_LOG.md), then [Changelog](../history/CHANGELOG.md).

**Conflict rule:** actual source and observed validation evidence outrank documentation; accepted ADRs/contracts govern intended behavior; memory and earlier conversation are not implementation evidence. When source and docs disagree, record the discrepancy and resolve it before extending the affected path.

## 2. Non-negotiable invariants

- Work directly on `main`; never create or switch to a development branch.
- Before each batch: re-fetch Project Rules, branch HEAD, tree, relevant contracts, source files and tests. If HEAD changes during work, stop and reconcile before committing.
- Commit only bounded, related files. Update `main` with an expected-HEAD lease; never force-push or rewrite history.
- Never touch, stage, overwrite, reset, delete or commit anything under `backend/data/`.
- Provider output is untrusted. The only permitted mutation path remains:
  `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
- Provider must not directly mutate Workspace. Workspace mutation stays behind Local Agent.
- `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied. Do not introduce arbitrary shell, arbitrary executable, AppleScript source or unrestricted input flags.
- Computer Use Execution Gate remains default-off. Do not enable it as part of implementation.
- Historical ADR-073 imposed a text-only visual-disclosure boundary; it is superseded for current Computer Use policy by ADR-080. Visual evidence may be processed or disclosed only under the exact Operation-scoped capture consent, separate image-processing consent, and exact destination/model consent required by `COMPUTER_USE_SESSION_CONTRACT.md`. No implicit consent, fanout, fallback, WebView injection or opaque destination is permitted; absent any required consent, image processing/disclosure MUST fail closed.
- Accessibility (AX) remains the preferred semantic observation path. Screenshot capture, if later implemented, is local-only, opt-in, explicitly bound to the approved Operation and separately subject to Screen Recording TCC. No silent AX-to-screenshot fallback.
- An Operation approval is not a session-wide grant and does not bypass per-Action policy, freshness, cancellation, timeout, idempotency or outcome verification.
- An unknown execution outcome blocks replay and dependent continuation. No blind retry.
- Do not mark a capability or batch complete because a class/file/schema exists. Require the complete integrated path and its defined acceptance evidence.

## 3. Baseline facts at the inspected HEAD

At `7b4d840bc8798084480aa8682b6ad66bbe3be24b` on `main`, immediately before B1A implementation:

- ADR-076 and the v1 Operation / Observation-Target documents are historical design artifacts; ADR-080 and the unified Session Contract are the current authorities.
- The historical Operation v1 rules have been consolidated into [Computer Use Session Contract](../protocols/COMPUTER_USE_SESSION_CONTRACT.md). Durable Operation and approval runtime components are now present; the new Task-level Session runtime remains unimplemented.
- Historical Observation/Target/Visual Consent rules are consolidated into the unified Session Contract. Current Vision and disclosure status, including the remaining schema/acceptance gaps, is recorded in [COMPUTER_USE_ARCHITECTURE.md](../computer-use/COMPUTER_USE_ARCHITECTURE.md).
- The redesign proposal records Batch 2A as source-updated and Batch 2B as pending. The repository context and changelog also record the Screen Recording TCC bridge and explicit Settings request control, with local macOS validation still pending.
- Existing runtime modules include per-Action `approval_store.py`, `execution_use_case.py`, `execution_models.py`, `observation_snapshot_registry.py`, AX observer and macOS adapter. The inspected architecture history describes the execution use case as one approved proposal/one Action, not Operation-level admission.
- No Operation-level runtime store/admission/orchestrator, ScreenCaptureKit evidence capture, visual target resolver, native CGEvent adapter or multi-Action Operation session path is evidenced as complete by the accepted contracts and current redesign status.
- The latest project context records a permissions-screen scroll/layout correction and a Flutter widget-test harness correction as source-updated with local retest pending. Do not convert these into PASS claims.

## 4. Batch register and dependency order

Statuses below are the repository-documented state at the baseline above. Re-check the source before relying on them after any subsequent commit.

| Batch | Scope / dependency | Current status | Exit condition |
|---|---|---|---|
| 0 | Execution-gate containment and decision reconciliation; prerequisite to all capability work | **Source updated; focused validation historically developer-reported; product acceptance open.** Default-off is restored. | Gate remains fail-closed by default; focused local evidence and macOS/TCC/E2E acceptance are separately recorded. This does not authorize enabling the gate. |
| 1 | Operation-level approval, canonical envelope/digest, durable lifecycle, Action admission and Desktop approval integration | **IN PROGRESS. B1A source committed; local validation NOT RUN. B1B–B1D not started.** | Backend persistence/API/admission/execution and Desktop approval UX are integrated; legacy per-Action semantics are not silently promoted; lifecycle/recovery and compatibility tests pass locally. |
| 2 | Dual observation: AX + optional local visual capture; depends on Batch 1 contracts and actual app TCC identity | **IN PROGRESS. Batch 2A source added; local acceptance pending. Batch 2B not complete.** | AX-only path remains functional; ScreenCaptureKit capture is explicit-consent + TCC gated; exact evidence is request-owned, digested, bounded and expiring; no Provider media path/log/history disclosure; denial and real capture are locally accepted. |
| 3 | Semantic/visual target resolution and coordinate transforms; depends on Batches 1 and 2 | **NOT STARTED.** | Exact AX identity preferred; visual target bound to exact capture/window/display; live freshness revalidation; ambiguous/stale targets fail closed; deterministic transform and macOS smoke evidence. |
| 4 | Fixed-purpose native Swift/Quartz CGEvent input; depends on Batches 1 and 3 | **NOT STARTED.** | Bounded pointer/key events, typed arguments, exact target/focus checks, cancellation/timeout; no shell/arbitrary flags; dispatch receipt separated from verified outcome; local Swift and macOS controlled-app evidence. |
| 5 | Action catalogue, intent binding, policy/capability matrix and outcome verification; depends on Batches 1, 3 and 4 | **NOT STARTED.** | Every advertised Action has schema, binding, policy, target freshness, timeout/cancellation and deterministic postcondition verification; admission requires one valid Operation envelope. |
| 6 | Bounded session orchestrator and model feedback loop; depends on stable Batches 1–5 | **NOT STARTED.** | Recoverable observe→propose→approve→execute→verify loop; bounded resources; one active Operation per lane; no scope expansion, duplicate execution or replay after unknown outcome. |
| 7 | Security, privacy, UX and full macOS acceptance; depends on Batches 0–6 | **NOT STARTED.** | Actual process TCC attribution, visible/revocable consent, complete approval preview, fail-closed failure paths, real AX and custom-drawn app E2E, recorded local acceptance. Gate remains off unless separately authorized by accepted decisions. |

### Batch 2 internal sequencing

- **2A — Screen Recording TCC bridge:** source added in `desktop/macos/Runner/AppDelegate.swift`, `desktop/lib/services/macos_accessibility_permission_service.dart`, permissions screen and focused test/docs. Repository records status inspection plus explicit user-triggered request; local Debug responsible-client attribution and post-change tests remain pending.
- **2B — Local visual acquisition/evidence:** not complete. Requires ScreenCaptureKit capture, request-owned local evidence lifecycle, digest/TTL/bounds/redaction and explicit consent binding to the approved Operation. No Provider transport.
- Batch 2 is not complete until both the implementation and local macOS acceptance criteria are satisfied.

## 5. Exact next step

**Batch 1 source-grounded specification is now recorded in [BATCH_1_OPERATION_RUNTIME_SPEC.md](BATCH_1_OPERATION_RUNTIME_SPEC.md).** It maps the current per-Action approval path, storage, request fence, API, composition, Desktop proposal UX, source SHAs, migration constraints and acceptance gates.

B1A is committed as `8da64e15d4d3f645aa009292b4e6df9b84c44c83` (continuity/durability metadata follow-up: `fa3cfeaed1429f24089ae78021566da9e34aac35`). Its source status is SOURCE UPDATED — VALIDATION PENDING. The next bounded action is **B1B — Backend API + request admission**, but do not proceed until the user authorizes local validation or explicitly accepts continuing with validation pending.

The specification requires:

1. Trace current proposal identity/digest, durable approval claim, execution admission, API response, Desktop approval presentation and restart recovery end-to-end.
2. Decide whether existing durable approval storage can be safely extended/reused or whether a distinct Operation store is required; justify from the actual schema and migration constraints.
3. Define the canonical immutable Operation envelope and digest, backend-owned request/conversation/provider/model identities, policy version, workspace/target/content/effect scope, Action count and deadline.
4. Define lifecycle transitions, one-time approval, per-Action admission, idempotency, cancellation/expiry, crash recovery and unknown-outcome halt.
5. Map every required source/test/UI file from the current tree; do not assume filenames from old plans.
6. Define compatibility behavior: existing per-Action approval stays active until the complete Operation path is wired and accepted. No implicit migration or authorization broadening.
7. Keep OS dispatch unchanged and Execution Gate default-off in Batch 1.

The specification is now grounded in the inspected source. Batch 1 is split into B1A–B1D as documented; every sub-batch remains directly on `main`.

## 6. Batch handoff template

Every future implementation batch must update this record with:

- **Batch / sub-batch ID and scope**
- **Rules SHA, branch, base HEAD**
- **Dependencies and contracts reviewed**
- **Files inspected and files changed** (actual paths)
- **Acceptance criteria and evidence**
- **Tests/commands run** or explicit **NOT RUN** with reason
- **Local validation evidence** (command, result, environment, exact tested commit)
- **Unresolved gaps / risks**
- **Commit SHA**
- **Status:** NOT STARTED / IN PROGRESS / SOURCE UPDATED—VALIDATION PENDING / VALIDATED / ACCEPTED

A source-only change is never called validated. A developer-reported result must be labelled developer-reported and tied to its exact checkout SHA. GitHub Actions is not the project's local acceptance authority.

## 7. Current task record

- **Task:** B1A Operation domain + durable Operation record.
- **Specification:** [BATCH_1_OPERATION_RUNTIME_SPEC.md](BATCH_1_OPERATION_RUNTIME_SPEC.md).
- **Runtime code changed:** canonical Operation model, isolated durable records in the existing approval store, exact approval decision, expiry and startup recovery-to-unknown.
- **Focused tests added:** Operation contract and Operation store regression modules.
- **Tests/validation commands executed:** none; NOT RUN by user instruction.
- **Commit:** `8da64e15d4d3f645aa009292b4e6df9b84c44c83`.
- **Batch 1:** B1A SOURCE UPDATED — VALIDATION PENDING; B1B–B1D NOT STARTED. No acceptance status promoted.
- **Next action:** B1B — Backend API + request admission, after B1A review/validation authorization.


## 8. B1A implementation handoff — 2026-11-09

- **Batch / sub-batch:** B1A — Domain + durable Operation record.
- **Scope:** canonical immutable envelope; contract/policy-bound digest; strict proposal validation; isolated Operation namespace under the existing approval-store root; one-time identity-bound approval decision; expiry; restart-to-unknown recovery.
- **Rules SHA:** `23f9d741fa4f6e95f73d453cbd9e1359de7e1888`.
- **Branch / base HEAD:** `main` / `7b4d840bc8798084480aa8682b6ad66bbe3be24b`.
- **Dependencies reviewed:** ADR-076 Operation Contract v1; existing per-Action approval store; API startup lifespan; legacy proposal tests.
- **Files changed:** `backend/agent/computer_use/operation_models.py`; `backend/agent/computer_use/approval_store.py`; `backend/main.py`; `backend/tests/test_computer_use_operation_contract.py`; `backend/tests/test_computer_use_operation_store.py`.
- **Acceptance focus:** immutable canonical envelope; backend-owned identity/workspace/provider binding; policy-bound digest; path traversal rejection; remote Provider visual disclosure rejection; separate legacy/Operation persistence; idempotent exact approval; expiry; recovery to unknown without replay.
- **Tests:** focused contract/store tests added; **NOT RUN** by user instruction.
- **Validation:** NOT RUN. No local evidence and no PASS claim.
- **Storage note:** existing default path is relative to process CWD (`data/computer_use_approvals`); the new namespace reuses the same store root and lock. Absolute runtime location remains environment-dependent.
- **Status:** SOURCE UPDATED — VALIDATION PENDING. B1B, B1C and B1D remain NOT STARTED.
- **Commit SHA:** `8da64e15d4d3f645aa009292b4e6df9b84c44c83`.


## 9. B1A review hardening — 2026-11-09

## 2026-11-09 — B1A review hardening: validate Operation ID before file lookup

- **Scope:** enforce the 32-character lowercase-hex Operation identifier invariant at the shared _read_operation boundary, so every lookup path (including approval decision) rejects malformed IDs before constructing a filesystem path.
- **Dependencies:** existing Operation record schema and ComputerUseApprovalStore path ownership; no storage format or API contract change.
- **Files:** backend/agent/computer_use/approval_store.py; backend/tests/test_computer_use_operation_store.py.
- **Acceptance:** malformed Operation IDs fail with ValueError before any Operation file lookup; valid IDs retain existing behavior; legacy per-Action records remain unchanged.
- **Regression test added:** test_decision_rejects_non_opaque_operation_id_before_lookup.
- **Validation:** tests NOT RUN by standing user instruction; no PASS claim. Exact local command remains python -m unittest tests.test_computer_use_operation_store -v from backend/.
- **Status:** SOURCE UPDATED — VALIDATION PENDING. B1A remains unaccepted until local validation is authorized and recorded.


## 10. B1B prerequisite/API foundation — 2026-11-09

- **Scope:** Backend-owned persistent Workspace identity; deterministic effective ComputerUsePolicy fingerprint; canonical Operation create/list/get/decision API foundation.
- **Dependencies:** B1A Operation model/store; existing WorkspaceManager and trusted ComputerUseEngine composition; ADR-076 Operation Contract v1.
- **Files:** backend/agent/workspace.py; backend/agent/computer_use/models.py; backend/agent/computer_use/engine.py; backend/agent/computer_use/approval_store.py; backend/api/computer_use_approvals.py; backend/tests/test_workspace_manager_defaults.py; backend/tests/test_computer_use_policy_fingerprint.py; docs/implementation/BATCH_1_OPERATION_RUNTIME_SPEC.md.
- **Acceptance criteria:** identity is generated by Backend, persisted across restarts and keyed to canonical workspace path; policy fingerprint is deterministic and covers all declared policy fields plus effective adapter platform/capability surface; Operation digest binds both values; Operation API derives request/conversation/Provider/model identity from trusted state; requested Action scope is bounded by effective policy; legacy API remains intact.
- **Tests:** Workspace identity persistence and policy fingerprint regression tests added; NOT RUN by standing user instruction.
- **Validation:** NOT RUN. No PASS claim.
- **Remaining B1B:** durable Action ledger admission API, Operation-scoped request/cancellation fence, concurrency/recovery integration and tests.
- **Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. B1C/B1D NOT STARTED.
- **Source commit SHA:** `73461c9883df14acb5d50f4c330fcabbfe8c10b6`.


## 11. B1B durable Action ledger and Request admission fence — 2026-11-09

- **Scope:** persistent sequential Action ledger within the existing Operation record; request-lock serialization for Action admission/cancellation.
- **Dependencies:** B1A Operation store and canonical digest; B1B Workspace identity and effective ComputerUsePolicy fingerprint; RequestStateManager's Computer Use admission lock.
- **Files:** backend/agent/computer_use/approval_store.py; backend/agent/core/request_state.py; backend/tests/test_computer_use_operation_store.py; backend/tests/test_request_state_persistence.py; docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md.
- **Acceptance criteria implemented in source:** per-Operation sequence and idempotency; Action digest bound to Operation ID/digest; approved scope/count/deadline checks; next Action requires verified prior success; unknown/failed outcomes block continuation; interrupted admitted Actions recover as unknown; request cancellation is fenced by an operation-bound in-flight admission token.
- **Security boundary:** the durable store method accepts a Backend-prevalidated descriptor only. Public HTTP Action-admission route is deferred until common ActionProtocol, ComputerUsePolicy and fresh-target validation produce that descriptor without trusting client claims.
- **Tests:** new store and RequestStateManager regression tests; NOT RUN.
- **Validation:** NOT RUN; no PASS claim.
- **Remaining B1B:** shared trusted descriptor builder, HTTP admission endpoint, executor/outcome integration, Operation terminal finalization and race/API integration coverage.
- **Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. B1C/B1D NOT STARTED.

- **B1B Action-admission source commit:** `81f65a58139854604793c58a97d7c3e3350b494e` (tests NOT RUN; acceptance pending).


## 12. B1B Operation terminal-success attestation — 2026-11-09

- **Scope:** durable terminal-success finalization for the existing Operation record.
- **Files:** `backend/agent/computer_use/approval_store.py`; `backend/tests/test_computer_use_operation_store.py`; Operation contract and synchronized project records.
- **Implemented:** Backend-internal `finalize_operation_success` requires every Action ledger entry to be durably succeeded and verified, plus an exact match for all canonical Operation success conditions. It persists verifier/evidence binding, an attestation digest and terminal timestamp. Same-attestation retries are idempotent; conflicting attestations and post-terminal Action admission are rejected. Read validation checks the attestation and prevents a succeeded record from containing an unverified Action.
- **Not implemented:** no public endpoint and no verifier is fabricated. The future caller must be an independent local Operation-level verifier; Provider output and dispatch receipts are insufficient.
- **Tests:** regression tests added; NOT RUN.
- **Validation:** NOT RUN; no PASS claim.
- **Remaining B1B:** trusted descriptor builder, HTTP Action admission, executor + verifier integration, request-scope release, and API/concurrency/recovery tests.
- **Status:** B1B PARTIAL — SOURCE UPDATED / VALIDATION PENDING. Execution Gate unchanged.

- **B1B terminal-success source commit:** `8ca362a7822f231ede837d7398d88f23c99a361a` (tests NOT RUN; validation pending).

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



## 2026-11-11 — Batch 7 Native Input adapter regression evidence

- Confirmed developer checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65`.
- Developer-run command from `backend/`: `pytest -q tests/test_computer_use_macos_native_input.py` — **23 passed, 7 subtests passed in 0.11s**.
- Evidence covers the focused Python Native Input adapter contract and semantic target receipt tests. It does not validate live OS event delivery, UI postconditions, TCC responsible-process attribution, durable CLICK/PRESS_KEY execution, independent click/key verification or E2E.
- No runtime capability was enabled. Batch 7 remains partial; default durable catalogue remains closed for CLICK, PRESS_KEY and TYPE_TEXT.


## 2026-11-13 — ADR-079 Batch 3 Desktop one-shot visual acquisition ledger

- **Source:** Operation-keyed `ComputerUseVisualCaptureLedger` added and integrated into `desktop/lib/main.dart` for semantic target-resolution capture and final Operation observation.
- **Invariant:** at most one native capture attempt per Operation; only the opaque Backend evidence reference is retained; conflicting references are rejected; ledger state is cleared when the Operation becomes terminal. Semantic target-resolution checks the Operation deadline before beginning native capture.
- **Focused local validation:** developer-reported `flutter test test/services/computer_use_visual_capture_ledger_test.dart` from `desktop/` on checkout `01be8d329ea62c0d97d9387b130f7c937a00d61a` — **5 passed**. Full evidence: `docs/history/VALIDATION_LOG.md`.
- **Remaining:** native capture-in-flight cancellation, live ScreenCaptureKit behavior, Screen Recording TCC responsible-process attribution, packaged-app validation, full Desktop/macOS E2E and overall ADR-079 acceptance. No production Action was enabled. Preserve `backend/data/`.
- This documentation-only synchronization was not tested.

## 2026-11-14 — ADR-080 CU-A completion endpoint fail-closed boundary

- backend/api/computer_use_approvals.py no longer accepts a Desktop/client assertion as proof that a Computer Use Task completed. After checking Request/Conversation correlation, the completion endpoint returns trusted_completion_evidence_required.
- The rejected path does not complete the parent Request, cancel pending Approval/Operation records or clear request-scoped observation/visual Evidence. Regression coverage is in backend/tests/test_computer_use_operation_api.py.
- Source commit: b7288ac232fac26a8de6b9ee80bd895765fbb7ab; final test commit/checkout: 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c.
- **Developer-reported focused validation:** pytest -q backend/tests/test_computer_use_operation_api.py — **23 passed, 6 subtests passed in 0.56s**. The assistant did not execute the tests.
- **Boundary:** only the tested API fail-closed path is validated. Backend-owned completion attestation issuance/verification, successful Session finalization and Desktop caller lifecycle adaptation remain unimplemented/unvalidated. CU-A remains PARTIAL; CU-B remains BLOCKED. Docs-only synchronization is not tested.

## 2026-11-14 — ADR-080 CU-A Desktop-triggered Backend completion verification (SOURCE + TESTS COMMITTED; BACKEND VALIDATION PENDING)

- The local authenticated Session completion route is now a trigger for the Backend-owned TaskCompletionFinalizer, not a trusted client completion assertion. It requires an awaiting_computer_use parent Request and exact Request/Session/Conversation identity binding.
- Evidence capture and independent postcondition verification execute in a worker thread. Only a prepared attestation reaches RequestStateManager.set_response(..., completion_prepared=True), which performs the existing serialized SessionCompleted/Request completion commit under cancellation fencing.
- If evidence is missing or unverified, the endpoint returns task_completion_unverified and leaves the Request open. Invalid Request state and Session identity mismatch are rejected before capture.
- Added four API regressions. Source/test commits are recorded in docs/history/VALIDATION_LOG.md.
- Developer-reported Desktop validation on the prior synchronized checkout: flutter test test/native_inference_service_test.dart — 47 passed; formatter check — 3 files, 0 changed. Backend tests for this new endpoint are pending.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Live macOS/TCC and Desktop E2E acceptance remain open.

- Follow-up hardening reads back the durable RequestState after the completion setter and returns success only for status completed. A regression ensures a failed Session commit is never reported as successful. Commits: 7a0190f83432722489a123607a24e9853a89dfb3 and a44901990c0b091159a19f14c48dc2b4fe0ee9fb. Backend validation pending.

## 2026-11-14 — ADR-080 CU-A Backend completion trigger validation

- Exact developer-confirmed local checkout: `b36ec43bafe97c3ba8d7023c80c7c5f42a69f69a` on `main`. Developer-reported focused Backend validation: **95 passed, 15 subtests passed in 1.11s** across the nine completion API/finalizer/evidence/lifecycle modules. Command: `pytest -q backend/tests/test_computer_use_operation_api.py backend/tests/test_task_completion_finalizer.py backend/tests/test_task_postcondition_evidence_capture.py backend/tests/test_task_postcondition_verifier.py backend/tests/test_task_completion_evidence_store.py backend/tests/test_task_completion_attestation_store.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_worker_task_completion_preparation.py`. Also, `python -m compileall -q backend/agent/computer_use backend/api backend/core backend/tests` completed without reported errors. Evidence provenance: local Mac terminal output supplied by the developer; the assistant did not execute these checks. Full Backend suite, live macOS/TCC and Desktop/macOS E2E were not run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.
- The endpoint reports success only after reading back durable Request status `completed`. This evidence is limited to focused Backend regressions and compileall; full-suite and live platform acceptance remain open.
- Status: CU-A PARTIAL; CU-B BLOCKED.


## 2026-11-15 — ADR-080 native visual capture cancellation registry correction

- AppDelegate termination cleanup now uses the registry-owned `cancelAll()` API rather than accessing dictionary internals. It cancels in-flight Tasks but intentionally retains each Operation reservation until the Task exits and its `defer` invokes `finish`.
- Source commit: `b649978059b775598888f6f8a0d8521de7ddd9ac`.
- The preceding developer Xcode run failed at Swift compile time on stale `values/removeAll` calls; XCTest did not run. Local macOS build and XCTest validation remain pending. No PASS is claimed.
- CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 macOS Runner test validation update

- The developer supplied a successful Xcode Runner test result: all 10 reported `RunnerTests` cases passed, including the regression that keeps a cancelled visual-capture reservation until its Task exits. Xcode reported `TEST SUCCEEDED`.
- This closes the immediate local Runner compile/XCTest retest gate for the reported run. The local checkout SHA was not supplied, so no exact validated commit is asserted.
- Debug Runner launch, live ScreenCaptureKit behavior, TCC responsible-process attribution, packaged-app behavior and Desktop/macOS E2E remain unverified. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — macOS Debug Runner launch correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the redundant AppDelegate applicationDidFinishLaunching override. Its only statement called super.applicationDidFinishLaunching(notification), which raised the developer-reported Objective-C unrecognized-selector exception at launch.
- Debug local authentication remains fail-closed: both the separately launched source Backend and Xcode-launched Runner must receive the same MYAGENT_LOCAL_CLIENT_TOKEN value matching ^[0-9a-f]{64}$.
- No authentication bypass, fallback token, hard-coded secret or Backend lifecycle change was introduced.
- Validation pending: local Runner launch with the shared token, Backend health/authenticated Desktop handshake, and live ScreenCaptureKit/TCC attribution. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 Debug Runner startup smoke-test update

- Developer-reported local validation now confirms the external Backend starts successfully and the macOS Debug Runner launches to its main screen with an interactive UI when both processes receive the same local client token.
- This closes the immediate Debug Runner startup/main-screen smoke-test gate for the reported local run. No exact tested checkout SHA was supplied.
- Authenticated Computer Use request flow, live ScreenCaptureKit behavior, TCC responsible-process attribution, native Action execution, packaged-app behavior and Desktop/macOS E2E remain unverified. Do not promote CU-A beyond PARTIAL or unblock CU-B.
- The exposed local token must be rotated before further testing; token values must remain out of repository files and logs.

## 2026-11-14 — ADR-080 global inventory Action terminalization (LOCAL FLUTTER VALIDATION PASS)

- Desktop routes global running-application/window-title inventory requests to the target-free `observe_running_applications` Action. It adds this Action to the canonical model-output action contract and regression coverage.
- Desktop now stops the Computer Use model-continuation cycle after this Action, including an unverified result. A successful inventory no longer triggers a second model response that can invent an unrelated Launch Operation. Unverified outcomes are reported without automatic replay.
- The captured inventory remains `local_source_untrusted_content`; Backend completion metadata does not make application names or window titles trusted instructions or independently verified facts.
- Source commits: `750d8f882a6f926bf9726fba524ed8e305877a02` (prompt routing); `9f567c51a30003e37ed9bb021847a16d2ed5e9cd`, `e544d1e0451b3569d8aa6b3e6f6881a14f04b59d`, `53f826e6c266cab62a37b6e17cb9ddd59e593b5b` (terminal guard and regression coverage).
- Developer-reported local validation at checkout `53f826e6c266cab62a37b6e17cb9ddd59e593b5b`: `flutter test test/native_inference_service_test.dart` — **49 passed**; `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — **3 files, 0 changed** on the clean rerun.
- The developer also supplied a macOS execution card showing `running_application_inventory_captured_untrusted`, status `complete`, completeness `complete`. This is evidence of inventory Action capture only, not trusted content or full CU-A acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Live TCC/process attribution, full Desktop/macOS E2E, and Backend-owned end-to-end completion acceptance remain separate gates.

## 2026-11-15 — Targeted UI observation routing guard (LOCAL FLUTTER PASS)

- Desktop prompt contract now gives strict read-only observation of a named, already-running application precedence over model-authored Completion or Operation proposals. It requires the legacy `observe_ui_text` Backend Action and the exact user-supplied or trusted-inventory bundle ID.
- A model-generated `computer_use_complete` claim without a successful Backend observation result is explicitly disallowed. No guessed UI text or mutating Launch/Focus action is permitted for this request.
- Source commits: `d9904f1201439f61b941cc526e800f09bf68f9d3`, `cde033c98fecb459ea936b4343068384237f8fa9`, `1fb7a330aa6785d0ea93d633fb7208f12926ad48`.
- Developer-reported local validation at exact checkout `1fb7a330aa6785d0ea93d633fb7208f12926ad48`: native inference Flutter suite **49 passed**; formatter clean rerun **2 files, 0 changed**.
- The attempted VS Code observation did not produce an accepted Action/Backend completion; the model's raw `computer_use_complete` text was rejected. No successful targeted UI capture is claimed.
- CU-A remains PARTIAL; CU-B remains BLOCKED. The actual macOS no-focus observer capability and full Backend-owned completion acceptance remain open gates.


## 2026-11-15 — VS Code explicit observation intent binding (BACKEND FOCUSED PASS)

- Failure observed: Backend rejected the correctly formed observe_ui_text proposal for com.microsoft.VSCode as observation_target_does_not_match_explicit_user_intent.
- Cause: the observation-intent recognizer did not accept “currently visible UI text”, lacked the VS Code bundle-ID mapping, and matched against the complete multi-paragraph user turn rather than its leading explicit directive.
- Fix: recognize the visible UI-text phrase and com.microsoft.VSCode; resolve the leading observation directive independently of subsequent read-only constraints. Exact application matching and fail-closed behavior remain in place.
- Regression tests added for the full user wording, exact VS Code bundle, wrong-bundle rejection, and API proposal admission.
- Source commits: 2ba95ee55b82e6c5d3df0f91ea517fb02f4dca3c, 1f9928545d1cf1d9a0ac87906f6d82678c32a775, 92ac0c5d017ff082a5717477aabcf6930bf64630, befd066f8a52cc37dabe3e49310912bf38c3b715, 4ca61a819e8d8af6cab11f71db37a204452f4362.
- Developer-reported local validation: pytest -q backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_approval_api.py — **79 passed, 27 subtests passed in 0.85s**.
- Scope is limited to parser/intent binding and proposal API admission. No live macOS observation or no-focus capability is established. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Live VS Code UI observation evidence (CAPTURE COMPLETE; TEXT EXTRACTION LIMITED)

- Developer supplied a successful live `observe_ui_text` execution for `com.microsoft.VSCode`: `ui_observation_captured_untrusted`, Backend status/completeness `complete`, source `macos.accessibility`.
- Exact target bundle ID and process identity were returned. The selected window ID/title was `myagent`; captured text was only `myagent` twice. AX elements were the window, groups and three unlabeled buttons; no editor content appeared. Treat this as a successful, bounded AX traversal with sparse content, not proof of complete VS Code UI text capture.
- Observer source reads the target process's own `AXFocusedWindow` and does not activate/focus the target application. The returned elements have `focused=false`. Evidence is still local-source untrusted content.
- Opaque observation ref `G9dgaLkOUy7IKtQ_em8nYuk9b9KZU1NItNi9jMVHbOI`; content SHA-256 `f014d7e704c38bccc29fe22182453272a47f9aaa598d0656addf8a0b89a9c37f`.
- Scope: live observer invocation and target binding are demonstrated; meaningful editor text extraction and full CU-A acceptance are not. CU-A PARTIAL; CU-B BLOCKED.

## 2026-11-15 — VS Code Accessibility child traversal diagnostics (FOCUSED BACKEND PASS)

- Root cause candidate: macos_accessibility_observer.swift previously returned from a node whenever AXChildren could not be read or cast, treating all such cases as normal leaves. That could silently produce a sparse tree marked complete. The prior live VS Code evidence did not include per-node AX status, so the cause of that exact result remains unconfirmed.
- Observer now treats AXError .noValue as a normal leaf; any other AXChildren read error or malformed child value sets truncated = true. This corrects completeness reporting, not the underlying availability of editor text.
- Commits: source a1ac289f1ac857ef3c88f2d51d93b99761947e3e; regression guard 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-reported local checks from backend/: pytest -q tests/test_macos_accessibility_observer.py — 15 passed, 1 skipped; swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift — no reported errors.
- No application focus, activation, click, typing or setting change was performed. AXEnhancedUserInterface was not enabled. Repeat the same read-only VS Code observation to learn whether the result is now truncated or remains complete with sparse content.
- Scope is focused regression validation and Swift type-check only. Useful/full editor text extraction remains unproven. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 Desktop duplicate read-only observation prevention

- Fixed a continuation loop in which Desktop resumed model inference after a successful strict read-only `observe_ui_text` Action. The model re-proposed the same Action, causing a second approval and a second live Observer execution.
- `NativeInferenceService.isStrictReadOnlyUiObservationRequest` recognizes explicitly strict read-only visible-UI-text requests that prohibit app launch/activation/focus, click, typing, keypress, mutation and window switching; compound launch/interact prompts are excluded.
- `isTerminalComputerUseAction` treats `observe_ui_text` as terminal only when bound to that original strict-read-only prompt. `main.dart` then displays final observation feedback and returns without another model call. Generic observation and compound workflows retain their continuation behavior.
- Source commits: `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7`, `5c970c2acc0690401baedb92ae0991fd3f89b3fb`; regression test commit: `1b6606651520f10bddb848ba3346322ca773dc28`.
- Developer-reported local command: `flutter test test/native_inference_service_test.dart` — **49 passed**. The following formatter command reported `Formatted ... (3 changed)`; it modified `lib/main.dart`, `lib/services/native_inference_service.dart` and `test/native_inference_service_test.dart`. The test was run before formatting and was not rerun afterward; checkout SHA was not supplied.
- Validation scope is the focused NativeInference Flutter test module. The formatter output is not evidence of a clean no-change check. Repeat the test after formatting before treating the formatted working tree as validated.
- The duplicate-execution fix does not resolve sparse VS Code Accessibility text. The previously supplied live observation captured only `myagent` twice. CU-A remains PARTIAL; CU-B remains BLOCKED.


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



## 2026-11-15 — ADR-080 CU-A Desktop completion trigger enforced at Service boundary (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- NativeInferenceService.completeComputerUseSession now requires ComputerUseSessionCompletionTrigger and returns without issuing HTTP for Operation decisions/outcomes, Action failures or parent Request terminal callbacks. The explicit model-completion trigger is passed by the sole Desktop call site.
- Added a regression asserting zero HTTP requests for all non-completion triggers; retained the positive model-completion path test, which still expects Backend evidence to be required.
- This closes a caller-level bypass risk; it does not make a model assertion authoritative or bypass Backend Task postcondition verification and durable attestation.
- Local validation pending: focused Flutter test and Dart format check. CU-A remains PARTIAL pending broader local Backend/Desktop/native macOS acceptance gates; CU-B remains BLOCKED.


## 2026-11-15 — CU-A Desktop completion-trigger guard focused validation

- Developer-reported `flutter test test/native_inference_service_test.dart`: **50 passed**.
- The test ran before the subsequent Dart formatter changed the three targeted files. Post-format test rerun and a clean formatter rerun remain pending.
- The focused Service-boundary regression is validated only in its pre-format state. No full Desktop/macOS E2E or full CU-A acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — CU-A Desktop completion-trigger guard post-format validation

- Developer-reported formatter verification: **3 files, 0 changed**.
- Developer-reported post-format `flutter test test/native_inference_service_test.dart`: **50 passed**.
- This closes the local formatting and focused regression gates for this Service-boundary hardening slice. It does not establish full CU-A acceptance, native macOS/TCC acceptance, or Desktop/macOS E2E. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — CU-A Provider-interaction recovery deferral (FOCUSED VALIDATION PASS)

- `ComputerUseSessionStore.recover_interrupted` now defers the Operation-proposed recovery branch when `active_provider_interaction_id` is still present, preserving the durable Session/event state and incrementing `deferred_provider_interactions`.
- Added regression coverage for exact snapshot and event-ledger preservation after reopening/recovery.
- Commits: `4f20e89489414ba44bb5d2dc4c8299a6e295e53f` (source), `83fd3ee5175b03232851a97fe1f7605d98b86c59` (test).
- Developer-reported local validation: **37 passed** across three focused Backend suites; targeted `compileall` completed without reported error. No local checkout SHA supplied. This is not full CU-A/macOS/TCC/E2E acceptance; CU-A remains PARTIAL and CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-synchronized checkout: `77e18d4413eb35c0b87bede4036c16131e81565e` on `main`.
- Focused Backend validation: **88 passed, 1 skipped, 19 subtests passed in 0.54s** across the Accessibility observer, macOS Task postcondition capture, Task evidence capture/verifier, evidence/attestation stores, completion finalizer and AgentContainer composition modules.
- Swift Accessibility helper `swiftc -typecheck`, targeted Python `compileall` and `git diff --check` all completed without reported errors.
- Evidence is developer-reported from the local Mac; the assistant did not execute these commands. This closes the local focused regression gate for the postcondition evidence provenance/process-instance slice only. It does not establish live helper TCC responsible-process attribution, Desktop/macOS E2E or overall CU-A acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Next intermediate work: continue implementation and focused non-E2E regressions. Bounded TCC attribution diagnostics may be performed separately; defer all end-to-end Task-completion workflows until the final ADR-080 gate.


## ADR-080 validation sequencing rule (2026-11-15)

- **E2E is a final-stage gate only:** defer all ADR-080 end-to-end tests until the complete contract implementation and its dependencies are finished. Do not run E2E workflows between implementation batches.
- Continue with focused unit/regression tests and static/type/compile/contract checks for each batch. Bounded TCC/platform diagnostics are not E2E and must not be recorded as E2E acceptance.
- Final E2E matrix and its exact results belong in `docs/history/VALIDATION_LOG.md`. Until then, do not claim overall ADR-080 acceptance; CU-B remains blocked.

## 2026-11-15 — CU-A durable evidence batch crash recovery focused validation

- Developer-reported focused Backend validation: **45 passed, 14 subtests passed** across evidence store, postcondition evidence capture, verifier and completion finalizer tests.
- Targeted Python `compileall` for the evidence store and capture modules completed without reported errors.
- This closes the focused local regression gate for durable batch journal recovery and fail-closed handling of corrupt journals. It does not establish full CU-A acceptance, live macOS/TCC behavior or E2E acceptance.
- Evidence source: terminal output supplied by the developer; the assistant did not run the commands.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Continue with remaining CU-A contract gaps using focused non-E2E validation; keep all ADR-080 E2E tests deferred to final acceptance.

## 2026-11-15 — CU-A evidence rollback journal retention hardening

- The failed-batch cleanup path now preserves the durable transaction marker if any already-published record cannot be removed. A subsequent Store initialization can retry rollback rather than losing the recovery intent.
- Added a regression for the combined publish failure + rollback unlink failure path.
- Commits: source `3e09db30062cc2c783a929d576e990ebe73ed287`; regression `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- Local validation is pending; the previously reported 45-test result predates this change. CU-A remains PARTIAL; CU-B remains BLOCKED.

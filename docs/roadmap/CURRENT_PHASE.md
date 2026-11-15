## 2026-11-15 — ADR-080 CU-A postcondition capture exception boundary (IMPLEMENTED; VALIDATION PENDING)

- Unexpected ordinary adapter/native helper and persistence exceptions now fail closed as unverified capture outcomes with no evidence references.
- Added adapter and persistence exception regressions.
- Commits: `2081345bcd56df2f728051f325dc7e287333ea8a`, `24910545bcd39382e69ca220a26c7f8b2cee2a44`, test `f0a858b0adae50ab2389a17104ef190080dbef35`.
- Local validation pending; previous 47-test focused PASS predates this change. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store read/publication fence (FOCUSED VALIDATION PASS)

- Evidence reads serialize with batch publication and startup recovery under the shared process/file lock.
- Developer-reported focused validation: **47 tests passed, 14 subtests passed in 0.32s**; targeted `compileall` completed without reported errors.
- This closes the focused validation loop for the read/publication fence only. Remaining CU-A acceptance gaps, including live macOS/TCC process attribution and final E2E matrix, remain open. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store read/publication fence (IMPLEMENTED; VALIDATION PENDING)

- Evidence Store reads now serialize with batch publication and startup recovery under the existing process/file lock.
- Added concurrency regression proving a read waits while a batch is only partially published.
- Commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Local validation is pending. The preceding 46-test PASS predates this change. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A evidence batch rollback recovery (FOCUSED LOCAL VALIDATION PASS)

- Hardened rollback handling: if a published record cannot be removed during immediate rollback, the durable transaction marker is preserved for recovery on the next Store initialization.
- Added regression coverage for publication failure + rollback failure + subsequent startup recovery.
- Developer-reported validation from `backend/`: focused four-module suite **46 passed, 14 subtests passed in 0.24s**; evidence Store/capture `compileall` completed without reported errors.
- This closes the focused validation loop for this evidence-batch reliability slice only. Remaining CU-A acceptance gaps, including live macOS/TCC process attribution and final E2E matrix, remain open. CU-A PARTIAL; CU-B BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A evidence batch reliability slice (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Task postcondition evidence capture now uses one bounded Store batch instead of sequential per-record writes.
- Store prevalidates every record, checks idempotency and capacity under one lock, stages/fsyncs new records, and rolls back records published by the current invocation if a later publication step fails. Existing single-record callers remain compatible.
- Added focused Store/capture regressions for idempotent retry and mid-batch storage failure.
- Local command pending: pytest -q tests/test_task_completion_evidence_store.py tests/test_task_postcondition_evidence_capture.py from backend/. No E2E is part of this intermediate slice.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding

- Corrected Task completion evidence capture to use the trusted read-only Swift Accessibility helper instead of the osascript / System Events process query. The helper requires Accessibility trust, resolves the exact bundle ID, reads the AX application role, and for application_focused cross-checks NSWorkspace.frontmostApplication with the target application's AX focused window. It does not activate or focus the target.
- Capture now emits a versioned schema_version=1 observation and binds PID and launch-date-derived process-instance identity, re-resolves the bundle ID after observation, and fails closed if the process instance changes. The independent Task verifier requires the exact process-instance field in the persisted evidence.
- The public evidence provenance remains macos.accessibility / ui.accessibility, now aligned with the actual capture mechanism. Operation-level System Events paths are unchanged.
- Source commits: Swift helper a6da902751c849a812267c8c412552dc6436ec1e, Python observer 3a80209b97a8d287f6da51c607f61b519980c6bf, adapter d1bb727f36f0b23781d1d313e69396a176504890 and strict validation 1c233de5fd6ff2a5196072292c117e7c89e5def1, evidence capture/verifier b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80 and 17d504c4ea7ee65be6d66fbb57aedb5297831799; regression commits are recorded in the Validation Log.
- Local validation pending: focused Backend pytest modules, Swift helper type-check and compileall must be run on the developer Mac. No test/build PASS is claimed. Live helper TCC responsible-process attribution and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.
## 2026-11-15 — CU-A Desktop cancellation-race validation update

- Developer reports `task_service_test.dart`: **36 passed** and `native_inference_service_test.dart`: **53 passed**.
- Final Dart formatter invocation reported **0 changed** across the five target files. The initial format-check invocation changed files; test runs preceded the final formatting pass.
- No macOS/TCC/live E2E acceptance is established. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — CU-A Desktop prompt terminal cleanup follow-up

- Closed a source-level lifecycle gap where a cancellation request racing with an already-terminal parent Request could leave its prompt occupying bounded Desktop registry capacity. Cleanup now requires exact Backend-confirmed terminal Request identity when cancellation itself is not confirmed.
- Commits: source `abb54002d8f920d03b9800a2eefa511211401c0e`; regression `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`.
- Local validation pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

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

## 2026-11-15 — ADR-080 CU-A Desktop prompt-context lifecycle hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Bounded original-prompt retention now covers both Local and API Provider Session paths; confirmed parent Task cancellation removes the exact Request context. Operation-level cancellation preserves parent Session context for safe continuation after reconciliation.
- Three focused registry tests added. Local Flutter test and formatter validation are pending; this does not close Desktop/macOS or CU-A acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A completion identity fence (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The focused Backend suite covering completion finalization, attestation, Session persistence and Request completion guard passed: **71 passed, 12 subtests passed in 0.62s**.
- Remaining CU-A work is not considered accepted by this focused test result; live macOS/TCC and end-to-end acceptance evidence remain open.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added fail-closed Request/Session immutable binding checks before and after Task postcondition capture and again at the SessionStore completion persistence boundary.
- Regression coverage includes Conversation, Provider ID, Computer Use Provider ID, Model ID and Provider fingerprint drift, including drift after preparation and immediately before durable completion.
- Source commits: 980727c187605d8a46215ee979e6fc1526da82d5, f095976f552f579cc80acf2710787ebc3a8a387f; tests: 5b408e182c850eae26f6346225dfa4cf8ba64975.
- Local focused validation pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — Accessibility title-only regression fixture correction

- Follow-up test-only commit on `main`: `fafccdc4b3125d499ab9e35b36a6786320c1c34c`.
- Corrected the title-only fixture to use actual newline characters, matching the helper's JSON-decoded text. The previous literal backslash-n was incorrectly classified as non-title content by the test input.
- No production behavior changed. Local focused pytest and Swift type-check are pending; CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-15 — VS Code/Electron title-only AX result fails closed

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- A successful `AXChildren` traversal that yields only the focused-window title/native chrome is no longer surfaced as `status=complete` UI-text evidence. The Backend now downgrades that result to `unsupported` and clears text/elements while retaining the exact window/process identity.
- Added a regression for the observed `myagent`-only tree and a guard that the Swift observer never writes `AXManualAccessibility` or any other target-app AX attribute.
- This is deliberately read-only. Electron documents that its Chromium accessibility tree may be disabled until assistive technology is detected or accessibility is manually enabled; the manual `AXManualAccessibility` path is a write and is excluded from this request. See https://www.electronjs.org/docs/latest/tutorial/accessibility.
- **Validation pending:** run from `backend/`: `pytest -q tests/test_macos_accessibility_observer.py` and `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. No local test, Swift type-check, or live VS Code extraction PASS is claimed. A complete VS Code editor-text result remains unproven; CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 remove orphaned Runner locator tests (SOURCE COMMITTED; LOCAL RETEST PENDING)

- Removed three stale XCTest methods referencing the absent, unused `DevelopmentBackendLocator` type. Current Debug startup remains external-backend mode.
- Re-run the Runner XCTest target locally after fast-forwarding to the corrective commit. No test/build PASS is claimed until the developer supplies output.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Live TCC attribution and Desktop/macOS E2E remain unaccepted.

---

## 2026-11-15 — ADR-080 macOS Swift compile correction (SOURCE COMMITTED; RETEST PENDING)

- Fixed the reported actor-isolated initializer error by removing type-wide `@MainActor` from the registry; all production operations remain called from explicit main-actor Tasks.
- Re-run the Runner XCTest target after fast-forwarding to `39ccbfe3821d41d11b2a6f60490eca660ac66ac3`. The prior attempt failed at compile time, so the test is still pending.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Live TCC attribution and Desktop/macOS E2E have not been accepted.

---

## 2026-11-14 — ADR-080 native capture cancellation race hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Source commit: `c7b1a2721a0323e34cb491e37e98f3a9b7b9bd28`; Swift regression-test refinement: `21b45f99c4e7067fba646ae87e18108800df59e0`.
- The native Runner retains the per-Operation visual-capture reservation until the actual capture Task exits, even after cancellation is requested. The test awaits Task exit and checks completion-defer cleanup.
- Local Runner XCTest and Debug Runner compilation/launch remain pending. This does not prove live TCC attribution, actual capture acceptance, or Desktop/macOS E2E. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native capture cancellation race hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The native Runner now retains the per-Operation visual-capture reservation until the actual capture Task exits, even after cancellation is requested. This closes the overlap window created by removing the reservation while ScreenCaptureKit may still be awaiting a system call.
- Added a Swift regression test for cancellation/reservation lifetime. Local Runner XCTest and Debug Runner compilation/launch remain pending.
- This is a native lifecycle hardening slice only; it does not prove live TCC attribution, actual capture acceptance, or Desktop/macOS E2E. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A Backend completion endpoint regression validated (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- The stale completion API regression now models a valid `awaiting_computer_use` Request and exact Session identity, then verifies that missing trusted postcondition Evidence returns `task_completion_unverified` without completing the Request or clearing approvals/evidence.
- Exact local checkout: `ca618128e7eed3e8c611794236d420c579ea6e77`.
- Developer-reported local validation: focused regression **1 passed**; approval API module **48 passed, 2 subtests passed**; full Backend suite **3,083 passed, 11 skipped, 522 subtests passed**, zero failures.
- No production code changed in this correction. Evidence is local Mac output supplied by the developer; the assistant did not run tests.
- **Next bounded acceptance work:** finish CU-A validation across the Desktop completion-caller lifecycle and live macOS/TCC/native evidence path, then Desktop/macOS end-to-end acceptance. Do not start CU-B Provider Tool integration or enable new Actions before CU-A is accepted.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Backend pytest success alone does not establish live macOS/TCC, packaged-app responsible-process attribution or Desktop/macOS E2E.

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
- CU-B-03 focused local regression validation PASS (developer-reported: 38 passed, 60 subtests). Next integration requires a trusted Provider adapter handshake and Tool dispatch boundary, after applicable CU-A acceptance gates.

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

## 2026-11-14 — ADR-080 CU-A distinct rejected Task Session terminal outcome (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- `SessionStatus.REJECTED` and durable `SessionRejected` event distinguish explicit parent Request rejection from execution failure.
- Operation approval rejection remains operation-scoped and leaves the Task Session ACTIVE for replanning.
- An executing or unknown native Operation remains fenced in `RECONCILIATION_REQUIRED` until independent terminal reconciliation.
- Developer-reported focused validation: **49 passed in 0.55s**. Full `pytest -q backend/tests` validation: **3,022 passed, 11 skipped, 460 subtests passed in 16.63s**, zero failures.
- The developer subsequently supplied `git rev-parse HEAD` and confirmed the exact tested checkout as `222bf328cef1487a983531319b0b55eb0aa9bdfa` on `main`. See `docs/history/VALIDATION_LOG.md` for commands, results and acceptance boundaries.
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

## 2026-11-14 — ADR-080 CU-A Task evidence primitives and AgentContainer composition (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Exact checkout: `9e28f8a0329a0aa6f8d5736dfbd9e0f537ea7c1b`.
- AgentContainer composition regression: **18 passed, 5 subtests**.
- Focused ADR-080 suite: **135 passed, 34 subtests**.
- Full `pytest -q backend/tests`: **2,982 passed, 11 skipped, 460 subtests**.
- These developer-reported local results supersede the immediately preceding “LOCAL VALIDATION PENDING” entry below. Full commands and provenance are recorded in `docs/history/VALIDATION_LOG.md`.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Native macOS evidence capture, durable completion-attestation persistence/finalization, dedicated non-success terminal transitions and Desktop/macOS E2E remain open. `SessionCompleted` remains fail-closed.

---

## 2026-11-14 — ADR-080 AgentContainer durable evidence-store path wiring correction (BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected composition to place `computer_use_task_evidence` beside the configured Computer Use Session store under the same runtime data root, and added a composition regression asserting the store path and verifier/store identity.
- Fix commits: `5bdd4f69e6299d00fdf60b662f779b83cd8ac37e`, `04b5cd62369fa063f618d94c3e8fbad01c79d472`, `57f6aa8d407dc15139b4a47f57e0c2f8d76a5478`, `5c873e3a0ffcf691e91f263d7d653bfa018550bf`.
- The later developer-confirmed full Backend run on checkout `c84f1c092ce86a9b303749e13bc3185a1c822e0a` passed **3,027 tests, 11 skipped and 462 subtests**, zero failures. This suite includes the AgentContainer composition regression. Evidence provenance: developer-supplied local Mac terminal output; the assistant did not execute the tests.
- **Status:** Backend composition correction covered by the full Backend PASS above. Live macOS/TCC capture, source authenticity and Desktop/macOS E2E remain unvalidated.

---

## 2026-11-14 — ADR-080 CU-A durable Task evidence and verifier primitives (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `TaskCompletionEvidenceStore`: immutable, bounded local evidence records bound to Request, Session, Conversation, Task digest, Manifest digest, application and condition; readback verifies content digest and exact binding. Batch publication now uses a durable transaction marker for startup rollback after interrupted publication, and runtime publication failures roll back newly published records. Idempotency key reuse with changed payload is rejected.
- Added `TaskPostconditionVerifier`: requires exact Manifest coverage, matching Request/Session identity, supported verifier/source identity, complete observation schema, positive process identity, satisfied conditions and observations no older than 30 seconds (with 2-second future skew). Missing, stale, malformed, false or mismatched evidence fails closed.
- AgentContainer now composes the store and verifier. The verifier returns an attestation candidate only; no durable attestation/finalizer or SessionCompleted transition is enabled. Native macOS evidence capture is not yet connected to this primitive.
- Source commits: `8567c6f2883e445ce804213f013b2568f5749afa`, `16de8cfcbb594737cf755a629322d05981433d7f`, `975e2bd6aae5e5ac715521fef20386c6d842f418`, `733b327a8c84e7b0c4ab480e1d03e0b7959f7a33`, `b02217e7bcbc6ee8541b13462199c9d346ab47e1`, `e136303a2cde41f3dc87ed505ef893ba27b0f9e2`, `db00beb86888284dfe49bef7b591fdf3e4ee8527`, `29ac91bf39c2d32337885b8ad0a68636f099d4d6`.
- **Validation:** pending local execution; no PASS is claimed. Run the new focused modules, existing ADR-080 focused suite, then the full Backend suite.
- **Status:** evidence persistence and pure Task verifier primitives are source-implemented but not locally validated or connected to native evidence capture. CU-A remains PARTIAL; CU-B remains BLOCKED. Completion attestation/finalizer, dedicated non-success terminal transitions and Desktop/macOS E2E remain open.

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
## 2026-11-14 — ADR-080 Desktop trusted-completion boundary (BACKEND + DESKTOP VALIDATION PASS)

- Backend and Desktop preserve the trusted completion boundary: a client/model completion assertion cannot terminalize the Request/Session; the endpoint remains pending until Backend-owned completion Evidence and independently verified Task postconditions exist.
- Desktop test `flutter test test/native_inference_service_test.dart` passed **46 tests** on exact checkout `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`. A prior 45-pass/1-failure run identified a prompt assertion that expected explicit local-only wording; commit `d832e2c143008c7e9e3406a1faa4994f5f2f61e9` corrected the prompt to require fresh local AX evidence and reject remote/inferred UI state.
- Dart formatting gate passed: `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart` — 3 files, 0 changes.
- Developer-reported Backend results: focused approval/Operation API suite **71 passed, 8 subtests**; full Backend suite **2,959 passed, 11 skipped, 451 subtests**. The Backend test checkout SHA was not included in that terminal report.
- Preserve local changes to `desktop/lib/main.dart` and `desktop/test/native_inference_service_test.dart`; preserve all runtime artifacts under `backend/data/` and `data/`. Do not stage or commit these as part of this batch.
- **Remaining CU-A gap:** Backend-owned durable completion attestation and independent Task postcondition verification; explicit cancellation, user-rejection and execution-failure terminal paths; full Desktop/macOS E2E and live TCC/native UI evidence.
- **Status:** this Backend/Desktop regression slice is validated; CU-A remains PARTIAL. CU-B remains BLOCKED and must not start until CU-A is complete and accepted. Documentation-only synchronization is not tested.

---


## 2026-11-14 — ADR-080 CU-A immutable Request/Session recovery identity fence (VALIDATED)

- Closed the RequestState-to-Session identity gap in terminal Request reconciliation and terminal Operation-to-Session reconciliation.
- Recovery now fails closed on Request/Conversation/Provider/Model/Provider-fingerprint/Computer-Use binding drift and, for read-only Operation recovery, Session Request ID or policy-fingerprint drift.
- Exact developer-validated checkout: `43e0d6cf8374b4bc819451879121d2718c13d54d`. Focused nine-module suite: **134 passed, 11 subtests passed**. Full Backend suite: **2,959 passed, 11 skipped, 451 subtests passed**.
- Source/test commits: 2323f6ed258e3ca894f54feb3af16f47c12118e8, 30aa17edd8500518e1a2018175c5a2506eaf54c2, f2d81391ab2104cdb86d5fb2c2402b22a7f1d3f6, aad9cdd00c410cb634ac2a26202b5ba96d46cc03, 623c5bedcfcbfc0df4c04903954bce5cc5cc26bb, 43e0d6cf8374b4bc819451879121d2718c13d54d. Full commands and provenance: `docs/history/VALIDATION_LOG.md`.
- **Next boundary:** continue CU-A audit for remaining Session lifecycle and trusted Task completion Evidence gaps. Do not start CU-B until CU-A is complete and accepted. Live macOS/TCC, Desktop E2E and full Provider feedback/replanning are not validated by these Backend tests.
- Documentation-only sync is not tested; preserve `backend/data/` and `data/`.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal recovery and Session reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Reused the existing OperationTerminalVerificationUseCase to resume a durable Operation in the narrow unknown/verifying recovery state after all Actions have been reconciled as independently succeeded with durable Evidence.
- Recovery validates the exact durable Session active Operation and Request/Conversation/Provider/Model bindings. It supports terminal parent Requests after volatile Request scope release without weakening normal active-Request guards.
- The existing read-only Operation verifier checks the complete canonical success-condition set. No Action dispatch occurs during recovery; deadline expiry blocks new dispatch but does not block safety-critical read-only reconciliation.
- Durable Operation success/failure is followed by CAS/idempotent Session OperationVerified / Reconciled events. Terminal Request cancellation/failure/expiry is applied only after the active Operation fence is cleared. Completed Request without Session completion Evidence fails closed.
- Terminal Operation replay retries Session event persistence after a crash between stores. Verifier-unavailable recovery remains retryable.
- Startup recovery promotes an interrupted Operation to terminal-verification recovery only when every Action is already succeeded with independent durable Evidence; otherwise the Operation remains fail-closed under `interrupted_by_restart`.
- Regression tests: terminal Request recovery, verifier retry, Session binding mismatch, verified Operation failure feedback and cross-store crash repair.
- Source/test commits: see docs/implementation/IMPLEMENTATION_STATE.md.
- Developer-reported validation on exact checkout `0ff03dce9b5206be18b155bc399b255073fe5d68`: focused Computer Use regressions **129 passed, 11 subtests passed in 1.20s**; full `pytest -q backend/tests` **2,954 passed, 11 skipped, 451 subtests passed in 17.86s**; zero failures. Exact commands and evidence provenance: `docs/history/VALIDATION_LOG.md`.
- Status: this recovery slice is locally validated. CU-A remains PARTIAL; CU-B must not start until CU-A is complete and accepted. Documentation-only synchronization is not tested.

## 2026-11-13 — ADR-080 CU-A bounded unknown Action reconciliation (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Operation Action ledger persists a single-use `dispatch_started_at` marker before dispatch. A marker already present blocks a second execution attempt; failure to persist the marker blocks dispatch.
- Startup Operation recovery preserves the marker while changing interrupted admitted Actions to unknown.
- Read-only reconciliation supports dispatched `LAUNCH_APPLICATION` and `FOCUS_APPLICATION` only. It reuses the trusted Action verifier and durable Evidence store, validates exact Operation/Action/request/conversation identity, and CAS-persists a determinate Action outcome without executing the Action again.
- Authenticated local Desktop endpoint: `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/reconcile`.
- A reconciled successful Action does not mark its Operation or Session complete. The Operation remains unknown pending independent verification of its complete success-condition set; the Session remains `RECONCILIATION_REQUIRED`. Unsupported Action types and Actions without a durable dispatch marker remain fail-closed.
- Regression test correction commit: `97fb00e4a93fcfa672e6132bd88ffe0e7aa89762`; conflicting terminal outcome replay is rejected, matching outcome/Evidence replay is idempotent.
- Developer-reported focused validation: **68 passed, 6 subtests passed in 0.80s**. Full `backend/tests`: **2,945 passed, 11 skipped, 451 subtests passed in 16.65s**, zero failures.
- Evidence provenance and commands: `docs/history/VALIDATION_LOG.md`. The exact local checkout SHA was not included in the developer terminal report.
- **Status:** this Action-level slice is validated. CU-A remains PARTIAL. Next: independent Operation-level terminal verification and Session finalization. CU-B must not start.

## 2026-11-13 — ADR-080 CU-A bounded unknown Action reconciliation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Operation Action ledger now persists a single-use `dispatch_started_at` marker before dispatch. A marker already present blocks a second execution attempt; failure to persist the marker blocks dispatch.
- Startup Operation recovery preserves the marker while changing interrupted admitted Actions to unknown.
- Added read-only reconciliation for dispatched `LAUNCH_APPLICATION` and `FOCUS_APPLICATION` only. It reuses the trusted Action verifier and durable Evidence store, validates exact Operation/Action/request/conversation identity, and CAS-persists a determinate Action outcome without executing the Action again.
- Added authenticated local Desktop endpoint: `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/reconcile`.
- A reconciled successful Action does not mark its Operation or Session complete. The Operation remains unknown pending independent verification of its complete success-condition set; the Session remains `RECONCILIATION_REQUIRED`. Unsupported Action types and Actions without a durable dispatch marker remain fail-closed.
- Regression tests cover single-use dispatch markers, restart preservation, read-only success/failure reconciliation, pre-dispatch unknown rejection and API identity binding.
- Source commits: `252cdfb135d3445bdc18bf1f6ff0e7ec8fdfa9be`, `2a5b4ddc7d2d20c5d3c536deb889d7c789c8af45`, `425f9d99f89204bdb0fe0272c5328247897279e8`, `b938d710130f8188c758192c412eb28ff0ea5d9b`, `204310b72fcaf9d3a989e6e551d6d2e858840ee6`, `4eb5dd19d0c3356db0320a3ca9a0b1ff67b630bc`, `7ab658e685ad7a74b25dddeb76a3b56eab07b011`. Test commits: `6c8f5627d6544d52f2f5d6b3861280152897e3d9`, `762b4990efb13fc446519636d19b2849e03fbdf4`, `49d3e51678d7ca12827db52977ae9bea4020361b`, `e62109ce8fc0febb7f4ce8845675a3a25bc64aca`, `46bde8100a30a595f3859b2c4fccf95f8db23aed`, `cf9436e8fa3ab4c1511abaabdc69891a5e054ce5`, `3006cc7ab08774e45cd778cd9c9d3116f5b6ee1f`.
- Validation has not been run. CU-A remains PARTIAL; Operation-level reconciliation, Session finalization and full end-to-end lifecycle acceptance remain open. CU-B must not start.

## 2026-11-13 — ADR-080 CU-A Request/Session lifecycle reconciliation (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Terminal Request callbacks now reconcile their durable Session and clean request-scoped resources. Startup runs Session interruption recovery before Request recovery, then retries callbacks for existing terminal Computer Use Requests.
- Cancellation of a safe/idle Session records cancellation intent and then terminalizes it. A dispatched/unknown Operation is never cancelled or replayed blindly: the Session remains `RECONCILIATION_REQUIRED`, with the active Operation identity retained.
- A terminal Request with status `completed` does not prove Computer Use Task completion. Without trusted completion Evidence, the Session fails closed. An executing Operation takes precedence and remains fenced for independent reconciliation.
- SessionStore now accepts safety-critical `ReconciliationRequired`, `Reconciled` and cancellation-intent events after the Session deadline so expiry cannot prevent recording an unknown side effect or cancellation fence.
- Request terminal callbacks run after releasing the Request admission lock; startup reconciliation retries existing terminal Request callbacks.
- Source commits: `ba940082bcd8ec545d59cec0218ca5897dc99e0f`, `80dd4fdc684152ac534747e64e460b916082214f`, `6abea6eb8c6cd8b6367f8994875deb92e4f9993b`, `475e765b20b8fbb8fed128a46a557486205d604e`, `9327f967d3c9d03458cd85c92ff5cca50498941e`, `7e97ba7489167cdecf62298ea0db30b1932bbf09`.
- Regression test commits: `2da0870ffe3b94cf3f371fb840b6c0739c3669bc`, `a1b7cff61ca0c8b021c48bca37ec86816757ae7f`, `3de1380566ef67caefcf1505e8999ad6c9cb4223`.
- Local validation is pending. CU-A remains PARTIAL; independent native outcome reconciliation and full end-to-end acceptance remain open. CU-B must not start.

## 2026-11-13 — ADR-080 CU-A absolute Request deadline source committed (LOCAL VALIDATION PENDING)

- RequestState now persists a Backend-generated UTC `deadline_at` at Task Request creation for Computer Use only; its duration is taken from the configured RequestWorker timeout.
- Deferred Task execution retains the original persisted deadline. RequestWorker applies the remaining budget to semaphore/queue acquisition and recomputes the remaining budget before Provider execution; missing, malformed, timezone-naive or expired deadlines fail closed before engine dispatch.
- Non-Computer-Use requests retain the previous timeout behavior.
- Source commits: `2aa4416a4fe2cb5b5e50292e2ea123dc607ac90b`, `d685c1227d6a06991b7b2ad0d44651430e209567`, `bf0828e245dc7f8800b7a5024b5d27600b75b956`, `36ae7b8c87be4bce39f047344084192ed9402010`, `770fc75421c301aa2bd869f09a20589059027c19`, `387e48f2c03bb02877f8683651eec96e8b729d1d`, `62b6459c619ad764483bce8ce9d664b361c3a83e` and `5926899376a0070e1def1e68e06e0e869d48f880` (finite-duration and RequestWorker timeout configuration hardening).
- Regression test commits: `3034dec8ee1c94f3db7a940db3f26677d6cc8438`, `95ae703581e40ae7bd955aa855014b756ded30a5`, `45fce5348269942e2208e6b3037396b595bfc1b6` and `0fd9e17fe1a4ebfb747052f39583952441cff640`.
- Tests have not been run by the assistant. Developer local validation is required; exact focused command is recorded in `docs/history/VALIDATION_LOG.md`.
- CU-A remains PARTIAL: durable Task-level Session creation/correlation, cancellation and terminal reconciliation, restart recovery and local validation remain open.

## 2026-11-13 — Computer Use next phase: Task-level Session lifecycle integration

**Current authority:** ADR-080 and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

- CU-A domain/store source exists: `session_domain.py` and `session_store.py` implement identity/state transitions, durable snapshots, append-only events, revision/idempotency checks and base recovery.
- Task admission identity binding is now implemented in source: an enabled Computer Use Task requires an existing Conversation and one enabled API/Local Provider with one unambiguous configured Model. Backend computes the Provider fingerprint; RequestState persists Conversation/Provider/Model/fingerprint and TaskRunner checks the binding across deferred execution.
- Source commits: `594a14cfbe53e1a6af483640f376684cb9cd2d06`, `518e135779c20c7cbc47ca88877f9b1142b46644`, `fe6c1968b5d84cfb0b35e5dab70645c56a97a2b6`; regression tests: `d2bdf6cdb3000f32ab6874a0196db94f5918a82a`, `487f70e0a7a874ed5f03b6cb9a82455686df8238`.
- **Developer-reported local validation PASS** on checkout `3d23c9d72`: focused Task API identity + RequestState persistence suites **28 passed, 23 subtests passed in 0.39s**; full Backend `pytest -q backend/tests` **2,921 passed, 11 skipped, 448 subtests passed in 15.62s**. Exact provenance and commands: `docs/history/VALIDATION_LOG.md`.
- TaskRunner now creates a durable Task-level Session immediately after RequestState persistence, using the trusted Conversation/Provider/Model/fingerprint binding and a Session deadline bounded by the absolute Request deadline (and the 900-second Session maximum). `find_by_request` provides durable Request-to-Session correlation.
- Cancellation propagation, terminal reconciliation, startup recovery orchestration and local validation remain open. The Session is not exposed as ACTIVE and no Provider Tool Interface is enabled.
- Next bounded slice: add an absolute Request deadline that includes queue wait, create the durable Session only after all trusted bindings are present, then implement fail-closed cancellation, terminal reconciliation and restart recovery. Do not activate Provider tools or new Actions.
- Subsequent sequence: CU-B Provider Tool Interface → CU-C Observation → CU-D Operation Coordinator → CU-E Feedback/Replanning → CU-F Workspace → CU-G Provider capability matrix → CU-H E2E acceptance.
- Preserve per-Operation approval, single-application scope, independent verification, cancellation/deadline fences and non-replayable unknown outcomes.


## 2026-11-13 — ADR-079 Local Ollama Vision final image-egress fence (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Source commit `08dfb483dc2b967d2f68e4d6922775a544041af2`; test correction commit `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`.
- Local Ollama image inference now revalidates the exact Operation/request/deadline/local-model consent and persisted evidence before image access, then again after Vision-capability discovery immediately before the image-bearing generation POST. A missing/rejected final authorization callback fails closed.
- Developer-run focused Backend commands on exact checkout `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`: `pytest -q backend/tests/test_native_inference_api.py` — **45 passed, 18 subtests passed**; `pytest -q backend/tests/test_ollama_inference.py` — **7 passed, 3 subtests passed**.
- PASS applies only to these two Backend modules. Live Ollama image delivery, macOS capture/TCC, remote API image disclosure, Desktop/macOS E2E and full ADR-079 acceptance remain open. No production Action is enabled. Preserve `backend/data/`.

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

## 2026-11-12 — ProcessManager cancellation tombstone capacity (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- **Source commit:** `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1` (parent `493e934438ee731b53cd293dc2b2e90551ae143b`); changed only `backend/agent/process_manager.py` and `backend/tests/test_process_manager.py`.
- **Contract:** ProcessManager cancellation tombstones are capped at 4,096 entries per manager and continue to expire by the existing TTL. Valid, unexpired tombstones are never evicted to admit a new ID. Existing IDs can be re-latched; active request IDs reserve capacity so inactive IDs cannot exhaust the slots needed to cancel registered helpers.
- **Cancellation behavior:** capacity rejection fails closed. RequestWorker/RequestStateManager do not transition a request to cancelled when the synchronous latch is rejected. No process-wide execution gate was introduced; the legacy no-active-child `cancel()` behavior remains unchanged. `backend/data/` was not changed.
- **Developer-run commands** (repository root):
  - `pytest -q backend/tests/test_process_manager.py` — **19 passed in 1.28s**.
  - `pytest -q backend/tests/test_request_worker.py backend/tests/test_request_state_persistence.py` — **28 passed in 1.54s**.
- **Evidence provenance:** both complete terminal outputs and the fast-forward sync to source commit `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1` were supplied by the developer. The assistant did not execute tests or other validation.
- **Acceptance boundary:** 47 focused Backend tests passed across the three named modules. This does not prove live Quartz/CGEvent delivery, TCC attribution, live macOS cancellation/deadline, packaged-app behavior, Desktop/macOS E2E or overall ADR-076 Batch 7 acceptance. Batch 7 remains open; default durable Action catalogue remains Launch/Focus only.
- This entry is documentation-only synchronization. The docs-only commit is not tested. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 cancellation/deadline fencing (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- **Source commits:** `f837fa1196049880d31cdda0a8aa2a2ff098f094` adds request-scoped cancellation tombstones and helper-spawn/deadline fencing, permits cancellation during a bound durable Operation Action while retaining its fence, and adds final Operation/deadline rechecks plus Swift pre-event deadline checks. `87093266442336c7de321c90e35d01cd0c3f80d3` fixes duplicate RequestWorker latch invocation and prevents release of a cancelled Operation scope.
- **Developer-run command** (repository root): the five focused modules `test_process_manager.py`, `test_request_worker.py`, `test_request_state_persistence.py`, `test_computer_use_macos_native_input.py` and `test_computer_use_operation_action_execution.py`; exact command: `docs/history/VALIDATION_LOG.md`.
- **Result on checkout `87093266442336c7de321c90e35d01cd0c3f80d3`:** **95 passed, 7 subtests passed in 2.94s**. The prior run had 93 passed and two regression failures; the correction commit addressed both and the full focused rerun passed.
- **Validated boundary:** Backend unit/regression coverage for cancellation latching, process spawn race, deadline guards, Operation admission fence and native helper outcome classification.
- **Still open:** actual Quartz/CGEvent delivery and UI effects; TCC responsible-process attribution; live cancellation/deadline against real macOS dispatch; packaged-app validation; Desktop/macOS E2E; overall Batch 7 acceptance. Default durable catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled.
- **Evidence provenance:** terminal output and checkout identity supplied by the developer. No tests or other validation were run by the assistant. This docs-only synchronization is not tested. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 candidate Action descriptor contracts (FOCUSED BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- **Source checkout:** `40d0b63d0cc4367bab2956f9ce30560b7d2bf753`.
- **Implementation scope:** Backend-owned candidate descriptors and semantic intent guards for bounded CLICK, Tab-only PRESS_KEY and TYPE_TEXT; Desktop Runner canonical effect/postcondition mappings and direct regressions.
- **Validation:** from repository root, the developer ran the three focused suites `test_computer_use_action_descriptor_builder.py`, `test_computer_use_action_descriptor_catalogue.py` and `test_computer_use_operation_action_admission.py`; result **45 passed, 27 subtests passed in 0.22s**. Full command and evidence provenance: `docs/history/VALIDATION_LOG.md`.
- **Catalogue state:** no activation. The production default durable Action catalogue remains Launch/Focus only. Candidate metadata alone is not sufficient to authorize an Action.
- **Still open:** completion of each Action's trusted runtime/capability and target path, actual Quartz/CGEvent effects, macOS TCC attribution, live cancellation/deadline and unknown-outcome handling, packaged-app validation, and full Desktop/macOS E2E. Batch 7 remains incomplete.
- Preserve `backend/data/`; no tests, formatter, analyzer, compile or build were run by the assistant. This record is based on developer-supplied local test output.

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

## 2026-11-11 — ADR-076 Batch 7 observation-freshness fixture regression (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-confirmed checkout: `aed10774ec2d7b452f13fe397c06dba400b12d97`.
- From `backend/`, `pytest -q tests/test_computer_use_adapter_hardening.py tests/test_macos_computer_use_adapter.py` passed: **64 passed, 3 subtests passed in 0.11s**.
- The fixture now supplies a current UTC observation timestamp; Production freshness enforcement remains unchanged. Exact command and evidence boundaries: `docs/history/VALIDATION_LOG.md`.
- This closes only the two named Backend test modules. Snapshot-registry suite, live Quartz/CGEvent, TCC attribution, cancellation/deadline, Desktop/macOS E2E and overall Batch 7 acceptance remain open. No Action catalogue expansion is claimed.

---

## 2026-11-11 — ADR-076 Batch 7 semantic checkbox CLICK / Tab verification (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Scope delivered in this increment:** semantic CLICK is narrowed to an exact AX checkbox and verifies an actual boolean state change from fresh AX evidence. PRESS_KEY is narrowed to Tab against a freshly revalidated focused semantic control and verifies focus movement to a different enabled control. Other click/key variants remain unavailable.
- **Backend verifier behavior:** fresh pre-dispatch baseline and post-dispatch AX observations are bound to the same application/window/process instance. Checkbox verification requires stable exact target identity, enabled state and changed canonical boolean value. Tab verification requires exactly one fresh focused enabled control with a different stable AX identifier. Ambiguous or missing evidence remains UNKNOWN/UNVERIFIED; a verified unchanged checkbox is FAILED.
- **Native dispatch boundary:** the adapter accepts only AXCheckBox semantic CLICK and Tab. The Swift helper checks checkbox baseline state immediately before dispatch. Durable Operation execution forwards the immutable target locator from the dispatch receipt into the independent verifier.
- **Developer-reported focused validation:** from `backend/`, the two commands recorded in `docs/history/VALIDATION_LOG.md` passed **104 tests, 1 skipped, 7 subtests passed** across six modules. Exact tested checkout SHA was not supplied and is not inferred.
- **Still incomplete:** real Quartz/CGEvent UI effect acceptance; TCC responsible-process attribution; live cancellation/deadline behavior; Desktop/macOS E2E; complete Batch 7 acceptance. No new Action is enabled in the default durable catalogue.
- **Security invariants:** one approval per immutable Operation; Backend authority; per-Action validation/admission/fencing; fresh target identity; independent TCC; local-only visual evidence; no automatic replay of uncertain side effects; no process-wide gate. Preserve `backend/data/`.

---


## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (FOCUSED LOCAL VALIDATION PASS)

- **Scope delivered:** sequential multi-step execution remains within one immutable approved Operation. Desktop reuses the existing runner; Backend enforces trusted catalogue prerequisites atomically at durable Action admission.
- **Backend evidence:** on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`, the focused ten-module command passed **131 tests and 48 subtests**.
- **Desktop evidence:** on the same source HEAD, the focused runner/timeline/Operation-service command passed **32 tests**.
- **Key invariants:** Focus depends on verified Launch success only when Launch is included in the approved scope; Focus-only remains valid. Compound intent requires explicit launch and focus of the same application. No scope expansion, new Action, API/approval surface, retry/replan, native-input/TCC change or `backend/data/` modification.
- **Status:** Batch 6 implementation and focused local validation complete. Batch 7 owns real macOS dispatch, TCC, cancellation/recovery and end-to-end acceptance. See ADR-076 and `docs/history/VALIDATION_LOG.md`.


## 2026-11-11 — Batch 7 Native Input receipt regression validation (FOCUSED PASS)

- Developer-confirmed checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65`.
- Focused command from `backend/`: `pytest -q tests/test_computer_use_macos_native_input.py` — **23 passed, 7 subtests passed in 0.11s**.
- This validates the focused native adapter/receipt contract tests only. It does not close live Quartz/CGEvent dispatch, independent CLICK/PRESS_KEY outcome verification, TCC attribution, live cancellation/deadline or Desktop/macOS E2E gates.
- **Batch 7 remains incomplete.** CLICK, PRESS_KEY and TYPE_TEXT remain disabled in the default durable Action catalogue. Next bounded slice was to connect semantic CLICK/PRESS_KEY receipt locators to fresh-baseline independent verifiers and the trusted Operation execution path, without enabling the Actions prematurely.

## 2026-11-12 — ADR-076 Batch 7 Native Input runtime composition (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- The trusted Native Input adapter now contributes its declared ui.native.input capability and medium risk class to Operation runtime capability composition. AgentContainer injects the trusted adapter and the configured Action descriptor catalogue into OperationActionExecutionUseCase.
- Runtime capability binding does not grant policy authorization: the Engine policy remains an independent admission boundary. The default catalogue remains closed to CLICK, PRESS_KEY and TYPE_TEXT; Launch/Focus are the only enabled entries.
- Developer-confirmed checkout: 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d. From repository root, the three focused Backend modules passed 38 tests and 5 subtests in 0.25s. Exact command, evidence provenance and limits are recorded in docs/history/VALIDATION_LOG.md.
- This closes only the runtime/composition regression slice. Live Quartz/CGEvent effects, actual UI side effects, TCC responsible-process attribution, live cancellation/deadline, packaged-app behavior, Desktop/macOS E2E and overall Batch 7 acceptance remain open.
- Documentation-only synchronization; no tests or validation commands were run for this docs update. Preserve backend/data/.


## 2026-11-12 — ADR-076 Batch 7 durable native-input/verifier integration (FOCUSED BACKEND VALIDATION PASS)

- **Local evidence:** developer-reported command from repository root covering `test_computer_use_action_descriptor_builder.py`, `test_computer_use_operation_action_admission.py`, `test_computer_use_operation_action_execution.py` and `test_computer_use_action_integration.py` returned **59 passed in 0.23s**. Checkout `01a94ce9c6f443e882db63b09b53f8400020fc80` was reported immediately before the run; no separate post-run SHA was supplied. See `docs/history/VALIDATION_LOG.md` for the exact command.
- **Validated boundary:** focused Backend descriptor composition, durable admission, Operation execution/fencing/recovery and Action integration regressions only.
- **Still incomplete:** full Batch 7 acceptance; real Quartz/CGEvent UI effects; TCC responsible-process attribution; live cancellation/deadline behavior; packaged-app validation; Desktop/macOS E2E. No new Action is enabled in the default durable catalogue; Launch/Focus remain the only enabled entries, and CLICK/PRESS_KEY/TYPE_TEXT remain disabled.
- **Next:** continue the remaining Batch 7 acceptance audit and identify any unclosed verifier/native dispatch lifecycle gaps without enabling Actions ahead of complete evidence. Preserve all `backend/data/` artifacts.
- This documentation-only synchronization was not tested.


## 2026-11-12 — ADR-076 Batch 7 Native Input malformed-success receipt regression (FOCUSED LOCAL VALIDATION PASS)

- **Source change:** commit `04baedb302526b30c40de0dc4c845350f13594b1` classifies non-string helper `stdout` after `success=True` as `NativeInputDispatchUnknown`. Since the helper may already have dispatched native input, this avoids treating an unusable receipt as proof of pre-dispatch rejection and preserves durable uncertainty/fencing semantics.
- **Regression coverage:** added `success=True` with `stdout=None`; malformed JSON now asserts the precise unknown-dispatch exception.
- **Developer-reported evidence:** exact checkout `04baedb302526b30c40de0dc4c845350f13594b1`; `pytest -q backend/tests/test_computer_use_macos_native_input.py` — **30 passed, 7 subtests passed in 0.08s**.
- **Validated boundary:** focused Native Input adapter regression module only.
- **Still incomplete:** live Quartz/CGEvent effects, TCC responsible-process attribution, live cancellation/deadline behavior, packaged-app behavior, Desktop/macOS E2E and complete Batch 7 acceptance. The default durable Action catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled.
- **Next:** continue the remaining Batch 7 acceptance audit, including live macOS/TCC and end-to-end evidence. Preserve all `backend/data/` artifacts.
- This is a documentation-only synchronization; no tests or validation commands were run for this docs update.


## 2026-11-12 — ADR-076 Batch 7 candidate-only Visual CLICK AX binding (FOCUSED BACKEND REGRESSION PASS)

- **Source commit:** `f69b7bd1308986b9de760019d989fa025dcb70b0`; **test-fixture correction:** `a719858316eb0ae26cab535fc770d143f76a61c6`.
- **Scope:** dedicated visual-semantic candidate descriptor; exact fresh AX snapshot binding; unique stable enabled AXCheckBox identity; helper AX hit-test receipt; independent fresh AX checkbox-toggle verification. Visual dispatch is isolated from semantic click and engine fallback.
- **Developer-run command** (repository root):
  ```bash
  pytest -q backend/tests/test_computer_use_operation_target_resolution.py backend/tests/test_computer_use_macos_native_input.py backend/tests/test_computer_use_action_descriptor_catalogue.py backend/tests/test_computer_use_action_descriptor_builder.py backend/tests/test_computer_use_action_integration.py backend/tests/test_computer_use_operation_action_runtime.py backend/tests/test_computer_use_operation_action_execution.py backend/tests/test_macos_computer_use_verification.py
  ```
- **Result:** **139 passed, 38 subtests passed in 0.33s**. The initial run had 138 passed and one failure because a legacy cancellation test constructed a CLICK request without the now-required trusted context. The regression fixture was corrected to use Launch, preserving the test's request-ID/ProcessManager cancellation purpose without weakening the trusted CLICK boundary; the full focused command then passed.
- **Validated boundary:** eight named Backend modules only. No live Quartz/CGEvent side effects, TCC responsible-process attribution, live cancellation/deadline against native dispatch, packaged-app behavior or Desktop/macOS E2E is proven.
- **Known unresolved blocker:** visual pixel mapping uses the current CGWindow frame at dispatch; capture-time window geometry is not stored/bound. A window move/resize can therefore invalidate pixel-to-screen correspondence. Keep Visual CLICK candidate-only and disabled until geometry binding/revalidation and full acceptance.
- **Action catalogue:** unchanged; Launch/Focus only. CLICK, PRESS_KEY and TYPE_TEXT remain disabled. No process-wide gate and no `backend/data/` changes.
- This documentation-only synchronization is not tested.


## 2026-11-13 — ADR-079 Batch 3 Desktop one-shot visual acquisition ledger (FOCUSED FLUTTER VALIDATION PASS)

- Added an Operation-keyed Desktop capture-attempt ledger. It allows only one native visual acquisition attempt per Operation, stores only the Backend-issued opaque evidence reference, rejects conflicting references and clears state at terminal cleanup.
- Integrated the ledger into both semantic target-resolution and final Operation observation so a prior successful capture is reused by reference rather than capturing the same window again. The semantic target-resolution path checks the Operation deadline before native capture.
- Source/test commits: `e88ab8faa454940c18c323848a8762d27273d8f2`, `408427f5d9db6de126ec2a90ad8b089810c58eac`, `7f6937b9d617beb22e155f91fea522f627394bcc`, `01be8d329ea62c0d97d9387b130f7c937a00d61a`.
- Developer-confirmed checkout `01be8d329ea62c0d97d9387b130f7c937a00d61a`; from `desktop/`, `flutter test test/services/computer_use_visual_capture_ledger_test.dart` — **5 passed**.
- **Validated boundary:** focused ledger unit tests only. Live macOS ScreenCaptureKit/TCC attribution, capture-time cancellation, packaged-app execution and Desktop/macOS observe/act/verify E2E remain unvalidated. No production Action was enabled; preserve `backend/data/`.
- **Next:** audit and test the native capture cancellation/deadline/TCC handoff, including whether capture-in-flight can be interrupted and whether the responsible packaged app receives the TCC grant. ADR-079 remains in progress.
- This is a documentation-only synchronization; no tests or validation commands were run for this docs update.

## 2026-11-14 — ADR-080 CU-A reject client-asserted Session completion

- The authenticated Session completion endpoint now refuses to treat a Desktop/client request as Task completion evidence. It verifies Request/Conversation correlation and returns trusted_completion_evidence_required without mutating Request state, pending approvals/Operations or request-scoped observation/visual Evidence.
- Regression test: backend/tests/test_computer_use_operation_api.py. Developer-reported local run on exact source checkout 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c: **23 passed, 6 subtests passed in 0.56s**.
- **Validated boundary:** focused API rejection/non-mutation regression only. No successful completion attestation path exists yet, and Desktop call sites have not yet been adapted to distinguish success, cancellation, rejection and failure. CU-A remains PARTIAL; CU-B remains BLOCKED.
- **Next:** implement Backend-owned, durable Task completion attestation bound to immutable Request/Session identity and trusted Task/Operation postconditions; then separate cancellation/rejection/failure transitions from successful completion and adapt Desktop callers. Do not accept model text or client-provided Evidence references as authority.
- This documentation-only synchronization is not tested. Preserve local backend/data/ and data/ artifacts.

## 2026-11-14 — ADR-080 CU-A Backend completion trigger handoff (SOURCE COMMITTED; BACKEND VALIDATION PENDING)

- The local Desktop completion route now invokes Backend-owned Task postcondition Evidence capture and verification. It is not trusted as proof of completion.
- Only a prepared immutable attestation may enter the RequestStateManager's serialized SessionCompleted + Request completed commit. Unverified Evidence leaves the Request open; invalid parent state and Request/Session/Conversation mismatch fail closed before capture.
- Added four API regression cases. Exact commits and pending validation command are in docs/history/VALIDATION_LOG.md.
- Desktop focused test validation is developer-reported: 47 passed in test/native_inference_service_test.dart; formatter check reported 3 files unchanged. This does not validate Backend completion or live macOS/TCC.
- Next: run focused Backend completion/finalizer/lifecycle regressions. Keep CU-A PARTIAL and CU-B BLOCKED until local Backend and live Desktop/macOS acceptance evidence is available. Preserve all backend/data/ artifacts.

- Completion response hardening now confirms persisted Request status is completed before returning success; a failed Session commit cannot be misreported as Task completion. Source/test commits: 7a0190f83432722489a123607a24e9853a89dfb3 and a44901990c0b091159a19f14c48dc2b4fe0ee9fb. Backend validation remains pending.

## 2026-11-14 — ADR-080 CU-A Backend completion verification focused validation

Exact developer-confirmed local checkout: `b36ec43bafe97c3ba8d7023c80c7c5f42a69f69a` on `main`. Developer-reported focused Backend validation: **95 passed, 15 subtests passed in 1.11s** across the nine completion API/finalizer/evidence/lifecycle modules. Command: `pytest -q backend/tests/test_computer_use_operation_api.py backend/tests/test_task_completion_finalizer.py backend/tests/test_task_postcondition_evidence_capture.py backend/tests/test_task_postcondition_verifier.py backend/tests/test_task_completion_evidence_store.py backend/tests/test_task_completion_attestation_store.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_worker_task_completion_preparation.py`. Also, `python -m compileall -q backend/agent/computer_use backend/api backend/core backend/tests` completed without reported errors. Evidence provenance: local Mac terminal output supplied by the developer; the assistant did not execute these checks. Full Backend suite, live macOS/TCC and Desktop/macOS E2E were not run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.

The focused evidence and its limitations are recorded in `docs/history/VALIDATION_LOG.md`. Documentation-only synchronization; no tests were run for this docs update.
undefined

## 2026-11-15 — ADR-080 macOS Runner XCTest retest passed

- The developer's local Xcode Runner test run succeeded with all 10 reported XCTest cases passing, including capture-reservation cancellation lifecycle coverage.
- Next validation remains Debug Runner launch and live macOS ScreenCaptureKit/TCC attribution, followed by the required Desktop/macOS integration evidence. Do not promote CU-A beyond PARTIAL or unblock CU-B based on unit tests alone.


## 2026-11-15 — ADR-080 Debug Runner launch correction (SOURCE COMMITTED; LOCAL RETEST PENDING)

- Removed the redundant AppDelegate launch override that caused applicationDidFinishLaunching: unrecognized-selector failure.
- Debug startup requires the same 64-character lowercase-hex MYAGENT_LOCAL_CLIENT_TOKEN in the external Backend and Xcode Runner environments. Setup is documented in docs/desktop/BACKEND_SUPERVISOR.md.
- Next validation: start Backend with the token, set the identical value in the Runner Run scheme, launch Runner, confirm Backend health and authenticated Desktop connection, then continue live ScreenCaptureKit/TCC validation. No PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 Debug Runner startup smoke test completed

- Developer confirmed that the Debug Runner launches, displays the main screen and accepts basic UI interaction when connected to the separately started Backend using the shared local client token.
- Next validation: rotate the exposed token, then exercise an authenticated Desktop/Backend request and collect correlated Runner and Backend logs. Continue with live ScreenCaptureKit capture and macOS TCC responsible-process attribution only after the authenticated request path is confirmed.
- This smoke test does not establish Computer Use operation completion, native Action execution or end-to-end acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-14 — ADR-080 global inventory Action continuation regression closed

- Global running-application inventory is routed through the target-free `observe_running_applications` Backend Action and is terminal in Desktop: no follow-up model proposal is requested after its result.
- Developer-reported local regression validation at checkout `53f826e6c266cab62a37b6e17cb9ddd59e593b5b`: native inference Flutter tests **49 passed**; formatter clean rerun **3 files, 0 changed**.
- Developer supplied a macOS result card with Action status `complete` and result code `running_application_inventory_captured_untrusted`. Treat the captured payload as untrusted local content, not trusted evidence or authority for subsequent actions.
- This closes the specific accidental follow-up Launch proposal path; it does not close ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. Continue with Backend-owned evidence/finalization and remaining native/TCC/Desktop E2E gates.

## 2026-11-15 — Targeted UI observation routing correction

- Added explicit strict-read-only routing for named-app UI text observation to the `observe_ui_text` Backend Action. Premature model-authored `computer_use_complete` and Launch/Focus proposals are prohibited until Backend supplies an actual observation result.
- Local developer validation at checkout `1fb7a330aa6785d0ea93d633fb7208f12926ad48`: **49 Flutter tests passed**; formatter clean rerun **2 files, 0 changed**.
- The first VS Code attempt was rejected by Desktop and does not prove observation. Next gate is a repeat of the exact no-activation/no-focus request, verifying the accepted Action and Backend result; if the observer cannot capture without focus, it must report unavailable.
- CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — VS Code observation intent mismatch corrected

- Corrected strict read-only observation intent recognition for “currently visible UI text” and the explicit com.microsoft.VSCode bundle ID; the parser now binds the leading user observation directive rather than requiring later safety paragraphs to match the same expression.
- Added unit and proposal API regressions, including rejection of a mismatched application target.
- Developer-reported focused Backend validation: **79 passed, 27 subtests passed** using pytest -q backend/tests/test_computer_use_application_intent.py backend/tests/test_computer_use_approval_api.py.
- Next gate: repeat the exact VS Code request and inspect the real Backend Observer result. A proposal accepted by the API is not proof of capture or no-focus behavior. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Live VS Code observation checkpoint

- **Completed evidence:** a developer-reported live `observe_ui_text` call against `com.microsoft.VSCode` returned `ui_observation_captured_untrusted` with Backend status and evidence completeness `complete`. This is the first supplied live result after the intent-admission fixes.
- **Limitation:** the only captured text is the window title `myagent` repeated twice; AX output contains groups and unlabeled buttons but no editor/document text. The AX traversal completed, but useful/full visible-text extraction remains unproven.
- **Safety:** source reads the target app's own focused window without activating/focusing it; output flags are `focused=false`. Captured content remains untrusted.
- **Next acceptance gap:** investigate why VS Code exposes only a sparse Accessibility tree for this window, without changing focus or interacting with the app; add a regression if a deterministic parser/observer gap is found. Do not infer or fabricate missing UI text.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code AX traversal failure visibility

- Fixed a silent completeness-reporting gap: AXChildren read failures and malformed child values are no longer treated as ordinary leaf nodes. AXError .noValue remains a normal leaf; other failures mark the observation truncated.
- Source/test commits: a1ac289f1ac857ef3c88f2d51d93b99761947e3e, 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-reported local validation from backend/: observer tests 15 passed, 1 skipped; Swift -typecheck completed without reported errors.
- This is a reporting fix and does not prove the specific cause of the earlier sparse VS Code result or restore editor text. No app interaction/focus/activation/settings changes were performed.
- Next gate: repeat the same read-only VS Code observation and inspect whether AX traversal is now truncated or remains complete with sparse content. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Strict read-only observation duplicate-Action guard

- Desktop now stops after the result of `observe_ui_text` when the original request is explicitly strict read-only visible-UI-text observation. This prevents the model continuation from proposing the same observation again and generating a second approval.
- Compound launch-and-interact prompts and ordinary observation continuations remain unaffected; terminal classification is bound to the original prompt, not merely the Action name.
- Source commits: `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7`, `5c970c2acc0690401baedb92ae0991fd3f89b3fb`; regression test: `1b6606651520f10bddb848ba3346322ca773dc28`.
- Developer-reported `flutter test test/native_inference_service_test.dart`: **49 passed**. Formatter subsequently changed all three specified files; post-format test rerun is pending. No checkout SHA was supplied.
- Next gate: rerun the same read-only VS Code request and confirm one approval and one observation only. Continue to investigate sparse AX content separately without activating/focusing or interacting with VS Code. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Post-format Flutter regression rerun (DEVELOPER-REPORTED PASS)

- After the formatter changed the three specified Desktop files, the developer reran `flutter test test/native_inference_service_test.dart` from `desktop/`.
- Supplied terminal result: `00:00 +49: All tests passed!`
- This closes the previously noted post-format focused Flutter-test rerun. The formatter's three local file changes are preserved. No exact checkout SHA was supplied, and this remains focused unit/regression evidence rather than Desktop/macOS E2E or live VS Code AX-content acceptance.
- CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — macOS Accessibility title-only regression retest (FOCUSED LOCAL PASS; DEVELOPER-REPORTED)

- The developer reran validation after syncing the fixture correction on `main`.
- From `backend/`, `pytest -q tests/test_macos_accessibility_observer.py` — **17 passed, 1 skipped in 0.05s**.
- From `backend/`, `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` returned to the shell without reported errors.
- This confirms the corrected title-only regression fixture and the Swift observer's static type-check at the developer's local checkout. The exact local checkout SHA was not included in the supplied output.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute the local commands.
- Scope boundary: focused observer tests and Swift type-check only. No live VS Code observation was repeated, so useful editor-text extraction remains unproven. No full Backend suite, packaged macOS/TCC attribution, or Desktop/macOS E2E acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — VS Code strict read-only observation attempt failed before content capture (DEVELOPER-REPORTED)

- The developer submitted the exact strict read-only request for `com.microsoft.VSCode`. Desktop displayed a Computer Use proposal for `observe_ui_text`, followed by **Execution failed** and **Execution cannot be automatically repeated**.
- No captured UI text, Backend result code, observer status, AX tree, or execution log was included in the supplied output. This is a failed/undetermined execution attempt, not an observation result and not evidence that the app was activated or focused.
- Source inspection: `MacOSComputerAdapter.execute` converts caught Accessibility observer exceptions into an unsuccessful adapter result; `ComputerUseExecutionUseCase` maps an unsuccessful or invalid observation result to `ui_observation_unavailable_or_invalid`. The supplied Desktop card does not expose the underlying exception or this result code, so the specific failure cause cannot be diagnosed from this evidence.
- Do not automatically replay the proposal: the UI explicitly marks execution as non-repeatable, and the durable execution outcome must be treated conservatively. Do not launch, activate, focus, switch windows, or otherwise interact with VS Code to recover.
- Next diagnostic gate: inspect the correlated Backend log/result for the original request and proposal, including the safe failure/result code and observer helper stderr/timeout classification if present. Only after the failure is classified should a new, separately approved read-only observation be considered.
- Scope: no captured content; no claim of observer regression, TCC failure, process identity failure, or VS Code Accessibility failure. CU-A remains PARTIAL; CU-B remains BLOCKED.



## 2026-11-15 — ADR-080 CU-A Desktop completion assertion guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Moved the completion-trigger restriction into NativeInferenceService.completeComputerUseSession itself. A caller must supply the typed trigger; all non-modelCompletionSignal triggers return before HTTP dispatch.
- The Chat call site supplies the explicit model-completion trigger. Added a regression requiring zero network requests for Operation decision/outcome, Action failure and parent Request terminal triggers.
- Local Flutter test and formatter validation remain pending; no PASS is claimed. This is a narrow CU-A hardening slice, not overall CU-A acceptance. CU-B remains blocked.


## 2026-11-15 — CU-A Desktop completion guard checkpoint

- Focused Flutter regression reported by developer: **50 passed** before formatting.
- Formatter then changed the three targeted Desktop files. Clean formatter verification and post-format focused test rerun are the next local validation gates.
- CU-A remains PARTIAL; do not begin CU-B until CU-A acceptance criteria are met.

## 2026-11-15 — CU-A Desktop completion-trigger guard validation closed

- Clean formatter check: developer-reported **3 files, 0 changed**.
- Post-format focused Flutter test: developer-reported **50 passed**.
- The focused validation gate for this hardening slice is closed. CU-A overall remains PARTIAL; continue with remaining CU-A acceptance work before CU-B.

## 2026-11-15 — CU-A Provider-interaction recovery validation closed

- Closed the focused local validation gate for recovery deferral when an Operation proposal coexists with an unfinished Provider interaction: developer-reported **37 Backend tests passed** across three focused suites; targeted `compileall` completed without reported error.
- Commits: source `4f20e89489414ba44bb5d2dc4c8299a6e295e53f`; regression `83fd3ee5175b03232851a97fe1f7605d98b86c59`.
- This is a focused recovery slice, not overall CU-A acceptance. macOS/TCC/live E2E evidence remains outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — CU-A Task postcondition evidence capture focused validation checkpoint

- At developer-synchronized `main` checkout `77e18d4413eb35c0b87bede4036c16131e81565e`, the focused eight-module Backend suite passed: **88 passed, 1 skipped, 19 subtests passed**.
- The Swift Accessibility helper type-check, targeted Python compileall and `git diff --check` completed without reported errors. Evidence is developer-reported from the local Mac.
- This closes the focused source/regression validation for the trusted Swift Accessibility Task postcondition capture and process-instance binding slice. It does not establish live TCC responsible-process attribution or Desktop/macOS E2E.
- **Next bounded CU-A implementation work:** continue focused non-E2E regressions and source completion. If required, investigate Debug Runner / Backend Accessibility TCC responsible-process attribution as a bounded platform diagnostic only. Defer the real Task-completion workflow, denial/revocation E2E, cancellation-during-capture E2E and Session/Request end-to-end correlation checks until the final ADR-080 E2E gate. Do not enable CU-B or new Actions.
- CU-A remains PARTIAL; CU-B remains BLOCKED.


## ADR-080 sequencing correction — E2E deferred to final acceptance (2026-11-15)

- All ADR-080 E2E tests are deferred until the full contract implementation (CU-A through CU-H and dependencies) is complete. No end-to-end Task workflow should be run during intermediate batches.
- Intermediate batches use focused unit/regression tests, static analysis, type-checking, compilation and contract checks only. Any bounded TCC/platform diagnostic is explicitly non-E2E and is not an acceptance run.
- At the end, run the complete ADR-080 E2E matrix and record it in the Validation Log. Until that final gate passes, overall ADR-080 acceptance is not established and CU-B stays blocked.

## 2026-11-15 — CU-A durable evidence batch crash-recovery validation closed

- Developer-reported focused Backend tests: **45 passed, 14 subtests passed** across the evidence store, postcondition capture, verifier and finalizer suites.
- Targeted Python `compileall` for the two changed evidence modules completed without reported errors.
- The durable batch journal recovery slice's focused local validation is closed. This is not overall CU-A acceptance and does not authorize CU-B.
- Continue remaining CU-A implementation with focused unit/regression and static checks. All ADR-080 E2E workflows remain deferred until the complete contract implementation is finished.

## 2026-11-15 — CU-A evidence rollback recovery hardening in validation

- Added a fail-safe branch that retains the durable batch journal if in-process rollback cannot remove a published record, plus a regression proving startup recovery can finish the rollback.
- Source and regression commits: `3e09db30062cc2c783a929d576e990ebe73ed287`, `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- Focused local pytest and compile validation are pending for this latest change. The previous 45-test PASS does not cover it. CU-A remains PARTIAL; CU-B remains BLOCKED.

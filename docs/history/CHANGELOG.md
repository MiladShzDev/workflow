## 2026-11-15 — ADR-080 CU-A fail-closed postcondition exception handling

- Unexpected ordinary exceptions from the native observation adapter and Evidence Store persistence now produce explicit unverified capture results with no evidence IDs.
- Added regressions for unexpected adapter and persistence exceptions.
- Source/test commits: `2081345bcd56df2f728051f325dc7e287333ea8a`, `24910545bcd39382e69ca220a26c7f8b2cee2a44`, `f0a858b0adae50ab2389a17104ef190080dbef35`.
- Local validation pending; CU-A remains PARTIAL.

---

## 2026-11-15 — ADR-080 CU-A Evidence Store reader serialization validated

- Recorded developer-reported focused Backend validation: **47 tests passed, 14 subtests passed in 0.32s**; targeted `compileall` completed without reported errors.
- The test run includes the concurrent reader/publication regression introduced with the shared-lock change.
- See Validation Log for exact commands, scope and evidence provenance. CU-A remains PARTIAL.

---

## 2026-11-15 — ADR-080 CU-A serialize Evidence Store reads with batch writes

- Updated `read_observation` to acquire the same process/file lock used by batch writes and startup recovery, preventing readers from observing intermediate multi-record publication or recovery state.
- Added a threaded regression for a concurrent read during paused batch publication.
- Source/test commits: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`, `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Local validation pending; CU-A remains PARTIAL.

---

## 2026-11-15 — ADR-080 CU-A evidence batch rollback recovery hardening

- Hardened batch rollback so the durable transaction journal is retained if immediate cleanup of a published record fails. This preserves the startup-recovery path rather than discarding the only recovery marker after an incomplete rollback.
- Added a regression that injects publication failure and rollback failure, then verifies the next Store initialization completes recovery.
- Source/test commits: `3e09db30062cc2c783a929f576e990ebe73ed287`, `d1775c21ca672ef2dc235f140b3d280b9624067c`.
- Developer-reported local validation: focused four-module pytest suite **46 passed, 14 subtests passed in 0.24s**; focused `compileall` completed without reported errors. See Validation Log for exact commands and evidence provenance.
- This is not full CU-A acceptance; CU-A remains PARTIAL and CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 CU-A bounded Task evidence batch persistence

- Added TaskCompletionEvidenceStore.store_observations to validate and publish a bounded set of immutable Task postcondition evidence records under one store lock. New records are staged and fsynced before publication; a durable transaction marker lets startup roll back an interrupted batch and clean abandoned staging files. Publication/directory-sync exceptions also roll back records published by the current call. Existing store_observation remains compatible through the batch implementation.
- TaskPostconditionEvidenceCapture now persists all declared postconditions in one batch and returns fail-closed without evidence references if storage fails.
- Added Store and capture regressions for idempotent batch retry, mid-publication rollback and empty-store failure behavior.
- Source commits: b50363c97e0d5ad6562fbe08e4b88003f6852f62, 9e5804cb11dc3eb1ca2958ca4579712740e868d1, c645e0a43beb4e9d39a799c5ead8fc1de652af81 and 9a1648f46e595a4113a026b8ae7b5fae6ec7e489; regression-test commits: f4f60a9545221f1c9ef33fb64765016b28adc460, 695a05cdf4b81e13565d273facde3bb512f97673 and 10080529549782cc5b5aa5a19322be9a5bd00ac9.
- Local validation is pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — Desktop terminal Request prompt cleanup validation

- Developer-reported Flutter tests: TaskService **36 passed**, native inference **53 passed**.
- Final Dart format run reported **0 changed** for all five target files (after an initial formatting pass). Tests were run before the final format invocation; post-format rerun is not evidenced.

## 2026-11-15 — Desktop Computer Use prompt cleanup race

- Fixed retained-prompt capacity leakage when a parent Request becomes terminal before the cancellation endpoint can confirm cancellation. Desktop now releases only after exact Backend Request status confirms a terminal state; unknown or live state remains retained.
- Added TaskService regression coverage for exact terminal Request identity.
- Commits: `abb54002d8f920d03b9800a2eefa511211401c0e`, `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`. Local validation pending.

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

## 2026-11-15 — ADR-080 CU-A Desktop Request-context lifecycle bound

- Added a bounded, shared Computer Use prompt-context registry for Local and API Provider Session continuation (default maximum 32 entries).
- Confirmed parent Task cancellation now removes the matching prompt context; Operation-level cancellation preserves it because the parent Session may continue after outcome reconciliation.
- Added focused registry regression tests. Local Flutter test and formatter validation are pending; no PASS is claimed.

## 2026-11-15 — ADR-080 CU-A completion identity fence — focused validation passed

- Developer-reported focused Backend suite: **71 passed, 12 subtests passed in 0.62s**.
- Request/Session identity revalidation is now covered by focused local tests across finalizer preparation, post-capture/commit checks, durable SessionStore persistence and Request completion guard composition.
- This is focused validation only; CU-A remains PARTIAL pending remaining acceptance evidence, including live macOS/TCC and end-to-end checks.

## 2026-11-15 — ADR-080 CU-A completion Request/Session identity fence

- Task completion preparation and commit now revalidate the full immutable Request/Session binding. SessionStore repeats the check under the Request completion guard immediately before durable Session completion.
- Added regressions for Request identity drift across Conversation, Provider, Model and Provider fingerprint fields, including the final persistence boundary.
- Source/test commits: 980727c187605d8a46215ee979e6fc1526da82d5, f095976f552f579cc80acf2710787ebc3a8a387f, 5b408e182c850eae26f6346225dfa4cf8ba64975.
- Local validation pending; no PASS claim.

## 2026-11-15 — Accessibility title-only regression fixture correction

- Corrected `test_title_only_electron_accessibility_tree_is_not_reported_complete` to supply actual newline-separated title text rather than a literal backslash-n sequence.
- Production observer and Swift helper are unchanged; this aligns the test fixture with the helper's JSON output.
- Follow-up test-only commit: `fafccdc4b3125d499ab9e35b36a6786320c1c34c`. Local retest is pending.

## 2026-11-15 — VS Code/Electron title-only Accessibility result regression (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Source/test commit directly on `main`: `210d0306eede59daca9a76e958a69b4d1cb603ec`.

- Backend observation parsing now checks whether a `complete` AX result contains text beyond the focused-window title. If the only captured strings repeat the window title and the remaining elements are unlabeled native chrome, the result becomes `unsupported` with empty text/elements; window and process identity remain available for diagnosis.
- Added a focused regression using the observed `myagent` / unlabeled-button shape, plus a source guard preventing any `AXUIElementSetAttributeValue` or `AXManualAccessibility` write/enable path.
- The change does not enable Electron accessibility, activate/focus VS Code, or alter app settings. Electron's documented manual accessibility switch is a state mutation and remains out of scope.
- **Local validation required from `backend/`:** `pytest -q tests/test_macos_accessibility_observer.py`; `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift`. The assistant did not execute these commands. Live VS Code re-observation is also pending.
- This correction prevents a title-only result from being mislabeled as complete; it does not make VS Code expose its editor tree. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 remove orphaned macOS backend-locator tests

- The developer's attached Runner build log showed three unresolved `DevelopmentBackendLocator` references in legacy XCTest methods.
- Confirmed the type has no implementation in the tracked repository and no current production use; current Debug backend startup is intentionally external to the Runner.
- Removed the three orphaned locator tests only. Production startup behavior is unchanged. Local Xcode retest is pending; no Swift PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — ADR-080 Swift actor-isolation compile correction

- Developer-reported Runner build error: a synchronous AppDelegate property initializer attempted to initialize a type-wide `@MainActor` registry.
- Removed the registry's global actor annotation in commit `39ccbfe3821d41d11b2a6f60490eca660ac66ac3`. Production registry calls stay inside explicit main-actor capture/cancellation Tasks, and the regression XCTest remains main-actor isolated.
- The failed compile is recorded as a failure; macOS retest, Debug Runner launch and live TCC validation remain pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation (SOURCE + SWIFT REGRESSION TEST; VALIDATION PENDING)

- Commits: `c7b1a2721a0323e34cb491e37e98f3a9b7b9bd28` (Runner lifecycle fix), `21b45f99c4e7067fba646ae87e18108800df59e0` (test refinement).
- Prevented overlapping native visual captures for one Operation after cancellation. The Runner retains the task reservation until the original capture Task exits and releases it from its completion defer.
- The Runner XCTest awaits cancellation unwind and verifies reservation release at Task completion.
- No TCC grant, capture consent, capture scope, Provider disclosure, or Backend authority changed. Local macOS Runner XCTest, Debug Runner compilation/launch and live TCC acceptance remain pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 native visual-capture cancellation reservation (SOURCE + SWIFT REGRESSION TEST; VALIDATION PENDING)

- Prevented overlapping native visual captures for one Operation after cancellation. The Runner now retains the task reservation until the original capture Task exits and releases it from its completion defer.
- Added an isolated OperationVisualCaptureTaskRegistry and a Runner XCTest regression for cancellation/reservation lifetime.
- No TCC grant, capture consent, capture scope, Provider disclosure, or Backend authority changed.
- Local macOS Runner XCTest, Debug Runner compilation/launch and live TCC acceptance remain pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 CU-A Backend completion endpoint regression contract correction (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Corrected the completion API regression test to exercise the current Backend-owned finalizer contract with an explicitly valid awaiting Request and exact durable Session identity. The test now expects `task_completion_unverified` with `task_postcondition_evidence_required` and proves no Request completion or approval/evidence cleanup occurs without trusted postcondition evidence.
- Production behavior was not changed in this correction; only `backend/tests/test_computer_use_approval_api.py` was updated.
- **Exact developer-confirmed local checkout:** `ca618128e7eed3e8c611794236d420c579ea6e77` on `main`.
- **Focused test:** `pytest -q backend/tests/test_computer_use_approval_api.py::ComputerUseApprovalApiTests::test_complete_session_rejects_client_assertion_without_mutating_request_or_evidence` — **1 passed in 0.44s**.
- **Approval API module:** `pytest -q backend/tests/test_computer_use_approval_api.py` — **48 passed, 2 subtests passed in 0.72s**.
- **Full Backend:** `pytest -q backend/tests` — **3,083 passed, 11 skipped, 522 subtests passed in 17.57s**; zero failures.
- Evidence provenance: exact checkout, commands and terminal output supplied by the developer from the local Mac. The assistant did not execute these tests.
- **Acceptance boundary:** the API regression and complete Backend pytest suite pass at this checkout. This does not establish live macOS/TCC behavior, packaged-app responsible-process attribution, Desktop/macOS E2E, or overall ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED pending CU-A acceptance.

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

## 2026-11-14 — ADR-080 CU-A durable verified Operation feedback handoff (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added a bounded, versioned, digest-bound feedback projection for terminal Operations. It carries exact Session/Request/Conversation/Provider/Model/Operation identity, including Provider and policy fingerprints, independently verified Action outcomes, verified success/failure conditions and opaque evidence references only.
- Wired the projection into durable `OperationVerified` / `Reconciled` Session events and validates it during event replay. Legacy events without the optional feedback field remain readable.
- Added focused unit and terminal-verification integration regressions. No raw UI text, screenshots, prompts, Provider output or evidence contents are included.
- Provider adapter delivery and generic replanning remain unimplemented. No Tool dispatch or execution capability is enabled.
- **Validation pending:** focused command: `pytest -q backend/tests/test_operation_feedback.py backend/tests/test_computer_use_operation_terminal_verification.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py`; then `pytest -q backend/tests`. No test was run by the assistant and no PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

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

## 2026-11-14 — ADR-080 CU-B Provider Tool envelope primitives (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added versioned immutable Provider Tool Call/Result envelopes with exact field validation, opaque identity correlation, bounded canonical JSON, typed result statuses and explicit non-replayable unknown-outcome semantics.
- Source: `backend/agent/computer_use/provider_tool_contract.py`; regression tests: `backend/tests/test_provider_tool_contract.py`.
- Source commits: `f726528b2f9977cbd1ef5aca50e9f3afa8717cfa`, `b95947514493009b6f03b5bc418dd981fbf25a99`; test commit: `7d76cfc63ad7ac4c8826420ea33b2aa759b8abe7`.
- Local validation is pending. No Tool registry, capability negotiation, Provider dispatch, OS execution or Workspace access is added. CU-A remains PARTIAL; CU-B remains BLOCKED.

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

## 2026-11-14 — ADR-080 rejected Task Session terminal outcome validated

- Developer-reported local focused lifecycle/store/operation-verification suite: **49 passed in 0.55s**.
- Developer-reported full Backend suite: **3,022 passed, 11 skipped, 460 subtests passed in 16.63s**, with zero failures.
- Exact tested checkout subsequently confirmed by the developer with `git rev-parse HEAD`: `222bf328cef1487a983531319b0b55eb0aa9bdfa`. Full provenance and acceptance limits are recorded in `docs/history/VALIDATION_LOG.md`.
- Live macOS/TCC and Desktop/macOS E2E remain separate acceptance gates. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 distinct rejected Task Session terminal outcome (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `SessionStatus.REJECTED` and the durable `SessionRejected` event for an explicitly rejected parent Request.
- Preserved the semantic distinction between rejecting a Task Request and rejecting one approved Operation; an Operation approval rejection still returns the Session to ACTIVE.
- Rejected Requests do not terminalize a Session while a native Operation has an unknown outcome. The existing reconciliation fence must clear first.
- Added regression tests for idempotent rejection, Operation-level approval rejection semantics, and rejection after Operation reconciliation.
- Source/test commits: `5058d03b69e540ecd4211f9702206d185740c04b`, `498c1bc24036a02dbef3daf40473f4591a2df0de`, `d603446559a95d7eaf46d1d273aea29b066ae62c`, `fb9ce08e222b5d392d06325f2e6755328a738622`, `c59bc4d612f461d8295aace37cebf5a8971a9327`, `bdf9716dcb77e8caedbf0410725eae731bdc5755`, `afc7ada77962526d1fd027eda6ece6b5ca52eaed`, `703198e3b141cd375b36fbf48e811d6d99c8ec94`.
- Local validation is pending; exact commands and acceptance boundaries are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-14 — ADR-080 macOS Focus and Request terminal-cleanup corrections validated

- Developer-confirmed local checkout `94c1a20d3ace853d06c24c667f494a683b0f5b31` on `main`.
- Focused macOS Focus / Request terminal-cleanup regressions: **32 passed, 4 subtests passed in 0.14s**.
- Full `pytest -q backend/tests`: **3,019 passed, 11 skipped, 460 subtests passed in 16.02s**; zero failures.
- The undefined Focus process identity and the invalid completion-cleanup test fixture are corrected. The explicit fail-closed regression without a trusted Task finalizer passes.
- Exact commands, checkout provenance and acceptance boundaries: `docs/history/VALIDATION_LOG.md`. Results are developer-reported local Mac output; documentation synchronization is not tested.
- Live macOS/TCC and Desktop E2E remain separate acceptance gates. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-14 — ADR-080 macOS Focus identity and Request terminal-cleanup regression correction (LOCAL VALIDATION PENDING)

- Fixed the undefined process identity variable in the native macOS Focus AppleScript builder by explicitly selecting the established `name` property. Existing unique-process selection, PID continuity and independent frontmost verification remain enforced.
- Updated the Request terminal-cleanup test fixture to supply the required completion-preparation/finalization callbacks and added a regression proving that a successful-looking Computer Use response without a trusted finalizer remains fail-closed.
- Source commit: `c3190069580e79b4998f6fcac0a2fdb76163a60f`; test commit: `e53cc38bf1f27baf5fed78ccdd6ff793f1961598`.
- Local validation is pending. Required focused command: `pytest -q backend/tests/test_computer_use_macos_application_process_binding.py backend/tests/test_macos_computer_use_verification.py backend/tests/test_computer_use_request_terminal_cleanup.py`; then run `pytest -q backend/tests`. No PASS is claimed.

---

## 2026-11-14 — ADR-080 CU-A durable Task completion attestation and finalizer (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `task_completion_attestation_store.py`: one immutable, digest-checked, fsynced completion attestation per Session, bound to Request, Session, Conversation, the exact Session revision at verification, Task and Manifest identities. Conflicting replacement is rejected.
- Added `task_completion_finalizer.py`: reuses an existing durable attestation after a crash, or runs the independent Task verifier and persists its candidate before asking SessionStore to terminalize the Session.
- SessionStore now binds the attestation ledger and exposes `record_completed_event`. Generic `record_event(..., event_type="SessionCompleted")` is rejected. RequestWorker offloads native capture and verification to a worker thread; RequestStateManager prepares outside its cancellation lock, then commits the Session event inside that lock before marking the parent Request completed. SessionStore revalidates the durable attestation, active Request identity and no-in-flight state before CAS append.
- Session domain completion validation requires exact non-empty Manifest coverage and the exact Session revision. Startup Request recovery retries only an already persisted attestation before fail-closed interruption handling; it does not recapture OS evidence. AgentContainer binds the attestation store before Session event replay and Request recovery.
- Added `backend/tests/test_task_completion_attestation_store.py`, `backend/tests/test_task_completion_finalizer.py`, `backend/tests/test_task_postcondition_evidence_capture.py`, `backend/tests/test_macos_task_postcondition_capture.py`, `backend/tests/test_request_completion_guard.py`, `backend/tests/test_request_state_computer_use_completion.py` and `backend/tests/test_request_worker_task_completion_preparation.py` for trusted capture, preterminal Request gating, cancellation during capture, crash recovery and Request/Session fail-closed checks; expanded AgentContainer composition regression.
- **Trust boundary:** source wiring now connects `TaskPostconditionEvidenceCapture` to the trusted `MacOSComputerAdapter.capture_task_postcondition` method and persists exact observations. Capture fails closed when the host adapter cannot obtain a unique process state. Live macOS/TCC behavior has not yet been validated locally, and the evidence source is not cryptographically signed. No public completion endpoint or Provider Tool Interface is added.
- **Latest developer-reported validation attempt:** checkout `2eb8ad663010b2468f670fddeb51a16ccde3ad81` produced **3 failed, 80 passed, 14 subtests passed** across the requested focused modules. The failures exposed missing Session `revision` in verifier/capture fixtures (the verifier previously raised `KeyError` instead of failing closed) and a RequestWorker path that did not explicitly downgrade a rejected preparation result. Corrections are committed in `48f13fb86d06b127c51f174bb4118d41e6ece863`, `fa00fba38cb20960364984070fb89351a723ad1a`, `2dc661f8a1753ece4f4a8806afdb6088b2fbb790` and `cb61f2c5a98277767cd45b8395c564eb109ce0ee`. **All local validation remains pending on the corrected HEAD; no PASS is claimed for these fixes.**
- **Validation:** local Mac execution pending. Run the new native-adapter/evidence-capture/finalizer/Request-guard modules, the ADR-080 focused suite and full `backend/tests`. No PASS is claimed.
- **Status:** CU-A PARTIAL; CU-B BLOCKED. `SessionCompleted` is reachable in source only through the dedicated Backend finalizer and persisted attestation path. Desktop/macOS E2E and trusted native evidence capture remain open.

---

## 2026-11-14 — ADR-080 CU-A Task evidence primitives and AgentContainer composition (FOCUSED + FULL BACKEND VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-confirmed checkout `9e28f8a0329a0aa6f8d5736dfbd9e0f537ea7c1b`.
- AgentContainer composition regression: **18 passed, 5 subtests**; focused ADR-080 regression suite: **135 passed, 34 subtests**; full Backend suite: **2,982 passed, 11 skipped, 460 subtests**.
- The earlier AgentContainer missing-`storage_path` collection failure is resolved by the configured persistent evidence-store path and regression coverage.
- Evidence and exact commands: `docs/history/VALIDATION_LOG.md`. Results are developer-reported local Mac output; documentation-only commits are not tested.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Session completion remains fail-closed pending the remaining trusted completion lifecycle work.

---

## 2026-11-14 — ADR-080 AgentContainer durable evidence-store path wiring correction

- Fixed AgentContainer composition to provide `TaskCompletionEvidenceStore` with a persistent path adjacent to the Computer Use Session store under the same runtime data root.
- Added a composition regression for the configured evidence-store path and verifier dependency identity.
- Developer-reported focused primitive tests on the preceding checkout passed **17 tests and 9 subtests**; the next focused suite exposed a constructor-argument error during collection. The correction is committed, but local rerun is pending and no PASS is claimed.
- Commits: `5bdd4f69e6299d00fdf60b662f779b83cd8ac37e`, `04b5cd62369fa063f618d94c3e8fbad01c79d472`, `57f6aa8d407dc15139b4a47f57e0c2f8d76a5478`, `5c873e3a0ffcf691e91f263d7d653bfa018550bf`.

---

## 2026-11-14 — ADR-080 CU-A durable Task evidence and independent verifier primitives

- Added immutable durable Task completion evidence persistence with strict Request/Session/Conversation/Task/Manifest binding, bounded content, digest validation, idempotency conflict detection and atomic writes.
- Added independent Task postcondition verification for exact Manifest coverage, trusted source/verifier identity, strict observation schema, positive process identity and bounded freshness.
- Composed the new services in AgentContainer and added focused evidence-store/verifier regression modules.
- The verifier emits an attestation candidate only. Native macOS capture wiring, durable attestation persistence, Session finalizer and non-success terminal paths remain unimplemented. No completion transition was opened.
- Source/test commits: `8567c6f2883e445ce804213f013b2568f5749afa`, `16de8cfcbb594737cf755a629322d05981433d7f`, `975e2bd6aae5e5ac715521fef20386c6d842f418`, `733b327a8c84e7b0c4ab480e1d03e0b7959f7a33`, `b02217e7bcbc6ee8541b13462199c9d346ab47e1`, `e136303a2cde41f3dc87ed505ef893ba27b0f9e2`, `db00beb86888284dfe49bef7b591fdf3e4ee8527`, `29ac91bf39c2d32337885b8ad0a68636f099d4d6`.
- Local validation pending; no PASS is claimed.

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
## 2026-11-14 — ADR-080 Desktop trusted-completion boundary validated; local-only prompt wording corrected

- Desktop completion handling remains fail-closed: `trusted_completion_evidence_required` is pending, and Request prompt/context is cleared only after Backend-confirmed `success=true, status=completed`.
- Backend approval/Operation API regressions: **71 passed, 8 subtests passed**; full Backend suite: **2,959 passed, 11 skipped, 451 subtests passed** (developer-reported).
- The initial Desktop run exposed one prompt-wording assertion failure (45 passed, 1 failed). Commit `d832e2c143008c7e9e3406a1faa4994f5f2f61e9` now states explicitly that Operation target resolution is local-only and uses only fresh local AX evidence, excluding remote or inferred UI state.
- Desktop rerun at exact HEAD `d832e2c143008c7e9e3406a1faa4994f5f2f61e9`: **46 passed**. Dart formatting check: **3 files, 0 changed**.
- Developer-local edits in `desktop/lib/main.dart` and `desktop/test/native_inference_service_test.dart`, plus runtime artifacts under `backend/data/` and `data/`, remain uncommitted and preserved. They are not included in this change.
- CU-A remains PARTIAL and CU-B remains BLOCKED. Backend-owned completion attestation, independent Task postcondition verification, dedicated non-success terminal transitions and Desktop/macOS E2E remain open. Full evidence and provenance: `docs/history/VALIDATION_LOG.md`.

---


## 2026-11-14 — ADR-080 CU-A immutable Request/Session recovery identity fence

- Terminal Request and Operation-to-Session reconciliation now require the complete immutable RequestState/Session admission identity: Request, Conversation, Provider ID, Model ID, Provider fingerprint and Computer Use opt-in.
- Read-only Operation recovery additionally checks the durable Session Request ID and current policy fingerprint before invoking the existing independent terminal verifier. Identity/policy drift fails closed; no Action dispatch or replay was added.
- Added regressions for Provider fingerprint mismatch, Provider ID mismatch and policy fingerprint drift, including assertions that verifier/Session mutation do not occur on mismatch.
- Source/test commits: 2323f6ed258e3ca894f54feb3af16f47c12118e8, 30aa17edd8500518e1a2018175c5a2506eaf54c2, f2d81391ab2104cdb86d5fb2c2402b22a7f1d3f6, aad9cdd00c410cb634ac2a26202b5ba96d46cc03, 623c5bedcfcbfc0df4c04903954bce5cc5cc26bb, 43e0d6cf8374b4bc819451879121d2718c13d54d.
- Developer-reported validation on exact checkout `43e0d6cf8374b4bc819451879121d2718c13d54d`: focused nine-module suite **134 passed, 11 subtests passed**; full `pytest -q backend/tests` **2,959 passed, 11 skipped, 451 subtests passed**. Full provenance and acceptance limits: `docs/history/VALIDATION_LOG.md`.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Live macOS/TCC and full Task-level Provider feedback/replanning remain outside this validation.
- This documentation-only synchronization was not tested. Preserve all local `backend/data/` and `data/` runtime artifacts.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal recovery and Session reconciliation (FOCUSED + FULL BACKEND PASS; DEVELOPER-REPORTED)

- Validated local checkout: `0ff03dce9b5206be18b155bc399b255073fe5d68` on `main`; developer supplied the successful fast-forward output and exact `git rev-parse HEAD` before running tests.
- Focused command (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_operation_terminal_verification.py \
    backend/tests/test_computer_use_task_session_lifecycle.py \
    backend/tests/test_computer_use_operation_action_execution.py \
    backend/tests/test_computer_use_operation_api.py \
    backend/tests/test_computer_use_operation_store.py \
    backend/tests/test_main_lifespan_recovery.py \
    backend/tests/test_agent_container_computer_use_composition.py \
    backend/tests/test_task_runner_computer_use_session_admission.py \
    backend/tests/test_request_state_persistence.py
  ```
- Focused result: **129 passed, 11 subtests passed in 1.20s**; zero failures.
- Full Backend command: `pytest -q backend/tests`.
- Full Backend result: **2,954 passed, 11 skipped, 451 subtests passed in 17.86s**; zero failures.
- Evidence provenance: complete terminal summaries, the successful fast-forward and exact tested HEAD were supplied by the developer. The assistant did not execute local tests.
- Acceptance boundary: PASS for the named focused Computer Use regression modules and the complete `backend/tests` suite at the exact checkout above. This validates the Operation terminal recovery and Operation-to-Session reconciliation regression slice. It does not establish live macOS native UI effects, TCC attribution, Desktop E2E, Task completion Evidence or overall ADR-080 acceptance.
- **Status:** this CU-A recovery slice is locally validated. CU-A remains PARTIAL; CU-B remains blocked until CU-A is completed and accepted. Documentation synchronization itself is not tested.

---

## 2026-11-14 — ADR-080 CU-A Operation terminal recovery and Session reconciliation

- Extended the existing Operation terminal verifier to resume read-only verification from the narrowly marked recovery state after all Actions have durable independently verified success.
- Added durable Session identity checks and Request-terminal recovery when the volatile Request scope is already released.
- Added revision/CAS Session OperationVerified / Reconciled transitions after durable Operation finalization, including terminal parent Request disposition and cross-store replay repair.
- Added regression coverage for terminal Request recovery, verifier retry, Session binding mismatch, verified Operation failure and cross-store crash repair.
- Native Actions are never replayed; deadline expiry does not prevent read-only verification of an already-dispatched Operation.
- Startup recovery preserves terminal-verification eligibility only for Operations whose complete Action ledger is already independently verified with durable Evidence; all other interrupted Operations remain fenced.
- Source/test commits: see docs/implementation/IMPLEMENTATION_STATE.md.
- Local validation pending; CU-A remains PARTIAL and CU-B remains blocked.

## 2026-11-13 — ADR-080 CU-A Action-level reconciliation validated

- Corrected the regression test to reject changing an already-persisted `failed` Action outcome to `succeeded` with the same Evidence, while accepting an idempotent replay of the matching `failed` outcome. Commit: `97fb00e4a93fcfa672e6132bd88ffe0e7aa89762`.
- Developer-reported focused validation: **68 passed, 6 subtests passed in 0.80s** across Action execution, Operation API, Operation Store and startup recovery modules.
- Developer-reported full Backend validation: **2,945 passed, 11 skipped, 451 subtests passed in 16.65s**, zero failures.
- CU-A remains PARTIAL. Whole-Operation terminal verification and Session finalization remain open; CU-B remains blocked.

## 2026-11-13 — ADR-080 CU-A unknown Action reconciliation source increment

- Added a durable pre-dispatch marker for Operation Actions and a single-use replay fence.
- Added read-only unknown Action reconciliation for Launch/Focus, durable trusted Evidence persistence, and a local authenticated API route.
- Added restart, success/failure, pre-dispatch rejection and API identity regression tests.
- Local validation pending; no PASS is claimed. Operation-level terminal reconciliation and Session finalization remain open.

## 2026-11-13 — ADR-080 CU-A lifecycle callback regression correction validated

- Developer reran `backend/tests/test_agent_container_computer_use_composition.py`: **17 passed, 5 subtests**.
- Developer reran the full `backend/tests` suite: **2,936 passed, 11 skipped, 451 subtests**, zero failures.
- This supersedes the earlier pre-fix full-suite failure. The test results are developer-reported; no local execution is claimed by the assistant.
- CU-A remains PARTIAL pending independent reconciliation of unknown native Operation outcomes and full end-to-end lifecycle acceptance. CU-B remains blocked.

## 2026-11-13 — ADR-080 CU-A lifecycle callback regression correction

- Developer reported the focused lifecycle regression set passing (**52 passed, 23 subtests**) and the full Backend suite with one failure (**2,934 passed, 1 failed, 11 skipped, 451 subtests**).
- The failure was a stale composition assertion expecting the Request terminal callback to point directly at payload cleanup. Updated it to assert the lifecycle wrapper and added a regression test proving the wrapper delegates to payload cleanup.
- Commits: `50c1093e039ca15d227a971e4079f8f409065b64`, `cae5bf9c75680c9e8485465a39b747adf95f6ba1`. Re-run the composition test and full Backend suite; no post-fix PASS is claimed yet.

## 2026-11-13 — ADR-080 CU-A Request/Session lifecycle reconciliation

- Connected Request terminal lifecycle to the durable Task-level Computer Use Session. AgentContainer recovers interrupted Sessions before Request recovery and retries reconciliation for already-terminal Computer Use Requests during startup.
- Idle cancellation is persisted through `SessionCancellationRequested` and `SessionCancelled`. If a native Operation is executing or its outcome is unknown, the Session is fenced in `RECONCILIATION_REQUIRED`; its active Operation is retained and never replayed or falsely terminalized.
- Request completion alone is not accepted as Computer Use Task completion; trusted Session completion Evidence is still required. A terminal Request without that Evidence fails the Session closed unless an in-flight Operation requires reconciliation.
- SessionStore now allows safety-critical reconciliation/cancellation-intent events after deadline. Request terminal callbacks execute Session reconciliation and payload cleanup outside the Request admission lock.
- Added regression coverage for cancellation idempotency, completion Evidence requirements, in-flight Operation fencing, restart recovery and terminal callback retry. Local validation is pending.

## 2026-11-13 — ADR-080 CU-A durable Task-level Session admission

- Connected the existing durable `ComputerUseSessionStore` to TaskRunner through AgentContainer/Task API composition.
- Computer Use Task admission now persists RequestState first, then creates a distinct durable Session bound to the trusted Request, Conversation, Provider, Model and Provider fingerprint. The Session deadline cannot exceed the Request deadline or the 900-second Session policy maximum.
- Admission fails closed if the Session Store is unavailable or durable Session creation fails. Deferred execution does not create a second Session.
- Added regression tests for durable Request-to-Session identity binding and fail-closed admission.
- Local validation is pending; no test PASS is claimed. Cancellation, terminal reconciliation and restart orchestration remain open.

## 2026-11-13 — ADR-080 CU-A absolute Request deadline implementation (SOURCE/TESTS COMMITTED; LOCAL VALIDATION PENDING)

- RequestState stores a Backend-generated absolute UTC `deadline_at` when a Computer Use Task Request is created. TaskRunner derives its duration from the configured RequestWorker timeout and deferred execution reuses the original persisted Request.
- RequestWorker includes semaphore queue wait in the deadline budget and recalculates remaining time before Provider execution. Missing, malformed, timezone-naive and expired deadlines fail closed before a new engine dispatch. Non-Computer-Use timeout behavior is unchanged.
- **Source commits:** `2aa4416a4fe2cb5b5e50292e2ea123dc607ac90b`, `d685c1227d6a06991b7b2ad0d44651430e209567`, `bf0828e245dc7f8800b7a5024b5d27600b75b956`, `36ae7b8c87be4bce39f047344084192ed9402010`, `770fc75421c301aa2bd869f09a20589059027c19`, `387e48f2c03bb02877f8683651eec96e8b729d1d`, `62b6459c619ad764483bce8ce9d664b361c3a83e`, `5926899376a0070e1def1e68e06e0e869d48f880`.
- **Regression test commits:** `3034dec8ee1c94f3db7a940db3f26677d6cc8438`, `95ae703581e40ae7bd955aa855014b756ded30a5`, `45fce5348269942e2208e6b3037396b595bfc1b6`, `0fd9e17fe1a4ebfb747052f39583952441cff640`.
- **Focused validation command (NOT YET RUN; repository root):**
  ```bash
  pytest -q \
    backend/tests/test_request_worker.py \
    backend/tests/test_request_state_persistence.py \
    backend/tests/test_api_task_request_identity.py
  ```
- The assistant did not execute local tests. Run the focused command first; if it passes, run `pytest -q backend/tests`. Do not infer PASS from source/test commits.
- This increment does not create a Task-level durable Session and does not complete cancellation/terminal reconciliation or restart recovery. CU-A remains PARTIAL. Preserve `backend/data/`.

---

## 2026-11-13 — CU-A Task admission integration regression correction (LOCAL RETEST PENDING)

- Developer-reported focused run at `89edccb70`: 2 failed, 26 passed, 23 subtests passed. One failure was an unhashable Provider test double in the type eligibility check; the other was passing optional Computer Use kwargs to TaskRunner even when the feature was disabled.
- Fix commit `09a4b58068f71d16cd46c29f89b944ff820a672e` changes the type comparison to tuple membership and preserves the prior TaskRunner call signature when Computer Use is off.
- Retest pending; exact evidence and command are in `docs/history/VALIDATION_LOG.md`.

## 2026-11-13 — ADR-080 CU-A Task admission identity binding

- **Source commits:** `594a14cfbe53e1a6af483640f376684cb9cd2d06` adds Task API admission checks for an existing Conversation and one enabled API/Local Provider with one unambiguous configured model; it computes the Provider fingerprint from trusted configuration and passes the binding to TaskRunner. `518e135779c20c7cbc47ca88877f9b1142b46644` persists the Conversation, Provider ID, exact Model ID and Provider fingerprint in RequestState. `fe6c1968b5d84cfb0b35e5dab70645c56a97a2b6` preserves and revalidates the binding across deferred Task execution. `8ac927a35b7a8d81e0c98f10dc77aa8dd3186cc0` applies the completeness guard before both initial and deferred execution.
- **Regression test commits:** `d2bdf6cdb3000f32ab6874a0196db94f5918a82a` covers missing Conversation rejection, WebView Provider rejection and trusted API Provider binding; `487f70e0a7a874ed5f03b6cb9a82455686df8238` verifies the binding survives RequestStateManager restart.
- **Security behavior:** WebView Providers are not admitted for Task-level Computer Use; Provider/Model identity comes from the Backend ProviderRegistry, not caller-supplied model/fingerprint fields. Ambiguous model configuration or invalid endpoint/protocol fingerprint fails closed. No Provider tool dispatch, OS action, Session creation or Action catalogue activation is added by this slice.
- **Validation status:** local tests have **not yet been run** for these commits. Do not infer PASS from source inspection. The developer should fast-forward to latest `main`, run `pytest -q backend/tests/test_api_task_request_identity.py backend/tests/test_request_state_persistence.py`, then the full Backend suite if focused tests pass.
- **Next CU-A slice:** attach the durable Session Store to Task admission using the persisted binding and a true absolute Request deadline; implement cancellation, terminal reconciliation and restart recovery before exposing Session as active.
- **Acceptance boundary:** CU-A remains PARTIAL. This increment persists Request/Conversation/Provider/Model binding only; it does not yet create/manage a Task-level durable Session. Preserve all `backend/data/` artifacts.

---

## 2026-11-13 — ADR-080 Computer Use regression fixes validated by full Backend suite

- **Validated local source checkout:** `10cca4032` (the developer supplied the fast-forward from `9c0494c87` to `10cca4032` before running tests). The terminal output did not include the full `git rev-parse HEAD` value; the abbreviated fast-forward target is recorded as shown.
- **Focused command** (repository root):
  ```bash
  pytest -q \
    backend/tests/test_computer_use_execution_use_case.py \
    backend/tests/test_computer_use_payload_import_action_integration.py
  ```
  **Result:** **26 passed in 2.20s**, zero failures.
- **Full Backend command** (repository root): `pytest -q backend/tests`.
  **Result:** **2,918 passed, 11 skipped, 448 subtests passed in 16.09s**, zero failures.
- **Fix commits included in the tested fast-forward:** `3b23aa3ed55b8badcaabd652217789b7d292274d` updates the canonical-executor regression to use the supported `launch_application` Chat path while retaining the `UNVERIFIED` assertion when independent outcome evidence is absent; `690e7bec23ebe4de5d289a674821bf5ac8e8e7ef` removes the obsolete process-wide `enabled` argument from the payload integration test; `038cc7190fe7fd9df25d539980cab8ef4e3076ff` clarifies the request-scoped execution gate in the use-case docstring.
- **Evidence provenance:** both commands, fast-forward output and complete pytest summaries were supplied by the developer from the local Mac. The assistant did not execute tests. No claim is made about tests outside `backend/tests`, Desktop/Flutter tests, live macOS/TCC behavior, or end-to-end acceptance.
- **Acceptance boundary:** full Backend suite PASS for this checkout. This does not by itself mean ADR-080 CU-A is accepted; Task API/TaskRunner durable Session lifecycle integration and the remaining ADR-080 batches remain open. Preserve all `backend/data/` artifacts.

---

## 2026-11-13 — ADR-080 CU-A Session Store validation fixture correction

- Corrected opaque identifier fixtures in `backend/tests/test_computer_use_session_store.py` to use valid lowercase hexadecimal IDs without weakening Production validation.
- Added a negative regression for non-hex iteration IDs and verified that rejected events do not mutate the durable Session revision or event ledger.
- Developer-reported local validation: `pytest -q backend/tests/test_computer_use_session_store.py` — **14 passed in 0.12s** after fast-forward to `fe0524939`.
- CU-A remains partial: Session domain/store source exists, but Task API/TaskRunner integration and broader validation remain open. No Action catalogue change.

## 2026-11-13 — ADR-080 and unified Task-level Computer Use documentation

- Added ADR-080 and the single normative `COMPUTER_USE_SESSION_CONTRACT.md`.
- Rebuilt `COMPUTER_USE_ARCHITECTURE.md` as the comprehensive architecture and source-backed implementation inventory.
- Marked ADR-076 and ADR-079 as historical authorities; their applicable controls are consolidated, not discarded.
- Consolidated the relevant discovery, screen observation, pointer/keyboard and cross-platform adapter contract material into the canonical Session Contract and architecture overview.
- Removed superseded standalone Computer Use contract files after consolidation.
- Task-level Session runtime, Provider Tool Interface and replanning remain unimplemented. No runtime code or Action catalogue changed.



## 2026-11-13 — ADR-079 Local Ollama Vision final image-egress revalidation (FOCUSED BACKEND VALIDATION PASS)

- Added fail-closed Local Ollama visual scope validation for the approved Operation, request lifecycle, deadline, exact local model consent and persisted visual evidence before image bytes are read.
- Added a mandatory adapter callback for image inference. After Ollama reports the selected model's Vision capability, the callback revalidates Operation/request/consent/evidence immediately before the image-bearing `/api/generate` request; absent or rejected authorization prevents that POST.
- Source commit: `08dfb483dc2b967d2f68e4d6922775a544041af2`. Test-only assertion correction: `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`.
- Developer-reported local validation on exact checkout `a8aebc45bcfe6c0c6a7a3a0d5389884f3927df81`: `test_native_inference_api.py` — **45 passed, 18 subtests passed**; `test_ollama_inference.py` — **7 passed, 3 subtests passed**. Exact commands and evidence limits: `docs/history/VALIDATION_LOG.md`.
- This is focused Backend regression evidence only. It does not establish live Ollama image delivery, TCC attribution, Desktop/macOS E2E or overall ADR-079 acceptance. No production Action was enabled. Preserve all local `backend/data/` artifacts.
- Documentation-only synchronization; no tests or other validation were run for this docs commit.

## 2026-11-13 — Fence API Vision image disclosure by Operation deadline and Request lifecycle

- Added fail-closed validation for missing, malformed and expired Operation deadlines before Provider lookup or visual-evidence access.
- Revalidate the bound RequestState before evidence access and again immediately before remote image disclosure; re-read the durable Operation identity, status and deadline before invoking the typed API Vision adapter.
- Added regressions for expired Operations, cancellation during image preparation, and successful delivery only to the exact consented API destination.
- Source commit: `3c2e38e780b528d776475879b71c8a941e3595ca`; test commit: `205dc0e4a063d0868f8d0c012cb7b6ed16c1e6e1`.
- Developer-reported focused validation: `pytest -q backend/tests/test_computer_use_operation_api.py` — **20 passed, 6 subtests passed in 0.49s**. Exact local checkout SHA was not included in the terminal output; evidence provenance and limits are recorded in `docs/history/VALIDATION_LOG.md`.
- Full ADR-079, Local-model image delivery, live Debug macOS/TCC, actual image privacy/destination and Desktop E2E acceptance remain open. No production Action or `backend/data/` change.
 
---

## 2026-11-12 — Bound ProcessManager cancellation tombstone capacity

- Added a 4,096-entry per-manager maximum for ProcessManager cancellation tombstones while preserving TTL expiry and refusing to evict unexpired cancellation state.
- Reserved capacity for request IDs with active registered child processes so inactive tombstone admission cannot exhaust the capacity required to latch cancellation for an active helper. Existing tombstones can be re-latched; capacity rejection is fail-closed.
- Kept cancellation request-scoped; no process-wide execution gate or `backend/data/` change.
- Source commit: `f21e5fa6b4bd7bda56df5ee73baba8ff6a3b2fd1`.
- Developer-reported focused validation: **19 passed in 1.28s** for `test_process_manager.py`, plus **28 passed in 1.54s** for `test_request_worker.py` and `test_request_state_persistence.py`. Exact commands and evidence boundaries: `docs/history/VALIDATION_LOG.md`.
- These focused unit/regression tests do not establish live Quartz/CGEvent delivery, macOS TCC attribution, live macOS cancellation/deadline, packaged-app behavior, Desktop/macOS E2E or overall ADR-076 Batch 7 acceptance. Batch 7 remains open.
- The following documentation synchronization is a docs-only commit and is not tested.

---

## 2026-11-12 — ADR-076 Batch 7 request cancellation and native helper deadline fencing

- Added request-scoped cancellation latching so cancellation and helper spawn are serialized; an active request-owned child is terminated, while a cancellation tombstone prevents a later helper from starting.
- Durable Operation Action requests can accept cancellation while retaining the Action admission fence. RequestWorker avoids duplicate synchronous cancellation latching, and cancelled Operation scopes cannot be released as active scopes.
- Operation execution rechecks durable request/Operation identity and deadline after target revalidation; the fixed-purpose Swift helper checks the Operation deadline immediately before native event posting.
- Source commit: `f837fa1196049880d31cdda0a8aa2a2ff098f094`; cancellation-latch and cancelled-scope regression correction: `87093266442336c7de321c90e35d01cd0c3f80d3`.
- Developer-reported local validation on checkout `87093266442336c7de321c90e35d01cd0c3f80d3`: **95 passed, 7 subtests passed in 2.94s** across five focused Backend modules. Exact command and evidence boundaries: `docs/history/VALIDATION_LOG.md`.
- This is focused unit/regression evidence only; it does not establish live Quartz/CGEvent, real TCC attribution, live macOS cancellation/deadline, packaged-app or Desktop/macOS E2E acceptance. The default durable Action catalogue remains Launch/Focus only; CLICK/PRESS_KEY/TYPE_TEXT remain disabled. Batch 7 remains open.
- Documentation-only synchronization; no tests or other validation were run for this documentation commit. Preserve `backend/data/`.

---

## 2026-11-12 — ADR-076 Batch 7 candidate Action descriptor contracts and focused Backend validation

- Source commit: `40d0b63d0cc4367bab2956f9ce30560b7d2bf753`.
- Added Backend candidate descriptor metadata and deterministic intent guards for semantic checkbox CLICK, Tab-only PRESS_KEY and bounded TYPE_TEXT; extended Desktop Operation Runner canonical effect/postcondition mapping and regression coverage.
- Production default durable Action catalogue remains Launch/Focus only. The candidate contracts do not enable dispatch or grant capabilities.
- Developer-reported local validation on the exact source checkout: **45 passed, 27 subtests passed in 0.22s** across the Action descriptor builder, catalogue and Operation admission suites. Exact command and boundaries: `docs/history/VALIDATION_LOG.md`.
- Live Quartz/CGEvent, TCC, cancellation/deadline, packaged-app and Desktop/macOS E2E remain open. Batch 7 is incomplete. No `backend/data/` changes.
- This documentation synchronization is a docs-only commit; no tests are run for it.

---

## 2026-11-11 — ADR-076 Batch 7 observation-freshness fixture regression validated

- Corrected the macOS observation freshness test fixture to use a current UTC timestamp; Production freshness enforcement was not weakened or changed. Fixture commit: `aed10774ec2d7b452f13fe397c06dba400b12d97`.
- Developer-reported focused local validation on that checkout: **64 passed, 3 subtests passed in 0.11s** across `test_computer_use_adapter_hardening.py` and `test_macos_computer_use_adapter.py`.
- This validates only those two Backend test modules. Live Quartz/CGEvent effects, TCC attribution, cancellation/deadline, Desktop/macOS E2E and overall Batch 7 acceptance remain open. No Action catalogue expansion; no `backend/data/` changes.
- Exact command and evidence provenance: `docs/history/VALIDATION_LOG.md`. Documentation synchronization is a separate docs-only commit; tests are not run for that commit.

---

## 2026-11-11 — ADR-076 Batch 7 semantic checkbox CLICK and Tab verification focused validation

- Added the bounded semantic CLICK-checkbox and PRESS_KEY-Tab verifier integration, including fresh AX postcondition checks and durable Operation verifier target-locator handoff. The implementation source and direct/regression tests are recorded in the preceding source commits on `main`.
- Developer-reported focused local validation passed across six Backend modules: **104 passed, 1 skipped, 7 subtests passed**. Exact commands and limitations are recorded in `docs/history/VALIDATION_LOG.md`.
- The developer's terminal output did not include the tested checkout SHA; it is not inferred. No full-suite, live Quartz/CGEvent, TCC, cancellation E2E or Desktop E2E acceptance is claimed.
- The default durable Action catalogue remains closed; no new Action was enabled. No `backend/data/` changes.

---

## 2026-11-12 — ADR-076 Batch 7 semantic CLICK/PRESS_KEY receipt target handoff

- Updated `backend/agent/computer_use/macos_native_input.py`: semantic CLICK and PRESS_KEY dispatch receipts now include an immutable exact AX target locator derived from the trusted resolved target.
- Added direct regression assertions in `backend/tests/test_computer_use_macos_native_input.py` for locator identity fields and immutability.
- Source commit: `0de90668e1ae2bfaaa50788dfc096c020a40fd37`. Tests were not run during implementation; local validation remains pending.
- This increment does not implement independent verification or durable Operation integration, and does not enable any catalogue Action. Live macOS/TCC/E2E remains open.

---

## 2026-11-11 — ADR-076 Batch 4 Native Input implementation source committed (VALIDATION PENDING)

- Added separate `macos_native_input.swift` and `macos_native_input.py` for fixed-purpose Quartz input; no legacy adapter, AppleScript helper, Action catalogue, API route, Desktop UI or `backend/data/` file changed.
- Added 13 focused Python test cases. Test source is complete but NOT RUN.
- The API accepts only semantic click, visual click and allowlisted single-key input. `TYPE_TEXT` remains explicitly out of scope. Native dispatch returns unverified status only.
- Python tests and macOS Swift type-check are pending developer-machine validation. Actual TCC and UI E2E remain Batch 7 gates.

---

## 2026-11-11 — ADR-076 Batch 4 Native Input scope recorded

- Added repository-grounded Batch 4 scope, dependencies, security constraints, affected files, acceptance criteria and explicit non-goals to ADR-076.
- No source or test files changed in this scope-recording milestone. `TYPE_TEXT` remains excluded; product Action integration is deferred to Batch 5.
- Batch 3 focused local validation remains 48/48 PASS. Native macOS/TCC and E2E acceptance remain open.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution focused local validation PASS

- Developer ran all five focused Backend suites on the local Mac at source checkout `3f3974625d018f0e18b3ee7151091d3e9f7ed4d9`: Target Resolution 5/5, Observation Snapshot Registry 19/19, Visual Evidence Store 7/7, Operation Action Execution 9/9, Operation Terminal Verification 8/8.
- Combined result: **48/48 PASS**. Exact commands, scope, provenance and limitations are recorded in `docs/history/VALIDATION_LOG.md`.
- This closes only the focused Batch 3 test gate. Formatter/analyzer/compile/build, native Quartz integration, live macOS/TCC and full E2E acceptance remain open. Batch 4/5 dependencies are unchanged.
- No `backend/data/` files were changed.

---

## 2026-11-11 — ADR-076 Batch 3 Target Resolution source implementation

- Recorded Batch 3 scope, dependencies, affected files and acceptance criteria in ADR-076.
- Added Backend Operation-bound semantic AX and image-relative visual target resolution with deterministic digest references and current Operation/request revalidation.
- Added AX source timestamp freshness enforcement and exact-owner image-free Visual Evidence metadata with validated PNG dimensions.
- Added focused direct/regression test source for semantic/visual binding, stale and foreign evidence, Operation tampering, pixel bounds and live revalidation.
- No Action catalogue expansion or native input dispatch. Batch 4 owns Quartz coordinate mapping/native window revalidation; Batch 5 owns catalogue integration.
- Tests, formatter, analyzer, compile, build and macOS/TCC checks were NOT RUN. Local validation pending. No backend/data/ files changed.

---

## 2026-11-12 — ADR-076 sole Computer Use contract and strict Batch workflow

- Declared ADR-076 the only open normative Computer Use contract.
- Closed the legacy Phase 17 Screen Observation contract and ADR-072's standalone Computer Use contract authority; closed the earlier Computer Use redesign proposal as superseded. Historical ADRs, implementation notes and TCC acceptance procedures remain available as context/evidence, not parallel contracts.
- Added ADR-076 Amendment C: all code and direct/regression test-source work for a Batch must be completed before any validation; no tests, formatting, analyzer, compile or build commands during coding; after implementation, only essential local tests are run by the developer on their Mac, one command/step at a time, with the output returned before the next instruction.
- Corrected the stale Current Phase entry: Batch 2 source and direct/regression test changes are implemented; local validation remains pending. macOS/TCC and E2E acceptance remain open.
- No runtime source, tests, dependencies or user data were changed by this documentation update.

## 2026-11-11 — macOS Apple M4 bundled GGUF CLI + Backend API smoke acceptance

- Developer-reported model-backed smoke test passed for `dolphin3-ollama.gguf` using the llama.cpp executable bundled in the Debug app.
- Verified bundled runtime identity `0.7.0-dev / 620d2225c`, Darwin arm64, and Apple M4 Metal device discovery (`MTL0`).
- Standalone CLI generation produced non-empty text at reported 20.5 tokens/s; direct `POST /api/v1/native-inference/gguf/generate` returned HTTP 200, `completed`, `model_loaded=true` and a non-empty response.
- Post-generation status reported `BUNDLED_RUNTIME_VERIFIED`, signature and artifact digest verified, `verified_for_generation=true` and `ready_for_generation=true`.
- Scope is the tested macOS Debug bundle, one Dolphin GGUF model and direct Backend API. Automated suites, complete Desktop UI E2E, Release/Developer ID/notarization, Windows, all-engine packaging, other models and broader Phase 25.7 acceptance remain open. Exact evidence and limits are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-11 — ADR-076 Batch 2 Dual Observation Runtime source implementation

- Added Backend-verified, default-off per-Operation Visual Capture consent bound to the original proposal digest and exact request/conversation/Operation identity; the canonical Operation digest is recalculated after consent is attached.
- Added independent AX/Visual lifecycle metadata, a local observation API, request-owned memory-only PNG evidence storage, one-shot enforcement, dimension/byte/concurrency/TTL bounds, request-cancellation cleanup and Operation-deadline rejection.
- Added the Desktop consent checkbox and post-Action observation orchestration. The macOS Runner uses ScreenCaptureKit only after passive Runner Screen Recording TCC preflight, only for the frontmost approved app with exactly one visible window.
- Added direct/regression Backend and Flutter test source. No tests, formatter, analyzer or native build were run in this environment; local validation and live macOS/TCC/E2E acceptance remain open.
- Source and test implementation commits: `fc3ab2230187611b302410f6e8d01c7e692236be` through `2e3ad3fa9cc50d526e50809625bbced830044644`. Exact native window identity is bound into local visual evidence metadata.  No `backend/data/` artifacts, Action catalogue entries or process-wide Execution Gate were changed.

---

## 2026-11-11 — Correct ADR-076 Batch 2 scope; reclassify process-identity hardening

- Corrected the controlling Batch 2 definition to **Dual Observation Runtime — Accessibility + local visual capture with explicit consent and independent lifecycles**. The accepted plan is recorded in ADR-076.
- The earlier macOS process-identity hardening commits and developer-reported 34/34 focused tests remain valid evidence for that separate maintenance change only. They do not implement or validate Dual Observation and do not close Batch 2.
- Current source remains AX-only for the relevant observation path; the visual runtime, Backend-verified consent flow, image-specific local evidence store and Desktop orchestration are not implemented by this documentation correction.
- Batch 2 implementation and local validation remain NOT STARTED / NOT RUN. No source code, Action catalogue, TCC grant, global Execution Gate or `backend/data/` artifact was changed.

---

## 2026-11-10 — ADR-076 Desktop Operation runner focused validation

- Developer-reported focused Flutter validation passed **70/70 tests**: Operation runner 7/7, conversation timeline 12/12, Operation transport 8/8 and native inference 43/43.
- Targeted analyzer reported 27 info-level notices, zero errors and zero warnings. `git diff --check` completed without reported errors.
- Validation was performed on checkout HEAD `5ab37f64f3555e4203ba5ae2d026b1a17d58e754` after formatting five Desktop files. See `docs/history/VALIDATION_LOG.md` for exact commands, working-tree context and limitations.
- Native macOS/TCC and end-to-end Computer Use acceptance remain open. No `backend/data/` artifacts were included or changed by this documentation update.

---

## 2026-11-12 — ADR-076 implementation governance and runner admission correction

- Added ADR-076 Amendment B as the normative batch workflow: complete all source and direct/regression tests for a bounded Batch before requesting its primary validation run; after failures, rerun only the failing tests and necessary regressions.
- Require developer-provided local evidence for PASS, sync documentation after successful validation, and publish directly to main with latest-SHA compare-and-swap. No Worktrees; preserve backend/data/.
- Corrected Desktop runner reporting so an invalid admission response before Execute is not misclassified as a possible side effect; added a focused regression.
- Source commit: a7aad8722a0fc348fed73e42fb95dba8d96033aa. Desktop local validation pending; no PASS claimed.

---

## 2026-11-10 — ADR-076 Amendment A Backend focused validation

- Developer-reported validation at checkout `4f7556ce670be8b5089a7445302b4c63eeee73d5`: six focused Backend modules passed **108/108 tests**; compileall and `git show --check` completed without reported errors.
- This does not claim full Backend-suite, Desktop runner, macOS/TCC or end-to-end acceptance. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-10 — ADR-076 Amendment A enforcement

- Removed process-level enable/disable switches from legacy Computer Use execution, Operation Action execution and Operation terminal verification.
- Removed corresponding AgentContainer configuration and API gate branches. Request-scoped enablement and all per-request safety controls remain.
- Updated focused Backend regressions to assert absence of process-level switches and retain per-request denial behavior.
- Local validation pending.

---

## 2026-11-10 — ADR-076 Desktop Action lifecycle orchestration

- Implementation commit: `ffaacc9a055292985c05818dbe8a02daf14e0b41`.
- Added a Desktop runner for the Backend-canonical, single-target launch/focus Operation subset.
- After one Operation approval, the runner admits Actions sequentially using stable idempotency keys, executes only Backend-issued durable Action IDs, and invokes independent terminal verification after all Actions report verified success.
- Added safe continuation for an approved Operation only when its durable Action ledger is a verified-success prefix. Admitted/unknown Actions are not replayed; no per-Action approval surface was added.
- Added focused runner and timeline regressions for sequencing, fail-stop, idempotency, safe resume and unresolved Action presentation.
- **Local validation pending:** no formatter, Flutter tests or analyzer PASS is claimed for this source batch. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-10 — ADR-076 Desktop Operation card and single approval surface

- Added an Operation proposal output type for the current launch/focus-only Backend descriptor catalogue and retained the legacy Action path for unsupported effects.
- Wired authenticated Operation creation, conversation-scoped reload and explicit approve/reject decisions into the Desktop conversation flow.
- Added a canonical Operation card showing intent/scope and one approval surface for the whole bounded Operation. Approval does not dispatch Actions.
- Added widget and parser regression tests. Local Flutter validation pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-10 — ADR-076 Desktop Operation lifecycle transport validation

- Developer-reported local Flutter validation: `flutter test test/computer_use_operation_service_test.dart` — **8/8 PASS**.
- Targeted `flutter analyze` for `lib/services/computer_use_operation_service.dart` and its test — **No issues found**.
- Source baseline: `b2eb69e7199f56bf505dce32eb1f5b8a6d3572d4`. The transport slice is validated; conversation UI/orchestration and end-to-end/macOS acceptance remain open.
- Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-10 — ADR-076 Batch 1 Operation deadline and restart recovery

- Enforced Operation deadline at the final pre-dispatch boundary and bounded native Action timeout by the remaining whole-second Operation budget.
- An admitted Action that expires before dispatch is durably closed without invoking ActionExecutor; the Operation becomes expired. Persistence uncertainty retains the exact request fence and blocks replay.
- Wired startup recovery so interrupted Operation records are recovered before interrupted request lifecycles.
- Added focused regression tests. Local validation pending; no PASS claimed.

---

## 2026-11-11 — Clarify explicit Computer Use test overrides after global gate removal

- Audited remaining execution-gate references in Operation API, Action execution, terminal verification, container composition and focused tests.
- Renamed residual disabled-path tests to identify explicit per-use-case dependency injection rather than a process-wide/default-off gate. Runtime behavior and ordinary request-scoped approval/admission controls are unchanged.
- Local validation is pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-11 — Remove process-wide Computer Use execution gate

- Removed the `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` environment/platform opt-in from runtime composition for Chat Actions, durable Operation Actions and terminal verification.
- Computer Use now composes enabled by default; existing per-request enablement, proposal/approval, validation, cancellation, timeout and evidence lifecycle remain.
- Withdrew the proposed one-shot inventory validation permit; Product Chat inventory validation proceeds through the canonical path.
- Local validation pending.

---

## 2026-11-11 — Product Chat inventory validation permit design proposed

- Reviewed the existing canonical Product Chat inventory Action and documented a proposed one-shot local permit for future gate-off validation.
- Proposal is not accepted and introduces no runtime code or execution bypass. Product Chat live acceptance remains open.

---

## 2026-11-11 — Product Chat running-app inventory safety hardening

- Added `observe_running_applications` to the existing managed proposal-cancellation allowlist.
- Added API regression coverage for managed cancellation and for proposal/approval remaining non-executing while the process gate is default-off.
- No gate bypass, alternate route, TCC or Action/Operation catalogue expansion. Local validation pending; live Product Chat inventory acceptance remains open.

---

## 2026-11-11 — Running Applications Diagnostic live macOS validation recorded

- Developer-reported focused Backend validation: 77/77 tests passed; Python compileall, Swift typecheck, and `git diff --check` completed without reported errors.
- Developer-reported Desktop validation: diagnostic Flutter test 4/4 passed; Dart formatting applied to the three diagnostic files and the follow-up check reported 0 files changed. `flutter analyze` reported 17 info-level notices in unrelated native inference / WebView files.
- Developer-reported live macOS diagnostic: `Status: complete`; 34 primary applications, 24 background applications, 4 helper processes, and 6 window titles (observed at `2026-11-11T03:13:17+00:00`).
- This records one completed diagnostic run, not process-by-process AX/TCC evidence or full Computer Use E2E acceptance. Keep the execution gate default-off and preserve `backend/data/`.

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

## 2026-11-10 — Implement isolated running-applications diagnostic source

- Added the local-only Backend diagnostic service and dedicated authenticated endpoint.
- Added the Desktop client and explicit Settings screen for read-only inventory inspection.
- Added focused Backend and Flutter tests; local execution remains pending.
- Diagnostic output remains in view memory, is no-store, and is not Product Evidence or Provider input. Execution Gate and Durable Operation Action catalogue remain unchanged.

---

## 2026-11-10 — ADR-078 Amendment A accepted: isolated read-only diagnostic design

- Added a dedicated contract for the local-Desktop-authenticated running-application diagnostic API.
- Recorded fixed scope, empty request, 10-second maximum timeout, Backend-generated request identity, bounded concurrency/rate, local-only text response and diagnostic-only SHA-256 checksum.
- Explicitly separated diagnostic data from Product Evidence, approvals, Operations, Provider context, telemetry and ordinary logs.
- No runtime code, UI, tests, execution gate, Action allowlist, Operation catalogue, TCC permission or `backend/data/` changes. Implementation and local validation remain pending.

---

## 2026-11-10 — ADR-078 safe live-validation boundary reviewed

- Confirmed the canonical inventory path is the Chat proposal/approval/execution lifecycle and remains subject to the default-off process gate.
- Determined that direct Swift-helper execution is diagnostic only: it does not exercise Backend request identity, approval admission, trusted evidence registration or result validation.
- Recorded live product-path acceptance as blocked pending an explicitly approved validation design; no gate bypass or runtime execution change was made.
- No code, `backend/data/`, action catalogue, or permission requirement changes.

---
## 2026-11-10 — ADR-078 validation and acceptance-state reconciliation

- Synchronized the running-application discovery contract, ADR-078, Current Phase, Implementation State and macOS TCC runbook with the developer-reported local validation evidence.
- Distinguished Backend/local test PASS from live product-path inventory/evidence acceptance and ADR-073 E2E, which remain open.
- Clarified that Screen Recording being Granted in the Runner UI does not make it a dependency of text-only inventory and does not authorize screenshot fallback.
- Execution Gate remains default-off; no runtime gate, `backend/data/`, or Computer Use action catalogue changes.

---
## 2026-11-10 — ADR-078 local validation evidence recorded

- Recorded developer-reported Backend validation on `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`: macOS adapter 52/52; full Backend suite 2,666 tests, 11 skipped, zero failures; compileall and git show check clean.
- Recorded Swift helper type-check 3/3 and Desktop Accessibility focused test 9/9.
- Recorded 17 Flutter info-level lints and in-app Runner permission statuses: Accessibility Granted, Screen Recording Granted, Automation confirmed by System Events response.
- Live `observe_running_applications` evidence and ADR-073 E2E acceptance remain pending. Execution Gate unchanged/default-off; no screenshot fallback or `backend/data/` changes.

---

## 2026-11-10 — Global read-only macOS Accessibility application inventory (SOURCE IMPLEMENTED)

- Added the target-free `observe_running_applications` action, explicit global-intent admission, and safe canonicalization of legacy targeted observation proposals for global requests.
- Added bounded NSWorkspace/AXUIElement enumeration through the trusted Swift observer helper, plus request-bound desktop evidence and result-digest validation.
- Added focused regression tests. Local validation is pending; no test PASS or live macOS/TCC acceptance is claimed.
- No screenshot fallback, Provider media disclosure, Operation Action catalogue expansion, execution-gate change, or `backend/data/` modification.

---

## 2026-11-10 — B1B full Backend suite validation PASS

- Developer-reported full Backend discovery on source commit `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`: **2,649 tests, zero failures, 11 skipped, 12.605 seconds**.
- The mapping-order canonicalization test now holds the generated Operation ID constant; production ID generation and digest binding remain unchanged.
- Next acceptance gate is local Debug macOS/TCC and ADR-073 E2E validation (Batch 2H). Execution Gate remains default-off.

---

## 2026-11-10 — Full Backend suite validation PASS

- Developer-reported local full-suite run on `main` at `dc76c1d4e08416ebb0a347aa81cc78b13adb597d`: **2,649 tests, zero failures, 11 skipped, 12.605s**.
- Confirms the test-only deterministic Operation ID correction resolves the prior canonicalization test failure; production Operation ID generation and digest binding are unchanged.
- Full Backend unit-test validation is now PASS. macOS/TCC and live OS action acceptance remain open; execution gate remains default-off.

---

## 2026-11-10 — Operation canonicalization test determinism

- Corrected the mapping-order stability test to hold the Backend-generated Operation ID constant while comparing canonical envelopes and digests. Production Operation ID generation and inclusion in the digest are unchanged.
- Initial developer-reported full Backend run: 2,649 tests, one failure in this test, 11 skipped. Corrected test and full-suite rerun remain pending.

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
- Developer-reported local validation: Operation API tests **7/7 PASS** at `15cde220e7151eaacbdb51f9e2ef8fee6374fc50`; related regression suites **99/99 PASS** on immediate predecessor `f64467d28c27489d1c9567c7e805e63c624d434b`; `compileall -q agent core tests` and root diff-check completed cleanly on the API checkout. The 99-test predecessor result is separate from the 7-test API result.
- Full Backend suite, formatter, packaged macOS/TCC and live OS acceptance remain open. Keep the execution gate default-off and preserve local `backend/data/`.

---

## 2026-11-09 — Operation terminal verification and atomic finalization (SOURCE UPDATED)

- Commit: `5b326d5b8f94b4f4608145ea04bd18787af94a23` on `main`.

- Added a trusted internal Operation terminal-verification use case that reopens and validates all durable Action evidence before Operation-level verification.
- Added a verifying lifecycle transition that atomically closes further Action admission, plus failed/unknown terminal transitions and immutable failure-evidence metadata.
- Added independent read-only macOS verification of the exact canonical application_running/application_focused conditions for one approved application target.
- Operation evidence is persisted before terminal state. Final success/failure commits are serialized against request cancellation by the RequestStateManager active-Operation-scope guard; the request scope is released only after the terminal record is durable.
- AgentContainer shares one OperationEvidenceStore instance per approval-store path between Action execution and terminal verification. The new factory remains disabled by default.
- Added focused tests for terminal outcomes, cancellation races, evidence identity, admission closure, macOS verifier behavior and composition.
- No HTTP/Provider surface, Action allowlist expansion, OS input dispatch, execution-gate enablement or backend/data/ change.
- B1B Evidence Store/integration results were developer-reported PASS (5/5 and 74/74; five earlier failures rerun individually and included in the 74). Terminal verification 9/9, Action admission 7/7 and AgentContainer composition 15/15 were subsequently reported PASS; `compileall` completed without reported errors. After the fixture correction in `f64467d28c27489d1c9567c7e805e63c624d434b`, Operation store passed 16/16 and `git diff ... --check` was clean. Full Backend and live macOS/TCC acceptance remain open.

---

## 2026-11-09 — B1B failure-path corrections (SOURCE UPDATED; LOCAL RETEST PENDING)

- Corrected the Operation Action executor's evidence-reader invocation to honor the trusted reader's keyword-only `request_id` and `content_ref` contract. Previously the positional call raised `TypeError`, which was caught as an evidence-persistence failure and incorrectly downgraded verified success/failure outcomes to `unknown`.
- Corrected Request Fence persistence-failure handling in the admission coordinator: unwrap the nested durable ledger `entry` returned by the RequestStateManager claim callback before reading `action_id` and `action_digest`; transition that exact durable Action claim to `unknown`.
- Existing focused tests already exercise both contracts: the execution fixture exposes a keyword-only `read_evidence`, and the admission failure test asserts Operation and Action ledger statuses become `unknown`. Test expectations were not weakened or changed.
- Developer-reported pre-fix local validation: Evidence Store 5/5 passed; integration selection 69/74 passed with five failures; all five failures reproduced individually. Source review identified the two implementation defects above.
- **Post-fix local validation: PENDING.** No local test, compile, formatter, runtime, diff-check or macOS/OS action was run by the assistant. Do not claim a post-fix PASS until the developer runs the focused and integration suites.
- Execution Gate remains default-off. No HTTP route, capability expansion, OS dispatch or `backend/data/` change.

---

## 2026-11-09 — B1B Durable Operation Evidence Store (SOURCE UPDATED; VALIDATION PENDING)

- Added a bounded immutable durable evidence store under the existing Operation approval root, with separate Action/Operation scopes, exact identity bindings, atomic writes, fsync and read-time digest verification.
- Operation Action execution now persists complete independently verified evidence before recording a verified Action outcome; the durable ledger stores an opaque evidence ID. Evidence persistence uncertainty results in unknown.
- Added focused persistence/restart/binding tests and synchronized the Operation protocol, Backend lifecycle contract and ADR-077.
- Source commits: b86444541f7878b2891a6836a8f27d1ba0721180 through 4e239293d97534bfb53cafb347ba3b776c3c8fb2 (see implementation state for the complete commit list).
- No HTTP/API route, Operation terminal verifier, OS dispatch, execution-gate change or backend/data/ change.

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

## 2026-11-09 — B1A review hardening: validate Operation ID before file lookup

- **Scope:** enforce the 32-character lowercase-hex Operation identifier invariant at the shared _read_operation boundary, so every lookup path (including approval decision) rejects malformed IDs before constructing a filesystem path.
- **Dependencies:** existing Operation record schema and ComputerUseApprovalStore path ownership; no storage format or API contract change.
- **Files:** backend/agent/computer_use/approval_store.py; backend/tests/test_computer_use_operation_store.py.
- **Acceptance:** malformed Operation IDs fail with ValueError before any Operation file lookup; valid IDs retain existing behavior; legacy per-Action records remain unchanged.
- **Regression test added:** test_decision_rejects_non_opaque_operation_id_before_lookup.
- **Validation:** tests NOT RUN by standing user instruction; no PASS claim. Exact local command remains python -m unittest tests.test_computer_use_operation_store -v from backend/.
- **Status:** SOURCE UPDATED — VALIDATION PENDING. B1A remains unaccepted until local validation is authorized and recorded.

---

## 2026-11-09 — Operation Contract implementation status synchronization

- Updated the Contract v1 status from documentation-only/runtime-not-started to implementation-in-progress after B1A source was committed.
- Clarified that B1A is source-updated but not locally validated; B1B–B1D remain pending. Normative contract semantics are unchanged.

---

## 2026-11-09 — Computer Use Batch 1A: Operation domain and durable record (SOURCE UPDATED; VALIDATION NOT RUN)

- Added a frozen canonical Operation envelope with strict proposal-field validation, backend-owned request/conversation/provider/model/workspace binding, policy-version-bound SHA-256 digest, bounded scope/content metadata, workspace-relative path checks and explicit prohibition of remote Provider visual disclosure.
- Extended the existing Computer Use approval store with a separate `operations/` namespace and strict Operation record schema. Operation records reuse the existing store root and owning instance lock; legacy per-Action records and their schema remain unchanged and are never promoted.
- Added identity/digest-bound one-time Operation approval, idempotency, expiry and restart recovery that marks in-flight Operation states unknown without replay.
- Wired Operation recovery into the existing FastAPI startup lifespan beside legacy approval recovery.
- Added focused contract/store regression tests. **Tests and validation were NOT RUN** per user instruction; no PASS is claimed.
- Base HEAD: `7b4d840bc8798084480aa8682b6ad66bbe3be24b`. Commit: `8da64e15d4d3f645aa009292b4e6df9b84c44c83`.

---

## 2026-11-09 — Batch 1 Operation Runtime specification

- Added `docs/implementation/BATCH_1_OPERATION_RUNTIME_SPEC.md`, grounded in the current approval store, one-Action execution use case, RequestStateManager admission fence, API, container composition and Desktop approval contract.
- Recorded storage/migration recommendation, API/UI requirements, source SHA manifest, B1A–B1D sequence, acceptance criteria and unresolved source-mapping risks.
- Updated the continuity record with inspected `main` baseline and exact next bounded action (B1A). Documentation-only; runtime code unchanged; tests NOT RUN.

---

## 2026-11-09 — Computer Use implementation continuity control

- Added `docs/implementation/IMPLEMENTATION_STATE.md` as the durable implementation handoff: canonical sources, non-negotiable invariants, inspected baseline, Batch 0–7 status, dependencies, acceptance gates and exact next action.
- Linked the handoff from the root project context, project context and current-phase roadmap. This is a documentation/control-plane change only; no Computer Use runtime behavior or execution capability changed.
- No tests or runtime validation were run for this documentation-only change. No implementation batch was promoted to validated or accepted.

---

## 2026-11-09 — Permissions layout regression-test cleanup (SOURCE UPDATED; LOCAL RETEST PENDING)

- Corrected the widget test to restore debugDefaultTargetPlatformOverride inside its test body before Flutter's binding invariant checks.
- The first developer-reported run exposed a test-harness invariant failure, not a production layout assertion. The focused permission-service suite separately passed 9 tests.
- The corrected widget test has not yet been rerun locally.

---

## 2026-11-09 — Computer Use Permissions short-window layout correction (SOURCE UPDATED; LOCAL RETEST PENDING)

- Wrapped the permissions content in a vertical SingleChildScrollView so shorter macOS windows can reach all Accessibility, Screen Recording, Automation and refresh controls without a RenderFlex overflow.
- Added a widget regression for a 900×600 logical-pixel window, checking for layout exceptions and scrolling to the final controls.
- This is a presentation/layout correction only. TCC behavior, per-Operation consent, screenshot capture, Provider media transport and the default-off Execution Gate are unchanged.
- Developer-reported pre-fix runtime showed a 159-pixel vertical overflow. Post-fix widget/runtime validation remains pending; no PASS is claimed.

---

## 2026-11-09 — Computer Use Batch 2A: Screen Recording TCC bridge (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added passive Screen Recording status inspection through the actual MyAgent Runner process and an explicit user-triggered permission request in Computer Use Permissions settings.
- Kept OS Screen Recording grant distinct from per-Operation visual consent. No screenshot capture, image evidence transport, Provider media disclosure, new Action or execution-gate change is enabled.
- Flutter/Swift local validation and real macOS Debug responsible-client attribution remain pending. Batch 2 is still in progress.

---

## 2026-11-09 — Computer Use Batch 1: ADR-076 and contract v1.0 accepted (DOCUMENTATION ONLY)

- Accepted one user approval per bounded `ComputerUseOperation`; constituent Actions inherit the immutable parent envelope and continue to pass independent policy, target, cancellation and outcome checks without repeated approval prompts.
- Added versioned Operation/approval/Action-admission and Observation/Target/Visual-Consent contracts, including lifecycle, trust classifications, compatibility, failure recovery and macOS TCC matrix.
- Kept ADR-073's text-only Provider boundary. Local screenshot capture is a future separately consented capability; remote Provider visual disclosure remains prohibited in v1.
- No runtime code, approval behavior, Action allowlist, screenshot capture, CGEvent input, TCC permission or execution gate changed. Runtime migration remains pending.

---

## 2026-11-09 — Computer Use Batch 0: restore default-off execution gate

- Restored ADR-073's fail-closed execution default. The gate is disabled on all platforms unless the local Backend process starts on macOS with the exact operator environment value `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true`.
- Changed the execution use-case default to disabled, clarified API gate reporting, and updated focused regression tests for default-off, strict opt-in and non-macOS rejection.
- Developer-reported local validation after fast-forward to `2c5c41d6f5badeda556d9d177ad4dc4c47e13e60`: 70 focused tests OK; `compileall` and `git diff --check` completed cleanly with the execution opt-in unset.
- Direct macOS process-gate probe also passed (developer-reported): unset is disabled, exact lowercase `true` enables on macOS, and noncanonical values fail closed. The focused tests/static checks and probe validate Batch 0's gate contract; macOS TCC attribution, real UI dispatch and ADR-073 E2E acceptance remain open. `RUN_PROCESS` and `CLOSE_APPLICATION` remain denied.

---

## 2026-11-09 — Computer Use operation-level approval design

- Refined the design-only Computer Use redesign proposal to define one approval per bounded user-intended Operation, rather than a separate approval for each implementation-level Action.
- An approved Operation may contain multiple necessary UI Actions without repeated approval, provided all remain inside the immutable approved target, workspace, content, effect and resource envelope. A new independent goal or material scope expansion requires a new approval.
- No source code, runtime approval behavior, Action allowlist, TCC permission or execution gate was changed. Formal ADR acceptance and implementation remain pending.

---

## 2026-11-09 — Computer Use dual-modality architecture redesign proposal

- Added `docs/computer-use/COMPUTER_USE_ARCHITECTURE_REDESIGN_PROPOSAL.md` as a design-only proposal covering dual Accessibility/visual observation, consent and evidence lifecycle, target resolution, CGEvent input, Action catalogue, bounded orchestration and per-Action approval.
- Defined implementation batches 0–7 with dependencies, acceptance criteria and local validation expectations.
- No runtime code, Action allowlist, TCC permission, screenshot transport or execution gate was changed. ADR-073 remains authoritative until the proposal is formally accepted.

---

## 2026-11-09 — Fix OBSERVE_UI_TEXT while MyAgent owns approval focus (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the observer's system-frontmost requirement. OBSERVE_UI_TEXT now reads only the exact target application's own unique AXFocusedWindow, allowing the observation proposal to execute while MyAgent is frontmost for user approval.
- The observer still requires one live process for the exact bundle ID, a focused window that belongs to that process's AXWindows, unique stable window identity, and the same focused-window object after traversal. It never activates the target application.
- Input dispatch is unchanged: CLICK/TYPE_TEXT retain frontmost-target checks, request-owned observation binding, exact process/window/element revalidation and per-action approval. No execution gate, Action allowlist, shell/process policy or media path changed.
- Added a regression assertion that the read-only observer does not depend on system frontmost state. Local Python tests, Swift type-check and live macOS background-target observation remain pending.

---

## 2026-11-09 — Remove global Computer Use execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` environment-variable requirement. Computer Use execution is now enabled by default on macOS; non-macOS platforms remain unsupported by this macOS execution composition.
- Changed `ComputerUseExecutionUseCase` to default to enabled when constructed without an explicit override. The API composition uses the platform capability result and no longer depends on an environment flag.
- This removes the global feature-off switch only. macOS TCC permissions, per-action approval, immutable proposal digest, request/provider/model identity, intent binding, ActionProtocol, ActionValidator, live UI target revalidation and outcome handling remain in force.
- Updated regression tests to assert macOS default-on behavior and that environment values cannot silently turn it off. Local tests, compileall and live macOS TextEdit E2E remain pending; no PASS is claimed.

---

## 2026-11-09 — Computer Use adapter regression fixture alignment

- Corrected four macOS adapter unit-test fixtures to supply trusted text-target metadata at the adapter/input boundary, allowing each test to reach its intended frontmost, helper-output, payload-length or cancellation assertion.
- The production request-owned observation binding, dispatch-time revalidation, native helper checks, approval requirements and execution gates are unchanged.
- Local focused Backend retest pending; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-09 — Computer Use duplicate-launch suppression and native text-target fallback

- ApprovalStore atomically prevents a second active/completed `launch_application` proposal for the same request; definitive terminal rejection/failure states remain retryable.
- Accessibility binding supports a restricted exact AX tree-path fallback for `TYPE_TEXT` when a focused editable native text control has no AXIdentifier. The fallback requires a complete request-owned snapshot, a unique focused/editable text element, exact process/window identity and live revalidation in both Backend and the native Unicode helper.
- `CLICK` continues to require stable AXIdentifier identity. Each action retains its own proposal and approval; no gate or approval behavior is bypassed.
- Added Backend regression coverage for request-scoped launch de-duplication, text path binding, live revalidation and Unicode helper target metadata.
- Local Backend validation and live macOS TextEdit E2E acceptance pending.

---

## 2026-11-09 — Deterministic compound Computer Use continuation

- Desktop now creates a separately approved observe_ui_text proposal directly after a supported compound launch_application step, rather than sending the original launch-and-interact request back to the model before observation.
- Launch-only requests now close their session after one launch result; unsupported observation targets or proposal failures close fail-closed rather than retrying or leaving a model continuation that can relaunch the app.
- Added a bounded application-name-to-bundle-ID mapping for the Backend-supported TextEdit, Calculator, Finder and Safari targets, Persian compound-intent detection, and stage-specific continuation instructions after observation/unverified outcomes.
- Added Flutter unit tests for routing detection, application mapping and continuation instructions. No action approval, execution gate, TCC permission or adapter policy was bypassed.
- Local validation pending; MYAGENT_COMPUTER_USE_EXECUTION_ENABLED remains unset.
## 2026-11-09 — Canonical Computer Use prompt/action schema

- Centralized the Local Chat Computer Use output contract in NativeInferenceService, enumerated canonical action names and specified launch, observation and observation-bound interaction parameter schemas.
- Explicitly prohibited noncanonical aliases including open_application. Added regression tests asserting canonical names, launch/observation/type/click schema hints and alias rejection. Backend validation remains authoritative; no execution gate or OS dispatch behavior changed. Follow-up commits 3476ef741d09b52ba6e3508a5cea4a2e2a379289 and 0b84ce6e2b3f8adc3fd74124f8261228530b3623 make the click target_application field explicit and test it.
- Local validation pending.

## 2026-11-09 — Computer Use execution-status projection correction

- Added a dedicated approval-store execution-status projection for the authenticated status endpoint. General proposal reads continue to hide the opaque `execution_id`; the status endpoint now reads it from the explicit projection.
- Added store and API regression coverage for the visibility boundary and persisted result data.
- Local revalidation pending. Source tip: `5b7cc9caa938024ec67a4e1dc4ac547199635c3b`.

## 2026-11-09 — Computer Use admission test fixture correction

- Updated execution-use-case test fixtures to transition into `awaiting_computer_use` before claim/admission. Previous fixtures stopped at `created` or `running` and were correctly rejected by the strict production admission gate.
- No production code or security gate was relaxed. Commit: `ddd41dc40a6cc743fdf2d9841e238d7a50633aef`. Local revalidation pending.

## 2026-11-09 — ADR-075 Chat multi-step integration correction (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a resumable `awaiting_computer_use` request lifecycle for multiple Local Ollama/GGUF inference turns under one immutable request identity and original user-intent binding.
- Added per-Action admission release after safe durable terminal outcomes; ambiguous execution remains fenced. Session completion is atomic with execution admission and invalidates unused approvals.
- Added strict request/app/process-bound `OBSERVE_UI_TEXT` result handling with exact evidence-byte SHA-256 verification. UI text remains untrusted and is returned only as bounded model context.
- Added Flutter feedback continuation, per-step proposal idempotency, explicit completion parsing and safe follow-up observation after unverified dispatch. Raw observation context is excluded from visible/persisted chat transcript.
- Preserved the existing ActionProtocol → ActionValidator → ActionExecutor route and all existing policy restrictions. `TYPE_TEXT` remains unverified until an independent observation/verifier proves its postcondition.
- Added regression tests for request lifecycle, sequential admission, session completion, observation evidence, unverified outcomes, approval API and Flutter parsing/client contracts.
- No tests, compileall, formatter, analyzer or diff-check were run in this environment. No macOS TCC/E2E acceptance is claimed. Execution gate remains disabled and `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset.

---

## 2026-11-08 — Chat intent / observation binding correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Root cause found in the Chat integration: the model prompt previously instructed `type_text` with only `target_application` and `text`, while Backend admission requires a request-owned fresh UI observation binding (`observation_ref`, app/window/element identity and process identity). Such proposals were correctly denied as `ui_observation_binding_missing_expired_or_ambiguous`.
- The prompt now requires launch-first sequencing for compound launch-and-interact requests and forbids fabricated UI binding data. Backend intent binding now recognizes explicit Persian/English compound launch requests and permits `observe_ui_text` as a read-only prerequisite only for an explicitly named app in a supported direct/compound interaction request; the existing bundle allowlist and rejection of model-selected window IDs remain.
- Flutter now preserves Backend `reason` / `message` in proposal rejection errors instead of showing only the generic status. Regression tests were added for compound intent, observation prerequisite binding and surfaced denial reason.
- This is a targeted integration correction, not a rewrite of ADR-075 batches. It does not implement the complete Chat multi-step feedback loop, prove live macOS behavior, or enable OS execution. `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset. Local focused tests, Flutter tests, formatting, analyzer and macOS E2E validation are pending; no PASS is claimed.

## 2026-11-08 — MyAgent Debug TCC identity and in-app Accessibility request (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Changed the macOS app Bundle ID from `com.example.desktop` to `dev.miladshz.myagent`; aligned all RunnerTests bundle identifiers.
- Made the Runner signing identity configurable through `MYAGENT_MACOS_SIGNING_IDENTITY`; default remains ad-hoc (`-`) to support local Debug without Developer ID. Ad-hoc designated requirements can remain CDHash-specific, so this does not guarantee TCC continuity across rebuilt binaries. A persistent local code-signing identity must be installed and selected separately for stronger continuity.
- Added native Flutter bridge methods for Accessibility status and an explicit user-triggered `AXIsProcessTrustedWithOptions` prompt. Added a Settings screen to request access and refresh status. macOS retains final consent authority.
- Reviewed existing entitlements: App Sandbox remains enabled; Debug/Profile retain JIT, user-selected file read/write, network client/server and Apple Events; Release retains its existing smaller set. No broad filesystem, Screen Recording, or Accessibility entitlement was added. Accessibility authorization is TCC consent, not a code-signing entitlement.
- Added Flutter regression tests for bundle/signing manifest and the native permission service. Tests/analyzer/format/macOS build and live TCC behavior have **not** been run in this environment.
- Next local gate: run focused Flutter tests, `dart format`, `flutter analyze`, then launch `flutter run -d macos`, open Settings → Computer Use Permissions, explicitly request access, complete the macOS system prompt and refresh. Verify which process macOS attributes; the source Backend is external in Debug and may require separate TCC attribution.
- No Backend Action dispatch, approval, policy or execution-gate change. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; `RUN_PROCESS` / `CLOSE_APPLICATION` remain disabled and `READ_SCREEN` retired.

---

## 2026-11-07 — ADR-075 Batch 2F generic local application integration (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Added a generic `LocalApplicationBridgeClient` / `LocalApplicationIntegrationAdapter` for stable app-specific structured APIs. The facade exposes a fixed read-only operation vocabulary and negotiates exact per-application/version capabilities; it does not claim a universal application API.
- Schema-v1 discovery/collection validates exact fields, request/application/operation identity, bridge/application version continuity, completeness and strict JSON serialization. Evidence is capped at 256 KiB and captured through the existing request-owned registry as `LOCAL_APPLICATION_API` / `LOCAL_SOURCE_UNTRUSTED_CONTENT`.
- Registered the exact adapter in AgentContainer; no bridge is configured or auto-loaded by default. Added fake-bridge tests and exact composition coverage. No application mutation, UI scraping, process launch/control, Action/approval/dispatch or execution-gate change.
- Contract: `docs/protocols/COMPUTER_USE_LOCAL_APPLICATION_INTEGRATION_ADAPTER.md`. Developer-reported validation at exact HEAD `ec9c3c7e106c7cdeb6e1f3d3f87aedd0a3c874fa`: focused 49 tests OK; full Backend 2,510 tests OK (11 skipped); compileall successful; diff-check clean. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.

---

## Batch 2E implementation hardening

- Collection now rejects IDE/bridge ID or version drift between capability discovery and evidence acquisition. Constructor validates the injected trusted bridge's callable contract without requiring a concrete vendor SDK.
- Added regressions for bridge identity drift and malformed/unsupported schema versions. Local validation remains pending.

---

## 2026-11-07 — ADR-075 Batch 2E generic IDE integration framework (IMPLEMENTED; LOCAL VALIDATION PASS, DEVELOPER-REPORTED)

- Added a product-independent, versioned IDE Bridge contract and trusted `IDEIntegrationAdapter` facade. Users do not select one IDE; optional vendor/family extensions implement the shared local contract and advertise only their supported IDE/version capabilities.
- Read-only operation allowlist: project state, open files, active editor, diagnostics, Problems, run configurations and test results. Discovery and collection are strict schema-v1; request/project/workspace/application/operation identity is checked; serialized evidence is capped at 256 KiB.
- The exact facade is registered in `AgentContainer` and reuses `TrustedCapabilityRegistry` / `EvidenceEnvelope`. No bridge is bundled or auto-loaded; absent bridge/capability is explicitly unavailable. Bridge output remains untrusted.
- Added fake-bridge unit tests and exact composition coverage. No IDE mutation, process launch, Action/approval/dispatch or execution-gate changes. `RUN_PROCESS` remains denied; `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset.
- Contract: `docs/protocols/COMPUTER_USE_IDE_INTEGRATION_ADAPTER.md`. Focused/full local tests, compileall and diff-check are pending; no PASS is claimed.

---

## 2026-11-05 — ADR-075 Batch 2D ProcessAction legacy override compatibility

- Replaced the new keyword-argument opt-in at the ProcessAction call site with `ProcessManager.run_with_terminal_evidence()`.
- The wrapper scopes evidence capture with a ContextVar and calls `run(executable, arguments, cwd, timeout)` using the original four-argument contract. Existing ProcessManager subclasses overriding `run()` remain compatible; base ProcessManager still performs explicit, request-owned, bounded capture when the wrapper is active.
- Added a regression using a legacy-signature ProcessManager override. No action allowlist, Computer Use RUN_PROCESS policy, process-control API, approval path or execution gate was changed.
- Source commits: `27e145fa1c2996dae85169df043d4fdcfc911619`, `b88edeb7b5eb45d2b01a8b70d1d24fcb954ccdea`, `94ec4d9c22081392c86cdcf5897f8a642042b252`. Full focused/full-suite revalidation is pending.

---

## 2026-11-05 — ADR-075 Batch 2D Process / Terminal Evidence Adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a trusted READ_ONLY ProcessEvidenceAdapter for request-scoped metadata of ProcessManager-owned child processes and bounded stdout/stderr excerpts only from existing allowlisted ProcessAction runs that explicitly opt in.
- Source commits: `37dedd3a539ddde3b8738d43ddb64c125c83ee28` (adapter/composition) and `375eccf8faaf11389ce8963a75c0a4be5e0bfda2` (explicit ProcessAction opt-in and output-retention scope). Latest implementation HEAD: `375eccf8faaf11389ce8963a75c0a4be5e0bfda2`.
- ProcessManager evidence retention is in-memory only, capped at 512 UTF-8 bytes per stream, four terminal records per request, 128 globally and a 120-second TTL; request-terminal cleanup clears retained results.
- Terminal output from internal OS helpers/default ProcessManager calls is not retained. No process execution/control method was added to the evidence adapter. No system-wide process enumeration, argv/cwd/environment capture or terminal input is exposed.
- Added explicit ProcessAction-only terminal capture opt-in and physical TTL purge through the existing Computer Use cleanup hook. Internal OS helper output and default ProcessManager calls are not retained.
- Source commits: `37dedd3a539ddde3b8738d43ddb64c125c83ee28` (adapter/composition), `375eccf8faaf11389ce8963a75c0a4be5e0bfda2` (ProcessAction-only capture opt-in), and `36d7e10a299601862a10d46f2d29542ab9456856` (physical TTL purge integration). Latest implementation HEAD: `36d7e10a299601862a10d46f2d29542ab9456856`.
- Computer Use RUN_PROCESS remains absent from the effective policy allowlist; execution gates remain disabled.
- Local focused/full validation, compileall and diff-check are pending developer execution. No PASS is claimed.

---

## 2026-11-05 — ADR-075 Batch 2C workspace evidence adapter local validation

- Developer-reported local validation at checkout `9ac5afae35b9c414b6ac35128b242af329f3dbde`: focused suite **48/48 OK**; full Backend suite **2,476 tests OK, 11 skipped**; `compileall` succeeded and `git diff --check` was clean.
- This supersedes the earlier Batch 2C validation-pending entries for the same source state. Evidence is developer-supplied terminal output; no independent execution is claimed.
- Batch 2C Backend implementation/regression validation is complete. Live macOS/TCC and ADR-073 end-to-end acceptance remain separate/open; Computer Use execution gates remain disabled. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 Batch 2C workspace listing metadata boundary

- Root-level `.myagent` Agent-owned identity metadata is now excluded from read-only workspace directory evidence.
- Added an explicit regression assertion. Developer-reported focused run before this correction had 48 tests with one failure; revalidation is pending.
- Commits: `cea1caa22d38db9b81f95841cf5c9eec3860074d`, `971da9018ee53afe9b905e2fb2a7cbad25f900f2`.

---

## 2026-11-05 — ADR-075 Batch 2C macOS workspace-root alias correction

- Developer-reported focused tests exposed four errors because standard macOS `/var` ancestor aliasing was incorrectly treated as a symlinked workspace root.
- The adapter now canonicalizes trusted ancestor aliases before descriptor pinning, while still rejecting a workspace root that is itself a symlink. Added a regression for the latter.
- Commits: `0614aa2dac7886e115e9f6b22022718a42c59779`, `1df0075791229a411b9b77b34b6f7c5ac9f57ebe`. Local revalidation is pending; no PASS is claimed.

---

## 2026-11-05 — ADR-075 Batch 2C workspace evidence adapter (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Added trusted, read-only `WorkspaceEvidenceAdapter` for explicit project/workspace-scoped bounded UTF-8 file evidence and non-recursive directory listing. Reuses `TrustedCapabilityRegistry` and `EvidenceEnvelope`; registered in `AgentContainer` beside macOS Accessibility.
- Added descriptor-relative no-follow traversal, strict UTF-8, symlink/special-file rejection, and file/directory output limits. No mutation, Action dispatch, approval or execution-gate changes.
- Focused regression tests added; local execution/compile/full-suite validation remains pending. See `docs/protocols/COMPUTER_USE_WORKSPACE_EVIDENCE_ADAPTER.md`.

---

## 2026-11-05 — ADR-075 Batch 2B local Backend validation PASS (DEVELOPER-REPORTED)

- Developer-reported validation at exact implementation checkout `62a0473a11f8a6d6d9fa663a87bb207afcc0d639`: focused capability/evidence/macOS adapter/AgentContainer suites **83/83 OK**; full Backend discovery **2,464 tests OK, 11 skipped, 0 failures/errors**; compileall succeeded and `git diff --check` was clean.
- Evidence is user-provided terminal output, not independently re-executed in this update. Runtime artifacts under `backend/data/` were preserved; execution gate was reported `unset`.
- This is local Backend validation only. Live macOS/TCC, packaged-app identity and ADR-073 E2E acceptance remain open; no execution gate is enabled. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-05 — ADR-075 Batch 2B trusted capability registration and evidence integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a Backend-owned registry for exact trusted adapter instances and immutable capability declarations. Duplicate/changed declarations and unknown operation/target pairs fail closed.
- Added request-scoped, bounded evidence-byte storage with opaque references, read-only source binding, SHA-256 computation and read-time digest verification, TTL expiry and request cleanup.
- Registered the macOS Accessibility adapter's read-only text-observation capability and attached schema-v1 evidence provenance to successful observations. Existing UI observation snapshots remain a distinct actionable-target registry.
- Provider/model claims cannot establish trusted adapter identity. Evidence content remains untrusted. No new dispatch path, Action policy, approval store/digest or execution gate was introduced.
- Focused/full Backend validation has not been run in this implementation session; no PASS is claimed. See docs/history/VALIDATION_LOG.md and docs/protocols/COMPUTER_USE_CAPABILITY_REGISTRATION.md.

---

## 2026-11-05 — ADR-075 Batch 2A local validation completed

- Developer-reported full Backend suite: **2,457 tests, OK, 11 skipped, 0 failures/errors** (14.933s) using `python -m unittest discover -s tests -v` from `backend/`.
- Combined with the previously reported 126/126 Batch 2A focused tests, compileall and diff-check, plus the post-fixture-fix 59/59 focused macOS suite, this completes Batch 2A source/regression validation. The two earlier CLICK fixture failures are resolved in the reported full run.
- PRESS_KEY high-impact keys Return/Enter/Delete/Backspace remain fail-closed pending distinct second confirmation; IMPORT_PAYLOAD dispatch remains outcome-unverified. ADR-075 overall and macOS/TCC/ADR-073 acceptance remain open. No execution gate enabled.
- The supplied full-suite summary did not include the local HEAD SHA or skipped-test reasons; neither is inferred.
- Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-05 — ADR-075 Batch 2A PRESS_KEY ambiguous-target hardening

- PRESS_KEY intent binding now fails closed when the target phrase contains multiple application candidates joined by English/Persian conjunctions, ampersands, commas or list separators. Added focused resolver regressions and synchronized the action-intent contract.
- Source commits: `1560e1c2069674275f4b41e774692958ccd0f3a0`, `318313dc75c15a8a4cb4c58c1acfa8c73124de04`, `fbe57f3c2a1d21e46a63b7bc21eccaf363a21dc6`, `e4fa915eda37232741b966a9e8e6f9093f803e0d` (regex escaping correction).
- Local revalidation is pending; no test PASS is claimed. See `docs/history/VALIDATION_LOG.md`. Computer Use execution gates remain disabled.

## 2026-11-05 — ADR-075 Batch 2A (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added latest-User-turn semantic binding for PRESS_KEY (one existing allowlisted key + exact target app) and IMPORT_PAYLOAD (explicit import intent + exact target app).
- IMPORT_PAYLOAD admission verifies request ownership, AGENT_TO_COMPUTER direction, exact destination/MIME/SHA-256 and actual bytes through the existing integrity-checking payload store. Trusted source identity is added to canonical approved parameters and rechecked by the macOS transfer boundary.
- Reuses the existing approval store/digest and canonical ActionExecutor path. No new router, approval store, payload store or execution path; no action allowlist or execution-gate change.
- Added focused unit/API/transfer/integration regressions and the contract at docs/protocols/COMPUTER_USE_ACTION_INTENT_BINDING.md.
- **LOCAL VALIDATION NOT RUN.** Developer must run the commands in the contract from backend/, report exact outputs and then run the full Backend suite. ADR-075 remains PARTIAL / IN PROGRESS. Return/Enter/Delete/Backspace are denied before persistence until a distinct second-confirmation UI is implemented. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.

---

## 2026-11-05 — ADR-075 Batch 1C CLOSED: UI Observation Binding and Dispatch-time Freshness (FOCUSED VALIDATION + LIVE TEXTEDIT OBSERVATION PASS)

- Extended macOS Accessibility observation metadata with PID/process-instance identity and explicit AXIdentifier uniqueness. Missing/duplicate identifiers remain displayable but non-actionable.
- Added frozen `ObservationTargetBinding` and registry resolution requiring exact request, app, focused window, process instance and unique stable element identity.
- Follow-up regression fixes on `main`: check exact proposal keys before target values, unify malformed Unicode-helper receipt failure wording without relaxing fail-closed behavior, and align the bounded TYPE_TEXT test fixture with the current observation/process binding contract. Developer-reported local validation: **150 tests ran, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped**; compileall, scoped/current diff checks and Swift type-check completed successfully. The separately enabled live TextEdit Accessibility observation smoke subsequently passed 14/14 tests; it confirms read-only text observation, not UI action dispatch or full ADR-073/TCC acceptance.
- CLICK/TYPE_TEXT proposal admission now requires observation/target binding fields and persists canonical parameters—including the binding—through the existing approval digest. CLICK uses the rounded integer center of the observed enabled element; TYPE_TEXT requires a focused editable AX element.
- Added pre-ActionExecutor live target revalidation and a second trusted adapter-boundary check. CLICK rechecks current center/bounds and the AppleScript verifies the approved PID before clicking. The Unicode helper verifies PID, process-instance discriminator and exact focused AXIdentifier before posting text. Stale/ambiguous targets fail closed.
- Added/updated focused Backend regressions. The six-module Python suite passed 150 tests; compileall, diff checks and Swift type-check passed. The separate live TextEdit Accessibility observer smoke passed 14/14 tests. Evidence and limitations are recorded in `docs/history/VALIDATION_LOG.md`. No execution gate was enabled.
- Contract: `docs/protocols/COMPUTER_USE_UI_OBSERVATION_BINDING.md`.

---

## 2026-11-05 — ADR-075 Batch 1B: shared Evidence Envelope / provenance contract

- Added immutable schema-v1 `EvidenceEnvelope` for request, source, target, locator, timestamp, content reference/digest, text MIME, completeness and trust provenance.
- Added explicit local source categories and trust classes that keep all referenced content untrusted. The DTO validates metadata only; it does not resolve or verify content or authorize Actions.
- Kept payload-transfer `ComputerUseDataEnvelope` and request-scoped `ObservationSnapshotRegistry` separate and unchanged. No runtime integration, approval binding, revalidation, routing or dispatch was added.
- Added focused contract tests and package exports. Developer-reported local validation from `backend/`: **93/93 focused tests passed** across the Evidence, Capability, Snapshot Registry, Text Contract and macOS Adapter suites; `python -m compileall agent api tests` and `git diff --check` completed cleanly. Evidence and limitations are recorded in `docs/history/VALIDATION_LOG.md`.
- This is focused Python contract/regression validation only; no live macOS operation, TCC acceptance, Swift type-check, App Build or ADR-073 end-to-end acceptance is claimed. All Computer Use execution gates remain disabled.

---

## 2026-11-05 — ADR-075 Batch 1A: shared capability and result contracts (FOCUSED LOCAL VALIDATION PASS)

- Added declarative `CapabilityDescriptor` and structural `ComputerUseCapabilityAdapter` Protocol for trusted local adapters. The protocol exposes capability metadata only and does not add an execution/dispatch entrypoint.
- Added a normalized result taxonomy distinguishing verified/unverified success, unsupported/unavailable, policy/request rejection, cancellation, timeout, failure and unknown outcome. Only independently verified success reports `succeeded=true`.
- Added focused contract tests and package exports. Existing ActionProtocol → ActionValidator → ActionExecutor and approval boundaries are unchanged.
- Developer-reported local validation from `backend/`: **64/64 focused tests passed**, `python -m compileall agent api tests` completed cleanly, and `git diff --check` was clean. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.
- This is focused Python validation only; no live macOS operation, App Build, Debug TCC acceptance or ADR-073 end-to-end acceptance is claimed. No execution gate or action allowlist changed.

---

## 2026-11-05 — ADR-075 slice B: focus and text-observation intent admission

- Added explicit latest-User-turn semantic guards for `FOCUS_APPLICATION` and `OBSERVE_UI_TEXT` at the authenticated Backend proposal boundary.
- Focus requires an exact application match and a focus-specific verb. Observation requires an explicit read/inspect/observe request and a recognized bundle ID; model-supplied window selectors fail closed.
- Added resolver and proposal API regression tests. Local validation is pending; no runtime execution gate or action allowlist was changed.

## 2026-11-05 — ADR-075 action-specific Computer Use intent validation design

- Audited the current effective Computer Use action allowlist, macOS adapter validation/dispatch paths, request admission, approval persistence and execution outcome reporting.
- Identified that ADR-074 semantic binding currently covers only LAUNCH_APPLICATION. Other admitted Actions have structural checks but lack complete binding to the latest registered User intent and/or fresh target evidence.
- Proposed ADR-075 with per-action requirements for FOCUS_APPLICATION, OBSERVE_UI_TEXT, CLICK, TYPE_TEXT, PRESS_KEY and IMPORT_PAYLOAD; CLOSE_APPLICATION and RUN_PROCESS remain policy-disabled, and READ_SCREEN remains retired.
- Defined immutable Backend-generated intent evidence, approval digest binding, pre-dispatch revalidation, independent postcondition verification and a focused regression matrix.
- Documentation/design only. No runtime code, effective allowlist, execution gate or macOS state was changed. Local validation is not applicable to this documentation-only change; implementation and local tests remain pending.

## 2026-11-06 — ADR-074 focused launch-intent validation revalidated

- Developer-reported local validation at source tip `1b378b4bc1eb75af7754a984f0e0e784aa4152fd`: **29/29 focused Backend tests passed** across the application-intent resolver and approval API suites.
- Developer-reported `python -m compileall agent api tests` completed without errors.
- Evidence and provenance are recorded in `docs/history/ADR-074_FOCUSED_VALIDATION_2026-11-06.md`. This is focused regression validation only; full Backend, live macOS/TCC and ADR-073 end-to-end acceptance remain open. Computer Use execution gates remain disabled.

---

## 2026-11-05 — ADR-073 focused-window observation hardening

- macOS `OBSERVE_UI_TEXT` now reads only the unique focused window of the frontmost target app, rejects ambiguous/mismatched window identities and rechecks focus after traversal.
- Python validates the returned focused-window identity; regression coverage added for missing identity and requested-window mismatch.
- Local validation pending. No real UI observation or OS action performed; Computer Use gates remain disabled.

## 2026-11-05 — ADR-073 macOS focused validation revalidated

- Revalidated the focused macOS Backend suites at source tip `15b379e6412d9b04178a12d61993a9ca6ac7cad5`: **50 tests passed, 3 opt-in real-smoke tests skipped**.
- `python -m compileall agent tests` completed cleanly; Swift helper type-check emitted the explicit `SWIFT_TYPECHECK_PASS` marker.
- Real TextEdit insertion/read-back, Debug TCC identity and full ADR-073 end-to-end acceptance remain open. Execution gates remain disabled.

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

## 2026-11-05 — ADR-073 macOS Automation entitlement alignment

- Aligned Debug/Profile and Release with the sandboxed `com.apple.security.automation.apple-events=true` entitlement and removed the Debug-only temporary Apple Events exception.
- Added manifest regression coverage for both build configurations and documented unresolved TCC identity acceptance: placeholder bundle ID and ad-hoc signing are not accepted production identity evidence.
- Local Flutter/macOS build, signed-entitlement inspection, Accessibility/Automation TCC and live OS execution remain pending. Execution gate stays off.

## 2026-11-04 — Task admission diagnostics and macOS execution gate audit

- Task API validation failures now include stable error codes; Desktop TaskService logs the code alongside the generic status without logging prompt text. Added a regression assertion for the Computer Use single-provider admission rule.
- Source commits: `696acb705379d9f57107064cb3ef6e74a77b3220`, `23931f10a1899221e27df3e932a421a826550613`, `efc6d3ac00d6cfdce9c8e0184b461a9358240514`.
- Audit finding: Local Ollama Computer Use already registers its request identity in RequestStateManager. The actual OS execution use case remains disabled; Accessibility/TCC and packaged Release entitlement acceptance remain unverified.

## 2026-11-04 — ADR-073 text-only Flutter regression revalidated

- Replaced the obsolete oversized image-observation widget test with a bounded text-only regression and suppressed legacy encoded image fields from proposal details.
- Developer-reported local validation after pulling source tip `4fd25fcf17e7733dec93362e270e71b942d8d6e7`: focused `conversation_timeline_test.dart` **9/9 PASS** and full Flutter suite **455/455 PASS**.
- Backend full suite also reported **2,355 tests OK, 11 skipped**; compileall and `git diff --check` completed cleanly.
- Earlier Flutter failure and stream-channel shutdown output are superseded by the successful focused and full rerun. Runtime `TASK ... invalid_request` messages remain untriaged and are not classified as test failures.
- Packaged macOS/TCC and live Local Ollama end-to-end acceptance remain open; execution gates remain disabled.

## 2026-11-04 — ADR-073 Flutter text-only regression follow-up

- Chat execution details now suppress legacy `image_base64` and its associated `mime_type` instead of displaying encoded image data as text.
- Replaced the obsolete >12 MiB image-decoding widget test with a text-only regression covering visible observation text and suppression of legacy image payload fields.
- Commits: `73b615caa8fce80e71cce3ca95b05bbeacba8949`, `33bfbf075ebb5791549003f9f47459d712019edd`.
- Developer-reported Backend suite: 2,355 tests, 11 skipped, OK; compileall and diff check clean. Flutter revalidation after the latest UI/test changes is pending.

## 2026-11-04 — ADR-073 text-only Computer Use UI/cancellation alignment

- Removed legacy PNG/Base64 rendering from the Chat Computer Use proposal card; result details are text-only.
- Updated managed cancellation support from `READ_SCREEN` to `OBSERVE_UI_TEXT`; added a regression for rejecting cancellation of legacy `read_screen`.
- Updated the payload-import cancellation fixture to use `text/plain`.
- Source commits: `54cc1b0225ba2fe1f3f5ffea04d6da6a68dbdff8`, `69789bdca7fd8c6a4125fd754c013bf58d645353`, `9ae9bcc4c8965fd1c0a20be5f61afba635d50145`, `12f956c342681feca1defab5a0d733a314e2a0dd`.
- Local validation pending; execution feature gates remain disabled.

## 2026-11-04 — ADR-073 Backend regression tests aligned with text-only boundary

- Updated the stale ActionExecutor fixture to use `OBSERVE_UI_TEXT` and textual result data.
- Updated the macOS capability matrix to reject legacy `READ_SCREEN` and expect `OBSERVE_UI_TEXT`.
- Replaced tests importing Batch 5-retired screenshot modules with regression checks that those modules remain absent.
- First developer-reported full Backend run: 2,354 tests, 1 failure, 3 errors, 11 skipped. Test-only corrections are committed; full rerun remains pending. No runtime implementation or feature gates changed.

## 2026-11-04 — ADR-073 Backend regression tests aligned with text-only boundary

- Updated the stale ActionExecutor fixture to use `OBSERVE_UI_TEXT` and textual result data.
- Updated the macOS capability matrix to reject legacy `READ_SCREEN` and expect `OBSERVE_UI_TEXT`.
- Replaced tests importing Batch 5-retired screenshot modules with explicit regression checks that those modules remain absent.
- First developer-reported full Backend run: 2,354 tests, 1 failure, 3 errors, 11 skipped. Test-only corrections are committed; full rerun remains pending. No runtime implementation or feature gates changed.

## 2026-11-04 — ADR-073 Batch 6 full Flutter regression suite

- Developer-reported `flutter test` completed with **456 tests passed, 0 failures**.
- `flutter analyze` reports 16 info-level lints and no warnings/errors; analyzer is not clean.
- Dart format check still reports `lib/main.dart` would change; the check-only command did not modify the file. Formatting and remaining Backend/macOS/Local Ollama acceptance gates remain open.
- Evidence: `docs/history/VALIDATION_LOG.md`. Batch 6 remains partial/not accepted; Computer Use feature gates remain disabled.

## 2026-11-04 — ADR-073 Batch 6 disclosure destination clarity correction

- Text-file sharing review now shows Provider and exact Local Ollama model as separate destination fields; unknown model identity is explicit.
- UI-only transparency fix; no ingress, approval, release or execution semantics changed. Local validation pending; Computer Use gates remain disabled.

## 2026-11-04 — ADR-073 Batch 6 ingress bound hardening

- Aligned Desktop selection, Flutter upload validation, Backend ingress and Local Ollama release preflight to one 64 KiB text-file limit.
- Oversized disclosures now fail before their one-time release is claimed; added Backend boundary and no-consumption regressions.
- Source committed on `main`; local validation pending. Feature gates remain disabled.

## 2026-11-04 — Batch 6 focused Flutter validation after picker correction

- Developer-reported local formatting completed for `desktop/lib/main.dart`.
- `flutter analyze`: 25 info-level lints, zero warnings and zero errors; analyzer is not clean.
- Focused Flutter suites passed: native inference service **30/30**, Computer Use ingress service **5/5**.
- The file-picker API errors are resolved. Full suites, macOS build/TCC and live Ollama end-to-end acceptance remain outstanding; Batch 6 is not accepted.
- Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-04 — Batch 6 file_picker v12 single-file API correction

- Replaced deprecated multi-file selection flags and result-wrapper assumptions with `FilePicker.pickFile()` and lazy `PlatformFile.readAsBytes()`.
- Enforces the 64-KiB limit using `PlatformFile.length()` before loading bytes, then checks the loaded byte count.
- Source commit: `7b413bf4cb48d1845b1d1d5b59506bc8f1764800`. Local analyzer/test rerun pending.

## 2026-11-04 — Batch 6 Flutter analyzer follow-up

- Fixed the file picker call to use the API exposed by the pinned `file_picker` package instead of `FilePicker.platform`.
- Added an unmounted-state guard before opening the disclosure review dialog; if the widget is disposed after disclosure creation, the disclosure is explicitly rejected and the request is cancelled.
- Developer-reported targeted Backend tests: 40/40 PASS; focused Flutter tests: 30/30 and 5/5 PASS. Initial analyzer found the API error plus info-level lints; rerun after the fix is pending.
- Source commit: 62c09635e1ab55a0bb2e61c4be5ea474afc2aec9.

## 2026-11-04 — ADR-073 Batch 6 text-only Chat file sharing source update (LOCAL VALIDATION PENDING)

- Added a Composer text-file picker for explicit Local Ollama Computer Use sharing; allowlist: TXT, Markdown, JSON and CSV; selected bytes are capped at 64 KiB in Desktop and validated as UTF-8 without NUL.
- Connected upload to request-bound text ingress and durable disclosure creation. The review dialog presents source/destination/integrity metadata and requires explicit approval or rejection.
- Local Ollama generation now accepts only an approved disclosure ID and digest; Backend one-time release validates request/conversation/provider/model identity and sends the text as untrusted reference content. No image/media transport was restored.
- Added Backend and Flutter service regression tests for disclosure release and exact request binding. Tests, formatting, analyzer, full suites and macOS E2E remain NOT RUN; see `docs/history/VALIDATION_LOG.md`.
- Source commits: `f3cc824bc2ba36ef4c38f81f165cbac3cc1bb0ec`, `c9def891872d0801287ed2fab3d4314a6d7275f5`, `fdbb1f5e2c8fb7297fa7da50d5c0986023eb0a2e`, `a1813509851dcebae5a7f18b60692fae886ec789`, `79fb5b30080723c240addbb9bd127c90ea32adb9`, `100cad522dd52711e521c8d6ae8400b0d4b8ba9e`, `8a845c9c7392097f1d0b22e23c7d5c16c542cedc`, `51630ae807bc217b628f2a55336f115cd4983692`.
- Feature gates remain disabled.

## 2026-11-04 — ADR-073 Batch 5 screenshot/capture ingress retired; targeted Backend validation PASS

- Retired legacy screenshot/window capture API routes and the capture-service composition; removed obsolete screen observer modules and stale exports.
- Removed `READ_SCREEN` from the macOS adapter support set and policy allowlist; the enum remains only for compatibility and is rejected fail-closed.
- Desktop Computer Use ingress now exposes bounded UTF-8 text-file upload/session registration rather than screenshot/window/file-media capture. The text-upload service is not yet connected to a main-chat picker.
- Follow-up fixes removed stale container imports/exports and obsolete capture-service assertions from the composition tests.
- Developer-reported local results against `cad6f5d5d646b3a9f161a6ce6384a70196ad3775`: **100 focused Backend tests passed, 2 skipped, 0 failures/errors**; `compileall agent api tests` and `git diff --check` clean. See `docs/history/VALIDATION_LOG.md`.
- This is targeted Backend validation, not full ADR-073 or product acceptance. Computer Use flags remain disabled.

## 2026-11-04 — ADR-073 Batch 4 Accessibility text observation validated locally

- Added the macOS Accessibility text observer and the `OBSERVE_UI_TEXT` action, wired policy/workflow composition, and added bounded-result, secure-field exclusion and execution-boundary regressions.
- Follow-up fix makes legacy image-valued `READ_SCREEN` fail closed without calling the screenshot observer. The text-only request/result validation remains strict.
- Source tip validated by developer: `8412ed6123179f089fc40056df8748861482e6e2`.
- Developer-reported focused results: 20 + 5 (1 skipped opt-in) + 41 + 9 + 12 tests passed; compileall and diff-check clean. The opt-in TextEdit real Accessibility smoke test was separately reported 6/6 PASS.
- This is targeted Backend validation only, not full ADR-073 or product acceptance. Computer Use flags remain disabled. Full evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-04 — ADR-073 Batch 3 provider payload test assertion corrected

- Fixed `test_provider_read_is_bound_to_exact_request_provider_and_model`: expected bytes now match the textual payload staged by the test, consistent with ADR-073.
- Commit: `48f0f67097d213a9159d043f0e2c895a58f7ed67`.
- Full local rerun after this fix is pending; see `docs/history/VALIDATION_LOG.md`. This is not a Batch 3 acceptance claim.

## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added one canonical Computer Use MIME allowlist: `text/plain`, `text/markdown`, `application/json`, and `text/csv`.
- Enforced it in immutable data envelopes, payload staging, durable disclosure creation, macOS import strategy and proposal validation. Payload bytes must be UTF-8; NUL is rejected; `application/json` must parse as strict JSON.
- Disabled legacy screenshot capture before invoking the screen observer. Reworked authenticated file ingress to stage bounded UTF-8 text files only; image/media uploads are rejected before body streaming.
- Added/updated regressions for allowed text types, media/binary rejection, invalid UTF-8/JSON, screenshot fail-closed behavior, text file ingress and text-only macOS transfer.
- **NOT VALIDATED LOCALLY:** focused Backend tests, compileall, formatter and `git diff --check` have not yet been run. No PASS is claimed. Keep Computer Use feature gates disabled.



## 2026-11-04 — ADR-073 Batch 6 full Backend regression validation

- Developer-reported full Backend suite: **2,354 passed, 11 skipped, 0 failures/errors**.
- `python -m compileall agent api tests` and `git diff --check` completed without reported errors.
- This closes the full Backend regression rerun for the Batch 6 test alignment; it does not establish packaged macOS/TCC or live Local Ollama end-to-end acceptance. Flutter formatting follow-up remains separate. Feature gates remain disabled. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-04 — Desktop Dart formatting follow-up

- Applied the formatter-only line wrapping in `desktop/lib/main.dart` to canonical `main` (commit `c7b676fcf4250c63238bc6347d37f03eb70114db`). No runtime behavior changed.
- Local validation reported `dart format lib/main.dart` with **0 changed**; the remaining local diff was the same formatting adjustment now present upstream.
- Preserved all generated and modified `backend/data/` files; no runtime/test data was removed or staged.

### Fixed
- Corrected a literal escaped-newline token in the ADR-075 application-intent test module that prevented Python from importing the test file. No runtime behavior or Computer Use execution gate changed; local validation remains pending.


## 2026-11-05 — ADR-075 FOCUS_APPLICATION / OBSERVE_UI_TEXT validation PASS

- Developer-reported local Backend validation: **82/82 targeted tests PASS** across application-intent, approval API and macOS adapter suites; `compileall agent api tests` and `git diff --check` completed without reported errors.
- Validation was performed with `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset. No Computer Use execution gate was enabled.
- This validates only the implemented focus/observation intent-guard slice. ADR-075 remains in progress; remaining action bindings, immutable approval binding and dispatch-time revalidation are not covered. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-05 — ADR-075 request-scoped observation snapshot registry

- Added a bounded, thread-safe in-memory registry for validated Accessibility observations with opaque request-owned references, exact application/window scoping, TTL expiry, capacity eviction, revocation and request cleanup.
- Snapshot retention is minimized to element metadata; full observed text is not retained. Added focused unit coverage. Local validation and integration with OBSERVE_UI_TEXT/proposal admission remain pending.
- Source commits: `9663727d1c353887977e3c658122ad66313d9bb8`, `e74ded5e87fed939e3c7246e5154f6171ea93840`, `37f4d83eb4cdf8fd6a138906c93d51555a3ff465`, `19cc3301df0cec8f5039f1ec7e8e0c96829d9612`.


## 2026-11-05 — ADR-075 OBSERVE_UI_TEXT snapshot integration and AX metadata

- Connected successful macOS Accessibility observations to the shared request-scoped Snapshot Registry. The result includes an opaque request-owned `observation_ref`.
- Added optional AX bounds and explicit editability metadata to observation elements. Geometry is emitted only when Accessibility returns valid AXPosition/AXSize; missing values are not guessed. Secure fields remain redacted.
- Added regression coverage for the enriched contract and registry handoff. Local Python/Swift validation remains pending; Computer Use execution gates are unchanged.
- Documented source-specific evidence adapters for workspace/filesystem, terminal/process, IDE and browser collection. `OBSERVE_UI_TEXT` remains a UI Accessibility source, not a universal data API.


## 2026-11-05 — ADR-075 local system-control and evidence architecture boundary

- Expanded ADR-075 from action-specific semantic binding into the target local Computer Use capability architecture for macOS and installed applications.
- Defined specialized local adapters for macOS Accessibility/UI, workspace/filesystem, process/terminal, IDE-specific state and stable local application APIs, all behind shared intent, policy, approval, lifecycle, evidence provenance and outcome verification.
- Explicitly excluded browser control, website interaction, DOM/accessibility extraction and web research. These remain owned by the separate Web Search subsystem; no Browser adapter is in ADR-075.
- Updated System Architecture, Backend bidirectional contract, Chat integration contract and project context. This is documentation/design only; no runtime code, action allowlist, execution gate or local validation status changed.


## 2026-11-05 — ADR-075 real macOS Accessibility / TextEdit smoke PASS

- Developer-reported local smoke from `backend/`: **14/14 tests PASS**, including the opt-in live TextEdit Accessibility observation (not skipped); 0 failures/errors, 2.084s.
- The smoke confirmed a live text-only Accessibility result with at least one element and no image/screenshot payload. It did not dispatch UI actions or establish Computer Use/ADR-073 end-to-end acceptance.
- Detailed command, evidence and scope limits: `docs/history/VALIDATION_LOG.md`. Execution gates remain disabled; preserve all local `backend/data/` artifacts.


## 2026-11-05 — ADR-075 stale macOS CLICK regression fixtures aligned

- Full Backend validation reported 2 failures among 2,457 tests. Source review traced both to old CLICK test fixtures that omitted the now-required approved Accessibility observation/process binding and request context; the adapter correctly failed closed before helper dispatch.
- Updated the two test fixtures to supply bound target metadata, request identity and a mocked successful dispatch-time freshness check. Production behavior and security boundaries are unchanged.
- Commits: `6b422f37a842a865a9d7e570078b702e2e718e9b`, `55c2ed2ba46518426a0183eba7a3adbf29bb5a94`. Local revalidation pending; no PASS claimed.


## 2026-11-05 — ADR-075 macOS CLICK fixture follow-up targeted validation PASS

- Developer-reported: both previously failing CLICK tests passed independently; the focused macOS adapter/verification/input suites passed **59/59** with no failures/errors.
- The test fixtures now satisfy the required request-owned Accessibility observation/process binding while retaining assertions for helper completion (not visual verification) and non-shell osascript execution.
- Full Backend discovery remains to be rerun. No execution gate was enabled. See `docs/history/VALIDATION_LOG.md`.

- Fixed Batch 2D ProcessManager TTL cleanup runtime error by importing `time` for monotonic expiry checks; local revalidation pending.


## 2026-11-07 — ADR-075 Batch 2G Action Outcome Verification (BACKEND IMPLEMENTATION AND LOCAL VALIDATION COMPLETE; DEVELOPER-REPORTED)

- Added typed action-outcome verification requests and immutable trusted attestations, including exact request/execution/action/target/approved-parameter/postcondition binding.
- Added fail-closed evidence validation through the existing TrustedCapabilityRegistry: READ_ONLY registered source, request ownership, complete provenance, SHA-256 read-back verification and bounded freshness.
- Integrated verification after canonical ActionExecutor dispatch. Dispatch success without a verifier is now UNVERIFIED rather than SUCCEEDED; confirmed postcondition miss is FAILED. No retry is introduced.
- Added focused verification tests and execution-use-case regression coverage. Developer-reported local validation: focused 72 tests OK; full Backend 2,525 tests OK (11 skipped); compileall successful; after pulling `main` through `44ecb5dc1ec8a68d70542a8d266dd388d53dcfaf`, the scoped diff-check completed with no output. Exact source SHA for tests/compile was not supplied. Backend Batch 2G validation is complete; live macOS/TCC and ADR-073 E2E remain open.
- Reused the macOS adapter's existing System Events post-action check as a narrowly bound local receipt for LAUNCH_APPLICATION and FOCUS_APPLICATION only; helper completion for CLICK/TYPE_TEXT/PRESS_KEY and payload-open dispatch remain unverified.
- Contract: docs/protocols/COMPUTER_USE_ACTION_OUTCOME_VERIFICATION.md. Execution gate remains unset.

## 2026-11-07 — ADR-075 Batch 2H initial TCC preflight implementation

- Added a read-only-by-default macOS Accessibility trust probe and strict Python CLI wrapper, with explicit opt-in for the OS permission prompt.
- Added regression tests for the preflight contract and documented its limitations: helper-process trust only, parent process metadata is not responsible-code proof, Apple Events remains unprobed.
- Local repository validation, Swift type-check, live Debug TCC and ADR-073 E2E remain pending. This is a partial implementation slice, not Batch 2H acceptance. Execution gate remains unset.

## 2026-11-07 — ADR-075 Batch 2H Swift TCC preflight compile fix and local invocation PASS (DEVELOPER-REPORTED)

- Fixed the Swift helper's AppKit import and unavailable process-path C macro in 9f0fb750dbb35922e1db66d66d91116a5f13549e.
- Developer-reported swiftc -typecheck, direct Swift helper invocation, and Python wrapper invocation all completed successfully after pulling 80f283fda75940afe8fc1c71d78dccf0f4a8e062.
- Current helper trust result is accessibility_trusted=false; no prompt was requested. Automation remains deliberately not_checked. Live TCC and ADR-073 E2E acceptance remain open; execution gate stays unset.

## 2026-11-07 — ADR-075 Batch 2H Accessibility helper trust observed (DEVELOPER-REPORTED)

- After an explicit opt-in prompt request, the helper reported `accessibility_trusted=true`; a subsequent default no-prompt check remained true.
- The result is scoped to the Swift helper process. Parent metadata identifies Python.app and has no parent bundle identifier; this does not prove MyAgent Debug responsible-process attribution or packaged-app TCC acceptance.
- Automation remains `not_checked`; real app-control and ADR-073 E2E acceptance remain open. Execution gate remains unset.

## 2026-11-08 — ADR-075 Batch 2H user-triggered macOS Automation probe (SOURCE UPDATED; VALIDATION PENDING)

- Added a narrow native bridge operation that sends one fixed, read-only Apple Event from MyAgent to System Events to read the application's name. It is invoked only by an explicit Settings button; no automatic prompt, arbitrary AppleScript, shell subprocess, target-app action or mutation is exposed.
- Added typed Flutter service handling, visible status mapping, in-flight protection and focused tests for authorized/denied/malformed native responses.
- The result distinguishes successful System Events response, macOS denial (-1743), unavailable target (-600/-10814), and generic failure. A successful probe is limited to this one System Events read and current app identity.
- Local Flutter tests/analyzer, native macOS build, live TCC prompt/Automation attribution and ADR-073 E2E are pending developer validation. Keep MYAGENT_COMPUTER_USE_EXECUTION_ENABLED unset.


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

## 2026-11-09 — Full Backend regression validation after approval lifecycle corrections

- Developer-reported local full Backend discovery now passes: **2,557 tests in 13.522s, 11 skipped, zero failures/errors**.
- The run follows the approval-store public projection correction and payload fixture lifecycle alignment; the earlier 2,548-test run with two failures is superseded for the corrected checkout.
- The focused 143-test integrated Computer Use suite, 48-test macOS adapter suite, `python -m compileall -q .`, and `git diff --check` were also reported successful.
- The exact source SHA for the full-suite run was not present in the terminal output and is intentionally not inferred.
- This is Backend regression evidence only. macOS TCC, live approved UI action, and ADR-073 E2E acceptance remain open. Execution gates remain disabled; `RUN_PROCESS` remains disabled.



## 2026-11-09 — Approval API execution capability projection alignment

- Clarified the execute endpoint docstring: execution attempts are governed by the composed platform capability gate.
- Updated three approval API regression tests to expect macOS default-on `execution_enabled=true` while preserving the distinction between platform capability and per-request cancellation/approval/execution result.
- No production approval, cancellation, intent-binding, Action validation or execution-admission guard was removed.
- Commits: `51c1c14126ed4b7f411e2bf9a994e7ba3bfec220`, `45119e6e04f839a68c8c94bb27669f8cacc967ce`.


## 2026-11-09 — B1B trusted Workspace identity and effective policy fingerprint (SOURCE UPDATED; VALIDATION PENDING)

- Added Backend-owned Workspace UUID persistence in the existing user workspace configuration, keyed by canonical active workspace path. IDs survive restarts; moving the directory changes identity and invalidates prior Operation scope.
- Added deterministic ComputerUsePolicy fingerprinting over all declared policy fields, plus an effective engine policy version that includes the trusted adapter platform and supported Action surface.
- Added authenticated Operation create/list/get/decision API routes. The Backend derives request, conversation, Provider/model, Workspace identity and policy version; requested Action scope is checked against effective policy/capabilities.
- Completing an idle Computer Use session now cancels unconsumed Operation records as well as legacy proposals.
- Added Workspace identity persistence and policy fingerprint regression tests. Tests were not run; no PASS is claimed.
- B1B remains PARTIAL: durable Action admission ledger/API and Operation-level request/cancellation fence are still outstanding. Legacy per-Action routes and execution gate remain unchanged.


## 2026-11-09 — B1B durable Action ledger and Request admission fence (SOURCE UPDATED; VALIDATION PENDING)

- Added durable sequential Action ledger admission to the existing Operation approval store. Each entry has a backend-generated opaque ID, per-Operation idempotency key and digest bound to the immutable Operation digest.
- Admission checks Operation approval/identity, action/effect/path/application/content scope, action-count and deadline bounds. Dependent Actions require the previous Action to have an independently verified success. Failed/unknown outcomes stop continuation; restart converts an in-flight admitted Action and its Operation to unknown.
- Added RequestStateManager Operation-bound admission fencing under the existing cancellation lock, plus exact-token release and fail-closed request recovery.
- Added focused store and RequestStateManager regression tests; tests NOT RUN. No PASS is claimed.
- No public HTTP Action-admission endpoint was added: trusted ActionProtocol/policy/fresh-target validation is not yet unified into a Backend descriptor builder. Exposing a client-submitted "prevalidated" descriptor would cross the Provider trust boundary.
- B1B remains partial pending shared descriptor validation, HTTP admission, trusted executor/outcome integration, terminal finalization and race/API tests. Execution gate unchanged.

 
## 2026-11-09 — B1B Operation terminal-success attestation (SOURCE UPDATED; VALIDATION PENDING)

- Added Backend-internal Operation success finalization. It requires all durable Action outcomes to be independently verified successes and requires an exact attestation for every canonical Operation success condition.
- Persists verifier ID, opaque local evidence reference, verified-condition list, verification timestamp, attestation digest and terminal timestamp. Same-attestation retry is idempotent; conflicting terminal claims and later Action admission are rejected.
- Persisted succeeded records are validated against their Action ledger and attestation. No Provider/client finalization endpoint was exposed; independent local verifier integration remains required.
- Added focused store tests. Tests NOT RUN; no PASS claim. B1B remains partial and the execution gate is unchanged.


## 2026-11-12 — ADR-076 Desktop Operation lifecycle API client

- Added an authenticated Desktop service for Operation create/list/read, explicit decision, Action admission, execution by admitted Action ID, and terminal finalization.
- Added eight mocked HTTP Flutter tests for route/body/auth contracts, conversation scoping, validation and failure handling.
- Desktop UI orchestration and local Flutter validation remain pending. No Backend runtime, Action catalogue, TCC, process-wide Execution Gate, or `backend/data/` change.


## 2026-11-11 — ADR-076 Batch 2 focused local test validation PASS (DEVELOPER-REPORTED)

- The developer ran the five essential Backend modules from `backend/`: **40/40 PASS**.
- The developer ran the four focused Flutter suites from `desktop/`: **35/35 PASS**.
- Combined focused result: **75/75 tests PASS** on checkout `f4c46f7d3166ac2d9004d595fb61b41c7aa65926`.
- Exact commands, coverage and limitations are recorded in `docs/history/VALIDATION_LOG.md`.
- This is focused local test validation only. Live ScreenCaptureKit/TCC responsible-client acceptance and end-to-end Computer Use acceptance remain open. No runtime source, test source, dependencies or `backend/data/` artifacts were changed by this documentation update.


## 2026-11-11 — ADR-076 Batch 4 Native Input focused validation

- The standalone Swift/Quartz helper passed local `swiftc -typecheck` with no diagnostics.
- The focused Python adapter suite passed **14/14** tests, including the resolved-PID visual-click dispatch regression.
- Batch 4's focused adapter validation is PASS. Real macOS/TCC and UI E2E remain Batch 7 gates; Action catalogue integration remains Batch 5 scope.


## 2026-11-11 — ADR-076 Batch 5 extensible durable Action runtime (FOCUSED LOCAL VALIDATION PASS)

- Completed the backend-owned spec-driven Action runtime path: immutable/injectable descriptor, target-strategy and intent-guard registries; runtime bindings for authorization, target revalidation, dispatch and independent verification; pre-dispatch context/policy/capability enforcement; and dynamic verifier resolution at dispatch.
- Added a regression ensuring that an unavailable independent verifier yields a durable UNKNOWN outcome without retry. The five focused Backend suites passed **57 tests plus 23 subtests** on source baseline `232a12d168c9ff83ed397018ef4f5ac5da211ba7`.
- No additional production Action was enabled. The default catalogue remains Launch/Focus only; Batch 4 Native Input is not connected to durable Operation execution. Actual native dispatch/TCC and full Computer Use E2E remain Batch 7 acceptance gates.
- Detailed command, transient failure triage, evidence provenance and limitations: `docs/history/VALIDATION_LOG.md`. Preserve `backend/data/`.


## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator focused validation PASS

- Completed Backend-enforced trusted Action prerequisite sequencing and explicit compound launch-and-focus intent support within one immutable approved Operation.
- Source/test commits: `88a248d252ce9366f16dcd7178b2b178dbff56e6`; validation-hardening commit: `e636babb4d8192730db8a0b7403769b8ecd01abe`. Batch scope commit: `928cbe67843a4bfc63014f53f22a8edb188d9f99`.
- Developer-reported local validation: Backend **131 passed, 48 subtests passed**; Flutter **32 tests passed** on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`.
- Focused validation only; full suites, real macOS/TCC/native dispatch and end-to-end acceptance remain Batch 7. Exact commands and boundaries: `docs/history/VALIDATION_LOG.md`.
- No new Action/API/approval surface or native capability was added. `backend/data/` was preserved.


## 2026-11-12 — ADR-076 Batch 7 scope accepted

- Product Owner approved Batch 7 integration scope for CLICK, PRESS_KEY and TYPE_TEXT, including native macOS dispatch, independent action-specific verification, cancellation/unknown-outcome handling and live macOS/TCC E2E.
- TYPE_TEXT is strictly limited to exact digest-bound, bounded, non-sensitive text visible in the approved Operation. Credentials, secrets, OTPs, recovery/payment/security-sensitive values and secure/ambiguous fields are prohibited. No clipboard/pasteboard fallback.
- Scope and acceptance criteria are recorded in ADR-076 Amendment D. Documentation only; no runtime source/test changes and no validation commands were run. Preserve backend/data/.


## 2026-11-12 — Batch 7 first native semantic TYPE_TEXT primitive (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Commit `196c0e59449f8115e6c069b99aec5ae23f7d53ec` extends the fixed-purpose Swift/Quartz helper and Python adapter with bounded semantic Unicode input. It revalidates the exact focused editable text element and rejects secure/sensitive-marked targets and bounded-input violations.
- Commit `aca162bab52a9c55c111a91b2f2b317a1885104e` requires a trusted approved-text resolver and rejects missing or mismatched approved text before dispatch.
- The helper reports dispatch only, never verified success. The resolver has no production composition; no Durable Operation integration, catalogue enablement or independent postcondition verifier is complete. No local tests/validation were run. Preserve `backend/data/`.


## 2026-11-11 — ADR-076 Batch 7 TYPE_TEXT Operation integration and independent verifier

- Composed the trusted approved-text resolver with AgentContainer/payload-store lifecycle and restricted it to an admitted, executing TYPE_TEXT Action in the exact narrow Operation scope.
- Added authenticated exact-content preview and Desktop approval gating so content-bound approval cannot proceed from metadata alone.
- Integrated TYPE_TEXT with the durable Action execution context and added independent fresh AX read-back verification. Verification binds exact trusted text digest/byte length to the pre-dispatch baseline and current target identity; hash-only evidence avoids plaintext retention.
- Developer-reported focused Backend validation: **47/47 passed** across four modules. Exact command, provenance and limits are recorded in `docs/history/VALIDATION_LOG.md`; checkout SHA was not present in the terminal output.
- CLICK/PRESS_KEY verifier integration and live native/TCC/UI acceptance remain open. No Action catalogue entry was enabled; no `backend/data/` change.



## 2026-11-11 — Batch 7 Native Input receipt regression tests validated

- Developer-confirmed checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65`.
- Focused Backend command `pytest -q tests/test_computer_use_macos_native_input.py` (run from `backend/`) passed: **23 tests and 7 subtests** in 0.11s.
- This validates the Native Input adapter/receipt regression slice only. Live Quartz/CGEvent effects, TCC attribution, durable CLICK/PRESS_KEY independent verification and overall Batch 7 E2E remain pending. No Action catalogue entry was enabled.

## 2026-11-12 — Desktop Batch 7 interaction orchestration focused validation

- Desktop Operation Runner and NativeInference interaction orchestration changes are recorded as focused-local-validation PASS on checkout `941af91b8e88fb0af905e3669a4f532befb06ace`: 60 tests passed using `flutter test test/native_inference_service_test.dart test/services/computer_use_operation_runner_test.dart` from `desktop/`.
- Documentation-only synchronization; no source or test code changed in this commit. No tests or other validation were run for this documentation commit.
- The Backend durable catalogue remains closed to CLICK/PRESS_KEY/TYPE_TEXT; live native dispatch, TCC and macOS E2E remain open. Batch 7 is not complete.


## 2026-11-12 — Batch 7 native-input runtime capability composition (FOCUSED LOCAL VALIDATION PASS)

- Connected the trusted macOS Native Input adapter's declared ui.native.input capability and medium risk class to the extensible Operation runtime composition through AgentContainer and OperationActionExecutionUseCase.
- Runtime resolution remains separate from Engine policy authorization. Regression coverage confirms that candidate CLICK runtime binding does not resolve without the native adapter and that Engine policy rejection still prevents authorization/dispatch when the adapter capability is present.
- Corrected the AgentContainer payload-resource restart regression fixture to use trusted resolver/process-manager dependencies and assert the adapter's actual _resolver dependency slot. The final correction was test-only; production source was unchanged by commit 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d.
- Developer-reported focused validation on checkout 25a4b8e64eee90e52be59bc7e2c7a4963d13a59d: 38 passed, 5 subtests passed in 0.25s across three Backend modules. Exact command and limits are recorded in docs/history/VALIDATION_LOG.md.
- This validates only runtime, Operation execution and AgentContainer composition regressions. Default durable catalogue remains Launch/Focus only; CLICK/PRESS_KEY/TYPE_TEXT remain disabled. Live Quartz/CGEvent, TCC, live cancellation/deadline and E2E acceptance remain open. Batch 7 is not complete.
- Documentation-only synchronization; no tests or other validation were run for this documentation commit. Preserve backend/data/.


## 2026-11-12 — Batch 7 durable native-input/verifier integration focused Backend validation

- Developer-reported local validation on checkout `01a94ce9c6f443e882db63b09b53f8400020fc80` (SHA reported immediately before the run) passed **59 tests in 0.23s** across the descriptor-builder, Operation-admission, Operation-execution and Action-integration Backend modules.
- This validates the focused descriptor/admission/execution/fencing/recovery/integration regression slice only. Exact command and evidence boundaries are recorded in `docs/history/VALIDATION_LOG.md`.
- Default durable catalogue remains Launch/Focus only; CLICK, PRESS_KEY and TYPE_TEXT remain disabled. Live Quartz/CGEvent, TCC, live cancellation/deadline and Desktop/macOS E2E remain open. Batch 7 is not complete.
- Documentation-only synchronization; no tests or other validation were run for this docs commit. Preserve `backend/data/`.


## 2026-11-12 — Batch 7 Native Input successful-helper malformed-receipt handling

- Source commit `04baedb302526b30c40de0dc4c845350f13594b1` changes non-string helper `stdout` after successful process completion from a definite `NativeInputError` to `NativeInputDispatchUnknown`. The durable execution path therefore treats the side effect as potentially dispatched and preserves its uncertainty/fence rather than permitting unsafe replay.
- Added a regression for successful completion with `stdout=None` and tightened the malformed JSON test to assert the unknown-dispatch exception.
- Developer-reported local validation on exact checkout `04baedb302526b30c40de0dc4c845350f13594b1`: **30 passed, 7 subtests passed in 0.08s** using `pytest -q backend/tests/test_computer_use_macos_native_input.py`.
- This validates only the focused Native Input adapter test module. Live Quartz/CGEvent, TCC, live cancellation/deadline and Desktop/macOS E2E remain open. Default durable catalogue remains Launch/Focus only; CLICK/PRESS_KEY/TYPE_TEXT remain disabled. Batch 7 is not complete.
- This is a docs-only synchronization commit; no tests or other validation were run for this documentation commit. Preserve `backend/data/`.


## 2026-11-12 — ADR-076 candidate-only Visual CLICK AX binding and regression validation

- Added a dedicated visual-semantic candidate descriptor and native dispatch path that binds visual evidence to a fresh AX observation and unique stable enabled checkbox identity. The helper returns the AX hit-test identity; the Backend independently verifies a fresh checkbox state transition.
- Source commit: `f69b7bd1308986b9de760019d989fa025dcb70b0`. Test-only trusted-request fixture correction: `a719858316eb0ae26cab535fc770d143f76a61c6`.
- Developer-reported focused Backend validation: **139 passed, 38 subtests passed in 0.33s** across eight modules. Exact command and limits: `docs/history/VALIDATION_LOG.md`.
- Visual CLICK remains candidate-only and disabled. Capture-time window geometry is not yet bound; current-frame mapping can drift after a window move/resize. Live Quartz/CGEvent, TCC, live cancellation/deadline, packaged-app and Desktop/macOS E2E remain open. Batch 7 remains incomplete. Default durable catalogue remains Launch/Focus only.
- This docs-only synchronization was not tested. Preserve `backend/data/`.


## 2026-11-13 — ADR-079 Desktop one-shot visual acquisition ledger

- Added `ComputerUseVisualCaptureLedger` and integrated it with Operation semantic target-resolution and final observation. The Desktop now permits one native visual capture attempt per Operation, retains only the opaque Backend evidence reference, prevents a second distinct evidence reference and clears the ledger at terminal cleanup.
- Added five focused Flutter tests for one-shot behavior, evidence-reference binding, conflicting/missing references, terminal cleanup and malformed Operation IDs.
- Source/test commits: `e88ab8faa454940c18c323848a8762d27273d8f2`, `408427f5d9db6de126ec2a90ad8b089810c58eac`, `7f6937b9d617beb22e155f91fea522f627394bcc`, `01be8d329ea62c0d97d9387b130f7c937a00d61a`.
- Developer-reported focused validation on exact checkout `01be8d329ea62c0d97d9387b130f7c937a00d61a`: `flutter test test/services/computer_use_visual_capture_ledger_test.dart` — **5 passed**.
- This does not prove live ScreenCaptureKit/TCC behavior, in-flight cancellation, packaged-app behavior or Desktop/macOS E2E. ADR-079 remains implementation-in-progress; no production Action was enabled. Preserve `backend/data/`.
- This documentation-only synchronization is not tested.

## 2026-11-14 — ADR-080 reject client-asserted Computer Use Session completion

- The Session completion endpoint now returns trusted_completion_evidence_required rather than terminalizing a Request from a Desktop assertion. The rejection path preserves approval records and request-scoped observation/visual Evidence.
- Added an API regression test proving the endpoint does not call Request completion, cancel pending approvals/Operations or clear Evidence on this path.
- Source commit: b7288ac232fac26a8de6b9ee80bd895765fbb7ab; final test commit/checkout: 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c.
- Developer-reported focused validation: pytest -q backend/tests/test_computer_use_operation_api.py — **23 passed, 6 subtests passed in 0.56s**. This is one focused API module only; full-suite and Desktop behavior remain unvalidated.
- Trusted Backend-owned Task completion attestation is not implemented yet. The endpoint intentionally remains fail-closed; this does not close CU-A. This documentation-only synchronization is not tested. Preserve backend/data/ and data/.

## 2026-11-14 — ADR-080 CU-A Backend-owned completion trigger

- The authenticated local Desktop Session completion route now triggers independent Backend Task postcondition capture and verification rather than unconditionally rejecting or trusting a client assertion.
- Only a persisted completion attestation can authorize the RequestStateManager's serialized SessionCompleted + Request completion commit. Unverified evidence keeps the Request open; Request/Session identity and awaiting-state checks happen before capture.
- Added four API regression tests for prepared completion, unverified evidence, non-awaiting Request rejection and Session identity mismatch. Backend validation is pending; see docs/history/VALIDATION_LOG.md.
- Source/test commits: 70dcf98d2cb347244a02005cc4717a3828884151, 294c93e047f8c4a386390d739ccbe04647aad97c, aa348239c702c11eca36690f80619ee96f9d8142, a0fbd3df52f2169f29099a4dede0861f2e928790.
- Developer-reported Desktop focused validation: 47 tests passed; formatter checked 3 files with 0 changes on the last synchronized source checkout. This does not validate the new Backend path or live macOS/TCC.
- CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve backend/data/ and data/.

- Follow-up hardening verifies the persisted Request status after the completion setter and adds a regression preventing a failed Session commit from being reported as successful. Commits: 7a0190f83432722489a123607a24e9853a89dfb3, a44901990c0b091159a19f14c48dc2b4fe0ee9fb. Backend validation pending.

## 2026-11-14 — ADR-080 CU-A Backend Task completion verification focused validation

- Exact developer-confirmed local checkout: `b36ec43bafe97c3ba8d7023c80c7c5f42a69f69a` on `main`. Developer-reported focused Backend validation: **95 passed, 15 subtests passed in 1.11s** across the nine completion API/finalizer/evidence/lifecycle modules. Command: `pytest -q backend/tests/test_computer_use_operation_api.py backend/tests/test_task_completion_finalizer.py backend/tests/test_task_postcondition_evidence_capture.py backend/tests/test_task_postcondition_verifier.py backend/tests/test_task_completion_evidence_store.py backend/tests/test_task_completion_attestation_store.py backend/tests/test_computer_use_task_session_lifecycle.py backend/tests/test_computer_use_session_store.py backend/tests/test_request_worker_task_completion_preparation.py`. Also, `python -m compileall -q backend/agent/computer_use backend/api backend/core backend/tests` completed without reported errors. Evidence provenance: local Mac terminal output supplied by the developer; the assistant did not execute these checks. Full Backend suite, live macOS/TCC and Desktop/macOS E2E were not run. CU-A remains PARTIAL; CU-B remains BLOCKED. Preserve local runtime artifacts.
- The authenticated Desktop completion route is a trigger only. Backend-owned evidence capture and independent postcondition verification must prepare an attestation before the cancellation-serialized Request/Session completion commit. Unverified evidence leaves the Request open; invalid Request/Session identity is rejected before capture.
- Documentation-only synchronization; no tests were run for this docs commit.


## 2026-11-15 — macOS visual capture registry termination API correction

- Added `OperationVisualCaptureTaskRegistry.cancelAll()` and replaced stale dictionary-specific termination cleanup in AppDelegate.
- Cancellation signals outstanding capture Tasks but does not clear reservations; Task-local `defer` remains the only release point.
- Source commit: `b649978059b775598888f6f8a0d8521de7ddd9ac`.
- Developer-reported prior Xcode build failed at compile time due to stale `values/removeAll` calls; XCTest did not run. Retest pending; no PASS claimed.


## 2026-11-15 — ADR-080 macOS Runner XCTest validation

- Developer-reported Xcode Runner test execution succeeded: all 10 test cases shown in the supplied `RunnerTests` output passed, including the cancellation-reservation regression.
- Xcode reported `** TEST SUCCEEDED **`. This confirms the test-target build and reported XCTest run, not live capture/TCC or end-to-end acceptance.
- Exact local checkout SHA was not included in the supplied output. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 Debug Runner launch and local authentication correction

- Removed the redundant AppDelegate.applicationDidFinishLaunching override whose superclass call caused the reported Objective-C unrecognized-selector exception during Debug launch.
- Documented the Debug requirement to provide the same 64-character lowercase-hex MYAGENT_LOCAL_CLIENT_TOKEN to the external Backend process and Xcode Runner process. The token remains local and must not be committed.
- Local Xcode/Backend retest is pending; no runtime PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — macOS Debug Runner startup smoke test

- Developer confirmed successful Debug Runner launch, main-screen display and basic UI interactivity with the separately started Backend.
- Backend startup was confirmed by Uvicorn's application-startup-complete message on `127.0.0.1:8765`.
- This is an initial startup/UI smoke test only; authenticated Computer Use, live capture/TCC, native Action execution and end-to-end acceptance remain unverified. CU-A remains PARTIAL; CU-B remains BLOCKED.
- The locally generated token was exposed in conversation and must be rotated before continued testing; never commit or log token values.

## 2026-11-14 — ADR-080 global application inventory continuation fix

- Routed system-wide running-application/window-title inventory to the target-free `observe_running_applications` Action and added canonical action-contract regression coverage.
- Made this Action terminal in Desktop so a captured inventory does not trigger a second model proposal or an unrelated application launch.
- Developer-reported local validation: native inference Flutter suite **49 passed**; formatter clean rerun **3 files, 0 changed** at checkout `53f826e6c266cab62a37b6fa524ed8e305877a02`.
- Developer supplied macOS inventory Action result: `complete` / `running_application_inventory_captured_untrusted`. The result remains untrusted local content; no trust boundary or execution authority was expanded. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Named-app read-only UI observation routing guard

- Added highest-precedence prompt routing for named-app, strictly read-only UI text observation to Backend `observe_ui_text`, forbidding model-authored Completion before Backend evidence and forbidding Launch/Focus/mutating proposals.
- Added regression assertions for the exact Action envelope and no-premature-completion rule.
- Developer-reported local validation: native inference Flutter suite **49 passed**; formatter clean rerun **2 files, 0 changed** at checkout `1fb7a330aa6785d0ea93d633fb7208f12926ad48`.
- VS Code behavioral attempt remains rejected/unverified; no observation result is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — VS Code read-only observation target binding

- Fixed Backend intent matching for the explicit “currently visible UI text” request and com.microsoft.VSCode bundle ID.
- Observation target is resolved from the leading explicit directive, so subsequent read-only safety paragraphs do not cause a false mismatch. Wrong application targets continue to fail closed.
- Added application-intent and API admission regression tests. Developer-reported focused Backend tests: **79 passed, 27 subtests passed**.
- This does not prove a real no-focus UI capture. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — Live VS Code Accessibility observation

- The exact-target VS Code `observe_ui_text` proposal now has a developer-reported successful live execution after the intent-parser/API admission fixes.
- Backend returned `ui_observation_captured_untrusted` with complete traversal and exact target bundle ID. The selected window title was `myagent`; only that title was captured (twice), with no editor text. This is a real observer result but not a complete/meaningful UI-text extraction result.
- Source inspection confirms the observer reads the target process's own focused window without activating/focusing the app. Evidence remains untrusted. CU-A PARTIAL; CU-B BLOCKED.

## 2026-11-15 — Accessibility observer AXChildren failure reporting

- Observer no longer treats every AXChildren query failure or malformed child value as a normal leaf. .noValue remains a normal leaf; other failures mark traversal truncated.
- Source/test commits: a1ac289f1ac857ef3c88f2d51d93b99761947e3, 31c72a5d59ed3d962958eb10e5e934206384c365.
- Developer-reported validation: 15 passed, 1 skipped for tests/test_macos_accessibility_observer.py; Swift type-check completed without reported errors.
- This corrects silent completeness reporting; the exact cause of the earlier sparse VS Code capture and successful editor-text extraction remain unproven. No app interaction or focus/activation/settings change was performed. CU-A PARTIAL; CU-B BLOCKED.


## 2026-11-15 — Prevent duplicate strict read-only UI observation

- Fixed Desktop continuation after a strict read-only `observe_ui_text` result. Previously, a second model turn could propose the same observation again, causing a duplicate approval and second Observer execution.
- The terminal rule requires the original prompt to be explicitly strict read-only visible-UI-text observation; compound launch-and-interact and generic observation workflows retain their continuation path.
- Commits: `fff12a0b589ec7fbfd33cc0c7ed232170b5dcbf7`, `5c970c2acc0690401baedb92ae0991fd3f89b3fb`, `1b6606651520f10bddb848ba3346322ca773dc28`.
- Developer-reported focused Flutter test: 49 passed. Formatter subsequently changed the three requested files; rerunning the test after formatting remains pending. This does not close CU-A or unblock CU-B.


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



## 2026-11-15 — ADR-080 CU-A Desktop completion trigger guard

- NativeInferenceService.completeComputerUseSession now requires a typed completion trigger and blocks non-model-completion triggers before HTTP dispatch.
- Desktop passes the explicit modelCompletionSignal trigger. Added regression coverage that Operation decisions/outcomes, Action failures and parent Request terminal callbacks produce zero HTTP requests.
- Source commits: 32cbca36a2828802c5ce3f91c8eb27fc7f60cc01, c06002213e7d8dbdea9c18551cbef323fd612a08, 6e8dc55c351d8e5999dda0ac7c22bcafae5f0357.
- Local Flutter test and Dart formatting are pending; no PASS is claimed.


## 2026-11-15 — ADR-080 CU-A Desktop completion-trigger guard validation

- Developer-reported focused Flutter test: `flutter test test/native_inference_service_test.dart` — **50 passed**.
- The subsequent Dart formatter invocation changed all three targeted Desktop files. A clean formatter rerun and a post-format Flutter test rerun remain pending.
- This validates the focused trigger-guard regression before formatting only; it does not establish overall CU-A acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A completion-trigger guard post-format validation

- Developer-reported clean formatter check: **3 files, 0 changed**.
- Developer reran `flutter test test/native_inference_service_test.dart` after formatting: **50 passed**.
- The focused Desktop regression is now validated after formatting. No local checkout SHA was supplied. Overall CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — CU-A Provider-interaction recovery hardening validated

- Recovery now defers an Operation-proposed Session when its Provider interaction is still active, rather than attempting an invalid IterationCompleted transition or fabricating Provider completion. The deferred count is returned as `deferred_provider_interactions`.
- Added a regression asserting that recovery preserves the exact snapshot and event sequence.
- Source commit: `4f20e89489414ba44bb5d2dc4c8299a6e295e53f`; regression commit: `83fd3ee5175b03232851a97fe1f7605d98b86c59`.
- Developer-reported local validation: **37 passed** across the Provider-interaction, Session-store and Task/Session lifecycle suites; `compileall` completed without reported error. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A active Request reconciliation after Operation-scope release (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Fixed `RequestStateManager.run_if_operation_reconciliation_allowed` so an active `awaiting_computer_use` Request may reconcile a terminal Operation after its transient Request-side Operation scope has already been released.
- The guard still rejects a different non-empty Operation binding and any in-flight Action admission. The callback runs under the existing Request admission/cancellation lock and must independently validate the exact durable Session/Operation identity; `reconcile_terminal_operation_session` performs that check before appending the Session event.
- Added Request-state regressions for released-scope recovery and rejection of a conflicting Operation binding; updated the terminal-verification fixture to model the production guard contract. Existing end-to-end recovery regression asserts the Session reaches `feedback` and clears `active_operation_id`.
- Local validation is pending. The developer must run the focused four-module pytest command from `backend/` and report the exact output. No PASS is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A active Request reconciliation after Operation-scope release (FOCUSED LOCAL VALIDATION CONFIRMED)

- Developer-reported focused Backend validation: **63 passed in 0.66s** across the four Operation admission, terminal verification, Task/Session lifecycle and Session-store suites.
- Targeted `compileall` for the four affected Backend modules completed without reported errors.
- Validation provenance and limits are recorded in `docs/history/VALIDATION_LOG.md`. No exact local checkout SHA was supplied; no full Backend, live macOS/TCC, Desktop/macOS E2E or overall ADR-080 acceptance is claimed. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding

- Corrected Task completion evidence capture to use the trusted read-only Swift Accessibility helper instead of the osascript / System Events process query. The helper requires Accessibility trust, resolves the exact bundle ID, reads the AX application role, and for application_focused cross-checks NSWorkspace.frontmostApplication with the target application's AX focused window. It does not activate or focus the target.
- Capture now emits a versioned schema_version=1 observation and binds PID and launch-date-derived process-instance identity, re-resolves the bundle ID after observation, and fails closed if the process instance changes. The independent Task verifier requires the exact process-instance field in the persisted evidence.
- The public evidence provenance remains macos.accessibility / ui.accessibility, now aligned with the actual capture mechanism. Operation-level System Events paths are unchanged.
- Source commits: Swift helper a6da902751c849a812267c8c412552dc6436ec1e, Python observer 3a80209b97a8d287f6da51c607f61b519980c6bf / 5e019bcb1f4d73b73ca5a7e0f73960c1e90d209a / f7f4e24a4cef4354b15cf37956c71c1fd4b44812, adapter d1bb727f36f0b23781d1d313e69396a176504890 / 1c233de5fd6ff2a5196072292c117e7c89e5def1 / 33811711d41c38a632caf140776eabdeca54c1de / 06ca3f5585cb8ee752bd030cf6adb14b4a088f0b, evidence capture b2d60900a40b6ce7af9f40ce9de9e32a2fb94f80 / 492ade97d377dee8e1ef691e5ae53b3a7b521456, and verifier 17d504c4ea7ee65be6d66fbb57aedb5297831799 / 8752caca9d0b7cd205dae0005a45bdf10a1c2d46. Regression commits are recorded in the Validation Log, including the version-rejection tests 29b1756eb26b63fcab55ce7ed48be393959e2147 and b7ceaf70dc1762a0967355b41d00c3bbf3514153.
- Local validation pending: focused Backend pytest modules, Swift helper type-check and compileall must be run on the developer Mac. No test/build PASS is claimed. Live helper TCC responsible-process attribution and Desktop/macOS E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 CU-A Task postcondition evidence provenance and process-instance binding (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- Developer-reported local Mac validation at `77e18d4413eb35c0b87bede4036c16131e81565e`: focused Backend suite **88 passed, 1 skipped, 19 subtests passed**; Swift Accessibility helper type-check, targeted Python compileall and `git diff --check` completed without reported errors.
- This validates the focused evidence capture/verifier regression slice only. Live macOS helper TCC attribution and Desktop/macOS E2E remain open; CU-A remains PARTIAL and CU-B remains BLOCKED.


## 2026-11-15 — ADR-080 validation sequencing: E2E at final gate only

- Confirmed the implementation order: all ADR-080 E2E tests are deferred until the complete contract implementation is finished. Intermediate batches use focused unit/regression and static/type/compile/contract checks; bounded TCC diagnostics are not E2E acceptance.
- Final E2E results will be recorded in `docs/history/VALIDATION_LOG.md`. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — CU-A durable evidence batch recovery validation

- Recorded developer-reported focused local validation for durable evidence batch crash recovery: 45 tests passed and 14 subtests passed; targeted compileall completed without reported errors.
- No E2E or overall ADR-080 acceptance is implied.

## 2026-11-15 — Preserve evidence recovery marker on incomplete rollback

- Evidence batch failure handling now retains the durable journal if rollback cleanup fails, allowing startup recovery to retry. Added a regression for this failure combination; local validation pending.

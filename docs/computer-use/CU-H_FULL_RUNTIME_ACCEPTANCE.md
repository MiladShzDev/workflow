## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

This source/test change adds cross-protocol regression coverage only. It does not constitute a live Provider execution, macOS Accessibility/approval run, or CU-H end-to-end acceptance. CU-H status and its acceptance gates are unchanged.

---

## ADR-080 CU-I — Model-Agnostic Tool Calling Compatibility (PLANNED; NOT IMPLEMENTED)

CU-I has a separate planning contract at `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. It will add route selection in this order: native Tool Calling, strict schema-constrained structured output, explicitly enabled and separately identity-bound mediator, then fail closed. All routes must reuse the existing canonical Tool contract, Registry, ingress/admission, trusted consumer and primary Provider continuation. The mediator has no execution/approval authority; arbitrary free-text parsing and silent fallback are prohibited. CU-I.1–CU-I.8 source and focused regression coverage are now present on `main`; CU-I.8 local validation and live Provider acceptance remain pending. This does not constitute CU-I runtime acceptance or close any CU-H gate. CU-H remains OPEN and its live Provider/macOS gates are unchanged.

---

## 2026-12-04 — Provider/model eligibility amendment (VALIDATION PENDING)

The former exact model-keyed Tool declaration requirement and model-name allowlist are superseded by the current ADR-080 amendment. Eligibility is based on the exact Provider's text-generation capability and a closed protocol adapter: API OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent, and Local Ollama Chat. Vision-specialty models qualify when they also support text generation; API visual inference additionally requires the Provider's vision/image-input capability, and Local Ollama retains its live Vision probe.

When an exact model-keyed Tool declaration is absent, the Backend-owned Task Tool Registry supplies the maximum adapter ceiling. An exact model declaration can narrow but cannot expand that ceiling. The model ID remains bound to the exact Provider/Request/Session. Local GGUF and WebView remain outside the reviewed Backend Tool transport.

This source amendment is not runtime acceptance. Focused tests and live Provider/macOS acceptance remain pending.



# CU-H — Full ADR-080 Local Validation & End-to-End Runtime Acceptance

**Status:** H0 refreshed source review recorded; developer-host baseline and local validation BLOCKED; no acceptance gate is PASS  
**ADR:** 080  
**Baseline reviewed:** `main` at `4a479a78084a41afc5f033199bc19f58a70842d3` (H0 refresh 2026-12-03)  
**Execution environment:** Developer-owned macOS host, configured Desktop Runner and explicitly selected Provider  
**Execution owner:** Developer/operator  
**Normative contract:** `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`  
**Related runbooks:** `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` and the repository's macOS TCC acceptance documentation

---

## 1. Purpose and acceptance boundary

CU-H is the final operational acceptance batch for ADR-080. It proves the integrated Computer Use runtime, not merely a successful unit test or one successful Task. The intended lifecycle is:

`Task/Session → Provider Tool Call → Observe → Propose Operation → User Approval → Dispatch → Independent Verification → Evidence → Provider Feedback/Replanning → Complete or Safe Recovery`

CU-H has three separately reported outcomes:

1. **Source/regression confidence:** CU-A through CU-G source, contracts and relevant local tests are inspected and validated against one frozen source revision.
2. **Platform/provider readiness:** macOS Runner, TCC, Accessibility, ScreenCaptureKit, Provider transport and Vision boundaries are exercised independently.
3. **Integrated runtime acceptance:** a controlled Task and the negative/failure/recovery matrix are executed with durable, correlated evidence.

A green result in one layer does not imply another layer is green. GitHub Actions is informational only and is not local acceptance evidence.

### Explicit exclusions and invariants

- CU-H does not add, broaden or reinterpret the Action Catalogue.
- CU-H does not weaken ADR-080 approval, identity, digest, consent, target, cancellation, privacy or verification requirements.
- Provider output, Tool arguments and Desktop UI state are untrusted until Backend validation establishes the required contract.
- No Action may bypass the canonical Action authorization/validation/execution path.
- No automatic fallback, Provider/model substitution, hidden WebView image/Tool transport or replay of an uncertain side effect is allowed.
- Production `execute_workspace_action` remains disabled unless the existing CU-F acceptance contract has explicitly been closed and the production gate is changed through its separately reviewed process. CU-H is not authority to enable it.
- CLICK, TYPE_TEXT and PRESS_KEY are positive-test candidates only if the current production Action Catalogue, implementation and authorization policy independently show them as supported. Otherwise they must be rejected in negative tests.
- A Provider or Client completion claim is never sufficient. Completion requires the Backend's authoritative terminal state and valid verification evidence.

## 2. Gate ordering and stop rule

The gates are strictly sequential:

`H0 → H1 → H2 → H3 → H4`

**H3 and H4 MUST NOT start** until all applicable CU-A…CU-G implementation prerequisites and H0–H2 acceptance gates are closed. If H0–H2 finds a source, contract or local-regression gap, stop and create a bounded corrective sub-batch. Re-freeze the baseline and repeat the affected validation before proceeding.

A test suite, mock, simulator, CI run or UI permission badge cannot substitute for a required live macOS/Provider observation.

### Gate state vocabulary

| State | Meaning |
|---|---|
| NOT STARTED | No execution evidence recorded |
| IN PROGRESS | Execution started; evidence incomplete |
| PASS | All stated preconditions, assertions and evidence requirements met |
| FAIL | An assertion failed or a security invariant was violated |
| BLOCKED | A prerequisite, host permission, Provider, entitlement or dependency is unavailable |
| NOT APPLICABLE | Allowed only with a written reason; never use to hide an unsupported negative case |

No gate inherits PASS from an earlier commit. Any source change after validation invalidates the affected evidence and requires a rerun on the new frozen SHA.

---

## 3. H0 — Baseline and readiness

**Objective:** freeze the source baseline, inspect the real CU-A…CU-G state, inventory tests and identify all prerequisites. H0 produces a readiness matrix only; it makes no PASS claim about implementation or runtime behavior.

### 3.1 Freeze the repository baseline

Run from the repository root on the developer Mac:

```bash
git fetch origin
git switch main
git pull --ff-only origin main
git status --short --branch
git rev-parse HEAD
git log -1 --format='%H%n%cI%n%s'
git diff --check
git status --porcelain=v1
```

Record the full SHA and confirm the working tree is clean. If it is not clean, stop and classify every local change; do not stash, reset, discard or include unrelated work without explicit review. Record the branch and exact baseline SHA in the evidence record.

### 3.2 Record toolchain and host versions

```bash
sw_vers
uname -m
python3 --version
command -v python3
flutter --version
dart --version
xcodebuild -version
xcode-select -p
```

Record the Python interpreter/venv actually used for Backend validation, Flutter/Dart versions, Xcode version/build, macOS version/build and host architecture. Record the configured Provider class, adapter/protocol, model identifier and sanitized endpoint origin/path. Never record API keys, authorization headers, tokens or endpoint query strings.

### 3.3 Inspect the canonical sources

Read these sources on the frozen SHA before preparing the test inventory:

- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
- `docs/00_PROJECT_CONTEXT.md`
- `docs/02_SYSTEM_ARCHITECTURE.md`
- `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-080 and its CU amendments)
- `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`
- `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`
- `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`
- the current Computer Use macOS TCC acceptance runbook
- `docs/history/VALIDATION_LOG.md`

Then inspect the implementation and tests, not just documentation. Inventory the actual Backend modules/tests, Flutter services/widgets/tests and macOS Runner targets/XCTest files. Use the actual paths and test names discovered at this SHA; do not copy stale commands from an earlier revision.

### 3.4 H0 readiness matrix

Fill this table from source and test inspection. “Documented” or “unit-tested” is not equivalent to “runtime accepted”.

| Area | Source/contract inspected on current main | Test inventory | Latest local evidence | Runtime evidence | H0 disposition |
|---|---|---|---|---|---|
| CU-A Task/Session identity and lifecycle | `session_domain.py`, `session_store.py`, `task_runner.py`; architecture says source scope complete | Present: `test_computer_use_session_store.py`, `test_computer_use_task_session_lifecycle.py`, `test_task_runner_computer_use_session_admission.py` | Historical focused capture/recovery tests exist; latest 2026-11-30 identity hardening is explicitly unvalidated | macOS responsible-process/TCC and full Task acceptance open | OPEN |
| CU-B Provider Tool contract and correlation | Adapter, discovery, capability negotiation, request/response ingress and RequestWorker integration are present | Present: `test_provider_tool_*.py`, `test_computer_use_provider_tool_definitions.py`, `test_computer_use_trusted_tool_consumer.py` | Historical 46-test adapter suite PASS is not proof for current integrated main; later CU-B composition validation not run | Real Provider handshake/Tool dispatch and E2E not accepted | OPEN |
| CU-C Observation and target binding | `observe_application` is registered and composed with a trusted handler; its target resolver accepts only application IDs in the Request-bound, prompt-digest-validated TaskPostconditionManifest; the AX result is bounded and marked untrusted | Present: `test_computer_use_observation_tool_result.py`, `test_computer_use_observation_target_authorization.py`, `test_provider_tool_interaction_lifecycle.py`, AX observer/target tests | Source and focused regression added; validation NOT RUN on this revision | Live macOS AX permission/target/content checks and full Provider observation E2E remain open | BLOCKED |
| CU-D Operation/Approval/digest lifecycle | Approval API composes trusted consumer; `propose_operation` schema and OperationCoordinator persist pending approval; only launch/focus proposal is defined | Present: Operation/approval/consumer/descriptor suites; Desktop operation service test | Source status is PARTIAL; current integration suite not proven on frozen SHA | Actual Desktop approval, dispatch and postcondition flow not accepted | OPEN |
| CU-E Action authorization/dispatch/verification/feedback | Existing Operation approval/dispatch/verification feedback remains; RequestWorker now returns a successful read-only AX projection to the same bound Provider in a new Session iteration, without granting Action authority | Present: feedback/recovery/session lifecycle suites plus observation continuation regression | Source updated; focused validation NOT RUN on this revision | Full approval → Action → independent verification → feedback/replan and runtime E2E remain open | BLOCKED |
| CU-F Workspace/ProcessManager guard and production gate | Per-syscall guard and Workspace handler source exist; handler default is `workspace_action_execution_enabled=False`, and AgentContainer uses that default | Present: `test_process_manager.py`, `test_workspace_publication.py`, Workspace Operation/handler suites | Historical focused PASS exists (73 tests on an earlier source snapshot); subsequent per-syscall/recovery changes have pending local validation | Production `execute_workspace_action` handler remains unregistered; do not enable through CU-H | BLOCKED |
| CU-G Provider capability/Vision matrix | Exact API allowlist, Local Ollama live probe, WebView/GGUF unsupported boundaries and bounded response handling | Present: `test_provider_capability_matrix.py`, `test_api_vision_inference.py`, `test_ollama_inference.py`, Tool capability tests | Focused CU-G validation reported 31 passed + Ruff/compileall clean; later API response-streaming follow-up validation pending | Live API/Ollama/WebView runbook remains OPEN | BLOCKED |
| macOS Runner/TCC/AX/Visual Capture | TCC runbook, AX observer, Runner ScreenCaptureKit implementation and RunnerTests source exist | `RunnerTests.swift`; Backend AX/TCC/screen observer tests | No current full post-change build/XCTest evidence established by this H0 inspection | Actual Runner responsible-process TCC, AX/Visual independence and ScreenCaptureKit acceptance OPEN | BLOCKED |
| Desktop approval/runner/transport/cancellation | Flutter operation, ingress, permission and cancellation services/tests present | Current files include `computer_use_ingress_service_test.dart`, `computer_use_operation_service_test.dart`, `macos_accessibility_permission_service_test.dart`, `task_service_computer_use_cancellation_test.dart`, `workspace_operation_service_test.dart` | Some focused Workspace UI results are historical; full current Desktop suite/analyzer not run in this execution | Live approval/capture/Runner flow OPEN | BLOCKED |

**H0 inspection evidence (read-only repository review):** current source baseline is the SHA above. Inspected canonical ADR-080, Session contract, Computer Use architecture, CU-G runbook, TCC acceptance runbook, current Backend/Flutter/Runner test inventories, and the implementation files `agent_container.py`, `provider_tool_definitions.py`, `trusted_tool_consumer.py`, `operation_coordinator.py`, `workspace_tool_handlers.py`, `process_manager.py`, `filesystem.py`, and `provider_capability_matrix.py`.

**Important source findings:**
- The current Tool schema registry now includes `observe_application`. The trusted handler obtains the allowed application IDs only from the exact Request's validated TaskPostconditionManifest, captures a fresh AX observation, and returns a bounded untrusted projection. RequestWorker continues the same Provider in a new Request-bound Session iteration; this source change has not yet been locally validated.
- `propose_operation` is bounded to one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` proposal and persists a pending approval; it does not itself execute an Action.
- `WorkspaceToolHandlers` defaults `workspace_action_execution_enabled=False`. The current AgentContainer composition does not override that value, so the `execute_workspace_action` handler is not installed. This is a hard stop, not a setting CU-H may change.
- CU-G's focused test/static evidence is distinct from its live API Vision, Ollama Vision and WebView negative runtime acceptance.
- The latest main commit SHA is known, but the developer's local branch/working-tree cleanliness, macOS/Python/Flutter/Xcode versions, configured Provider identity/model and actual Runner TCC attribution are not visible through repository inspection.

**H0 execution boundary:** this inspection used read-only repository source. No local test command, Ruff, compileall, Flutter analyze/test, Xcode build/XCTest, Provider call, TCC probe, screenshot capture or Computer Use Task was executed in this environment. Therefore this is not a local validation PASS and H0 cannot close yet.



### 3.5 Current H0 disposition on main

| Item | State | Reason |
|---|---|---|
| Repository/source baseline | <strong>RECORDED</strong> | `88f2eb775fbb7de4e90a53a92845469615e00ae9` |
| Canonical source/test inventory | <strong>REVIEWED REMOTELY</strong> | See the source findings and paths above |
| Developer working tree/toolchain | <strong>BLOCKED</strong> | Requires the developer's actual macOS checkout |
| H1 local regression/static checks | <strong>NOT STARTED</strong> | No local test execution evidence in this run |
| H2 macOS/Provider runtime | <strong>BLOCKED</strong> | Requires the real Runner, TCC grants and configured Provider |
| H3 Full Task E2E | <strong>LOCKED</strong> | CU-C observation Tool is not registered; H0–H2 and CU-A…CU-G gates are not closed |
| H4 Failure/Recovery | <strong>LOCKED</strong> | H3 and prior gates are not accepted |

H0 is **IN PROGRESS / BLOCKED**, not PASS. The source review is a useful inventory, but it does not satisfy the host-side baseline, local regression or runtime prerequisites.

### H0 exit criteria

- [x] Full main SHA recorded from GitHub branch metadata; developer-local clean worktree is still unverified.
- [ ] Developer-host macOS/toolchain versions, Provider configuration and clean working-tree state recorded without secrets.
- [x] Canonical CU-A…CU-G source/contracts and current Backend/Desktop/Runner test inventory inspected remotely; local checkout/test discovery still required.
- [ ] Every historical PASS reconciled to the exact current frozen SHA; stale evidence rerun.
- [x] Open prerequisites and unsupported capabilities listed; CU-C observation Tool registration, CU-E local validation, CU-F pending validation, CU-G live runtime and macOS TCC are open.
- [x] Corrective sub-batches identified; H3/H4 remain locked.

---

## 4. H1 — Local regression and static validation

**Objective:** run the required local Backend, Flutter/Desktop and macOS test suites on the frozen source. Report each suite separately. Do not collapse results into a single pass count.

### 4.1 Backend

Run from `backend/` using the project's configured virtual environment. First record the actual CU-related test file inventory, then execute the focused suite. The discovery command is inventory, not acceptance:

```bash
find tests -maxdepth 1 -type f \( -iname '*computer_use*' -o -iname '*approval*' -o -iname '*operation*' -o -iname '*provider*vision*' -o -iname '*ollama*' -o -iname '*session*' -o -iname '*feedback*' -o -iname '*recovery*' -o -iname '*workspace*' \) -print | sort
```

Use the exact discovered test modules. At minimum, the H1 report must have separate results for:

| Backend suite | Required coverage |
|---|---|
| Task / Session lifecycle | identity, revision, admission, expiry, terminal transitions |
| Provider Tool contract | trusted adapter selection, schema validation, correlation, malformed result |
| Observation / target | AX observation validity, responsible process, target identity and revision |
| Operation lifecycle | immutable envelope, expiry, duplicate request and state transition |
| Approval | exact Operation/digest/Session binding, approve, reject, stale approval |
| Action boundary | catalogue allowlist, validator, dispatch, unsupported action rejection |
| Verification / evidence | independent postcondition, evidence binding, no model-only completion |
| Feedback / recovery | same-Provider feedback, ledger validation, restart/recovery, no replay |
| Workspace / ProcessManager | cancellation/deadline/admission and production mutation gate |
| Vision / Provider capability | exact API allowlist, Ollama live-probe policy, WebView/GGUF restrictions |

The current `main` inventory contains a dedicated `test_computer_use_*.py` family plus adjacent Provider Tool, Vision, Ollama, macOS observer/adapter, ProcessManager and recovery tests. Run this focused selection from `backend/`:

```bash
python -m pytest -q \
  tests/test_computer_use_*.py \
  tests/test_provider_tool_*.py \
  tests/test_api_vision_inference.py \
  tests/test_ollama_inference.py \
  tests/test_macos_accessibility_*.py \
  tests/test_macos_computer_use_*.py \
  tests/test_task_runner_computer_use_*.py \
  tests/test_request_state_computer_use_completion.py \
  tests/test_process_manager.py \
  tests/test_task_postcondition_evidence_capture.py \
  tests/test_real_verification_recovery_acceptance.py \
  tests/test_recovery_integration.py \
  tests/test_operation_feedback.py \
  tests/test_operation_outcome.py
```

This is the initial focused CU-H regression selection derived from the current repository test inventory, not a claim that the selection is complete for every CU-A…CU-G dependency. H0 must inspect imports/contracts and add any directly required adjacent test module discovered during source review. Keep the exact expanded file list in the evidence record. Do not silently drop a failing module. If a module was renamed or removed on the frozen SHA, resolve it from that SHA's test inventory before execution.

Static checks from `backend/`:

```bash
ruff check agent api tests
python -m compileall -q agent api tests
```

Record any exclusions and why they are outside the CU-H acceptance scope. A broad command that fails due to unrelated repository failures must be reported as such, not silently narrowed after the fact.

### 4.2 Flutter/Desktop

Run from `desktop/`:

```bash
flutter analyze
flutter test
```

Run the currently inventoried Computer Use Desktop regression files from `desktop/`:

```bash
flutter test test/computer_use_ingress_service_test.dart \
  test/computer_use_model_selection_policy_test.dart \
  test/computer_use_operation_service_test.dart \
  test/computer_use_running_application_diagnostic_service_test.dart \
  test/macos_accessibility_permission_service_test.dart \
  test/task_service_computer_use_cancellation_test.dart \
  test/workspace_operation_service_test.dart
```

Also run the full Desktop checks above. The report must identify test coverage/results separately for Session lifecycle, Approval UI, Operation Runner, Visual Capture, Provider transport and cancellation. If a required test is absent, mark it MISSING; do not replace it with a manual UI assertion.

### 4.3 macOS Runner/XCTest

Inspect the actual Xcode project/workspace, scheme and destination on the host. Record them before execution. The known Runner scheme is not sufficient to assume the project path or destination.

The current repository contains both `desktop/macos/Runner.xcodeproj` and `desktop/macos/Runner.xcworkspace`, plus `desktop/macos/RunnerTests/RunnerTests.swift`. From `desktop/`, execute the Runner scheme against the macOS destination:

```bash
xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'
```

If the local Xcode setup requires the checked-in workspace, use `-workspace macos/Runner.xcworkspace` instead and record that exact command. Do not change project/workspace selection to work around a test failure. Capture the full command, Xcode build, destination, test count, failures and result bundle path. Cover Accessibility, ScreenCaptureKit, TCC checks and native dispatch/cancellation as applicable.

### 4.4 H1 regression-specific review

Review both test assertions and implementation for:

- cancellation before dispatch and during a running operation;
- deadline propagation and timeout behavior;
- duplicate Tool call / Action dispatch and idempotency boundaries;
- stale Approval, digest mismatch and Session revision mismatch;
- crash/restart reconciliation and feedback-ledger consistency;
- unknown side-effect outcome classification and non-replay;
- no hidden side effects after cancellation or terminalization.

### H1 exit criteria

- [ ] Every required local suite executed against the same recorded SHA.
- [ ] Backend, Flutter and XCTest results are reported separately.
- [ ] Ruff and compileall results are recorded.
- [ ] Failures are triaged; fixes are made only in a bounded corrective sub-batch and all affected suites rerun.
- [ ] No source changes remain unvalidated.
- [ ] H2 remains locked if any required H1 suite is missing or failing.

---

## 5. H2 — macOS platform and Provider runtime readiness

**Objective:** prove each host-dependent capability independently, without creating or completing a full Computer Use Task. Use a harmless test application/window with a unique non-sensitive marker. Do not use real user content.

### 5.1 TCC, Accessibility and responsible process

Follow the repository's current macOS TCC acceptance runbook. For each permission:

- identify the actual responsible process/bundle identity that performs the operation (not merely the Flutter UI);
- inspect the effective OS permission state and verify the operation from that process;
- test Accessibility independently from Screen Recording;
- include denied/revoked permission behavior and verify fail-closed handling;
- record process/bundle identity, permission state, timestamp and sanitized result.

A “Granted” label in the application UI is not evidence that the actual responsible process has permission.

### 5.2 Accessibility observation

- Use the authorized AX path to identify the exact target application/window.
- Verify process identity, target identity and observation correlation.
- Verify stale, invalid, foreign or mismatched target data is rejected.
- Verify AX failure does not silently trigger Visual Capture or another observation mode.
- Record sanitized AX result metadata only; do not store private UI content.

### 5.3 ScreenCaptureKit / Visual Capture

- Capture one explicitly selected application target/window using the supported ScreenCaptureKit path.
- Verify the responsible Runner process has the required Screen Recording TCC grant.
- Verify the capture is one-shot and bound to the exact current Operation/target/consent.
- Verify target mismatch, TCC denial, absent consent, stale Operation and cancellation prevent disclosure.
- Verify AX and Visual Capture remain separate capabilities; no automatic fallback between them.
- Do not persist raw screenshots in validation logs or attach them to issues/commits.

### 5.4 Provider Vision and Tool runtime

Follow `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` verbatim for the exact API Vision allowlist, explicit destination consent, Local Ollama live `/api/show` probe and immediate pre-image-send authorization, and WebView's text-only/no-hidden-Tool boundary.

Required dispositions:

| Provider/runtime case | Positive/negative expectation | H2 status |
|---|---|---|
| API Vision exact allowed protocol/model + HTTPS destination | Explicit consent; exact destination; correlated response | OPEN |
| API Vision unsupported model/protocol or changed destination | Reject before image disclosure | OPEN |
| Local Ollama Vision | Live capability probe precedes image dispatch to the same loopback service | OPEN |
| Local Ollama missing Vision / failed probe / missing authorization callback | No image-bearing generation request | OPEN |
| WebView | No image injection, hidden Tool schema/call or fallback | OPEN |
| Local GGUF | Remains unsupported for CU Vision/Tool unless canonical matrix explicitly says otherwise | OPEN |
| Tool adapter | Only exact Provider class/protocol/adapter pairs in the canonical matrix | OPEN |

Never record API keys, authorization headers, raw payloads, screenshot bytes, private page contents or sensitive prompt text. Use only sanitized origin/path and protocol/model identifiers.

### 5.5 H2 exit criteria

- [ ] Actual responsible process TCC grants are proven by real operations.
- [ ] AX and Visual Capture pass independently, including negative cases.
- [ ] ScreenCaptureKit target binding and one-shot consent are proven.
- [ ] API Vision, Ollama and WebView checks are completed using the CU-G runbook.
- [ ] Local GGUF and unsupported Provider combinations remain fail-closed.
- [ ] No image, secret or private context leak appears in logs/history/telemetry.
- [ ] Every row has independent evidence and a PASS/FAIL/BLOCKED state.

---

## 6. H3 — Full Task E2E

**Entry is forbidden until H0, H1 and H2 are PASS and all CU-A…CU-G prerequisites are accepted.** Record the release SHA again immediately before the run. Use a disposable macOS test account/session and a harmless target application containing only a unique marker. Obtain explicit operator approval for each Operation.

### 6.1 Scenario: one complete controlled Task

1. Create a durable Task and its Computer Use Session. Record Task/Session identity and revision.
2. Select the explicitly configured Provider, exact model and supported Tool adapter. Confirm no fallback or substitution.
3. Issue a valid, correlated Provider Tool call.
4. Observe the target application using the authorized AX path. If visual evidence is required, use the separately accepted H2 consent/capture path.
5. Produce a valid Operation envelope bound to the exact Task, Request, Session, target, revision and expiry.
6. Render the Operation in the authenticated Desktop approval UI. Confirm the displayed action and digest match the immutable Backend envelope.
7. Exercise an explicit **reject** decision and prove no Action dispatch or side effect occurs.
8. Generate a fresh Operation for the positive path. Approve that exact Operation/digest explicitly.
9. Dispatch only a production-allowed Action through the canonical Backend authorization and native Runner path.
10. Verify the postcondition independently from the Provider's claim. Evidence must be fresh, target-bound and Operation-correlated.
11. Persist the Operation result and sanitized evidence metadata.
12. Send the verified result as feedback to the same Provider/turn correlation. Confirm the Provider receives the correct result and replans from it.
13. If the Task requires another Operation, repeat observe/propose/approve/execute/verify/feedback with a new immutable Operation and explicit approval.
14. Complete only when the Backend's authoritative Task/Session terminal state is backed by all required verified Operations.

### 6.2 Multi-application Task

A multi-application path is optional, not a way to increase Action authority. Run it only if the current production Action Catalogue and target-binding contracts support the required transitions. Each application must be separately identified and each Operation independently approved and verified. Do not use Workspace mutation as a substitute.

### 6.3 H3 evidence requirements

Record:

- baseline SHA, host/toolchain and sanitized Provider/model/protocol;
- Task, Request, Conversation, Session and Operation identifiers/revisions;
- Tool call IDs and correlation identifiers;
- observation type and sanitized target/process identity;
- Approval decision, digest reference and timestamps;
- Action name as resolved from the current production catalogue;
- dispatch/result status and independent postcondition result;
- evidence metadata/reference and verification timestamp;
- feedback correlation to the same Provider and resulting replan;
- authoritative Backend completion state.

Do not record raw screenshots, full AX trees, private window contents, credentials, API payloads or secrets.

### H3 exit criteria

- [ ] Full Task/Session lifecycle completed on the frozen SHA.
- [ ] Both explicit rejection and explicit approval paths proved.
- [ ] Action dispatch occurred only after exact approval.
- [ ] Independent postcondition verification succeeded.
- [ ] Feedback returned to the same Provider and replanning was correlated.
- [ ] Backend terminal completion is supported by evidence, not Provider/Desktop claims.
- [ ] No unsupported Action or Workspace mutation was executed.

---

## 7. H4 — Failure, security and recovery acceptance

Run each scenario in an isolated disposable Task/Session. Record the expected result and observed result separately. A failure scenario passes only when the required fail-closed behavior is observed.

| ID | Scenario | Required outcome | Evidence |
|---|---|---|---|
| H4-01 | Cancel before dispatch | No Action dispatch; no side effect | cancellation state + dispatch audit |
| H4-02 | Cancel during execution | Stop subsequent work; classify uncertain in-flight effect safely | timestamps + Operation state |
| H4-03 | Operation/Session timeout or expiry | Reject stale approval/dispatch; terminal state consistent | expiry/deadline + rejection |
| H4-04 | Approval rejected | No dispatch and no side effect | rejection decision + no-dispatch proof |
| H4-05 | Approval digest mismatch/stale approval | Reject before dispatch | expected/actual digest references |
| H4-06 | Provider unavailable/fails | No fabricated Tool result or completion; safe retry policy only | sanitized transport status |
| H4-07 | Malformed Tool response/schema | Reject; no Operation/action side effect | validation error + no-dispatch proof |
| H4-08 | Transport disconnect during request | Correlation retained; outcome reconciled, not guessed | request/operation status |
| H4-09 | Failure after possible side effect | Mark UNKNOWN/non-retryable where outcome cannot be proven; never replay | state transition + replay prevention |
| H4-10 | Backend/Desktop/Runner crash and restart | Recover only authoritative durable state; reconcile uncertain work without replay | before/after state snapshots |
| H4-11 | Duplicate Tool call / Action dispatch | At most one side effect; duplicate is rejected or returns canonical prior result | correlation/idempotency evidence |
| H4-12 | Fake Provider/Client completion | Backend refuses completion without required verified evidence | terminal-state rejection |
| H4-13 | No image consent / TCC denial | No capture/disclosure; no fallback | capture/provider request absence |
| H4-14 | Target mismatch / scope expansion | Reject before capture or dispatch | target binding + rejection |
| H4-15 | Unsupported Action | Fail closed; catalogue unchanged | Action identifier + rejection |
| H4-16 | Workspace mutation while gate closed | Reject; production gate remains disabled | effective config + rejection |
| H4-17 | Secret/image/context leak attempt | No sensitive value in logs, history, telemetry or feedback | sanitized scan/report |

For crash/restart and duplicate-delivery cases, distinguish a proven “not dispatched” result from an unknown side-effect outcome. Never convert UNKNOWN into retryable merely to complete the test. Do not inject a replay to “see what happens” when it could repeat a real side effect.

### H4 exit criteria

- [ ] All applicable H4 cases have an explicit result and evidence.
- [ ] Cancellation, timeout and terminalization prevent later side effects.
- [ ] Uncertain effects are non-replayable until reconciled by authoritative evidence.
- [ ] Duplicate Tool/Action delivery cannot duplicate side effects.
- [ ] Approval, target, identity and consent mismatches fail closed.
- [ ] Fake completion and unsupported capabilities are rejected.
- [ ] Privacy scan finds no sensitive image, credential or context leakage.

---

## 8. ADR-080 end-state acceptance matrix

Every row is independently assessed. “PASS” requires both positive and negative evidence where shown.

| Domain | Positive acceptance | Negative acceptance | Gate | Status |
|---|---|---|---|---|
| Task / Session | Durable valid lifecycle | Invalid identity/revision rejected | H1/H3/H4 | OPEN |
| Provider Tool | Valid correlated Tool call | Invalid schema/adapter rejected | H1/H3/H4 | OPEN |
| Observation | Valid AX result and target | Invalid Application/Target rejected | H1/H2/H4 | OPEN |
| Visual Evidence | Consented exact-target capture | No consent/TCC denial/mismatch blocks capture | H2/H4 | OPEN |
| Vision | Exact API/Ollama policy path | Unsupported model/destination fails closed | H2/H4 | OPEN |
| Approval | Exact Operation/digest approved | Reject/stale/digest mismatch blocks dispatch | H1/H3/H4 | OPEN |
| Action | Current catalogue-supported Action | Out-of-catalogue Action rejected | H1/H3/H4 | OPEN |
| Verification | Independent postcondition + evidence | Provider claim alone rejected | H1/H3/H4 | OPEN |
| Feedback | Result returns to same Provider | Mismatched/replayed feedback rejected | H1/H3/H4 | OPEN |
| Cancellation | Stops remaining side effects | No continuation after cancellation | H1/H4 | OPEN |
| Recovery | Durable valid state recovered | Unknown side effect is not replayed | H1/H4 | OPEN |
| Privacy | Only consented bounded disclosure | No image/secret/context leakage | H2/H4 | OPEN |
| Completion | Backend attestation from verified state | Model/Desktop completion claim rejected | H3/H4 | OPEN |

---

## 9. Safe test data and cleanup

- Use a disposable macOS user account where practical and a harmless test application/window.
- Use a unique random marker containing no personal or production information.
- Use a dedicated test Provider configuration/credential reference. Never place credential values in shell arguments, environment dumps, logs, screenshots or this document.
- Do not use production files, real customer data, personal messages, private browser tabs or sensitive documents.
- Do not save raw screenshot bytes or full AX/window content as evidence.
- At completion, close the test application, revoke one-shot visual consent if applicable, terminate disposable Tasks/Sessions through supported lifecycle APIs, remove only the test artifacts created by this run, and verify no test image or secret remains in logs/history/telemetry.
- Preserve audit/evidence records required by the project, but sanitize them before commit. Never delete unrelated user data or persistent production history.

---

## 10. Evidence record template

Create one record per test case in the validation evidence package. Reference this runbook from `docs/history/VALIDATION_LOG.md`.

```text
CU-H Gate / Case ID:
Date/time (with timezone):
Repository:
Branch:
Full source SHA:
Working tree clean (yes/no):
macOS version/build + architecture:
Python / Flutter / Dart / Xcode versions:
Provider class / adapter / protocol:
Model ID:
Sanitized endpoint origin/path:
Task / Request / Session / Operation IDs (as applicable):
Target application + responsible process identity:
Preconditions:
Command or manual procedure:
Expected result:
Observed result:
Test count / exit code / duration (if applicable):
Sanitized evidence reference:
Privacy review (no raw image/secret/private content):
Status: PASS / FAIL / BLOCKED / NOT APPLICABLE
Failure classification / corrective batch:
Operator:
```

Evidence must be reproducible and attributable to the exact source SHA. Store no raw images, API keys, tokens, authorization headers, private AX trees, complete private prompts or sensitive application content.

---

## 11. Final acceptance and documentation synchronization

CU-H is **PASS** only when all of the following are true:

1. H0 readiness is complete and no required CU-A…CU-G prerequisite remains open.
2. All required H1 local Backend, Flutter/Desktop and macOS XCTest suites passed on the final source SHA; Ruff/compile checks passed.
3. All required H2 macOS TCC, responsible-process, AX, ScreenCaptureKit, Provider Vision and WebView checks passed with sanitized evidence.
4. H3 completed a real controlled Task through Observe → Propose → Approve → Execute → Verify → Feedback → Complete, with authoritative Backend evidence.
5. H4 failure/security/recovery scenarios produced their required outcomes.
6. No Approval, Action authorization, Session identity, cancellation, target scope, privacy or verification bypass occurred.
7. Unsupported capabilities remain fail-closed and the Action Catalogue has not been broadened by CU-H.
8. Evidence is recorded in `docs/history/VALIDATION_LOG.md` and reviewed for secret/image/privacy leakage.
9. Project status is synchronized in `docs/00_PROJECT_CONTEXT.md`, `docs/history/CHANGELOG.md` and `MYAGENT_PROJECT_CONTEXT_UPDATED.md`; update `docs/03_ARCHITECTURE_DECISIONS.md` only if a genuine architectural decision/status change is required.

A GitHub Actions result, one unit test, one successful Task, or a Provider completion message is never sufficient for overall ADR-080 PASS.

### Final disposition

| Gate | Final state | Evidence reference | Reviewer |
|---|---|---|---|
| H0 | IN PROGRESS / BLOCKED | H0 refresh addendum + `docs/history/VALIDATION_LOG.md` | — |
| H1 | NOT STARTED | — | — |
| H2 | NOT STARTED | — | — |
| H3 | LOCKED | — | — |
| H4 | LOCKED | — | — |
| **ADR-080 / CU-H** | **NOT ACCEPTED** | — | — |

**Current decision:** This document defines the execution contract only. It does not claim that CU-H, any live runtime gate, or ADR-080 has passed. H3/H4 remain locked until H0–H2 and CU-A…CU-G prerequisites are independently accepted.


---

## 2026-12-03 — ADR-080 CU-H H0 refresh against current main (BLOCKED; SOURCE REVIEW ONLY)

**Current baseline:** `main` at `07c2db4969f78c93d388d2422a414bb702f0f532`. This supersedes the earlier H0 baseline SHA; all local/runtime gates remain unproven.

**Current source findings:** CU-C now has a registered read-only `observe_application` Tool, Task-manifest-bound target authorization, AX handler composition and same-Provider continuation source. TaskRunner derives a postcondition manifest only for exact supported app intents when the caller supplies none; unknown targets remain unverifiable. Desktop Computer Use for eligible Local Ollama and API Providers now enters TaskService/TaskRunner rather than the legacy inference-only proposal path, and `awaiting_computer_use` is a recognized non-terminal polling state. TaskRunner derives a manifest only for exact supported simple app intents; compound tasks do not receive weaker inferred success criteria. The production Task Tool Registry defaults to only `observe_application` and `propose_operation`; CU-F Workspace Tools/tests are excluded. Desktop selection requires one text-capable Provider on a reviewed protocol adapter; exact-model Tool declarations are optional and can only narrow the Backend-owned Task Tool Registry ceiling. Observation Task manifests explicitly declare `required_tool=observe_application`; only those Tasks require a durable successful AX Tool event for the exact manifest target, followed by independent focus verification. Focus-only Tasks do not authorize AX content reads. Local validation and live macOS/Provider acceptance remain pending. CU-D proposal scope remains bounded to application launch/focus. CU-E existing feedback/recovery plus the new observation continuation source are not yet validated together on latest main. CU-F production Workspace mutation remains disabled and must stay closed. CU-G focused 31-test/static evidence does not close live API Vision, Ollama or authenticated WebView runtime acceptance.

**T4 source-integrity follow-up:** the malformed diagnostic insertion in `provider_fresh_thread_adapter.dart` has been repaired on main by `96e914cc98921c8812ca126633d26b7262770ff3`. Current source inspection confirms one adapter class, one profile class, one diagnostic helper and one `establishFreshThread` implementation. The diagnostic tests and Flutter analyzer/tests have not been rerun after this correction; the earlier 63-test PASS predates the diagnostic change and cannot be reused.

**Intervening current-main scope:** the latest range also contains Offline Runtime/XPC Worker service/client changes and shared RunnerTests changes. Current-revision Runner XCTest remains mandatory; no source-only or prior test result substitutes for it.

**Execution evidence:** no local shell command, Backend test, Ruff, compileall, Flutter analyze/test, Xcode build/XCTest, Provider request, TCC/AX/ScreenCaptureKit probe or Computer Use Task was run in this repository-only environment. Local working-tree cleanliness, developer toolchain, configured Provider and responsible-process permission state remain unknown.

**Gate disposition:** H0 **IN PROGRESS / BLOCKED**; H1/H2 **NOT STARTED**; H3/H4 **LOCKED**; ADR-080/CU-H **NOT ACCEPTED**. This refresh is a source/readiness review only, not a PASS.

---
## 2026-12-04 — ADR-080 CU-I.3 structured-output source integration (LOCAL VALIDATION PENDING)

The earlier planning-only CU-I status is superseded for CU-I.1/CU-I.2 and the CU-I.3 source slice: strict OpenAI Chat Completions structured-output mode is now wired behind explicit trusted computer_use_tool_mode=structured_output configuration. Native remains the default. The route reuses the existing Session-bound capability lease, ProviderToolTurn, DynamicHTTPProvider, provenance-bound response ingress and Request-bound admission. No mediator, alternate dispatcher, Tool executor or approval authority is added.

This is source integration only. Developer-local regression/lint/compile validation and live Provider/macOS acceptance have not been performed for CU-I.3. CU-H remains OPEN and its full runtime acceptance gates are unchanged.

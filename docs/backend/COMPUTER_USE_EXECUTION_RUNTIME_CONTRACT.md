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

## 2026-11-05 — ADR-073 execution opt-in focused local validation (DEVELOPER-REPORTED PASS)

- `python -m unittest tests.test_computer_use_execution_config tests.test_computer_use_execution_use_case tests.test_computer_use_approval_api -v`: **40 tests passed, 0 failures** (4 execution-config, 16 execution-use-case, 20 approval API).
- `python -m compileall agent api tests`: completed cleanly.
- Combined with the earlier developer-reported Flutter `flutter test test/native_inference_service_test.dart`: **33/33 PASS**.
- These results validate the default-off macOS opt-in helper and focused Backend execution/approval contracts. They do not validate packaged-app TCC permissions or live OS Action execution. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset; do not claim end-to-end acceptance.

---

> **2026-11-05 — ADR-073 controlled execution opt-in (SOURCE UPDATED; LOCAL VALIDATION PENDING):** The API's execution composition now reads a dedicated `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED=true` operator setting through a strict helper. The setting is effective only on macOS; unset, malformed/truthy-alternative values and non-macOS platforms remain disabled. It is deliberately not a remote API toggle. Keep it unset until packaged-app Accessibility/Automation TCC and local end-to-end acceptance pass. This does not assert TCC readiness or authorize arbitrary actions.

> **2026-11-05 — ADR-073 execution-gate reporting alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING):** Backend API responses now derive `execution_enabled` from the composed `ComputerUseExecutionUseCase.enabled` property instead of repeating a hard-coded false value. Desktop accepts either boolean gate state while continuing to require authenticated, typed execution responses. The API composition remains explicitly `enabled=False`; this change does not activate OS execution. Regression coverage checks the read-only gate property and the Desktop enabled-response contract. Local Backend/Flutter tests and macOS E2E remain pending.

> **ADR-072 contract extension (2026-11-02):** This existing trusted execution runtime is the foundation for bidirectional Computer Use. Computer → selected Provider data ingress and selected Provider → Computer data egress remain inside this same approval/execution boundary; they do not introduce a parallel runtime. See `docs/backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md`. CU-BD-02 envelope/store and the CU-BD-03A layout-independent Unicode text source slice are now present; CU-BD-03A local validation and live macOS verification are pending, and binary/document/provider transfer is not implemented. Keep `enabled=False` and `execution_enabled=False`.

---

## 2026-11-01 — READ_SCREEN managed cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- `MacOSScreenObservationAdapter` injects the shared ProcessManager into `MacOSScreenObserver`; `screencapture` runs as a non-shell managed child process scoped by the current Action request ID.
- The observer raises a dedicated cancellation signal only when ProcessManager reports a cancelled helper; `MacOSComputerAdapter` maps it to `ComputerUseResult(cancelled=True)`. The authenticated proposal cancellation route now permits READ_SCREEN.
- Temporary screenshot files are still removed in `finally`. A terminated capture does not establish whether a screenshot was fully produced or whether other effects occurred; execution outcome remains unknown until persisted by the original worker.
- New tests are pending local validation. This does not enable OS Action execution.

## 2026-11-01 — Authenticated managed-process cancellation endpoint (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added `POST /api/v1/computer-use/proposals/{proposal_id}/cancel`, protected by the router's Local Desktop bearer-auth dependency.
- The route accepts only a proposal already in `executing`, revalidates conversation/request ownership, `computer_use_enabled` and `computer_use_execution_admitted`, then delegates to the trusted `ComputerUseEngine.cancel(request_id)` boundary.
- Current supported cancellation surface is deliberately narrow: launch_application, focus_application, click, type_text and press_key, where the injected ProcessManager owns the helper process. READ_SCREEN and other actions return unsupported; no generic thread cancellation is claimed.
- `cancellation_confirmed` means a tracked helper process group was observed stopped. It does not prove that no side effect occurred before termination. `cancellation_unconfirmed` does not change the execution result. In both cases the outcome remains unknown until the original worker persists its terminal result; automatic retry/replay remains prohibited.
- ProcessManager returns zero without recording a cancellation tombstone when no child process is tracked, avoiding stale request-ID markers. A caller may retry while the helper is active; cancellation is not queued for future processes.
- API and ProcessManager regression tests added; local validation pending. Execute composition remains disabled (`enabled=False`).

## 2026-11-01 — Request-scoped macOS process cancellation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- `ActionRequest.request_id` carries the parent request identity into `ComputerUseActionExecutor`; a ProcessManager context is installed only for the duration of that trusted Computer Use dispatch and reset in `finally`.
- The injected MacOSComputerAdapter delegates cancellation to the same ProcessManager used by the Workspace TerminalProcessBoundary. Managed AppleScript click/key helpers, the Swift/CoreGraphics Unicode text helper, and application helper processes are registered under the parent request ID and can be terminated by process group.
- ProcessManager cancellation reports the number of child processes whose termination was confirmed after wait; a request with no tracked process does not report successful termination. This boolean/count is not proof that an OS side effect did not occur before termination; execution result remains conservative.
- This is a lower-level adapter/process capability only. The current RequestStateManager refuses cancellation after durable execution admission, and no API route yet connects a post-admission cancellation request to `ComputerUseEngine.cancel`. READ_SCREEN observer cancellation also remains unimplemented. These are explicit integration gates; do not advertise end-to-end active cancellation.
- Added local regression tests; validation pending. API execution remains `enabled=False` and OS Action execution remains disabled.

## 2026-11-01 — Batch C composition and policy alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- AgentContainer now injects the existing ProcessManager and WorkspaceManager into MacOSComputerAdapter, so its optional RUN_PROCESS implementation is backed by the Workspace-rooted TerminalProcessBoundary rather than an unconfigured adapter.
- The Chat Computer Use policy allowlist now contains only the six currently permitted non-destructive actions. CLOSE_APPLICATION remains destructive and RUN_PROCESS remains policy-disabled; adapter implementation/capability alone does not grant authority.
- Added focused composition/policy tests covering dependency identity and fail-closed policy decisions. Tests and compileall have NOT been run locally. API execution remains `enabled=False`.

## 2026-11-01 — Batch B source update (LOCAL VALIDATION PENDING)

- Local Ollama/GGUF Computer Use requests are now bound to the canonical RequestStateManager after the request ID is confirmed to belong to the supplied conversation. Registration is idempotent only for the same provider/prompt and a still-created, opted-in request; it does not upgrade ordinary requests or reopen cancelled/terminal requests.
- Request identity creation and Local Computer Use registration share the admission lock. Duplicate request IDs are rejected instead of overwriting an existing lifecycle record. A Local request in the initial created state can be cancelled through the existing request manager lifecycle.
- Execute API now includes the explicit `execution_enabled: false` field required by the Flutter fail-closed DTO.
- Added focused regression tests for persisted/idempotent Local registration, collision/cancellation rejection, conversation ownership and Execute response shape.
- Local tests, compileall, Flutter tests/analyzer and runtime checks have NOT been run in this environment. This source update is not validated. API composition remains `enabled=False`; no OS Action can execute.

# CU-04C — Computer Use Trusted Execution Runtime Contract

> **Repository status correction (2026-11-01):** Earlier statements in this contract that the use case is not wired or that Execute/Status endpoints do not exist are superseded. Current Source includes AgentContainer composition and authenticated Execute/Status routes. The API constructs the use case with `enabled=False`; OS execution remains disabled. See `docs/history/COMPUTER_USE_FULL_REPOSITORY_AUDIT_2026-11-01.md` for the full source inventory and remaining integration gaps.


**Status:** CONTRACT + EXECUTION USE-CASE/COORDINATOR + AGENTCONTAINER/FASTAPI ROUTES IMPLEMENTED — API EXECUTION DISABLED; LOCAL VALIDATION STATUS IS RECORDED IN VALIDATION_LOG  
**Prerequisites:** CU-03 proposal/review path; CU-04A one-time approval claim state machine; CU-04B local Desktop caller authentication  
**Product invariants:** Local execution · Selected provider/model only · Every Action separately approved

## 1. Repository findings (main)

The current repository contains:

- `backend/agent/computer_use/approval_store.py`: durable JSON proposal records, digest binding, expiry, idempotent decision handling, one-time `approved → executing` claim, execution-ID-fenced terminal result persistence, and startup recovery of interrupted executions to `unknown`.
- `backend/agent/computer_use/engine.py`: policy/capability validation and delegation to an injected `ComputerUseAdapter`.
- `backend/agent/actions/executor.py` + `validator.py` + `registry.py`: canonical Action validation and registry dispatch.
- `backend/api/computer_use_approvals.py`: authenticated proposal create/list/decision/auth-check plus Execute and execution-status routes. The Execute route is composed with the use case disabled, so it cannot dispatch OS Actions.
- `backend/agent/computer_use/adapter.py`: trusted adapter abstraction; unsupported adapter fails closed; base cancellation currently returns false.
- `backend/agent/computer_use/macos_adapter.py`: macOS adapter for application, screen, pointer/keyboard and bounded process operations. Its synchronous OS calls and cancellation behavior need explicit runtime integration/verification.
- `backend/agent/computer_use/orchestration.py` and `workflow.py`: sequential multi-step workflow execution through ActionExecutor. This is not a valid Chat execution primitive because an approval must authorize one Action only.
- `backend/agent/computer_use/terminal.py`: Workspace-rooted process boundary allowing only `flutter` and `dart`; it is not a general Chat process authority.
- `backend/agent/execution/request_worker.py`: bounded request concurrency, pending limits, timeout and cancellation lifecycle for the general request pipeline; it is not yet an execution coordinator for a claimed Computer Use proposal.

A disabled-by-default use case connects approval claim → canonical ActionExecutor → ComputerUseEngine → trusted adapter → finish_execution. It is constructed through AgentContainer and exposed through authenticated Execute/Status API routes; the API composition passes `enabled=False`, so OS dispatch remains disabled.

## 2. Trust and authority model

The only permitted caller is the authenticated native Desktop client through the existing `require_local_desktop_client` dependency. WebView/provider content is untrusted and must never receive the Bearer token or invoke the runtime directly.

The Backend is responsible for resolving the persisted proposal. An execute request must not supply or override action name, parameters, provider/model identity, timeout, destructive classification, adapter identity, or execution policy. These values come only from the stored, digest-bound record and trusted configuration.

The platform adapter is injected by trusted application composition. Provider output must never choose, instantiate, or reconfigure an adapter.

## 3. Single-Action execution sequence

```text
Authenticated Desktop
  → execution admission
  → resolve proposal + parent request/conversation
  → cancellation/expiry/identity checks
  → atomic one-time approval claim (persist executing)
  → reconstruct one canonical ActionRequest
  → ActionExecutor / ActionValidator / ActionRegistry
  → ComputerUseEngine policy + capability validation
  → injected trusted platform adapter
  → persist terminal result with execution_id fence
  → sanitized response
```

The runtime MUST execute exactly one Action per proposal. It MUST NOT pass an approved Chat proposal into `ComputerUseExecutionOrchestrator`, `IDEWorkflowComposer`, or any multi-step/batch workflow. A subsequent Action requires a separate proposal and explicit user decision.

## 4. Claim, idempotency and crash semantics

- Claim is performed immediately before dispatch and persists `executing` before any OS side effect.
- Digest and request/conversation/provider/model identities must match the stored proposal.
- Concurrent claims must yield exactly one winner. A second request must not dispatch the Action.
- The internal execution ID is a fencing token for result persistence and must never be exposed to the Desktop client.
- A repeated API call after a successful/failed terminal result returns the stored terminal result; it must not execute again.
- A process restart while a record is `executing` leaves it `unknown`; unknown is never automatically retried or replayed.
- A timeout, lost response, or process crash after dispatch may mean the side effect occurred. The runtime must report `unknown` unless it can prove the operation did not start or was terminated before side effects.
- Existing JSON store is single-process only. Until replaced by a cross-process transactional store, the application must enforce one Backend worker/process for the approval directory.

## 5. Cancellation and deadlines

Cancellation before claim prevents execution. Cancellation after claim is best-effort and must be propagated to the exact adapter/process operation. A coroutine cancellation or HTTP disconnect is not proof that a synchronous OS call stopped.

The coordinator must own a bounded task handle, action deadline, concurrency slot and cancellation state. FastAPI integration must not block the event loop. Moving work to a thread is not sufficient unless the underlying operation has a real cancellation/termination strategy.

The adapter must distinguish cancellation requested from termination confirmed. The current base adapter returns false for cancellation; a macOS implementation and tests are prerequisites before advertising cancellation support.

The current approval store terminal outcomes are `succeeded`, `failed`, and `unknown`. A distinct `cancelled` terminal status must not be added casually: define whether it means confirmed no-side-effect termination, update schema/validation/recovery, and add migration/regression coverage. If the result is uncertain, use `unknown`.

## 6. Observation and verification

A separate `read_screen` action is itself an OS observation and requires its own proposal and approval. Do not silently capture screen content as a hidden verification step. Any product-level verification strategy must be explicit about which observations are included in an approved Action and which require separate approval.

Result payloads must be bounded and sanitized. Screen bytes, arbitrary process stdout/stderr, application content, credentials and other sensitive data must not be returned or logged by default. The result contract should expose only the minimum structured status needed by the UI.

## 7. Failure modes and required tests

- expired, rejected, cancelled, malformed or digest-mismatched proposal;
- parent request cancellation racing execution admission/claim;
- wrong conversation/provider/model/request identity;
- two concurrent execute requests for the same proposal;
- adapter validation rejection and unsupported platform;
- adapter exception, malformed result, timeout and confirmed cancellation;
- cancellation requested but operation continues;
- Backend restart before claim, after claim/before dispatch, during dispatch and after side effect/before result persistence;
- duplicate client retry after success, failure, unknown and lost HTTP response;
- corrupt/oversized approval records and store capacity exhaustion;
- single-process deployment guard;
- Workspace Computer Use regression and proof that Chat execution does not acquire implicit Workspace authority.

## 8. Implementation gates

1. Define the typed execution request/result and terminal state semantics.
2. Implement a single execution use case/coordinator; keep API handlers thin.
3. Reconstruct the canonical Action from persisted proposal data and dispatch only through ActionExecutor.
4. Add an authenticated execute/status API without exposing internal execution IDs.
5. Implement truthful macOS cancellation/termination reporting and non-blocking dispatch.
6. Add store/API/concurrency/restart tests and Desktop integration tests.
7. Run local Backend and Flutter tests, macOS Debug build and controlled macOS success/failure/timeout/cancellation/restart scenarios.
8. Keep the feature disabled until all required local evidence passes.

## 9. Explicit non-goals

No arbitrary shell or executable; no provider-selected adapter; no multi-Action/batch execution; no automatic retries/replay; no privilege escalation or permission bypass; no Workspace-rooted implicit authority; no claim of cross-platform support without a validated adapter on that platform.

This contract describes the intended safety boundary and current runtime implementation. Execute/Status routes and the disabled use case are present; this does not mean OS execution is activated.


## 10. First implementation slice — disabled typed use case

The initial Backend slice now exists in:

- `backend/agent/computer_use/execution_models.py`: immutable typed request, status enum and sanitized result DTO.
- `backend/agent/computer_use/execution_coordinator.py`: bounded active-plus-pending capacity lease and thread dispatch. A timed-out worker retains its slot until the underlying thread actually exits.
- `backend/agent/computer_use/execution_use_case.py`: persisted proposal lookup, identity and digest recomputation, parent request/conversation binding and cancellation checks, request-level Computer Use opt-in, one-time claim, server-side Action reconstruction, canonical `ActionExecutor.execute()` dispatch, and terminal result fencing.
- `backend/tests/test_computer_use_execution_use_case.py`: direct unit coverage including canonical ActionExecutor integration, replay prevention, digest/identity mismatch, cancellation, timeout and conservative unknown outcomes.

Safety properties of this slice:

- `enabled=False` is the default. The use case is constructed by `AgentContainer` and the authenticated FastAPI Execute/Status routes are present. The current API composition explicitly keeps execution disabled; no OS Action is dispatched.
- The public result DTO exposes only proposal ID, coarse status and a bounded result code. It does not expose the execution ID, Action result data, screen bytes or arbitrary adapter messages.
- Adapter false results, worker exceptions and timeouts become `unknown` because the current adapter contract cannot prove that no side effect occurred.
- A timeout does not cancel the worker thread. Its capacity lease remains held until actual worker completion, preventing unbounded orphan work.
- The use case verifies that the parent request still belongs to the digest-bound conversation and that its persisted `computer_use_enabled` flag is true. A second conversation/request eligibility and cancellation check occurs after claim and before dispatch. `RequestStateManager` currently has no atomic cancellation/admission transaction, so a narrow race remains; the feature stays disabled until that lifecycle race is closed or explicitly accepted with a stronger synchronization boundary.
- Dispatch is synchronous from the use-case caller's perspective. Any future async API must call it off the event loop (for example via a managed worker thread) and must not treat request disconnect as OS-operation cancellation.

This is a bounded source implementation only. It has not been locally executed or validated. Do not enable it or expose it through an API until direct Backend tests and the remaining cancellation, lifecycle and macOS acceptance gates pass.



## 2026-11-02 — Execution result and observation payload update (SOURCE UPDATED; LOCAL VALIDATION PENDING)

The durable approval record now stores a bounded JSON object in `execution_result_data` alongside the terminal status, result code and execution timestamps. The result payload is limited to 9 MiB after canonical JSON encoding, is accepted only as an object, and is fenced by the same execution ID as the terminal transition. Idempotent terminal writes must match status, result code and result data. The trusted use case forwards `ActionResult.data` only for a confirmed successful Action; uncertain outcomes do not publish unconfirmed adapter data.

The Execute and Status responses expose the execution ID, result data and timestamps for the authenticated local Desktop client. The Desktop proposal card renders structured result fields and displays a PNG READ_SCREEN observation when its payload is present. This is a local authenticated API surface, not a public internet API.

The result payload may contain sensitive screen content. It must remain behind the existing local Desktop authentication boundary, must not be written to logs, and is retained in the durable approval JSON record until the existing record-retention policy removes it. The 9 MiB bound is a storage/transport ceiling, not permission to capture arbitrary content. READ_SCREEN remains a separately proposed and approved action.

New store tests cover result-data persistence across store reconstruction and reject non-object or oversized payloads. These tests, the execution-use-case/API tests, Flutter widget tests, format/analyzer, compileall and full suites are **LOCAL VALIDATION PENDING**. Execution remains disabled in API composition (`enabled=False`).

## 11. macOS managed cancellation and post-action verification

The canonical ComputerUseActionExecutor binds the persisted parent request_id into the ProcessManager request context before entering ComputerUseEngine. macOS helper processes (osascript, open, and screencapture) must use that injected shared manager; a helper launched outside this boundary is not eligible for a confirmed cancellation response.

The authenticated proposal cancellation route revalidates the persisted proposal, its conversation and the admitted parent request before calling ComputerUseEngine.cancel(request_id). ProcessManager.cancel targets only the process group registered under that exact request ID, sends SIGTERM, escalates to SIGKILL after the bounded grace period, and reports a positive count only when the tracked root process is observed terminated. The API's cancellation_confirmed means helper termination was confirmed; it never means an OS side effect was rolled back. The execution worker remains the sole writer of the durable terminal outcome, which stays unknown when a side effect may already have happened.

Application operations now return explicit verification metadata:
- launch_application: System Events confirms the named process exists.
- focus_application: System Events confirms the named process is frontmost.
- close_application: System Events confirms the named process no longer exists.
- click, type_text, and press_key: successful osascript exit is reported only as helper_completed; the adapter does not claim the UI effect was observed.

For all three pointer/keyboard Actions, the immutable approved parameters must include an exact \`target_application\` process name. The macOS adapter resolves exactly one matching System Events application process, requires it to be frontmost, dispatches the event through that process object, and returns its positive PID as bounded verification metadata. Missing, ambiguous or non-frontmost targets fail closed. This confirms the target precondition only; it does not assert the resulting UI effect. The target name is part of the proposal digest; no implicit screenshot/OCR verification is permitted.
- read_screen: remains a separately proposed and approved observation. No implicit screenshot, OCR, or hidden screen read is used to verify another Action.

A failed or unavailable application-state check fails closed and must not be converted to a successful Action. Verification data is bounded structured metadata; it must not contain screenshot bytes, arbitrary app content, or credentials. The local regression target tests.test_macos_computer_use_verification covers application-state verification and request-correlated process cancellation. Local macOS permission and live-app behavior still require developer validation. The API feature remains disabled.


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



## 13. Trusted execution of an admitted Operation Action

The internal `OperationActionExecutionUseCase` consumes only an Action ledger entry already in `admitted` state and the exact persisted `RequestStateManager` Operation/Action fence. It must not accept a Provider/client descriptor or reconstruct scope from caller fields.

Execution requirements for the current application-only slice:

1. Re-load the Operation from the durable store and bind approval ID, Operation digest, request ID and conversation ID.
2. Require the RequestState to remain `awaiting_computer_use`, Computer Use enabled, and the exact Operation ID + Action ID fence to be active.
3. Rebuild the descriptor from the durable Operation, current effective engine policy, trusted request state and canonical User intent; compare every descriptor field to the durable ledger entry before dispatch.
4. Dispatch exactly one canonical `ActionRequest(name="computer_use")` through `ActionExecutor` → `ComputerUseEngine` → the registered platform adapter. The current fixed Action timeout is 30 seconds and the coordinator permits one in-flight execution with no pending queue.
5. After dispatch, independently re-query the target application state through the trusted macOS adapter. The read-only `ui.accessibility/verify_application_state` evidence must be request-owned, complete, locally sourced, digest-checked and fresh; helper success or Provider output is not a postcondition attestation.
6. Persist `succeeded` or `failed` only from a verified postcondition. Missing, stale, malformed or unavailable evidence yields `unknown`.
7. Persist the terminal ledger outcome before releasing the exact Action fence. If the outcome write or fence release fails, retain the remaining fence. An unexpected ActionExecutor exception marks the ledger `unknown` and retains the fence because termination is not proven.
8. A verified Action success leaves the parent Operation `executing`; only a separate Operation-level verifier may call the existing terminal attestation store method.

The AgentContainer factory is internal and defaults `enabled=False`. No HTTP endpoint is exposed by this slice. The process gate remains controlled by explicit local macOS operator opt-in; API/Provider payloads cannot change it. Only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION` are currently executable through this Operation path.


**Idempotent execution retry:** the executor resolves the durable Action ledger entry before requiring a live request Action fence. If that entry is already `succeeded`, `failed` or `unknown`, it returns the stored terminal status as a read-only replay and never dispatches again. A non-terminal `admitted` entry still requires the exact active request fence.


## Durable Operation evidence persistence

The internal Operation Action executor now persists each independently verified Action receipt to OperationEvidenceStore before recording a verified terminal Action outcome. The store is rooted beside the Operation records (approval_store.base_path/operation_evidence) and uses immutable per-Operation evidence records with exact Operation/request/conversation/Action/digest bindings.

The evidence payload is bounded to 1 MiB; each Operation is bounded to 128 records. Atomic same-directory writes, file fsync and read-time digest verification are required. The durable Action ledger stores the opaque evidence_id only after the evidence record is committed. If the evidence reader or durable write fails, the executor records unknown and does not claim a verified outcome.

This is an instance-local storage lock, not cross-instance or cross-process coordination. Evidence content remains untrusted. Global capacity is 10,000 records / 256 MiB; each Operation is limited to 128 records and each payload to 1 MiB. No terminal Operation verifier, HTTP route, API exposure or default execution enablement is added. See COMPUTER_USE_OPERATION_EVIDENCE_STORAGE.md.

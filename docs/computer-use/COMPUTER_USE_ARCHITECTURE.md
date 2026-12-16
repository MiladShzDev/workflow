## 2026-12-16 — Task-bound read-only observation scope separated from completion criteria

TaskPostconditionManifest v2 carries a separate canonical `observation_targets` array. TaskRunner derives it only from an exact, explicitly named application in a supported compound interaction directive. The immutable Request-bound resolver authorizes `observe_application` only for those exact bundle IDs. The array is covered by the manifest digest but does not create Task postconditions: a Task with observation targets and no independently verifiable postconditions remains `unverifiable` for completion.

The Persian launch → focus the same named application window → type form is now recognized for exact TextEdit target binding. This permits the read-only AX observation prerequisite and same-target focus intent only. It does not add a TYPE_TEXT Tool/Action, grant typing/click/key authority, create an Operation, or bypass per-Operation approval. Legacy manifest v1 remains accepted under its original required-Tool postcondition rules. Local validation is pending.

## 2026-12-09 — CU-J Visual Grounding and Input Orchestration architecture amendment

ADR-139 and the CU-J amendment to the canonical Computer Use Session Contract establish the next extension of ADR-080. This is an additive integration plan, not a parallel runtime.

**Reuse confirmed in source:** request-owned AX observation/snapshots; ScreenCaptureKit Runner bridge; one-shot capture ledger; bounded VisualEvidenceStore; ObservationToolResultAssembler; OperationTargetResolver; existing Session/Provider Tool/Operation/approval/execution/verification lifecycle; ActionProtocol/ActionValidator/ActionExecutor/ComputerUseEngine; macOS input boundary and native helper.

**Current production limits:** Provider Tools include `observe_application` and `propose_operation`; the latter admits only one application target and one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action, with visual capture/disclosure disabled. The production Action descriptor catalogue contains only launch/focus. Candidate click/key/text/visual-click descriptors are not production authorization. The native visual click candidate is limited to a point mapped to a unique AX checkbox. The current input boundary/helper is not a general mouse/keyboard scheduler. No logical multi-pointer registry or input scheduler was found.

**Design decision:** AX-first observation with optional Operation-consented one-shot visual evidence; local OCR and exact CU-G Vision adapters may be added within current evidence ownership and consent boundaries. Multiple logical pointer contexts are supported as planning/target lanes, while actual native input is serialized whenever cursor, keyboard, focus or window state is shared. Multiple simultaneous physical macOS cursors are not assumed. All mutation continues through ADR-080's existing approved Operation and trusted Action execution path.

**Task plan:** `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md` (CU-J.0–CU-J.8). Source implementation and local/macOS acceptance have not started by this documentation amendment.

---

## 2026-12-08 — Installed application identity resolution

Application launch identity resolution now uses the exact Backend in-memory installed-app catalog in addition to the small canonical alias set. The catalog is refreshed from local macOS bundle metadata on each Desktop launch. Semantic intent binding and the macOS adapter share the same resolver; known installed names become bundle IDs, and duplicate display-name matches fail closed. This does not change the Computer Use Action/approval/execution contract. The legacy Running Applications Diagnostic is separate and is not a source of startup catalog data. Local validation remains pending.

---

## 2026-12-06 — Local GGUF Computer Use transport amendment (ADR-138)

Local GGUF Computer Use proposals now use ordinary text completion on the existing unmodified llama-server. Backend projects the trusted negotiated Tool names and closed argument contracts into bounded prompt text; it does not depend on engine-side constrained JSON generation. Model output remains untrusted and is independently parsed and validated by the existing Provider Tool response adapter and trusted Registry, then admitted through Request-bound ProviderToolResponseIngress. The existing consumer, Operation approval and Action execution path is unchanged.

This is a proposal transport capability, not a new execution authority. Invalid, unnegotiated, malformed or stale intents fail closed. WebView remains unsupported. Source is committed; developer-local validation and live Gemma 3 4B IT completion are pending. Canonical decision: ADR-138; protocol: `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

The native route's canonical composition remains `ProviderToolCapabilityProfileResolver` → closed adapter pair registry → `ProviderToolTurnContext` → `ProviderBridge` → provenance-bound response ingress → Request-bound admission → RequestWorker → `TrustedProviderToolConsumer`. CU-I.2 adds four-protocol regression coverage at request projection/response ingress and preserves existing transport and consumer tests. No new dispatcher, Tool Registry, admission store or execution boundary is introduced. Local validation remains pending; CU-H and live runtime acceptance remain open.

---

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

## ADR-080 CU-I.1 — Provenance-bound intent primitive

Added an additive `ProviderToolIntent` contract that wraps the current `ProviderToolCall` without altering native wire decoding or Session event schemas. It binds origin, Request/Session/revision, primary Provider/Model/fingerprint, active interaction, both required task digests, and exact Tool schema identity; mediator-origin requires a separately bound mediator identity/configuration revision. The primitive validates against a trusted active Session and expected authoritative digests but cannot admit or dispatch a Tool. Native ingress integration and all compatibility routes remain pending; no new execution path or authority was introduced.

---

## ADR-080 CU-I.0 — Frozen compatibility/mediator threat model (2026-12-04)

CU-I.0 is DESIGN FROZEN / DOCUMENTATION ONLY. Route precedence: native Provider Tool Calling → strict schema-constrained structured output → explicitly enabled, separately identity-bound mediator → fail closed. Primary Provider/Model remains the immutable conversation destination. Mediator is an untrusted proposer of at most one registered Tool intent and has no execution, approval, Workspace or Action authority. All proposals must enter the existing ingress/admission/trusted-consumer path.

Intent binding requires BOTH the immutable original Request prompt/task digest and a versioned bounded task-projection digest, plus Request/Session/revision, primary Provider fingerprint, interaction slot, route and exact Tool schema version/digest. Mediator additionally binds its own Provider/Model fingerprint, role and configuration revision. Mediator receives only an allowlist-built bounded projection; credentials, unrestricted history, Workspace/filesystem content, raw media and hidden prompts are excluded.

Frozen ceilings: one mediator call and one intent per interaction; 8,192 UTF-8 input bytes including schemas; 2,048 output tokens (or stricter enforceable limit); deadline min(15s, remaining Request deadline); zero automatic retries; cancellation propagation and late-result discard. No silent fallback, free-text extraction, recursive delegation or parallel calls. Existing CU-A through CU-H and execution/approval boundaries are unchanged. No runtime source was changed in CU-I.0.

Full threat table, migration and exit checklist: `CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`.

---

## 2026-12-05 — ADR-080 CU-I.8 shared ingress convergence

CU-I.8 source now routes mediator proposals through the same `ProviderToolResponseIngress` provenance and Request-bound admission seam used by native Provider Tool Calling and strict structured output. The mediator-only ingress reconstructs the intent from the trusted mediator profile and current primary Session before invoking the common canonical validation/admission path. All three routes retain the existing `TrustedProviderToolConsumer`, OperationCoordinator, RequestWorker and TaskRunner continuation; no parallel Tool execution or approval infrastructure is introduced.

Route precedence remains native Provider Tool Calling → strict schema-constrained structured output → explicitly enabled, separately identity-bound mediator → fail closed. The selected primary Provider/Model remains the conversation owner. The mediator remains proposal-only, least-privilege and bounded; it cannot execute, approve, access Workspace or replace the primary identity. Tool Results return only to the exact primary Provider/Model through existing continuation machinery. Arbitrary free-text parsing and silent fallback remain prohibited.

Focused Backend integration regression source now exercises all three routes through real Request-bound admission and the trusted consumer, plus mediator disablement, profile drift, cancellation, deadline, one-shot retry prevention and bounded projection. Source is committed; developer-local pytest/Ruff/compileall and live Provider acceptance are pending. See `CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. CU-I.8 is SOURCE IMPLEMENTED — VALIDATION PENDING; CU-H/live runtime acceptance remains separate.

---

Local Ollama keeps its existing /api/generate inference endpoint. Computer Use Tool calls are routed to the same-origin /api/chat endpoint; Backend validates that the Tool endpoint preserves the Provider origin and expected Ollama path before dispatch.

## 2026-12-04 — Model-agnostic Computer Use eligibility (source committed; validation pending)

Computer Use model eligibility is now based on the exact selected Provider, its text-generation specialty, and a closed Backend wire-protocol adapter—not on a hard-coded model-name allowlist or a manually authored model-specific Tool declaration.

Reviewed Tool transports:
- API: OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent.
- Local: Ollama Chat.

The selected model remains exact and immutable in the Request/Session binding. One selected text-capable model is required. A Vision-specialty model is eligible when it also declares chat or text-generation; API visual inference additionally requires the Provider to declare vision or image-input and use one of the typed Vision protocols. Local Ollama retains its live Vision capability probe before image-bearing dispatch.

When no exact model-keyed computer_use_tool_capabilities entry exists, discovery uses only the Backend-owned Task Tool Registry as the protocol adapter ceiling. An exact model declaration, when present, may narrow that set; it cannot add Tools. The production Registry remains application-only, CU-F Workspace Tools remain excluded, and the Action catalogue, user approval, Backend admission, independent verification, and fail-closed behavior are unchanged.

Local GGUF inference and WebView remain outside the Backend Computer Use Tool transport until dedicated, reviewed Backend adapters are implemented. A GGUF projector is not itself a runnable model or Tool adapter.

**Validation:** source and focused regression tests are committed; local Backend/Flutter tests and live Provider/runtime acceptance have not been run on this revision.


## 2026-12-02 — ADR-080 CU-E code implementation complete

The fixed CU-E implementation requirements in ADR-080 and the scope-lock amendments have been implemented and committed on main. Coverage includes digest-bound verified Operation feedback, same-Provider/Model continuation, bounded data-only feedback projection, atomic Request feedback claims and Worker admission, cancellation/deadline/revision fences, ApprovalDecided(rejected) continuation, and startup/terminal lifecycle recovery.

**Implementation status:** COMPLETE for the fixed CU-E code scope. Tests, Ruff, formatting, static checks and runtime validation were NOT RUN; no PASS or correctness claim is made. This is not an end-to-end ADR-080 acceptance claim and does not imply CU-A through CU-H or live macOS/TCC acceptance are complete.

---


## 2026-12-02 — ADR-080 CU-E feedback event domain validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The common feedback-ledger selector now validates the semantic domains as well as exact field types: OperationVerified/Reconciled candidates require `operation_status` in `succeeded|failed`; ApprovalDecided candidates require `decision` in `approved|rejected`. Invalid older candidates fail the complete ledger and cannot be masked by a valid tail event in live resume or startup recovery.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`; regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
Validation NOT RUN; no PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E exact built-in feedback-ledger proof boundary (SOURCE + REGRESSION; VALIDATION NOT RUN)

Central feedback resume now requires an exact built-in event-ledger list; each event must be an exact built-in dictionary with a built-in string event type and built-in dictionary payload. Candidate Operation identity, Operation status, approval decision and Operation digest are type-checked before equality. A matching feedback projection must be an exact built-in dictionary, and its outcome is type-checked before consent-branch selection.

Startup feedback recovery applies the same structural and candidate-field fences. Malformed ledgers/candidates are rejected without resuming Provider work; independent startup candidates continue. The existing feedback digest, atomic Request claim, Session revision compare-and-claim, final Worker admission and at-most-once/uncertain-submission semantics are unchanged.

Source: `backend/agent/task_runner.py`. Regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.
## 2026-12-01 — ADR-080 CU-E isolate malformed Request snapshots during startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager now filters and deep-copies each candidate Request independently under the existing admission lock. A non-dictionary Request state or ordinary per-candidate deepcopy exception is skipped with metadata-only diagnostics; other valid candidates remain available to the startup feedback scanner. The skipped Request is not modified or resumed, and all valid candidates still pass the independent central Request/Session/event-ledger/digest/lifecycle validation before claim or Worker admission.

Source: `backend/agent/core/request_state.py`. Regression: `backend/tests/test_request_state_response_contract.py`.
Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity); regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and exact-claim cleanup hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed if the Request snapshot needed to confirm a Session-guard rejection's terminalization cannot be re-read. It returns `feedback_request_state_unavailable_after_worker_rejection`, reports `request_terminalized=false`, and logs only Request ID and exception type. The terminalization check is bound to the exact Request ID. After a known pre-registration Worker refusal, TaskRunner now checks the exact Operation ID + feedback digest claim-clear result and distinguishes `feedback_claim_cleanup_rejected` from `feedback_claim_cleanup_unavailable`; neither is treated as a successful release or permission to replay feedback.

Source: `backend/agent/task_runner.py`. Regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py` (three new cases).
Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`; regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup (SOURCE + REGRESSION; VALIDATION NOT RUN)

A refused pre-queued Worker submission may release only the exact durable feedback claim whose Operation ID and feedback digest were submitted. A stale refusal carrying the same Operation ID but a different digest can no longer clear a newer claim. RequestStateManager validates the supplied SHA-256 digest and compares it under the admission lock; TaskRunner passes the digest from the validated feedback projection. Regression source verifies that a mismatched digest preserves the queued claim and the exact digest clears it after a known refusal.

Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`. Regression: `backend/tests/test_request_state_persistence.py`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E pre-approval success-condition compatibility

OperationCoordinator now rejects Task-level proposals before durable persistence unless the success-condition set exactly matches the postconditions of the declared trusted Action types and every condition is supported by the independent terminal verifier. Idempotent retries are rechecked against their persisted envelope. OperationTerminalVerificationUseCase and MacOSComputerAdapter share one immutable mapping for the currently supported application_running and application_focused conditions. This prevents a syntactically valid but semantically unsupported condition from surviving approval and Action execution only to fail during terminal verification. Regression source is committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E trusted postcondition registration validation

The immutable trusted ActionDescriptorCatalogue now validates each postcondition_id against the same canonical machine-identifier grammar used by CU-E feedback (^[a-z][a-z0-9_]{0,127}$). This prevents a trusted extension from registering normalized free-form text that later crosses the Action descriptor / terminal feedback boundary. This is a schema-registration fence only; it does not authorize an Action, add verifier support, or change terminal verification semantics. Regression source is committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers

The Operation feedback builder and persisted-feedback validator now require machine condition identifiers matching `^[a-z][a-z0-9_]{0,127}$`. Natural-language condition values are rejected even if bounded, normalized and covered by a recomputed feedback digest. Trusted Backend catalogue extensions must use the same identifier grammar. Regression source committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening

The continuation prompt distinguishes Backend-validated outcome structure from trust in its text values. All strings and identifiers inside the feedback JSON are explicitly data-only; Provider-authored condition descriptions cannot override policy, bypass approval, replay an Operation or authorize UI mutation. New UI mutation requires a new bounded Operation and separate explicit approval. Regression source committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence

TaskRunner binds pre-queued feedback continuation submission to the exact durable Operation ID and feedback digest. RequestWorker independently checks the exact Request identity, Computer Use enablement, queued Request status, Operation ID, digest and queued claim state before creating an execution task. Invalid claims fail closed before task creation. This strengthens the at-most-once admission boundary without promising exactly-once Provider execution. Regression source committed; tests and static validation NOT RUN. CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E startup feedback claim validation

Startup recovery delegates every durable feedback candidate to the central TaskRunner resume path, even if a Request already carries the same feedback Operation ID. The scanner no longer bypasses feedback digest, claim-state or Request-lifecycle validation. A mismatch fails closed without a second Provider submission. Regression source is committed; tests and static validation were NOT RUN. CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E durable feedback startup recovery (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Backend startup now scans durable non-terminal Computer Use Requests still awaiting approval/continuation, finds the latest feedback-bearing Session event, and routes it through the same TaskRunner identity/digest/deadline/cancellation validation. Request Operation scope release is idempotent, repairing a crash after the Session event commit but before Request-scope release. Existing Request feedback claims suppress duplicate dispatch.

This is at-most-once recovery, not exactly-once Provider execution. A claimed continuation is not replayed after restart if queue acceptance is uncertain; queued/running Request interruption continues through existing fail-closed recovery. No Action or prior Operation is replayed. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests and static validation NOT RUN; CU-E remains PARTIAL.

## 2026-11-30 — CU-D RequestWorker dispatch boundary (PARTIAL; VALIDATION NOT RUN)

The production RequestWorker now consumes exact admitted Provider Tool Calls through the composed `TrustedProviderToolConsumer`. The only registered Tool is the immutable, Backend-authored `propose_operation` schema, intentionally restricted to one application and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; Workspace paths, content bindings, visual capture, remote disclosure and arbitrary Actions are excluded. The trusted `OperationCoordinator` creates only a pending user-approval Operation and binds its exact ID to the Request's `awaiting_computer_use` state. RequestWorker closes the matching Session interaction and iteration and does not terminalize that approval-waiting Request.

If the consumer is absent, or the receipt/schema/handler/Operation binding fails, the existing fail-closed rejection path remains. No Action execution authority is added. Tool Result feedback to the Provider is not implemented; CU-E remains separate. `observe_application` is not registered because trusted Backend application-target authorization is not yet composed. Regression source added; validation NOT RUN.

---

## 2026-11-30 — CU-D trusted consumer and Operation proposal source status (PARTIAL)

`trusted_tool_consumer.py` and `operation_coordinator.py` now provide source-level boundaries for admitted-call consumption and canonical Operation proposal persistence. `AgentContainer.build_computer_use_provider_tool_consumer` composes them against a registered approval store. Only explicitly injected handlers matching immutable Registry entries are callable. Operation proposals are text-staged, checked against the trusted effective Action policy, bound to the parent Request's `awaiting_computer_use` state, persisted as pending user-approval records and linked by a Session `OperationProposed` event; no approval or Action execution authority is created. The default Registry remains empty, and RequestWorker still uses the fail-closed no-dispatch path. This is not production Tool dispatch or CU-D acceptance. Validation NOT RUN.

---



**CU-C source status (2026-11-30; validation NOT RUN):** Added `backend/agent/computer_use/observation_tool_result.py` as a bounded, Request-fenced projection seam for the single `observe_application` Tool Result. It correlates the admitted Tool Call with the live Session revision and Request binding; requires the application target to come from trusted Backend authorization; resolves AX snapshots only for their owning Request/Application; projects at most 32 elements while redacting secure/editable and obvious credential/OTP values; and omits process identity fields. Optional visual evidence is resolved only through the exact approved Operation, one-application scope, one-shot Desktop Capture consent and matching Visual Evidence Store ownership/expiry. The result carries opaque references and bounded metadata only—never image bytes—and exposes local/API image-processing consent as `consented_not_dispatched`; simultaneous local+API consent is rejected to prevent fan-out. The final result publication is fenced against Request cancellation and Session revision drift.

This is not yet an active Provider Tool handler: the trusted Tool Schema Registry remains empty and CU-B's fail-closed RequestWorker path is unchanged. CU-D now supplies source-level consumer/Operation proposal coordination, but the consumer is not wired into RequestWorker and no reviewed Tool schema/handler is registered. No image inference/disclosure, capture, Action, Workspace access or approval authority is added. Regression source was added but not executed; no tests, lint, formatter, compile/static checks, live Provider calls, TCC checks or E2E were run. No PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam

Added `ProviderToolTurnContext` to bind request projection and response admission to the exact live Session revision and backend-owned iteration/interaction IDs. `ProviderBridge.execute` accepts this typed context; for the supported dynamic HTTP runtime it sends only the negotiated OpenAI Chat Completions or Ollama Chat declaration shape, and sends nothing when the runtime adapter is missing or mismatched. The response is passed through the matching strict decoder and Request-bound admission ingress. Raw Tool arguments remain transient and are not copied into the durable Session event ledger.

This is a transport/ingress seam, not full production TaskRunner integration: no AgentContainer capability-profile resolver or per-Provider handshake adapter is composed yet, and the current RequestWorker does not supply a turn context. WebView and legacy Provider runtimes remain unsupported for Tool transport. An admitted call is not dispatched; no Operation, Action authorization or Workspace access is created. A trusted in-memory consumer/Operation Coordinator is still required before this path can be enabled for production Computer Use.

Source + regression commit: `16d7d92d82aa860a2d0203060ef690822e39f278`; field-collision hardening: `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`. Regression source was added for the dynamic HTTP OpenAI/Ollama request shape and adapter mismatch. Validation was NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

The production RequestWorker now opens a durable Provider turn for each Computer Use-enabled Request: under the owning Request cancellation/deadline/identity fence it activates the Session, starts one iteration and starts one Provider interaction before dispatching the existing ProviderBridge request. On a returned Provider response, it closes the exact interaction and iteration under the same Request fence. AgentContainer composes the lifecycle service into the production RequestWorker. Missing lifecycle composition fails closed before Provider dispatch.

This is lifecycle integration only. ProviderBridge remains text-oriented: no negotiated Tool declarations are yet sent over the Provider transport, response ingress is not wired into the TaskRunner/RequestWorker path, and no Tool dispatch, Operation creation, Action authorization or Workspace access is added. Failed/cancelled terminal Requests continue through the existing Session reconciliation path.

Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`. Regression source covers atomic Request-turn lifecycle transitions and RequestWorker integration. Validation was NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.

## 2026-11-30 — ADR-080 CU-B Provider Tool request schema projection (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `provider_tool_request_adapter.py` with OpenAI Chat Completions and Ollama Chat function-tool declaration projectors. Each projector requires the Session-bound capability lease to carry the exact adapter ID, selects only the canonically ordered negotiated Tool names, resolves every name from the closed trusted Registry, checks the supported schema version, and returns defensive copies of provider-facing declarations. Unknown Registry entries and adapter mismatches fail closed. Added focused regression source for both formats, negotiated allowlisting, adapter mismatch, missing trusted definitions, empty negotiation and defensive-copy isolation.

This is a schema-projection boundary only. It does not perform capability discovery, Provider configuration selection, network transport, TaskRunner integration, Tool-call admission, dispatch, Operation creation, Action authorization or Workspace access. ProviderBridge remains text-oriented and CU-B remains incomplete. No tests, Ruff, formatter, compileall, static/type checks or live Provider calls were run by request; validation is NOT RUN and no PASS is claimed.

Source commit: `05863897fba39ce8adbe0417245833d41963572a`.

---

## 2026-11-30 — ADR-080 CU-B Provider response decoding and admission ingress (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added strict response decoders for OpenAI Chat Completions function calls and Ollama `/api/chat` tool calls. Both normalize untrusted wire payloads into Contract v1 `ProviderToolCall` envelopes using Backend-owned Session/iteration/interaction correlation and Backend-canonical idempotency keys. Duplicate JSON keys, malformed/non-object arguments, invalid tool names, mismatched finish reasons and parallel Tool Calls are rejected. Added an admission-only response ingress that requires the decoder adapter ID to match the Session-bound capability lease and delegates to Request-bound durable admission. It does not invoke Tools, create Operations, authorize Actions or touch Workspace. TaskRunner transport wiring and trusted dispatch remain open. Regression source was added; no tests, lint, formatter, compile or live Provider operation was run by request.

Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

---

## 2026-11-30 — ADR-080 CU-B Request-bound Provider Tool admission (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

The new `ProviderToolRequestAdmissionService` composes durable Session admission with a RequestStateManager cancellation fence. The Request lock remains held while the service validates Request status, deadline and exact Request/Session Provider, Model, Conversation and fingerprint binding, then commits `ToolCallAdmitted` through the existing SessionStore CAS path. Regression source covers valid admission and fail-closed terminal/cancelled/identity-drift cases.

This is still an admission receipt only. No invocation, dispatch, Operation, Action or Workspace authority is granted. Concrete Provider-specific adapters and TaskRunner response wiring remain open. Tests, formatting, static checks and compile validation were not run by request.

Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778`, `442a540869d7f02f3701d9ea6700d10421768c56`, `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7`.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool admission (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_admission.py` with a fail-closed admission service. It validates the immutable Provider Tool envelope against the closed trusted schema Registry, exact Session-bound negotiated capabilities, active iteration and Provider-interaction correlation, then appends `ToolCallAdmitted` through the durable SessionStore revision/CAS path. The Session domain atomically enforces the existing Tool Call budget. Backend-canonical idempotency binds Session, iteration, Provider interaction and Tool Call IDs; exact duplicate envelopes return the original durable receipt, while changed content reusing a Tool Call ID is rejected.

The event ledger stores the bounded Tool name/schema metadata and SHA-256 of the complete validated envelope, not raw Provider arguments. No Tool invocation, dispatch, Operation creation, Action authorization, Workspace access or TaskRunner integration is introduced. The capability lease is revision-bound; any Session revision change invalidates it and requires a fresh handshake before another admission.

Source commits: `c212373c0f30ec0fe26a013f9a843b9eb3758724`, `34cf3b1764101ee42dda592558aedb995b2f6fb4`, `9dcaa13fadca67599247c2b14c6a161e12be56a6`. Regression test commits: `1d861ddc396334f8d3bc7987ba46517781a1e2e7`, `85027255b604100af36a9b4927f7c4371865b486`. Tests, Ruff, formatter and compile validation were not run by request; no PASS is claimed. CU-B remains partial: concrete Provider adapter integration, Request-level admission wiring, Tool dispatch and TaskRunner integration remain open.

---

## 2026-11-30 — ADR-080 CU-B Provider Tool adapter focused local validation (PASS)

Developer-reported local macOS validation from `backend/`:

```bash
pytest -q tests/test_provider_tool_adapter.py tests/test_provider_tool_capabilities.py tests/test_provider_tool_registry.py tests/test_provider_tool_contract.py
```

Result: **46 passed, 1 warning, 70 subtests passed in 0.17s**. The sole warning is AnyIO's `PytestRemovedIn10Warning` because `_pytest.python.CallSpec2` was renamed to `CallSpec`; no test failure was reported.

This is a focused regression PASS for the Provider Tool adapter, capability, registry and contract test modules. It does not validate Ruff, formatting, compileall, a live Provider handshake, Tool dispatch, TaskRunner integration, Computer Use runtime, macOS/TCC behavior or E2E. Those gates remain separate and pending. CU-B is **PARTIALLY IMPLEMENTED**, not complete: generic Tool-call admission, concrete Provider adapter integration, and dispatch/TaskRunner integration remain outstanding.

Evidence source: developer-supplied terminal output in the project conversation; the exact local checkout SHA was not supplied.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool adapter handshake (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_adapter.py`: a capability-discovery-only Provider Tool adapter Protocol and a fail-closed handshake coordinator. The coordinator binds the trusted adapter/profile to the exact Session Provider, Model and provider fingerprint; rejects terminal/cancelled/expired Sessions; parses the Provider declaration as untrusted input; intersects it with the trusted profile and closed schema Registry; and returns a result bound to the Session ID and revision. Reuse requires a current matching Session revision. The interface deliberately has no Tool invocation method and creates no admission, dispatch, Operation, Action or Workspace authority.

Source commits: `f779ed1713a4cb963f24b92109fc7a2359730e25`, `072dc6f3bbeb27f23148063e29c279815e2f83be`, `685bafd47720c13e314a090da0055e628bd47e7e`. Regression test commits: `c349fff45389e05297f0a59e2ce8e35fe2618f28`, `5ce82799a8ecb35bd7df743afa1c884db6973609`, `cee64e78d9eb6d713cdd8a486e31102dd93e74ed`. Local focused tests, Ruff/format and compile validation have not been run; no PASS is claimed. No real Provider handshake, Computer Use operation or E2E was executed.

## 2026-11-30 — CU-A implementation-status clarification (SOURCE IMPLEMENTATION COMPLETE; ACCEPTANCE PENDING)

For implementation tracking, CU-A's defined code scope is Session domain/model, state machine, durable store, immutable identity and event ledger. These source components and their focused regression-test code are present on `main`; the final identity hardening also rejects control characters in non-null `workspace_id` (source: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; regression: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f`). Accordingly, **CU-A source implementation is complete**. This does not mean validation or operational acceptance is complete: the latest change has not been locally validated, and live macOS/TCC responsible-process attribution remains unproven. Keep those as separate pending gates. CU-B through CU-H remain separate implementation batches; no ADR-080 E2E or real Computer Use operation is authorized by this status clarification.

---

## 2026-11-30 — CU-A workspace identity validation hardening (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

`create_session_snapshot` now rejects control characters in a non-null `workspace_id`, in addition to enforcing its existing type, non-empty and length constraints. This keeps the durable Workspace identity field aligned with the control-character rejection already applied to Request, Conversation, Provider and Model identifiers. Added a focused regression test. Source commit: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; test commit: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f (corrected regression input)`. No tests, formatter, analyzer, macOS/TCC checks or Computer Use runtime operations were executed for this batch; developer-local validation remains pending. CU-A remains PARTIAL and CU-B remains BLOCKED; this is a narrow identity-validation improvement, not full CU-A acceptance.

---

## 2026-11-14 — ADR-080 CU-A Desktop Operation/Task lifecycle separation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop no longer sends the reject-only `POST /computer-use/sessions/{request_id}/complete` assertion after an Operation approval rejection, a legacy Action proposal rejection, an Operation terminal outcome, an Action failure, invalid model output, or Provider inference/transport failure. These outcomes are not trusted parent Task completion.
- The client completion assertion is now called only for an explicit model completion signal. Its response remains non-authoritative: only Backend `success=true, status=completed` can clear the retained Task prompt/context. A typed `ComputerUseSessionCompletionTrigger` policy makes the permitted trigger explicit and testable.
- Regression added to `desktop/test/native_inference_service_test.dart`; Desktop call sites updated in `desktop/lib/main.dart`.
- Source commits: `0d190a704e29ee01614766a1678ecebaa9a46d34`, `dea4f3d1f43b667105b108c704854d206f7ec9d2`, `547f51ecc07e62f04df5d5e5ac2bce9bf3d264e4`, `ce207a49f46fedc2a69acb419a2db61bd8477236`, `39d52bc2c5b20edf34824867ff0b9772f32d8013`, `2c113238d61f9739ec3ddddc7708f1b22ae15c50`.
- **Validation pending:** developer must run from `desktop/`: `flutter test test/native_inference_service_test.dart`; then `dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart`. No local test or formatter PASS is claimed.
- **Acceptance boundary:** this is a Desktop lifecycle call-site correction only. It does not implement generic Provider feedback/replanning, prove Backend Task finalization on live macOS/TCC, or establish Desktop/macOS E2E. CU-A remains PARTIAL; CU-B remains BLOCKED until CU-A acceptance.

---

## 2026-11-30 — ADR-080 CU-B fail-closed admitted Tool Call lifecycle (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN)

When a decoded Provider Tool Call is durably admitted but no trusted dispatcher is registered, ExecutionEngine preserves the typed admission receipt for RequestWorker. RequestWorker checks exact Session/iteration/interaction/Tool Call binding, records `ToolCallRejected` under the Request fence, then closes the interaction and iteration. The Request fails with `computer_use_tool_dispatch_unavailable`; no raw arguments are copied into its durable response and no Operation/Action/Workspace execution occurs. Regression source added; validation NOT RUN.

---

## 2026-11-30 — ADR-080 CU-B production Provider-turn composition (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN)

AgentContainer composes exact-model OpenAI/Ollama discovery adapters, the trusted capability profile and Session negotiation service, the closed request/response adapter registry and Request-fenced Tool admission. RequestWorker prepares a Session/iteration/interaction-bound turn context before dispatch; ExecutionEngine passes it to ProviderBridge for typed request projection, strict response decoding and admission. The production Tool Schema Registry remains intentionally empty, so no Tool is advertised or sent. No dispatch, Operation/Action authority, Workspace access or feedback loop is added. Regression source was updated; tests and static validation were NOT RUN.

---

## 2026-11-30 — ADR-080 CU-B configured Provider discovery adapters (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN)

Added exact-model configured discovery adapters for OpenAI Chat Completions v1 and Ollama Chat v1. They verify Provider ID, Model ID, enabled definition and selected adapter, then read only the exact model-keyed advisory declaration from Provider configuration. When no exact model declaration exists, discovery uses the Backend-owned Task Tool Registry ceiling; an exact declaration can narrow but cannot expand it. No network probe or inference is performed; declarations remain untrusted and cannot expand the Backend profile or Registry. AgentContainer/RequestWorker/ProviderBridge wiring remains open. Regression source is committed; tests and static validation were NOT RUN.

---

## 2026-11-30 — ADR-080 amendment: Provider capability discovery boundary

Product Owner amendment approved. The first OpenAI Chat Completions v1 and Ollama Chat v1 discovery adapters will read only the optional exact-model `computer_use_tool_capabilities` declaration from the bound Provider configuration. It is advisory/untrusted and intersects the trusted Backend profile and closed Tool Schema Registry. No extra Provider request, model-name inference, metadata-based claim, fallback, or execution authority is introduced. A real Tool Call is only observed on the normal Tool-enabled response path and still requires strict decoding and Request-fenced admission. Concrete adapters and production wiring remain implementation work; no tests or live Provider calls were run for this decision.

---

# Computer Use — معماری جامع و وضعیت واقعی پیاده‌سازی

**آخرین بازبینی:** 2026-11-14  
**مرجع هنجاری یگانه:** [قرارداد Task-level Computer Use Session](../protocols/COMPUTER_USE_SESSION_CONTRACT.md)  
**تصمیم جاری:** [ADR-080](../03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract)

این مستند نمای کلی محصول، مرزبندی معماری، موجودی قابلیت‌های واقعی کد، محدودیت‌های پذیرش و نقشه توسعه Computer Use است. این فایل قرارداد اجرایی مستقلی ایجاد نمی‌کند؛ هر قاعده هنجاری فقط در قرارداد واحد بالا تعریف می‌شود.

## 1. هدف محصول

Computer Use باید به Provider منتخب اجازه دهد برای انجام یک Task واقعی، محیط برنامه‌های کاربر را در محدوده مجاز مشاهده کند، Operationهای محدود پیشنهاد دهد، پس از تأیید کاربر اجرا کند، Evidence و نتیجه را دریافت کند و بر اساس نتیجه برنامه را اصلاح کند.

نمونه Task: پیاده‌سازی Profile در یک پروژه فروشگاهی. Provider ممکن است IDE را باز کند، Workspace را بررسی کند، وجود پوشه Profile را تشخیص دهد، تغییرات را به Local Agent بسپارد، تست اجرا کند و در صورت نیاز UI برنامه را با Computer Use بررسی کند.

این هدف محصول، به معنی وجود فعلی یک حلقه عمومی چندمرحله‌ای نیست. وضعیت واقعی در بخش 5 تفکیک شده است.

## 2. معماری canonical

```text
User
  → Flutter Desktop UI
  → WebView Provider UI / Native Provider Adapter
  → Flutter Bridge
  → FastAPI Backend
  → Task / Session Orchestration
  → Provider Tool Interface
       ├─ Computer Use Agent
       │    → Operation Approval
       │    → Action Admission / Execution
       │    → Native macOS / Accessibility / Capture
       └─ Local Agent
            → Semantic Layer
            → ActionProtocol
            → ActionValidator
            → ActionExecutor
            → Workspace
```

مرز مالکیت:

- Provider تصمیم می‌گیرد و Tool درخواست می‌کند؛ مستقیماً OS یا Workspace را تغییر نمی‌دهد.
- Computer Use Agent مسئول مشاهده و تعامل با رابط کاربری قابل مشاهده است.
- Local Agent مسئول خواندن/تغییر فایل‌های Workspace و اجرای تست‌هاست.
- Backend مرجع Session، Request، Approval، Action Admission، Evidence و verification است.
- Desktop مسئول تجربه کاربر، نمایش Operation و دریافت تصمیم صریح است؛ مجوز Backend را جعل یا جایگزین نمی‌کند.

## 3. چرخه هدف Task

```text
Task
 → Request
 → Session
 → Provider reasoning
 → Tool call
 → Tool admission
 → Operation approval (when Computer Use mutation)
 → Action admission / execution
 → Independent verification
 → Evidence / feedback
 → Provider replanning
 → next iteration or Task completion
```

یک Task می‌تواند چند Operation متوالی و چند Workspace Action داشته باشد. هر Operation فقط یک Application Target دارد و Approval مستقل خودش را می‌خواهد. هیچ Session-wide approval وجود ندارد.

## 4. تفاوت Session فعلی و Session هدف

در سورس فعلی، `POST /api/v1/computer-use/sessions` در `backend/api/computer_use_disclosures.py` وجود دارد. این endpoint یک Request محلی را با RequestStateManager ثبت می‌کند و request_id، conversation_id، provider_id، model_id و status اولیه `created` را برمی‌گرداند. این مسیر bootstrap وابسته به Request و ingress/disclosure است؛ Session durable مستقل، iteration state، Tool routing، Operation coordination یا replanning را پیاده نمی‌کند.

همچنین `computer_use_enabled` در Task API یک opt-in flag است و الزام انتخاب دقیقاً یک Provider را اعمال می‌کند؛ این flag به‌تنهایی Tool Interface یا Computer Use Orchestrator ایجاد نمی‌کند.

## 5. موجودی قابلیت‌های واقعی در کد

### 5.1 Task و Provider

| قابلیت | محل کد | وضعیت واقعی |
|---|---|---|
| Task API و اعتبارسنجی Computer Use flag | `backend/api/task.py` | پیاده‌سازی‌شده |
| الزام یک Provider در حالت Computer Use | `backend/api/task.py` | پیاده‌سازی‌شده |
| TaskRunner | `backend/agent/task_runner.py` | پیاده‌سازی‌شده |
| ProviderBridge متنی | `backend/agent/execution/provider_bridge.py` | پیاده‌سازی‌شده؛ Tool interface عمومی نیست |
| Provider Tool Call/Result envelope v1 | `backend/agent/computer_use/provider_tool_contract.py` | مدل immutable و validation/correlation پیاده‌سازی‌شده؛ تست متمرکز طبق گزارش توسعه‌دهنده PASS؛ بدون registry/dispatch |
| Provider Tool Adapter capability handshake | `backend/agent/computer_use/provider_tool_adapter.py` | Protocol و Session-bound handshake پیاده‌سازی‌شده؛ فقط capability discovery؛ regression tests اضافه شده‌اند، validation محلی pending؛ بدون Tool invocation/admission/dispatch |
| Trusted Provider Tool Capability Negotiation | `backend/agent/computer_use/provider_tool_capabilities.py` | Trusted profile bound to Provider/Model/fingerprint; strict Provider claim parsing and intersection with closed Registry; focused local Mac regression PASS (38 passed, 60 subtests); no execution authority |
| Trusted Provider Tool Schema Registry | `backend/agent/computer_use/provider_tool_registry.py` | Registry immutable و بسته با validation محدود JSON Schema پیاده‌سازی‌شده؛ default خالی؛ تست متمرکز طبق گزارش محلی توسعه‌دهنده ۱۳ passed و ۱۵ subtests؛ بدون capability negotiation/dispatch |
| Request-bound Computer Use bootstrap | `backend/api/computer_use_disclosures.py` | پیاده‌سازی‌شده؛ Task Session نیست |
| Session domain و state machine | `backend/agent/computer_use/session_domain.py` | هم‌بستگی durable شناسه Provider interaction با iteration و Tool Call source-implemented؛ تست‌های متمرکز طبق گزارش محلی توسعه‌دهنده ۲۴ passed؛ orchestration عمومی Provider هنوز متصل نیست |
| Durable Session snapshot/event store و recovery | `backend/agent/computer_use/session_store.py`, `backend/agent/computer_use/session_lifecycle.py` | startup و Request recovery، Action-level Launch/Focus و Operation-to-Session terminal reconciliation با CAS/idempotency در سورس پیاده‌سازی‌شده؛ `SessionRejected` برای Request صریحاً rejected از `SessionFailed` تفکیک شده و unknown Operation همچنان تا reconciliation fence می‌ماند؛ rejection batch با ۴۹ تست متمرکز و کل Backend (۳٬۰۲۲ تست موفق، ۱۱ Skip و ۴۶۰ subtests) طبق گزارش محلی توسعه‌دهنده PASS شده است؛ checkout تست‌شده با `git rev-parse HEAD` توسط توسعه‌دهنده تأیید شد: `222bf328cef1487a983531319b0b55eb0aa9bdfa`؛ E2E همچنان باز است؛ terminal Request callback اکنون legacy pending approvals و Operationهای `awaiting_user_approval`/`approved` را پیش از Session terminalization لغو می‌کند و در صورت شکست cleanup، Session reconciliation را تا retry متوقف نگه می‌دارد؛ Operationهای executing/unknown دست‌نخورده می‌مانند؛ validation محلی این batch pending است |
| Task-level Session lifecycle | `backend/agent/task_runner.py`, `backend/api/task.py`, `backend/core/agent_container.py` | admission، cancellation/terminal reconciliation و startup recovery orchestration پیاده‌سازی‌شده؛ validation محلی و independent Operation reconciliation باز است |
| Session-level Provider interaction، Tool routing و replanning | — | پیاده‌سازی نشده |

### 5.2 Operation و Approval

| قابلیت | محل کد | وضعیت واقعی |
|---|---|---|
| canonical Operation envelope و SHA-256 digest | `backend/agent/computer_use/operation_models.py` | پیاده‌سازی‌شده |
| Operation scope و action-plan validation | همان | پیاده‌سازی‌شده |
| Approval API و persistence | `backend/api/computer_use_approvals.py` و Storeهای مرتبط | پیاده‌سازی‌شده |
| Durable Action admission و ledger | `backend/agent/computer_use/operation_action_execution.py` و اجزای مرتبط | پیاده‌سازی‌شده |
| Deadline و cancellation fencing | Backend Request/Operation و native helper | پیاده‌سازی‌شده؛ پذیرش زنده کامل باز است |
| Independent terminal verification | `operation_terminal_verification.py`, `approval_store.py` | مسیر عادی و recovery read-only از recovery marker پیاده‌سازی‌شده؛ validation محلی recovery pending است |
| Startup Operation verification recovery | `approval_store.py`, `backend/main.py` | فقط ledger کاملاً verified به terminal-verification recovery ارتقا می‌یابد؛ Action نامعلوم همچنان non-replayable و fenced می‌ماند |
| Unknown Action reconciliation | `operation_action_execution.py`, `approval_store.py`, `/actions/{action_id}/reconcile` | read-only reconciliation برای dispatched Launch/Focus؛ سایر Actionها fail-closed باقی می‌مانند |
| چند Operation زیر Session عمومی Task | — | پیاده‌سازی نشده |

### 5.3 Action catalogue و تعامل UI

| قابلیت | وضعیت کد |
|---|---|
| `LAUNCH_APPLICATION` | در Default durable Action catalogue فعال |
| `FOCUS_APPLICATION` | در Default durable Action catalogue فعال |
| `CLICK` | Candidate/زیرساخت‌های محدود وجود دارد؛ در Default catalogue فعال نیست |
| `PRESS_KEY` | Candidate/زیرساخت‌های محدود وجود دارد؛ در Default catalogue فعال نیست |
| `TYPE_TEXT` | Candidate و بخشی از resolver/verification وجود دارد؛ در Default catalogue فعال نیست |
| Scroll / Drag / Double-click / Hotkey | از وجود enum یا طرح قدیمی نباید پشتیبانی تولیدی نتیجه گرفت |
| `RUN_PROCESS` و `CLOSE_APPLICATION` | در Default durable catalogue فعال نیستند |

نکته: `ComputerUsePolicy` legacy، مجموعه‌ای شامل Launch، Focus، `OBSERVE_UI_TEXT`، `OBSERVE_RUNNING_APPLICATIONS` و `IMPORT_PAYLOAD` دارد. این Policy و مسیر Chat قدیمی با Default durable Operation Action catalogue یکسان نیستند. `OBSERVE_UI_TEXT` یک legacy Chat Action است و Action type معتبر Durable Operation محسوب نمی‌شود؛ افزودن آن به `action_plan` باعث `invalid_operation` می‌شود. `READ_SCREEN` تصویرمحور در Policy رد می‌شود. نام Action در enum یا وجود adapter به‌تنهایی مجوز اجرا نیست.

### 5.4 Observation و Visual Evidence

| قابلیت | محل کد | وضعیت واقعی |
|---|---|---|
| AX observation و snapshot/target registry | Backend Computer Use modules | پیاده‌سازی‌شده |
| target resolution | `operation_target_resolution.py` و Desktop resolver | پیاده‌سازی‌شده |
| Visual Evidence Store | Backend Computer Use | پیاده‌سازی‌شده |
| one-shot capture ledger | `desktop/lib/services/computer_use_visual_capture_ledger.dart` | پیاده‌سازی‌شده |
| macOS ScreenCaptureKit Runner bridge | Desktop/macOS native code | پیاده‌سازی‌شده |
| capture cancellation handoff | Desktop Runner و AppDelegate | پیاده‌سازی‌شده؛ توقف فوری عملیات native در حال اجرا تضمین نشده |
| live Screen Recording TCC attribution | — | پذیرش زنده کامل ثبت نشده |

AX و Visual Capture دو modality مستقل‌اند. نبود دسترسی به یکی نباید باعث fallback خاموش به دیگری شود.

### 5.5 Vision و Data Disclosure

| قابلیت | وضعیت واقعی |
|---|---|
| Typed API Vision adapter | پیاده‌سازی‌شده برای protocol/modelهای allowlisted |
| Local Ollama image adapter | پیاده‌سازی‌شده با capability discovery و callback اجباری قبل از image POST |
| Provider/model/destination fencing | Operation/Request/Provider/Model/HTTPS destination binding در مسیر API و Request/مدل/loopback و pre-dispatch authorization در مسیر Local پیاده‌سازی شده؛ پذیرش زنده باز است |
| WebView Provider image/tool automation | پشتیبانی نشده؛ text-only |
| Local text-only GGUF به‌عنوان Vision | پشتیبانی نمی‌شود |
| Live Ollama image delivery | validation زنده ثبت نشده |
| Live API image disclosure و privacy acceptance | validation زنده کامل ثبت نشده |
| Operation model v1 برای remote disclosure | در سورس فعلی remote flag را رد می‌کند؛ migration/هم‌ترازی با تصمیم Vision باز است |

وجود API Vision adapter به‌معنی آن نیست که هر API provider یا هر model می‌تواند تصویر دریافت کند. مقصد، protocol و model باید دقیقاً allowlisted و consent-bound باشند.

### 5.6 Workspace

Workspace mutation از مسیر Computer Use UI انجام نمی‌شود. Local Agent باید از Semantic Layer، ActionProtocol، ActionValidator و ActionExecutor استفاده کند. Provider نباید path یا فرمان دلخواه را مستقیماً به filesystem بدهد.

Computer Use برای مشاهده/کنترل IDE یا Browser است؛ Local Agent برای فایل‌ها، کد و تست‌هاست. این تفکیک در Session آینده نیز حفظ می‌شود.

## 6. قابلیت‌هایی که هنوز وجود ندارند

- cancellation و terminal reconciliation بین RequestState و Session و startup recovery orchestration اکنون پیاده‌سازی شده‌اند. Operation در حال اجرا با outcome نامعلوم در `RECONCILIATION_REQUIRED` fence می‌شود و تا independent reconciliation قابل terminalize یا replay نیست.
- primitiveهای immutable برای Provider Tool Call/Result، Registry بسته و trusted capability negotiation در سورس وجود دارند. رابط Provider Tool Adapter و Session-bound capability handshake نیز در `provider_tool_adapter.py` اضافه شده‌اند؛ handshake به Session ID/revision و Provider/Model/fingerprint bind است و فقط capability discovery انجام می‌دهد. تست‌های regression این batch اضافه شده‌اند اما validation محلی pending است. Concrete adapterهای Provider، Tool-call admission/dispatch و اتصال orchestration به TaskRunner هنوز پیاده‌سازی/متصل نشده‌اند.
- generic tool-call dispatch برای Local و API providers
- اتصال capability discovery به lifecycle عمومی Session/TaskRunner و persistence نتیجه negotiation
- iteration persistence و feedback routing
- provider replanning loop
- Operation-level terminal verification و Session transition پس از Action-level reconciliation؛ unknown native Actionهایی که durable target receipt ندارند همچنان fenced می‌مانند
- اتصال end-to-end Computer Use Agent و Local Agent زیر یک Task
- Task چندمرحله‌ای واقعی با مشاهده، عمل، تأیید نتیجه و replanning عمومی

## 7. محدودیت‌های پذیرش و ریسک‌ها

- تست واحد Backend/Desktop معادل live macOS/TCC یا E2E نیست.
- ScreenCaptureKit source و ledger به‌تنهایی پذیرش TCC و حریم خصوصی را اثبات نمی‌کنند.
- API/Local Vision adapter source به‌تنهایی اثبات image delivery واقعی به مقصد صحیح نیست.
- مدل GGUF متنی نمی‌تواند screenshot را تحلیل کند.
- Actionهای Candidate نباید در Production catalogue فعال شوند.
- Operationهای دارای outcome نامعلوم قابل Replay نیستند.
- UI text و page content untrusted هستند و نباید به‌عنوان instruction اجرا شوند.
- یک Operation نمی‌تواند چند Application را پوشش دهد؛ Task چندبرنامه‌ای به چند Operation نیاز دارد.

## 8. نقشه توسعه

| Batch | دامنه | خروجی |
|---|---|---|
| CU-A | Session Domain | identity، state machine، persistence و event ledger |
| CU-B | Provider Tool Interface | typed envelope، trusted schema registry، capability negotiation و Session-bound adapter handshake source-implemented؛ validation محلی batch pending؛ concrete adapter binding و Tool admission/dispatch خارج از این primitive boundary باقی است |
| CU-C | Observation Integration | bounded AX + one-shot Visual Evidence در یک correlated Tool Result؛ مستقل‌سازی consent و Request/Session fence به‌صورت source seam پیاده‌سازی شده؛ dispatcher/Tool activation و Vision delivery خارج از این slice |
| CU-D | Operation Coordinator | Trusted consumer and canonical pending-approval proposal coordination source-implemented; RequestWorker dispatch integration, approved Action admission/execution and verification handoff remain pending |
| CU-E | Feedback / Replanning | بازگشت نتیجه به همان Provider |
| CU-F | Workspace Integration | Local Agent boundary; every mutation/test execution requires a separate explicit digest-bound Operation approval |
| CU-G | Provider Capability Matrix | Local/API/WebView |
| CU-H | End-to-End Acceptance | Task کامل و امنیت/بازیابی |

## 9. شواهد Validation و آزمون عملی گزارش‌شده

شواهد زیر از Validation Log و نتایج محلی گزارش‌شده توسط توسعه‌دهنده استخراج شده‌اند؛ اجرای آن‌ها در این تغییر مستندات تکرار نشده است.

| آزمون/رویداد | نتیجه گزارش‌شده | مرز اعتبار |
|---|---|---|
| `pytest -q backend/tests/test_computer_use_operation_api.py` | 20 passed، 6 subtests | فقط Operation API lifecycle؛ E2E نیست |
| `pytest -q backend/tests/test_native_inference_api.py` | 45 passed، 18 subtests | فقط API Vision/request fencing |
| `pytest -q backend/tests/test_ollama_inference.py` | 7 passed، 3 subtests | فقط Local Ollama adapter |
| `flutter test test/services/computer_use_visual_capture_ledger_test.dart` | 5 passed | فقط one-shot ledger |
| `flutter test test/services/macos_visual_capture_service_test.dart test/services/computer_use_visual_capture_ledger_test.dart` | 12 passed | فقط Flutter service/ledger tests |
| `flutter build macos --debug` | موفق | Build، اثبات TCC یا E2E نیست |
| `flutter analyze` | 84 مورد info و بدون error | موارد info نامرتبط در این مرحله اصلاح نشده‌اند |

### آزمون عملی TextEdit

در آزمون واقعی گزارش‌شده توسط کاربر، Operation مربوط به `launch_and_focus_TextEdit` با وضعیت مستقل `application_running` و `application_focused` موفق شد. در همان اجرا `Visual capture requested by proposal: false` بود؛ بنابراین هیچ screenshot یا متن قابل مشاهده‌ای استخراج و تأیید نشد. این آزمون فقط Launch/Focus را ثابت می‌کند، نه مشاهده تصویری یا چرخه کامل Task.

### مواردی که هنوز PASS عملیاتی ندارند

- ScreenCaptureKit live capture با TCC attribution نهایی.
- Live image delivery برای Ollama.
- Live remote API image disclosure به مقصد دقیق.
- Native CLICK/TYPE_TEXT/PRESS_KEY side effects در محیط واقعی با verifier کامل.
- Task-level Session چندمرحله‌ای، feedback/replanning و restart recovery.
- Desktop/macOS end-to-end برای یک Task کامل.

## 10. مرجع و شواهد

- قرارداد جاری: [COMPUTER_USE_SESSION_CONTRACT.md](../protocols/COMPUTER_USE_SESSION_CONTRACT.md)
- تصمیم جاری: [ADR-080](../03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract)
- UI و approval flow: [COMPUTER_USE_CHAT_APPROVAL_UI.md](../desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md)
- macOS TCC acceptance: [COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md](../desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md)
- implementation evidence: [IMPLEMENTATION_STATE.md](../implementation/IMPLEMENTATION_STATE.md)
- validation provenance: [VALIDATION_LOG.md](../history/VALIDATION_LOG.md)
- Request cancellation/timeout: [REQUEST_LIFECYCLE.md](../protocols/REQUEST_LIFECYCLE.md)

این مستند جایگزین شواهد Validation نیست و هیچ قابلیت جدیدی را فعال نمی‌کند.


## 11. آخرین تغییر اعتبارسنجی‌شده در CU-A — 2026-11-14

- Terminal Request و terminal Operation-to-Session reconciliation اکنون پیش از mutation، هویت immutable بین RequestState و Session را برای Request، Conversation، Provider ID، Computer Use Provider ID، Model ID، Provider fingerprint و opt-in تطبیق می‌دهند.
- مسیر read-only Operation recovery علاوه بر آن Session Request ID و policy fingerprint جاری را بررسی می‌کند. هر mismatch پیش از اجرای verifier یا تغییر Session fail-closed است.
- توسعه‌دهنده روی checkout دقیق `43e0d6cf8374b4bc819451879121d2718c13d54d` گزارش کرد: focused suite **134 passed, 11 subtests passed** و کل `backend/tests` برابر **2,959 passed, 11 skipped, 451 subtests passed**. جزئیات و محدودیت شواهد در Validation Log است.
- این نتایج Backend regression هستند؛ live macOS/TCC، Desktop E2E و حلقه کامل Provider feedback/replanning را اثبات نمی‌کنند. CU-A همچنان PARTIAL و CU-B مسدود است.

## 12. Session completion trust boundary — 2026-11-14

The authenticated Desktop endpoint POST /api/v1/computer-use/sessions/{request_id}/complete no longer treats the client's completion assertion as proof of Task success. It returns trusted_completion_evidence_required and leaves Request state, pending approvals/Operations and request-scoped observation/visual Evidence unchanged. The focused API regression module was developer-run with 23 passed and 6 subtests passed on checkout 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c.

This is a fail-closed safety boundary, not a completed completion workflow. Backend-owned Task completion attestation, independently verified postconditions, recovery semantics and Desktop lifecycle adaptation remain open. Model text and client-provided references are not trusted completion proof.

## 2026-11-15 — CU-A Desktop parent-cancellation terminal-race reconciliation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Desktop Task cancellation now distinguishes Backend-confirmed cancellation, a cancellation race resolved by a validated terminal status read for the exact Request ID, and unresolved cancellation.
- Only the first two outcomes release the exact Request's retained Computer Use prompt and stop local polling. If cancellation is not confirmed and the follow-up status is unavailable, malformed, mismatched or non-terminal, the prompt remains retained and the UI reports that cancellation could not be confirmed.
- The shared resolution is used by both the normal parent-Task cancellation path and the pre-existing cleanup path used after Computer Use session/disclosure setup failures.
- Source commits: TaskService a4561681d1dbc36e5fbd4e5df94e5f5ddbf37737; Desktop integration 172a15f61d3cd71aaf8bc3b40e404bc6575e8f88; regression test 871949513472223e29e7526e5a8cfa9f37fe8296.
- Validation pending from desktop/: flutter test test/task_service_computer_use_cancellation_test.dart test/native_inference_service_test.dart; dart format --set-exit-if-changed lib/services/task_service.dart lib/main.dart test/task_service_computer_use_cancellation_test.dart.
- This is Desktop parent-Request lifecycle cleanup only. It does not create/terminalize Backend Session state, prove macOS/TCC attribution, or establish overall CU-A/ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED; all ADR-080 E2E remains deferred.


## Durable Session special-file and append-bound hardening (validation pending)

Session Store lock, snapshot and event-ledger access now rejects non-regular filesystem objects using no-follow/nonblocking opens and descriptor metadata checks. Event append checks the current ledger size plus the pending record against the configured aggregate bound before writing. Focused regressions cover FIFO lock/read/append paths and aggregate append overflow. Local validation remains pending.


## 2026-11-30 — ADR-080 CU-B concrete Provider adapter pair registry (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added a closed `ProviderToolAdapterRegistry` that binds the OpenAI Chat Completions request projector to its matching response decoder and the Ollama Chat request projector to its matching response decoder. Binding construction accepts only the exact reviewed concrete pairs; unknown IDs, mismatched pairs, duplicate IDs, mutable binding collections and Session capability adapter-identity drift fail closed. Capability-based resolution requires the negotiated adapter ID to equal the Session-bound lease adapter ID.

This is a composition/allowlist primitive only. It does not select Provider configuration, perform capability discovery or network transport, wire TaskRunner/ProviderBridge, admit Tool Calls, dispatch Tools, create Operations, authorize Actions or access Workspace. No provider-specific live call is made. Regression source covers the closed pair catalogue and fail-closed conditions.

Scope: `backend/agent/computer_use/provider_tool_adapter_bindings.py`, `backend/tests/test_provider_tool_adapter_bindings.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use runtime, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; TaskRunner/Provider transport integration and trusted dispatch remain open.


## 2026-11-30 — ADR-080 CU-B Request-fenced Provider Interaction lifecycle (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `ProviderToolInteractionLifecycle` to persist Session activation, IterationStarted, ProviderInteractionStarted, ProviderInteractionCompleted and IterationCompleted through SessionStore CAS. Iteration and Provider-interaction IDs are generated by the Backend. Every transition re-reads the current Session and executes under a new RequestStateManager cancellation/deadline/identity fence; stale correlation, Request terminalization, Request/Session identity drift, active Tool Call slots and invalid Session state fail closed. The existing Request-bound Tool admission method now delegates to the shared Request-fenced transition primitive while preserving its additional execution-admission guard.

This batch provides durable lifecycle orchestration only. It does not connect TaskRunner or ProviderBridge to real Provider transport, perform capability discovery, build/send Provider requests, decode/admit responses, dispatch Tools, create Operations, authorize Actions or access Workspace. The existing ProviderBridge remains text-oriented; no real Provider call or Computer Use operation was executed.

Source: `backend/agent/core/request_state.py`, `backend/agent/computer_use/provider_tool_interaction_lifecycle.py`. Regression source: `backend/tests/test_provider_tool_interaction_lifecycle.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; Provider transport/TaskRunner integration, response ingress wiring and trusted Tool dispatch remain open.

Implementation commit: `b6997bfdc0e00d3bcc9c9e7ea81a0d9c588a25a0`.

## 2026-11-30 — ADR-080 CU-B trusted Provider capability profile resolution

Added `ProviderToolCapabilityProfileResolver`. It resolves a trusted capability ceiling only when the exact Session destination still matches an enabled API/Local `DynamicHTTPProvider`, its immutable Provider/Model fingerprint, and an explicitly configured adapter from the closed OpenAI Chat Completions / Ollama Chat request-response pair registry. The profile's Tool names and schema versions come exclusively from the Backend-owned closed Tool Schema Registry; Provider configuration cannot add Tool names. Empty Registry remains an empty profile. Runtime-definition drift, ambiguous Model configuration, disabled/non-dynamic Providers, stale destination fingerprints and unsupported adapters fail closed.

This is trusted profile resolution only. It does not perform a remote Provider capability handshake, create a Session capability lease, send Tool declarations, wire TaskRunner/ProviderBridge, admit/dispatch Tools, create Operations, authorize Actions or access Workspace. Added regression source in `backend/tests/test_provider_tool_capability_profile_resolver.py`.

Source commit: `e5367caa881eb1711dd7a49d157095a451344201`; regression source commit: `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operations or E2E were executed. No PASS is claimed.


## 2026-11-30 — ADR-080 CU-B Session-bound capability negotiation composition

Added ProviderToolDiscoveryAdapterRegistry and ProviderToolCapabilityNegotiationService. The service composes the trusted Provider capability profile resolver, the closed reviewed request/response transport catalogue, an explicitly injected discovery adapter, the Backend Tool Schema Registry and the durable Session Store. After asynchronous discovery it re-reads the Session and rejects stale revision or destination results. Missing adapters and malformed declarations fail closed.

This is composition infrastructure only: no concrete remote OpenAI/Ollama discovery implementation is registered, no AgentContainer/RequestWorker/ProviderBridge integration is added, and no negotiated Provider request, Tool dispatch, Operation, Action authorization or Workspace access occurs. The lease is descriptive and in-memory.

Source commits: 121b1bf0dba30fba9981e85c85b34935a91f61fc, 333a4b87981250cb9b5150c77f55607332d0c2ae, d8d4243fcad1c4b4d19cff232c608b4e4beb21bc, caf1c19a5c766eba9dd08bd1b3b3b1ab28f4bf0d. Regression source commit: 46af5150540fc9431a63cd043de1074d11ae8f6d. Validation: NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion

Capability discovery now checks the exact owning Request through RequestStateManager before the asynchronous handshake and again after it completes. Both checks use the immutable Request/Conversation/Provider/Model/fingerprint binding and the serialized Request cancellation/deadline fence. After discovery, Backend re-reads the durable Session and validates the exact Session-bound lease while the Request fence is held. Provider/network I/O is never performed while holding that lock.

This is a source-level hardening of lease publication only. It does not add concrete remote discovery adapters or production RequestWorker/ProviderBridge context wiring, and does not dispatch Tools, create Operations, authorize Actions or access Workspace. Regression source covers cancellation during discovery. Validation: NOT RUN by explicit request; no PASS is claimed.

Source: `backend/agent/computer_use/provider_tool_capability_negotiation.py`; regression source: `backend/tests/test_provider_tool_capability_negotiation.py`.


## 2026-11-30 — ADR-080 CU-B production composition and fail-closed admission status

The current `main` source now composes exact-model configured OpenAI/Ollama discovery, trusted Chat-specialty and destination profile resolution, Request-fenced capability negotiation, the paired typed Provider request/response adapters, RequestWorker turn preparation, ExecutionEngine/ProviderBridge transport integration, strict response ingress, durable Request-bound admission, and fail-closed `ToolCallRejected` handling when no trusted dispatcher exists. Raw Tool arguments are not persisted. The default production Tool Schema Registry intentionally remains empty; no Tool is advertised or sent. Dispatch, Operation coordination, Action authorization, Workspace access and feedback/replanning are not claimed as CU-B implementation.

Regression source is committed. Tests and static validation were not run by explicit request; no PASS is claimed. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-01 — ADR-080 CU-E Session-admission terminalization evidence

TaskRunner's Task-level Session admission failure path now uses metadata-only diagnostics and distinguishes a confirmed failed Request transition from a rejected or unavailable transition. The response includes request_terminalized; Worker admission is not reached when Session creation fails. Regression source covers false and exceptional Request terminalization outcomes. This does not make RequestStore and SessionStore transactional and does not claim automatic cleanup of a SessionCreated event that may have been committed before a later snapshot-write error. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E interrupted Task Session-admission recovery

RequestStateManager startup recovery now fails only fully bound Task-level Computer Use Requests that remain in `created` state after process restart. It revalidates the live Request under the admission lock, uses reason `computer_use_session_admission_interrupted`, and invokes the existing terminal callback so a matching created Session is reconciled through the durable event ledger. Ordinary Requests and local-chat registrations without Task-level binding remain untouched. The existing terminal reconciliation preserves active Operation uncertainty. Regression source added; tests/static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup recovery candidate isolation

The general Request startup recovery loop now isolates each candidate's snapshot copy. A single malformed, non-dictionary, identity-mismatched or uncopyable Request no longer aborts recovery for unrelated Requests. Request-store key identity and live Request ID/status are checked before terminalization. Failures are logged using bounded metadata only; the unreadable record remains untouched for a later repair/recovery pass. Regression source added; tests/static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup Recovery persistence isolation

Startup recovery now isolates Request-store write failures per candidate. If a save raises, the exact Request record is read back to distinguish a confirmed post-replace transition from an unconfirmed write. Only a confirmed Request ID/status/update-time/reason tuple is reflected in memory and passed to terminal cleanup. Unconfirmed writes leave the candidate unchanged in memory and do not stop unrelated candidates. An uncertain completion write is not downgraded to an interrupted failure. Metadata-only diagnostics and three regression cases were added for pre-replace failure, post-replace confirmation and uncertain completion persistence; tests/static validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.

## 2026-12-01 — ADR-080 CU-E isolate startup feedback candidate extraction failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

The startup feedback scanner now includes Request ID and Computer Use eligibility extraction within its per-candidate exception boundary. A malformed snapshot mapping that raises during field access is rejected independently, logged with only the validated Request ID (or `unavailable`) and exception type, and cannot stop later valid Requests from reaching the existing central feedback-proof path. The failed candidate receives no Session, claim, Worker or Provider side effects. Regression source covers a field-access exception followed by a valid independent candidate.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable Request feedback-proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

`TaskRunner.resume_computer_use_feedback` now isolates ordinary exceptions raised while reading the copied Request's ID, status or Computer Use enablement. An unreadable Request proof returns `request_state_unavailable` with metadata-only diagnostics and exits before Session lookup or any claim, terminalization, Worker or Provider side effect. Non-dictionary and readable non-resumable states retain their existing classification.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

## 2026-12-01 — ADR-080 CU-E isolate Request/Session binding and lifecycle snapshot failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now guards all Request/Session binding, deadline and idle-lifecycle field reads. An ordinary accessor exception returns `feedback_binding_or_lifecycle_unavailable` with metadata-only diagnostics and exits before event-ledger inspection or any claim/terminalization/Worker/Provider work. Existing invalid-value and readable-mismatch statuses are preserved.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

## 2026-12-01 — ADR-080 CU-E isolate unreadable durable feedback event entries (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now catches ordinary exceptions raised while reading event/payload fields during reverse durable-event selection. It returns `feedback_event_ledger_unavailable` with metadata-only diagnostics and performs no feedback validation, claim, terminalization, Worker or Provider continuation for an unreadable proof ledger.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.


## 2026-12-01 — ADR-080 CU-E exact refused-claim cleanup identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The known pre-registration Worker-refusal cleanup now accepts only exact built-in string Request/Operation/digest inputs and type-checks the stored Request ID, lifecycle state and feedback claim tuple before equality. Non-built-in-string or malformed stored values fail closed without custom comparison, in-memory mutation or Request-store writes. This does not alter ambiguous submission behavior: the durable claim remains preserved and is never replayed automatically.

Source: `backend/agent/core/request_state.py`; regression: `backend/tests/test_request_state_persistence.py`.
Source commit: `5ec77784da0786d142c0315a00d29193f07c3845`; regression commit: `3cc72a7bde561e1535a906f1f9e823a070f63e12`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The retained compatibility helper `RequestStateManager.prepare_computer_use_feedback` now requires exact built-in string inputs and validates its stored Request identity, lifecycle state and optional Operation/feedback claim IDs before equality. Malformed values fail closed without mutation or Request-store writes. The helper remains non-canonical; production feedback admission continues to use the atomic Operation-scope-release plus feedback-claim transition.

Source: `backend/agent/core/request_state.py`; regression: `backend/tests/test_request_state_persistence.py`.
Source commit: `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression commit: `1b09016f6eed4abeb97445d98ed611fd9a235139`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The atomic Operation-scope-release/feedback-claim transition and final Worker dispatch-admission fence now require a built-in Request dictionary and exact built-in lifecycle/claim strings before equality. Claim preparation requires `awaiting_computer_use`, Computer Use enabled and execution admission absent/`None` or explicitly false. Worker registration independently requires `queued`, the exact Operation/digest/queued claim, Computer Use enabled and execution admission absent/`None` or explicitly false. Malformed state fails closed before persistence or callback/task registration.

Source: `backend/agent/core/request_state.py`; regression: `backend/tests/test_request_state_response_contract.py`.
Initial source commit: `154c26b3ddd56420c9525673c7e7d835bfae9447`; compatibility follow-up: `791fdbd2da8da992079fec2f839bfbda43855498`; regression commit: `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup Request recovery now accepts only built-in Request mappings and exact built-in Request-store key, embedded Request ID and lifecycle status strings before snapshotting or compare-and-persist. Specialized feedback-dispatch interruption classification additionally requires exact built-in feedback-state, Operation ID and digest strings. Malformed feedback claim metadata receives generic interrupted-Request recovery; valid durable claims remain evidence and are never replayed.

Source: `backend/agent/core/request_state.py`; regression: `backend/tests/test_request_state_recovery.py`.
Source commit: `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression commit: `2cce58020086d7ad67fdb40ac7f46ff50f607b60`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.



## 2026-12-01 — ADR-080 CU-E exact built-in snapshots at feedback-resume boundaries (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume entry now rejects custom Request and initial Session dictionary subclasses before reading their fields or inspecting the Session event ledger. The final Worker Session re-read independently requires an exact built-in dictionary; a custom mapping is treated as unavailable admission proof, preserving the durable feedback claim and the existing fail-closed Request terminalization behavior. Session resource-budget metadata is type-fenced before comparison.

Source: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `581907f7b26f6380aeb5eead0e77a95ba5e1deef`, `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`; regression commit: `466296c85d382005837bc7ae7619732647bdf456`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL.


## 2026-12-02 — CU-F read-only Workspace Tool source slice (VALIDATION NOT RUN)

The current Provider Tool Registry adds bounded `inspect_workspace` and `read_workspace_file` handlers behind the trusted Local Agent. The handlers bind the Session to the active Workspace identity, enforce Request/Session/deadline rechecks, reject traversal/symlinks/special files, and cap directory/file output. Workspace mutation and process/test execution remain unavailable pending a separate digest-bound Workspace Operation approval and existing Action execution integration. CU-F is not complete. Tests and validation were not run by explicit instruction.


## 2026-12-02 — CU-F separate Workspace Operation approval source slice

Workspace change proposals now use a separate durable Workspace Operation namespace and dedicated approval endpoint, rather than reusing Computer Use UI Operation approval. The proposal handler canonicalizes Actions through ActionProtocol and persists a digest-bound envelope; it does not execute or mutate Workspace. Workspace execution and test Tools remain unavailable pending their trusted execution paths. Validation NOT RUN; CU-F remains in progress.

## 2026-12-02 — ADR-080 CU-F approved Workspace Action dispatch source slice (IN PROGRESS; VALIDATION NOT RUN)

The Backend Tool Registry and trusted Local Agent now expose execute_workspace_action as an identity-only dispatch for a previously approved, immutable Workspace Operation. The handler validates the complete stored Action set, claims the Operation under the Request cancellation fence, and dispatches through the canonical ActionExecutor outside the Request lock. Lease and scope checks prevent replay and fence ambiguous outcomes.

This does not complete CU-F. run_workspace_tests and the Desktop Workspace approval UI remain pending. No tests or static validation were run; no PASS is claimed.

## 2026-12-02 — ADR-080 CU-F Workspace test ProcessManager source slice (IN PROGRESS; VALIDATION NOT RUN)

The five normative Workspace Tools are now represented in the Backend Registry and trusted Local Agent composition. run_workspace_tests creates a separate immutable test Operation on its first call and executes only after explicit approval plus an exact ID/digest resubmission. It permits one canonical Python test file, hashes that target, and uses a fixed Backend-owned Python/pytest command through ProcessManager with Request cancellation and the approved Worker Lease deadline. Provider-supplied executable/command fields are rejected. Ambiguous execution is UNKNOWN and never replayed.

This is not CU-F completion. Desktop Workspace approval presentation/integration remains outstanding. Tests and static validation NOT RUN; no PASS is claimed.



## ADR-080 CU-G — Provider Capability Matrix (2026-12-03)

Canonical policy: `backend/agent/provider_capability_matrix.py`.

- API Vision uses exact protocol/model allowlists shared with `agent/inference/api_vision.py`.
- Local Ollama Vision is live-probe-only; the existing inference adapter checks the selected model's live `/api/show` capability and calls the required authorization callback immediately before image dispatch.
- Local GGUF and WebView are text-only for Computer Use. GGUF ordinary-Chat Vision remains a separate capability.
- Tool adapter eligibility is constrained by Provider class: API → reviewed OpenAI Chat Completions v1 or Ollama Chat v1; Local → Ollama Chat v1; WebView/Custom → none. The closed request/response pair registry and Backend Tool Schema Registry remain additional independent gates.
- The trusted profile resolver enforces the matrix before composing Tool schema versions. Provider declarations only narrow; no self-asserted capability, fallback, Action authority or Workspace execution is added.

Regression source: `backend/tests/test_provider_capability_matrix.py`, `backend/tests/test_provider_tool_capability_profile_resolver.py`, `backend/tests/test_api_vision_inference.py` and `backend/tests/test_ollama_inference.py`. Developer-reported focused local validation: four-module pytest **31 passed, 1 warning, 22 subtests**; targeted Ruff over eight CU-G files clean; targeted compileall over the same files clean. The warning is the non-failing AnyIO `PytestRemovedIn10Warning`.

**Focused source/test/static-validation gate: PASS. Live API/Ollama/WebView runtime acceptance: OPEN.** Follow `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`; do not infer live image delivery or privacy acceptance from unit tests.


## 2026-12-03 — CU-C read-only AX Tool and Provider continuation source slice (VALIDATION NOT RUN)

The immutable Provider Tool Registry now includes `observe_application` with one exact `application_id` argument; Provider-selected window IDs, screenshots, visual capture and Actions are not accepted by this Tool. `ObservationTargetAuthorizationResolver` derives its allowlist from the owning Request's Backend-admitted, prompt-digest-bound TaskPostconditionManifest: v1 uses its explicit `required_tool=observe_application` postcondition, while v2 uses the separate `observation_targets` array. A v2 observation target does not make Task completion verifiable. The resolver fails closed for missing/invalid manifests, inactive Requests or out-of-scope applications.

`ObservationToolHandler` captures a fresh bounded macOS Accessibility snapshot under the Request's ProcessManager identity, registers the request-owned snapshot and delegates projection to `ObservationToolResultAssembler`. The returned result remains explicitly untrusted and contains no media bytes. AgentContainer composes the handler into the trusted Consumer.

After a successful read-only observation, RequestWorker closes the exact Provider interaction, starts a new bounded Session iteration, and sends the bounded observation projection back to the same Session-bound Provider. It does not re-run Task intake, switch Providers, grant Action authority or treat observation as approval. A subsequent mutation still requires `propose_operation`, a distinct user approval and the existing verified Action path. CU-F Workspace execution configuration is unchanged.

Regression source: `backend/tests/test_computer_use_observation_target_authorization.py`, `backend/tests/test_computer_use_provider_tool_definitions.py` and `backend/tests/test_provider_tool_interaction_lifecycle.py`. Validation NOT RUN on this revision; live AX, TCC and Provider E2E acceptance remain OPEN.


## 2026-12-03 — Desktop Computer Use Task/Session route alignment (VALIDATION NOT RUN)

The Desktop Computer Use entry point for eligible Local Ollama and API Providers now queues through `TaskService.queueTask(computerUseEnabled: true)` instead of creating an inference-only Session and asking Desktop to manufacture the initial Operation. Backend TaskRunner owns Request/Session admission, Provider Tool capability negotiation, Tool Call admission and Operation proposal persistence. Desktop polls the canonical Request status, treats `awaiting_computer_use` as non-terminal, loads the pending Operation for explicit approval, and retains the exact Request identity while approval/action execution is in progress.

When the caller does not supply explicit `computer_use_postconditions`, TaskRunner derives one only from an exact supported application directive in the user's task (for example, launch → `application_running`, focus/observe → `application_focused`) and the Backend's exact canonical-alias plus installed-application catalog resolver. Unsupported or ambiguous targets remain unverifiable; no Provider classification is trusted to create this manifest. A supplied explicit postcondition list remains authoritative and is validated by the existing manifest builder.

Desktop still uses the existing digest-bound Operation approval and Action execution UI after the Backend proposes an Operation. The Backend remains authoritative for Action admission, dispatch, independent verification and feedback. The legacy direct API inference helper remains in source for compatibility but is no longer called by the API Computer Use submit path. Validation NOT RUN; Desktop Flutter tests and a live API-provider Task remain open.


### 2026-12-03 — CU-F isolation in the canonical Task Tool registry (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

The production `AgentContainer` now builds its canonical Computer Use Task Registry with `include_workspace_tools=False` and `include_workspace_tests=False`. The Task consumer composes only the read-only `observe_application` handler; `propose_operation` remains the reserved OperationCoordinator path. Workspace inspection, file reads, Workspace change proposals, Workspace Action execution and Workspace test execution are not advertised or dispatched by this Computer Use Task runtime. The existing CU-F Workspace classes and schemas remain available only to separate explicit compositions; this change does not enable them. The optional Workspace store argument is retained only for API composition compatibility and is not injected into the Task consumer.

Focused schema regression: `test_application_task_registry_excludes_all_workspace_tools`. Validation NOT RUN; CU-F remains closed.


## 2026-12-03 — Desktop Provider eligibility is declaration-bound (VALIDATION NOT RUN)

Desktop Computer Use provider selection now requires the exact reviewed adapter identifier (`openai_chat_completions_v1` for API or `ollama_chat_v1` for Local) and an exact-model `computer_use_tool_capabilities` declaration containing both `observe_application` and `propose_operation` at schema version `1.0`. Generic Vision support, model-name allowlists, Local GGUF, and an untrusted model claim alone do not establish Tool Calling eligibility. Backend capability negotiation remains authoritative and independently validates the declaration against the adapter and application-only Registry.


### 2026-12-03 — Focused Task completion requires durable AX Tool evidence (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

A Task postcondition that declares `required_tool=observe_application` cannot be finalized from process/focus state alone. `TaskPostconditionEvidenceCapture` requires a matching successful `ToolCallCompleted` Session event for `observe_application`, bound to the exact manifest application ID and carrying a non-empty evidence-reference list. `TrustedProviderToolConsumer` persists the Tool name, canonical application ID, result status and evidence references in the terminal Session event; non-success Tool Results are recorded as `ToolCallRejected`. The finalizer then independently captures and verifies the current application-focused postcondition as before. Focus-only Tasks omit `required_tool` and do not trigger an AX content read.

This prevents a Provider from claiming that it observed or focused an application without actually completing the authorized AX Tool Call. The AX Tool description instructs the Provider to use it before declaring an application-focused Task complete. Application-running-only launch Tasks retain their existing independent process-state verification. Validation NOT RUN.


## 2026-12-04 — ADR-080 CU-I.1 native ingress provenance enforcement

Native Tool responses now pass through ProviderToolIntent provenance construction and trusted matching before Request-bound admission. The original task digest is sourced from the Session task manifest; the exact outbound Provider prompt is hashed by ProviderToolTurnContext at dispatch; the Tool schema digest is derived from the closed Backend registry. No Provider-supplied provenance is trusted. Existing v1 call envelope, Session event/replay schema and trusted execution/approval boundaries are unchanged. Structured-output and mediator routes remain disabled; focused local validation is pending.
## 2026-12-04 — ADR-080 CU-I.3 OpenAI structured-output route source integration (LOCAL VALIDATION PENDING)

The optional structured-output route is now wired as an explicit mode within the existing Provider Tool path. computer_use_tool_mode is trusted Provider configuration, defaults to native, and accepts structured_output only with the OpenAI Chat Completions adapter. The selected mode is bound to the trusted capability profile and Session-bound capability lease. AgentContainer selects the corresponding decoder; ProviderToolTurn projects a strict versioned schema into the typed transport envelope; DynamicHTTPProvider enforces configuration/transport mode agreement and emits response_format without native tools.

The decoder is restricted to the exact negotiated Tool set, normalizes one strict JSON intent into ProviderToolCall v1, and sends it through the same provenance-bound ingress and Request-bound admission path as native Tool Calls. It creates no alternate Tool execution or approval path. Native mode remains the default and unchanged. Local validation and live Provider compatibility testing are pending; CU-I.3 must not be reported PASS until developer-local tests, Ruff and compile validation succeed.


## 2026-12-04 — ADR-080 CU-I.4 trusted mediator identity profile (LOCAL VALIDATION PENDING)

The Backend now has a dedicated `ProviderToolMediatorProfileResolver` and immutable `TrustedProviderToolMediatorProfile`. The primary Provider may explicitly opt in using a versioned mediator selection (Provider ID, Model ID, configuration revision); absent/disabled selection remains off. The resolver validates the distinct mediator Provider, exact configured model, supported dynamic HTTP runtime and reviewed text protocol, then binds a separate Provider fingerprint and mediator role. Configured credentials are checked ephemerally via the injected credential resolver and are not retained in the profile.

This is configuration and identity resolution only. No mediator transport call, task/context projection, Tool intent generation, admission, execution, approval or fallback has been introduced. Local pytest/Ruff/compile validation is pending.

## ADR-080 CU-I.5 — constrained mediator route (SOURCE COMMITTED; VALIDATION PENDING)

The mediator route is opt-in and separate from the primary Provider identity. AgentContainer selects it only when trusted primary Tool negotiation produces an empty Tool set and the configured mediator profile resolves. The one-shot mediator call uses protocol-owned bounded HTTP transport, a minimal Task/Tool projection, strict single-intent parsing, a durable Request-fenced attempt event and Backend-generated mediator provenance. Proposals pass the same Request-bound Tool admission and TrustedProviderToolConsumer as native/structured-output calls; the mediator cannot execute Tools, Actions, approvals or follow-up operations. Local focused validation remains pending; primary continuation and Desktop disclosure are separate later milestones.


## 2026-12-09 — CU-J.0 source reconciliation and contract freeze

The authoritative comparison is recorded in `docs/computer-use/CU-J_SOURCE_RECONCILIATION.md`.

**Important distinction:** the ADR-080 Task-level Provider Tool path and the existing per-Operation Chat/Approval API are separate surfaces. Provider Tools currently expose AX-only `observe_application` and a launch/focus-only, one-Action `propose_operation`. The per-Operation API already owns one-shot ScreenCaptureKit capture, consent, VisualEvidenceStore, dual observation, API Vision processing and Action admission/execution. Existing components must be reused; the per-Operation API does not imply that these capabilities are already exposed through Provider Tools.

ADR-073 is the text-only default; ADR-080 Decision 7 is the narrow consented visual exception. The current native-input foundations include an older bounded pointer/keyboard boundary and an Operation-bound helper for semantic checkbox click, Tab and approved text, plus candidate visual click mapped to a unique AX checkbox. Production Action descriptors remain launch/focus only. General local OCR and a Logical Pointer/Input Scheduler are not present.

CU-J.0 also corrected the Operation model to enforce ADR-080's one-application-per-Operation invariant when an explicit action plan is supplied. Regression is committed; developer-local validation is pending. No new Tool or Action is enabled.

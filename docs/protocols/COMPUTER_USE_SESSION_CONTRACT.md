## 2026-12-06 — ADR-138 Local GGUF text-completion Tool proposal amendment

The Local GGUF route uses ordinary chat completion with the trusted Tool Intent schema projected into prompt text. It does not send an engine-side `response_format` or require grammar/constrained decoding. The assistant response is untrusted and must pass the existing strict response decoder, trusted Tool Schema Registry, Request/Session provenance checks and ProviderToolResponseIngress Request-bound admission before the existing consumer/approval/action path. No new Tool authority, dispatcher or execution path is introduced.

This supersedes earlier statements in this contract that Local GGUF has no reviewed Backend Tool transport. Implementation is committed; developer-local validation and live Gemma completion remain pending. See ADR-138 and `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

---

## 2026-12-06 — CU-GGUF.2 bounded completion-response streaming (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The local GGUF Computer Use completion transport now reads the HTTP response through HTTPX streaming with an 8 KiB decoded-body ceiling. It stops consuming the response when the accumulated body crosses that bound, parses JSON only after bounded collection, and maps invalid UTF-8/JSON to the existing invalid-response error. The assistant content limit remains independently enforced, and all error paths retain the existing child-process cleanup/capacity-release guard. A regression verifies overflow short-circuiting and process reaping. Source commit: cbcd12deb29e96b8f769cf40b14ae4bcb26f3a73. Local validation is pending; this change does not establish live llama-server/real-GGUF acceptance.

---

## 2026-12-06 — CU-GGUF.2 repeated-cancellation cleanup focused Backend validation PASS

Developer-reported local Backend regression evidence:
- Pytest: **11 passed, 5 subtests passed** across the GGUF Computer Use API and inference modules.
- Targeted Ruff: **All checks passed!**
- Targeted compileall: completed without diagnostics.
- One non-failing AnyIO deprecation warning (PytestRemovedIn10Warning, deprecated CallSpec2 alias).

The new regression covers a second cancellation during process cleanup and verifies termination escalation and reaping. This focused evidence does not establish full Backend acceptance or live llama-server/real-GGUF interoperability. See docs/history/VALIDATION_LOG.md for exact commands and output.

---

## 2026-12-06 — CU-GGUF.2 focused Backend + Desktop regression validation

Developer-reported focused regression evidence:
- Backend pytest: **50 passed, 7 subtests passed**; targeted Ruff and compileall passed.
- Desktop Flutter: **44 tests passed**; targeted analyzer reported **No issues found**; `git diff --check` was clean.
- The Desktop selection covers model-selection policy, Operation/model binding, Operation service and Operation runner. The Backend selection covers GGUF inference and Provider Tool capability/runtime resolution.

The focused validation does not establish full Backend/Desktop acceptance, live llama-server/real-model interoperability, or overall Computer Use acceptance. A Dart formatter run was not reported. Exact command output and source commits are in `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 local Computer Use transport (SOURCE COMMITTED; VALIDATION PENDING)

GGUF Local Providers in the Text & conversation specialty now use CU-I's strict structured-output route over the verified bundled llama-server. Backend-owned JSON Schema constrains the response; the resulting proposal still passes through the existing CU-I provenance, admission and trusted consumer path. The per-interaction server is bound to a unique private UDS socket (no TCP listener), API-key protected, single-lease and cleaned up after child termination/reaping on completion, failure or cancellation. Ordinary GGUF chat remains on llama-cli. Local validation and real-model acceptance are pending; no PASS is claimed. See ADR-136, LOCAL_GGUF_INFERENCE.md and COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-12-05 — ADR-080 CU-I.8 shared response-ingress contract

Native Provider Tool Calling and strict structured output continue to enter through their trusted wire decoders in `ProviderToolResponseIngress.admit_response`. The mediator's strictly parsed canonical proposal now enters through `ProviderToolResponseIngress.admit_mediator_intent`; that method reconstructs the provenance envelope from the trusted mediator profile and current primary Session, validates the same Request/Session/interaction/task/schema/capability bindings, then invokes the same internal canonical intent validation and Request-bound admission path.

The mediator-only ingress binding accepts no raw wire response and exposes no dispatch method. All three routes return the existing `ProviderToolResponseAdmission` value consumed by the existing `TrustedProviderToolConsumer`/RequestWorker path. ProviderToolCall v1, Session event schema, durable admission receipt, Operation approval and Action execution contracts are unchanged. Focused local CU-I.8 pytest (39 cases, 9 subtests), targeted Ruff and compileall are developer-reported PASS; live Provider acceptance and integrated remote routing remain pending.

---

## 2026-12-04 — ADR-080 CU-I.6 primary Tool Result continuation claim

A read-only Tool Result may be relayed to the exact primary Provider only after the trusted consumer has completed it and the RequestWorker has validated its correlation. Before closing the originating Provider interaction or submitting the continuation, the Backend MUST append `PrimaryToolResultContinuationStarted` under the owning Request/Session transition fence.

The event payload is closed and binds `request_id`, `session_id`, `iteration_id`, `provider_interaction_id`, `tool_call_id`, canonical `tool_result_sha256`, and the exact primary Provider ID, Model ID and Provider fingerprint. Session transition validation MUST require the matching active iteration/interaction, an empty Tool Call slot, active/non-cancelled Session, and exact equality with the immutable Session primary identity. The event is durable and never cleared. A duplicate claim for the same Tool Call or interaction MUST fail closed. After a claim is durable, an uncertain continuation submission MUST NOT be retried; this is at-most-once admission, not exactly-once Provider execution.

RequestWorker MUST revalidate the Request's exact primary Provider/Model/fingerprint before claiming and again before preparing the next turn. The continuation uses the existing RequestWorker → ExecutionEngine → ProviderBridge route and does not repeat Task intake. Observation content remains untrusted data. Operation proposals remain pending explicit approval and verified CU-E feedback; this event does not grant Action, Operation or approval authority.

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

For CU-I.2, the four reviewed native request/response pairs normalize into the same `ProviderToolCall` v1 and `ProviderToolIntent` v1.0 provenance envelope, then use the existing Request-bound durable admission receipt. Provider protocol selection remains bound to exact trusted Provider configuration and Session fingerprint. The expanded ingress regression covers all four pairs; no Session event/replay schema or admission receipt schema changed. Local validation is pending.

---

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

## ADR-080 CU-I.1 — Additive Tool intent provenance envelope

`ProviderToolIntent` v1.0 is an additive immutable wrapper around the existing `ProviderToolCall` v1. It requires origin, Request ID, Session ID/revision, primary Provider/Model/fingerprint, active iteration/interaction, both task digests, and Tool schema version/digest. Mediator origin additionally requires a distinct mediator Provider/Model/fingerprint and configuration revision. Its trusted `assert_matches` check compares exact active Session identity/revision/slots plus authoritative prompt, projection and Tool schema digests. The wrapper is validation-only and does not grant admission or execution authority. Existing Session event schema v1 and historical events remain unchanged; no provenance is fabricated during replay or migration. Current native ingress is not yet switched to this wrapper; CU-I.2 integration must do so before enabling compatibility routes.

---

## ADR-080 CU-I.0 — Frozen Session/identity rules (DESIGN ONLY)

- Primary Provider/Model and its exact fingerprint remain the immutable Session conversation destination.
- A candidate intent must bind both the immutable original Request prompt/task digest and the versioned bounded task-projection digest, as well as Request ID, Session ID/revision, active interaction slot, route and exact Tool schema version/digest.
- Mediator-origin intents additionally bind the mediator Provider ID, Model ID, fingerprint, explicit role and mediator configuration revision. The opaque primary prompt digest does not authorize disclosure of the original prompt or history to the mediator.
- Mediator use is disabled by default and explicit. Its input is allowlist-built, at most 8,192 UTF-8 bytes including exact allowed Tool schemas; credentials, unrestricted history, arbitrary Workspace/filesystem data, raw screenshots/media and hidden prompts are excluded.
- Frozen mediator ceilings: one invocation and one proposed Tool intent per interaction; at most 2,048 output tokens (or stricter enforceable limit); deadline min(15 seconds, remaining Request deadline); zero automatic retries; cancellation propagation; discard late results.
- Route precedence is native → strict structured output → explicitly enabled mediator → fail closed. The selected route is pinned for the interaction; no silent downgrade, cross-Provider fallback, replay or parallel Tool Call is allowed.
- CU-I.0 does not change Session event/replay schema, admission records, runtime code or authority. Any provenance schema migration belongs to CU-I.1 and must be versioned and recovery-tested.

See the CU-I contract for the complete threat model and compatibility requirements.

---

## ADR-080 CU-I — Optional mediator and structured-output continuation contract (PLANNED)

This section records the planned contract only; it does not authorize runtime behavior.

- The primary Provider/Model and its fingerprint remain the immutable Session conversation destination.
- Native Tool Calling is preferred. A strict structured-output route may be used only through a reviewed protocol mode and a bounded, duplicate-key-rejecting parser. Free-form text/markdown extraction is prohibited.
- An optional mediator must be explicitly enabled and separately bound to its exact Provider ID, Model ID, configuration fingerprint and role. Its identity must never replace the primary Session destination.
- Mediator input is a minimal, redacted, bounded projection of the exact task plus only the Backend-owned Tool schemas required for that task. Credentials, secrets, unrestricted Conversation history, arbitrary Workspace content and raw screenshot bytes are excluded.
- Every mediator proposal is untrusted. It must be bound to the exact Request, Session, primary prompt/task digest, active lifecycle slot, Tool schema version and mediator identity/configuration revision before it can enter the existing ProviderToolResponseIngress and Request-bound admission path.
- All routes normalize to the existing ProviderToolCall contract and use the existing ProviderToolRequestAdmissionService, ProviderToolAdmissionService and TrustedProviderToolConsumer. No second Registry, admission ledger or dispatcher is permitted.
- Tool Results and verified Operation feedback return to the exact primary Provider/Model through RequestWorker/TaskRunner continuation. Mediator failure, timeout, cancellation, stale identity or uncertain submission fails closed; no silent provider switch or replay is allowed.
- Mediator output cannot approve an Operation, authorize an Action, widen target scope, access Workspace or bypass ActionProtocol → ActionValidator → ActionExecutor.
- The current single-active-Tool-Call constraint, Session revision/cancellation/deadline fences, resource budgets and at-most-once recovery rules remain in force unless separately amended.

The full task breakdown and acceptance criteria are in `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`.

---

For Local Ollama, the ordinary Provider inference endpoint remains /api/generate. Tool-enabled Computer Use requests use the same-origin /api/chat endpoint. The Backend derives or validates that endpoint against the configured Provider origin; a different origin, query, fragment, or non-Ollama path fails closed.

## 2026-12-04 — Model eligibility and Tool discovery amendment

This amendment supersedes earlier wording that required an exact model-keyed computer_use_tool_capabilities declaration as a prerequisite for eligibility.

- The exact model ID is still bound to the Provider, Request, Session, provider fingerprint, and every Tool interaction. No model-name guessing or cross-model fallback is introduced.
- Eligibility is protocol-scoped. Reviewed API adapters are openai_chat_completions_v1, anthropic_messages_v1, and gemini_generate_content_v1; Local Ollama uses ollama_chat_v1. The Backend resolves the adapter from Provider type and configured wire protocol; an optional explicit adapter setting must match.
- A Provider must still declare chat or text-generation. A Vision-specialty model can be selected when it also supports text generation. API visual inference additionally requires vision or image-input in the exact Provider capability profile and a supported typed Vision protocol. Local Ollama Vision remains guarded by its live capability probe.
- If the exact model-keyed Tool declaration is absent, the discovery adapter advertises only the Backend-owned Tool Registry ceiling for that reviewed protocol. An exact declaration, if supplied, can narrow that set; it cannot expand it. A declaration for a different model is never reused.
- This is capability negotiation only. It does not grant Tool execution, create Operations, authorize OS Actions, or expose Workspace Tools. The canonical production Registry remains application-only; CU-F remains disabled; approval, Action admission, and independent verification remain unchanged.
- Local GGUF and WebView do not yet have a Backend Tool transport adapter and remain ineligible. A GGUF projector remains an auxiliary sidecar, not a standalone model.

**Validation state:** source/test commits exist; focused Backend/Flutter tests and live API/Ollama/vision acceptance are pending.


## 2026-12-03 — CU-F per-syscall cancellation/deadline fence (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

The five approved Workspace mutation Actions now run under a trusted Request mutation context whose callback does not retain the global ProcessManager lock. Each side-effecting filesystem syscall and durability syscall is routed through ProcessManager.run_current_mutation_step. The method atomically checks the owning Request's cancellation tombstone and deadline and invokes exactly one syscall under the same lock used by cancellation latching. Cancellation can be latched between syscalls; a later syscall is rejected. An admitted syscall may still block and is not forcibly interrupted. Private temporary staging cleanup remains best-effort after cancellation/deadline failure.

Source: ProcessManager commits 857633256ea95f4877de9d49615dc00fc0218773; FileSystemManager commits 7524136d5b5ce9fe17d52fc6ac081d446b3f24fa and a67bd2fb20fac14d0480f0765e4fcab4cae55397. Regression: test_process_manager commits 860a3c5d834585bc16c9d6323154f1357eb442c1, f6caa2d0ffd113616590ecc3f72cd0db295cacf9 and 618dbc2c68883a6c6528011518c8006ccf80d6ee, 8a44b2f430442d0fb9ab67d93dbb0e3042587c47; test_workspace_publication commit 9d407778d0c3f61ac67d67519f1ee2e854dccc8b. Local validation pending. Production Workspace mutation remains gated.

---

## 2026-12-03 — CU-F recovery isolation when one candidate cannot be persisted

Recovery MUST isolate ordinary persistence failures to the affected candidate. If fencing an expired `executing` record cannot be persisted, that candidate is not counted as recovered and must not be assigned a known terminal result. The sweep MUST continue to independent records. A later recovery invocation may retry the still-`executing` candidate; it MUST transition to `outcome_unknown` and MUST NOT be dispatched again. If the underlying write reached atomic replacement before a durability error, a later read either observes the already-fenced terminal state or, after crash recovery, fences the remaining `executing` state; neither path authorizes replay. Process-control `BaseException` values continue to propagate.

Regression: `backend/tests/test_computer_use_workspace_operation_store.py::test_recovery_continues_after_one_candidate_persistence_failure` (test source commit `f855db68197d76bb5589f198b68c5f270055f41c`; import-order-only follow-up `68be557931facd7168879f454e994c6145dfe780`). Local validation pending. This strengthens recovery resilience only and does not alter production Workspace execution gates.

---

## 2026-12-03 — CU-F per-record Workspace Operation recovery isolation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Workspace Operation startup recovery now processes persisted records independently. A malformed, unreadable, or unpersistable candidate is left untouched, emits a metadata-only warning containing only a canonical filename Operation ID (when valid) and exception type, and does not prevent independent expired leases from transitioning to `outcome_unknown`. The sweep continues for ordinary per-record exceptions; process-control `BaseException` values still propagate. No malformed record is repaired, replayed, or assigned an inferred terminal outcome.

Source: `backend/agent/computer_use/workspace_operation_store.py`; regression: `backend/tests/test_computer_use_workspace_operation_store.py` (`test_recovery_isolates_corrupt_record_and_recovers_other_expired_claims`). Commits: `596ef9c45c449e28248ae8b8032fc885a7dc622b`, `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local unittest, Ruff, formatting and compile validation are pending. This does not change Workspace execution availability or production gates.

---

## 2026-12-02 — CU-F bounded Workspace writes and platform atomic rename

The five approved Workspace mutation Actions are bounded at the FileSystemManager boundary: UTF-8 publication payloads are limited to 1 MiB, and file content is sent through individual os.write calls of at most 65,536 bytes. The active Request mutation deadline is checked before each write syscall, before file fsync, before publication, and before parent-directory fsync. Oversized content is rejected before Workspace parent directories or temporary files are created.

move_file uses Linux renameat2(RENAME_NOREPLACE) or macOS renameatx_np(RENAME_EXCL). The racy stat + ordinary rename fallback is removed. Unsupported platforms, unavailable native symbols and filesystems that reject the exclusive rename flag fail closed; no weaker rename is attempted.

These controls bound payload size and each write request, but they do not hard-interrupt a syscall already entered. In particular, fsync and metadata syscalls may still block in the kernel. A deadline checkpoint rejects the next syscall after expiry; an ambiguous or partial effect remains UNKNOWN and is never replayed. File replacement remains unsupported. Production execute_workspace_action remains unavailable pending local regression and platform validation.

Source: backend/agent/filesystem.py commit e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed. Regression: backend/tests/test_workspace_publication.py commits 9dc22b49e80882aca0b69058600ad84aedc6f7a5 and 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa. Validation NOT RUN.

---

## 2026-12-02 — CU-F Request-scoped mutation deadline checkpoints

The approved five filesystem Actions now receive a trusted in-process ActionMutationContext derived only from the validated Workspace Operation execution lease and active Session. Its deadline is the earlier of execution-lease expiry and Session deadline. ActionExecutor dispatches the five mutation Actions through ProcessManager.run_with_request_mutation_guard. FileSystemManager consults the active guard immediately before each Workspace mutation boundary, including parent mkdir, temporary file create/write, publication link, delete unlink, directory mkdir and rename.

The guard performs Request/deadline admission and installs a trusted mutation context, but does not hold the ProcessManager lock for the complete Action callback. Each side-effecting Workspace filesystem syscall and required durability syscall is invoked through ProcessManager.run_current_mutation_step. That primitive checks the cancellation tombstone and deadline and invokes one syscall while holding the same lock used to latch cancellation. Cancellation can be latched between syscalls, but cannot be acknowledged between the check and invocation of an individual guarded syscall. The next guarded syscall is rejected after cancellation or deadline expiry. A syscall already admitted may still block; cancellation waits for it to return, and hard interruption is not claimed. If an Action has begun and the outcome may be partial or ambiguous, the existing Workspace Operation handler records or retains UNKNOWN and does not replay the Operation.

This is still not permission to enable production execute_workspace_action. Local test/lint/compile validation has not been run, and hard interruption of an in-flight filesystem syscall is not claimed.

Regression source: backend/tests/test_computer_use_workspace_tool_handlers.py (cancelled admission and deadline expiry between filesystem steps). Validation NOT RUN.

## 2026-12-02 — CU-F cancellation-serialized mutation admission primitive

ProcessManager.run_with_request_mutation_guard validates the Request identity/deadline and cancellation tombstone before callback entry, then installs the trusted context without retaining the ProcessManager lock across the callback. Every Workspace mutation syscall MUST use ProcessManager.run_current_mutation_step, which performs the cancellation/deadline check and one syscall under the cancellation-latch lock. This permits cancellation to be recorded between syscalls while serializing cancellation against each individual syscall admission.

The primitive does not interrupt an already-running OS syscall. Ambiguous in-flight effects remain UNKNOWN. Production execute_workspace_action MUST remain unavailable until the complete integration, platform boundedness evidence and local validation are satisfied.

Regression source: backend/tests/test_process_manager.py (two new mutation-guard tests). Validation NOT RUN.

## 2026-12-02 — CU-F production Workspace mutation gate (2026-12-02)

Although Request identity is propagated through the ActionExecutor dispatch context, production MUST keep `execute_workspace_action` unregistered until hard deadline and cancellation enforcement cover every synchronous filesystem mutation boundary. `WorkspaceToolHandlers` defaults this capability off and requires an explicit internal-only flag to expose it; the production AgentContainer does not inject ActionExecutor/ActionValidator into this handler. Regression harnesses may opt in solely to exercise the otherwise-closed path. The fixed-profile `run_workspace_tests` remains a separate ProcessManager path with its exact Worker Lease deadline. This gate preserves the existing fail-closed requirement and grants no new Provider or Action authority.

### CU-E clarification — isolate interrupted Session recovery candidates (2026-12-02)

The durable `ComputerUseSessionStore.recover_interrupted()` startup sweep MUST isolate ordinary failures to the individual Session candidate. A failure while loading, validating, classifying or persisting recovery for one Session MUST increment the aggregate `rejected` count, emit metadata-only diagnostics containing the validated Session ID and exception type, and continue with independent Session IDs. The Session whose proof or recovery transition failed MUST remain fail-closed; the sweep MUST NOT synthesize a terminal outcome, replay a Tool Call/Operation, clear an unknown-outcome fence, or infer that an uncertain persistence result was committed. Process-control `BaseException` values MUST propagate.

Directory enumeration and verified storage-root failures remain sweep-level failures because no trustworthy candidate set is available. Existing per-Session event-ledger authority, revision CAS, cancellation recovery, deadline handling, deferred Provider-interaction behavior and `reconciliation_required` no-replay semantics remain unchanged.

Regression source: `backend/tests/test_computer_use_session_store.py`. Source: `2596c6d0f18427cf462d42f1bf0135d664791ffb`; regression: `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`, import-order follow-up `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — atomic Task-level Session admission against Request terminalization (2026-12-02)

Initial Task-level Session admission MUST be serialized with Request cancellation and every terminal Request transition. TaskRunner MUST create the durable Session through the RequestStateManager admission boundary while the Request admission/cancellation lock is held. Admission is permitted only for the exact live built-in Request dictionary whose embedded Request ID is an exact matching built-in string, whose status is exactly `created`, and whose Computer Use enablement flag is exactly `True`.

The admission callback MUST be synchronous and limited to bounded local Session persistence. It MUST NOT mutate Request state or dispatch Worker, Provider, Tool or native Computer Use work. The lock MUST remain held until Session-store creation returns. Terminal callbacks continue to execute after the lock is released; therefore, if terminalization wins first (or cancellation wins where the lifecycle permits it), Session admission MUST be rejected without creating a Session, and if Session creation wins first, the subsequent terminal callback MUST observe the durable Session and reconcile it.

A rejected admission MUST preserve the already-terminal Request and MUST NOT attempt to reopen or downgrade it. This rule closes the Request-terminal-callback-before-Session-create race; it does not alter Operation execution, unknown-outcome reconciliation, feedback claims or at-most-once Worker submission.

Regression source: `backend/tests/test_task_runner_computer_use_session_admission.py`. Source commits: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`, typing `3ec73e2880e2256636fe49c79a34fe6cdb9c25b7`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`; regression `483d4cf54df371f806ed8fe0e333e91458a308b7`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — exact Request proof at Task-level Session admission (2026-12-02)

Before creating a durable Task-level Session, TaskRunner MUST accept only an exact built-in Request dictionary and an exact built-in Request ID. The embedded Request ID MUST be an exact built-in string matching the bounded input ID before equality. The Computer Use enablement flag MUST be exactly `True`; Conversation, Provider and Model bindings MUST be bounded exact built-in strings; the Provider fingerprint MUST be an exact lowercase 64-character SHA-256 string; and creation/deadline timestamps MUST be exact built-in ISO-8601 strings with timezone information.

If a Task postcondition manifest is present, its container, key strings, schema version, postcondition list, entry dictionaries and entry values MUST use the exact built-in types and canonical field shape before manifest validation. Malformed or unreadable Request proof MUST fail closed before Session-store creation. No Session may be created from a custom mapping, custom identity comparison, malformed binding, fingerprint, timestamp or manifest.

The Session deadline remains bounded by both the persisted Request deadline and the canonical maximum Session lifetime. This is an admission proof fence only; it does not change Provider authority, Operation approval, Action execution, feedback claim atomicity or at-most-once Worker submission.

Regression source: `backend/tests/test_task_runner_computer_use_session_admission.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — exact Request state/status proof at terminal cleanup boundaries (2026-12-02)

The in-process terminal cleanup retry MUST accept only an exact built-in Request dictionary. Its embedded Request ID MUST be an exact built-in string matching the bounded pending key, and its lifecycle status MUST be an exact built-in string before terminal-status membership checks. A custom Request mapping or non-string status MUST be rejected without invoking custom accessors or equality; the candidate remains pending and independent candidates continue.

Startup terminal reconciliation MUST likewise accept only an exact built-in live Request dictionary and MUST type-check both the enumerated snapshot status and the freshly read live status as exact built-in strings before comparing them or checking terminal membership. Malformed proof is isolated to that candidate; no terminal callback or cross-store cleanup is authorized from it. Existing Request-lock snapshot capture, callback-outside-lock behavior, metadata-only diagnostics, and ordinary-Exception isolation remain mandatory. Process-control BaseException values are not normalized.

Regression source: `backend/tests/test_request_state_response_contract.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — canonical terminal feedback proof before Request Operation-scope handoff (2026-12-02)

When terminal Operation verification or replay handles a live Task Request in `awaiting_computer_use`, the Request's Operation scope MUST remain bound until TaskRunner can atomically release it with the durable feedback-dispatch claim. The terminal verifier's handoff guard MUST receive the authoritative terminal Operation snapshot and MUST NOT authorize handoff from an Operation ID match plus a dictionary-shaped feedback field alone.

The guard MUST require an exact built-in terminal Operation dictionary whose exact built-in Operation ID, Request ID, Conversation ID and succeeded/failed status match the verification request. It MUST validate the complete exact built-in Session event ledger and require OperationVerified/Reconciled proof for both the same Operation ID and the same terminal outcome. It MUST rebuild the canonical digest-bound feedback projection from the bound Session and authoritative Operation, validate the persisted feedback against the Session/Operation identity and outcome, and require exact equality with that rebuilt projection. Empty, forged, malformed, mismatched or unreadable feedback proof MUST fail closed and preserve the Request Operation scope. This rule applies to first-time success/failure finalization and terminal replay/recovery paths; it does not permit Provider replay or direct Request-scope release.

Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — validate complete terminal Operation evidence before Session reconciliation (2026-12-01)

Before terminal Operation reconciliation may return a terminal Session, append or replay a Session event, release an active Operation fence, or transition Session lifecycle state, it MUST validate the canonical digest-bound terminal feedback projection against the bound Session. This validation MUST cover the terminal success/failure attestation, its verification digest, declared success conditions, and every Action Ledger outcome/evidence reference. A non-empty status label or a present-but-empty attestation dictionary is not independent proof. Invalid or corrupted evidence MUST fail closed with SessionConflict and MUST NOT mutate the Session.

Regression source: backend/tests/test_computer_use_task_session_lifecycle.py. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — terminal Operation replay outcome binding (2026-12-01)

When Session reconciliation resumes after the active Operation scope has already been released, the complete durable Session event ledger MUST prove both the exact Operation ID and the exact terminal outcome. For each OperationVerified or Reconciled event inspected, payload.operation_id and payload.operation_status MUST be exact built-in strings, and the status MUST be succeeded or failed. A matching Operation ID whose recorded outcome differs from the durable terminal Operation snapshot MUST raise a reconciliation conflict; it MUST NOT release or terminalize the Session based on mismatched proof. The caller MUST pass the verified Operation status into the ledger proof check.

Regression source: backend/tests/test_computer_use_task_session_lifecycle.py. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — exact Operation terminal proof and fail-closed feedback handoff release (2026-12-01)

The Operation terminal-verification entry MUST accept only an exact OperationTerminalVerificationRequest whose Operation ID, expected digest, Request ID and Conversation ID are exact non-empty built-in strings. The durable Operation snapshot MUST be an exact built-in dictionary; its identity, status, provider/model and optional recovery-code fields MUST be type-checked before comparison or lifecycle branching. The live Request and recovery Session snapshots MUST likewise have exact built-in containers and exact string identity/lifecycle fields before comparison. The complete Action Ledger MUST be an exact list of exact dictionaries with exact string statuses and exact boolean outcome-verification flags. Action parameters, postconditions and evidence metadata MUST be type-fenced before digesting or comparing them. The Operation envelope returned after the verification claim MUST be revalidated before constructing the read-only verifier request.

For a live Task Request whose Operation scope is retained for feedback dispatch, terminal scope release MUST require positive evidence from an exact Session snapshot and exact event ledger proving the matching OperationVerified/Reconciled feedback handoff. A missing, malformed or unreadable Session/event ledger MUST return a non-release result; it MUST NOT fall through to the ordinary scope-release callback. This preserves the atomic Request scope-release/feedback-claim boundary and avoids a duplicate-dispatch/crash window.

Regression sources: backend/tests/test_computer_use_operation_terminal_verification.py. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — exact Request snapshot and post-claim reread identities (2026-12-01)

Startup Request snapshot enumeration MUST accept only exact built-in Request dictionaries. When filtering by lifecycle status, the stored status MUST be an exact built-in string before comparison with the requested status; malformed/custom values MUST be skipped with metadata-only diagnostics, without invoking custom mapping accessors or equality behavior. Independent valid Request snapshots MUST continue to be returned.

After the atomic feedback-claim transition rejects, the central resume path MUST treat the subsequent Request read as a separate proof boundary. It MUST require an exact built-in dictionary, an exact built-in Request ID matching the requested Request, an exact built-in lifecycle status, and None or exact built-in strings for the feedback Operation ID, digest and claim state before any equality or duplicate-claim classification. Invalid proof MUST return feedback_dispatch_claim_mismatch; it MUST NOT submit Worker work or clear a claim. This preserves the at-most-once rule.

Regression sources: backend/tests/test_request_state_response_contract.py and backend/tests/test_task_runner_computer_use_feedback_recovery.py. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---


### CU-E clarification — exact built-in event-ledger containers and feedback fields (2026-12-01)

The central `TaskRunner.resume_computer_use_feedback` path MUST require the complete Session event-ledger result to be an exact built-in `list`. Every entry MUST be an exact built-in `dict` with an exact built-in string `event_type` and an exact built-in dictionary `payload` before any event selection begins. A malformed entry anywhere in the ledger MUST reject the complete proof with `feedback_event_ledger_unavailable`; a valid later event MUST NOT mask it.

For a candidate `OperationVerified`, `Reconciled` or `ApprovalDecided` event, the Operation identity MUST be an exact built-in string before comparison. Verified/Reconciled candidates MUST carry an exact built-in string `operation_status` and exact built-in dictionary `feedback`. ApprovalDecided candidates MUST carry an exact built-in string `decision`; a rejected decision MUST additionally carry an exact built-in string `operation_digest` and exact built-in dictionary `feedback`. The feedback `outcome` MUST be `None` or an exact built-in string before comparison. Malformed matching proof fields MUST fail closed; custom equality/accessors MUST NOT execute.

Startup feedback recovery MUST apply the same exact built-in ledger/list/event/payload and candidate identity/feedback fences before it selects a candidate for the central resume path. A malformed candidate increments the bounded rejected count and does not resume a continuation. These checks do not change digest validation, atomic Request claim, Session revision fencing, Worker admission, or the at-most-once/uncertain-submission rule.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
### CU-E clarification — exact identity at feedback-resume entry (2026-12-01)

`TaskRunner.resume_computer_use_feedback` MUST reject Request ID and Operation ID values unless `type(value) is str`; subclasses are not accepted. Before comparing the initial stored Request ID with the caller identity, the snapshot's Request ID and lifecycle status MUST be exact built-in strings, and its optional `computer_use_operation_id` MUST be `None` or an exact built-in string. Invalid input returns the existing invalid-identity result; malformed stored identity returns `request_not_resumable`. These checks MUST occur before Session lookup, event-ledger reads, claim mutation, Worker registration or Provider continuation. Custom equality must never be invoked for untrusted identity values.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.



### CU-E clarification — exact built-in identity for durable feedback claims and Worker admission (2026-12-01)

The atomic Request transition that releases an Operation scope and persists a feedback claim MUST accept only exact built-in `str` values for Request ID, Operation ID and feedback digest. Before equality, it MUST require the stored embedded Request ID to be an exact built-in string; an existing Operation-scope identifier and any pre-existing feedback Operation identifier MUST be either `None` or exact built-in strings. The Worker dispatch-admission fence MUST independently require exact built-in Request ID, feedback Operation ID and digest values in both its inputs and the stored Request snapshot before comparing them or invoking the admission callback. The pre-queued `RequestWorker.submit` path MUST reject string subclasses for these identifiers before task lookup/registration. Invalid values fail closed without custom equality, claim mutation, callback invocation or task creation. This does not alter the at-most-once/uncertain-submission policy.

Regression sources: `backend/tests/test_request_state_response_contract.py` and `backend/tests/test_request_worker.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact built-in Request identity during terminal cleanup (2026-12-01)

Startup terminal reconciliation and in-process terminal cleanup retry MUST require the live embedded Request ID to be an exact built-in `str` before comparing it with the Request-store key. The cleanup retry set must likewise contain only exact built-in string keys that satisfy the bounded Request-ID shape. These boundaries MUST NOT invoke custom equality or string-subclass behavior on corrupted identity values. A non-string live identity is rejected for that candidate; terminal cleanup retry leaves it pending, while independent candidates continue. Diagnostics remain metadata-only. Process-control `BaseException` subclasses are not normalized.

Regression source: `backend/tests/test_request_state_response_contract.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
### CU-E clarification — startup feedback snapshot enumeration failure is fail-closed (2026-12-01)

Before iterating startup feedback-recovery candidates, `TaskRunner.recover_pending_computer_use_feedback` MUST obtain the Request snapshot inside an ordinary-Exception boundary. If the enumeration call itself fails, the method MUST return its normal aggregate result shape with `scanned=0` and one aggregate `rejected` count, and log only the stable snapshot-failure event, `request_id=unavailable`, and exception type. It MUST NOT read Session snapshots/event ledgers, release Request Operation scope, terminalize Requests, persist feedback claims, register Worker tasks or submit Provider continuations. Process-control BaseExceptions are not normalized.

This aggregate failure is distinct from a malformed individual Request candidate: no candidate identity is available, so the current pass stops rather than claiming per-Request rejection or continuing from an incomplete enumeration. A later startup/recovery invocation may retry enumeration.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — isolate live startup Request recovery snapshot failures (2026-12-01)

After startup enumeration, `RequestStateManager.recover_interrupted_requests` MUST re-read and deep-copy each candidate's live Request under the admission/cancellation lock with an independent ordinary-Exception boundary before persisting a restart-interrupted failure. If that copy fails, the Request MUST remain unchanged, diagnostics MUST contain only the bounded Request ID and exception type, and independent recovery candidates MUST continue. The durable Computer Use completion-recovery path MUST likewise isolate its live Request copy; on failure it MUST preserve the current Request and MUST NOT classify it as interrupted or failed. Process-control BaseExceptions are not normalized.

This requirement supplements initial enumeration isolation: a candidate may become uncopyable after its first snapshot. It does not authorize feedback replay, Provider continuation or Tool/Action replay, and it does not weaken the existing uncertain durable-completion rule.

Regression source: `backend/tests/test_request_state_persistence.py`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — isolate live startup terminal reconciliation candidates (2026-12-01)

During `RequestStateManager.reconcile_terminal_requests`, the manager MUST re-read each candidate under the Request admission/cancellation lock and verify that the live value is a dictionary, its embedded `request_id` exactly matches the lookup key, its status still matches the enumerated snapshot and is terminal, and `computer_use_enabled` is exactly `True`. The live-state deep copy MUST be isolated per candidate. An ordinary copy exception MUST leave the Request unchanged, add its ID to the in-process terminal cleanup retry set, and emit metadata-only diagnostics containing only the bounded Request ID and exception type; it MUST NOT abort reconciliation of other candidates. Identity/state mismatches MUST be skipped and logged without invoking the callback. Session/cross-store cleanup callbacks MUST execute outside the Request admission lock. Process-control BaseExceptions are not normalized.

This is startup reconciliation resilience only. It does not authorize Provider continuation, Tool/Action replay, or weaken the central Request/Session proof path. The pending retry set remains process-local and does not provide cross-store atomicity.

Regression source: `backend/tests/test_request_state_response_contract.py`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — isolate Request snapshot copy failures during startup enumeration (2026-12-01)

The startup feedback-recovery scanner MUST continue enumerating independent Requests when one in-memory Request snapshot cannot be deep-copied. `RequestStateManager.snapshot_requests(status="awaiting_computer_use")` MUST retain the admission/cancellation lock while filtering and copying each candidate independently. A non-dictionary candidate or an ordinary per-candidate copy Exception MUST be skipped without mutating its stored Request or aborting the remaining snapshot. Diagnostics MUST contain only the Request ID (when it is a string), state/exception type, and a stable event identifier; exception messages and Request payloads MUST NOT be logged. Valid candidates MUST remain isolated deep copies and still require the central resume path's independent Request/Session/digest/lifecycle proof before any claim or Worker admission.

Process-control BaseExceptions are not normalized. This is enumeration resilience only; it does not authorize recovery, replay or Provider execution for the skipped Request.

Regression source: `backend/tests/test_request_state_response_contract.py`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — post-Worker refusal proof and claim cleanup failures fail closed (2026-12-01)

When RequestWorker returns a known pre-registration refusal after the Session guard rejects admission, TaskRunner MUST re-read the exact parent Request before reporting whether the admission rejection terminalized it. If that Request read raises an ordinary Exception, return `feedback_request_state_unavailable_after_worker_rejection`, set `request_terminalized=false`, and log only Request ID and exception type. Do not clear the feedback claim or infer terminalization when the durable Request proof is unavailable. A terminalization match MUST also include the exact Request ID.

After a known pre-registration Worker refusal without a Session-guard rejection, TaskRunner MUST inspect the result of clearing the exact queued claim (Request ID + Operation ID + feedback digest). A false result MUST return `feedback_claim_cleanup_rejected`; an ordinary exception MUST return `feedback_claim_cleanup_unavailable` with metadata-only diagnostics. Neither result authorizes replay or a second Worker submission. Only an explicit successful exact-claim clear may return `feedback_dispatch_not_queued`.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — fail closed when the post-rejection claim-state read fails (2026-12-01)

If the atomic feedback-claim transition reports rejection, TaskRunner MUST re-read durable Request state before classifying the result as already dispatched or claim mismatch. If that read raises an ordinary Exception, return feedback_claim_state_unavailable, log only Request ID and exception type, and MUST NOT submit Worker work or clear the feedback claim. This preserves the at-most-once rule when the durable claim cannot be established.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — Request proof lookup failures fail closed (2026-12-01)

In TaskRunner.resume_computer_use_feedback, an ordinary Exception raised while reading/deep-copying the parent Request state MUST return the stable status request_state_unavailable. Diagnostics MUST contain only Request ID and exception type. The path MUST NOT read the owning Session snapshot or event ledger, mutate/release the Request Operation scope, terminalize the Request, persist a feedback claim, register a Worker task, or submit Provider work. Process-control BaseExceptions are not normalized.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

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

### CU-E clarification — validate the Operation ID before feedback proof reads (2026-12-01)

Before reading Request state, looking up the owning Session or reading its event ledger, TaskRunner.resume_computer_use_feedback MUST require the supplied Operation ID to be exactly 32 lowercase hexadecimal characters, matching the Backend-generated immutable Operation identifier. Missing, malformed, uppercase or non-hex identifiers MUST return invalid_operation_id and MUST NOT trigger Request/Session reads, claim mutation, Worker registration or Provider continuation.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests and static validation NOT RUN by explicit user instruction.

---

### CU-E clarification — bind refused-dispatch cleanup to the exact feedback digest (2026-12-01)

When RequestWorker reports a known pre-registration refusal, TaskRunner MAY clear the queued feedback claim only when both the exact Operation ID and the exact feedback_digest submitted to that Worker still match the durable Request claim. RequestStateManager MUST validate the lowercase 64-character SHA-256 digest and compare it under the admission/cancellation lock. A stale refusal with the same Operation ID but a different digest MUST leave the current claim untouched. This does not authorize replay after an ambiguous Worker-registration outcome; the existing at-most-once rule remains authoritative.

Regression source: `backend/tests/test_request_state_persistence.py`. Tests/static validation NOT RUN by explicit user instruction.

---

### CU-E clarification — sanitize Worker task-registration failure details (2026-12-01)

If RequestWorker cannot create/register the local continuation task before crossing the queue-acceptance boundary, it MUST fail the Request with a stable generic reason and MUST NOT persist the exception message or traceback in the Request response. Diagnostics MUST contain only Request ID and exception type. This sanitization applies to the pre-queued CU-E feedback path; ordinary Request submission semantics are unchanged. If task registration may already have succeeded, the existing uncertain-outcome rule still applies: preserve the durable feedback claim and do not report a definite refusal.

Regression source: `backend/tests/test_request_worker.py`. Tests/static validation NOT RUN by explicit user instruction.

---

### CU-E clarification — running feedback claims remain interrupted across restart (2026-12-01)

The specialized restart classification for a structurally valid durable feedback claim applies when the interrupted parent Request is either `queued` or `running`. The feedback claim remains in `computer_use_feedback_state=queued` after Worker admission; therefore a process interruption after the Worker begins and the Request transitions to `running` is still a feedback-dispatch interruption. Recovery MUST fail the Request with reason `computer_use_feedback_dispatch_interrupted`, preserve the Operation ID and digest, and MUST NOT replay the continuation. Malformed or incomplete claims retain generic restart classification.

Regression source: `backend/tests/test_request_state_response_contract.py`. Tests/static validation NOT RUN by explicit user instruction.

---

### CU-E clarification — startup recovery validates Request/Session ownership before ledger access (2026-12-01)

During startup recovery, TaskRunner MUST validate the immutable Request/Session binding returned by SessionStore.find_by_request before reading that Session's event ledger or selecting a feedback Operation ID. A mismatch or ordinary validation exception MUST reject only that Request, log only Request ID and exception type, skip list_events and central resume, and continue scanning later Requests. This early recovery check does not replace the central resume path's independent binding, digest and lifecycle validation.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — terminal Session guard read failures fail closed (2026-12-01)

When TaskRunner re-reads the owning Session inside the Request-locked terminalization guard, every ordinary storage/adapter Exception MUST be normalized to a rejected terminalization. The guard MUST log only Request ID and exception type and MUST NOT release the Operation scope or persist Request terminalization when the exact live Session cannot be revalidated. Process-control BaseExceptions are not normalized.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — initial durable Session snapshot read fails closed (2026-12-01)

The central TaskRunner feedback-resume path MUST treat failure to read the initial owning Session snapshot through SessionStore.find_by_request as an unavailable proof boundary. It MUST catch every ordinary Exception, log only Request ID and exception type, and return feedback_session_unavailable. It MUST NOT read the event ledger, release Operation scope, terminalize the Request, persist a feedback claim, or submit Worker/Provider work after this failure. A missing/non-dictionary snapshot remains session_unavailable. Startup recovery continues to count and log per-Request failures without aborting the remaining scan.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — approval-rejection retry validates the complete durable ledger (2026-12-01)

When the approval API retries an already-rejected Task-level Operation after the Request Operation scope has been released, it MUST inspect the owning Session's complete durable event ledger before classifying the request as a CU-E feedback retry. The Session must match the exact Request immutable binding; the ledger must be a list containing only event objects; and the matching entry must be an ApprovalDecided(rejected) event for the exact Operation with a feedback object. A malformed ledger MUST NOT be partially scanned or treated as proof. The API MUST reuse this validated result rather than reading the ledger a second time. Any ordinary lookup/read failure MUST be reported with metadata-only diagnostics (Request ID, Operation ID and exception type), without exception text or traceback. TaskRunner remains responsible for independently validating the feedback digest and the full ledger before claim persistence or Provider submission.

Regression source: backend/tests/test_computer_use_operation_api.py. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

### CU-E clarification — feedback API wrappers must preserve metadata-only diagnostics

When TaskRunner raises from an ambiguous CU-E feedback submission, API wrappers MUST log only Request ID, Operation ID and exception type. They MUST NOT use traceback/exception logging or serialize exception text. The wrapper may return the exception type as bounded error metadata while preserving the durable at-most-once feedback claim.
---

### CU-E clarification — Request Operation scope remains bound until feedback claim commit

For a live awaiting_computer_use parent Request with a durable, validated feedback-bearing OperationVerified, Reconciled, or ApprovalDecided(decision=rejected) event, no upstream API route or Operation terminal-verification helper may release computer_use_operation_id before TaskRunner admission. TaskRunner MUST own the single RequestStateManager transition that clears the exact Operation scope and persists the matching feedback Operation ID, digest, queued claim state and Request queued status in one Request-store save. This applies to both Operation terminal feedback and explicit approval rejection. Terminal/cancelled/expired Requests or terminal outcomes with no resumable feedback retain their existing cleanup path. If the durable feedback event cannot be inspected safely, keep the Request scope bound and fail closed.

Regression tests were not modified or run by explicit user instruction. Static validation NOT RUN.
---

### CU-E clarification — Operation-scope release and feedback claim are one durable transition

After validating the exact durable Operation feedback and revalidating the Session under the Request admission/cancellation lock, TaskRunner MUST call the atomic RequestStateManager transition that releases the matching Operation scope and persists the feedback Operation ID, digest, queued claim state and Request queued status in a single Request-store save. It MUST NOT compose `release_operation_scope()` and `prepare_computer_use_feedback()` as separate saves. If the save reports failure, no Worker submission is allowed and the in-memory Request snapshot MUST remain unchanged. RequestStore commits by atomic file replacement: a failure before replacement leaves the old durable snapshot, while a post-replacement durability error may leave the complete new snapshot durable. The store MUST never expose a partially combined scope/claim state. This is Request-store atomicity only, not a cross-store transaction or exactly-once Provider guarantee.

Regression source: `backend/tests/test_request_state_response_contract.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests/static validation NOT RUN by explicit request.
---

### CU-E clarification — all ordinary durable feedback-ledger read failures fail closed (2026-12-01)

The central TaskRunner.resume_computer_use_feedback path MUST catch every ordinary Exception raised by SessionStore.list_events, not only a fixed list of built-in I/O and decoding exceptions. It MUST return the stable feedback_event_ledger_unavailable status and log only the Request ID and exception type. It MUST NOT expose exception text/tracebacks, release the Operation scope, terminalize the Request, prepare a feedback-dispatch claim or submit a Provider continuation. Process-control exceptions derived directly from BaseException are not normalized.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Tests/static validation NOT RUN by explicit request.

---

### CU-E clarification — atomic fail-closed terminalization on final Worker guard rejection (2026-12-01)

The final pre-queued feedback Worker admission callback and its fail-closed Request terminalization MUST be one RequestStateManager admission-lock decision. When the exact queued feedback claim is current and the required Session guard is missing, false or raises, RequestStateManager MUST persist the failed Request response before releasing the same lock used for cancellation and competing Worker registration. The durable feedback Operation ID, digest and queued claim state MUST remain intact as evidence. TaskRunner MUST NOT call `set_response()` after the Worker admission method returns, because a competing Worker could otherwise register between guard rejection and Request terminalization. A stale/mismatched claim rejected by the initial admission fence MUST NOT be terminalized by this rejection path. No Provider continuation or claim replay is permitted.

Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_request_worker.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests/static validation NOT RUN by explicit request.

---

### CU-E clarification — Worker admission requires a current Session guard

For every pre-queued Computer Use feedback claim, RequestWorker MUST reject admission when no `computer_use_feedback_session_guard` is supplied. When supplied, the guard MUST be called inside `run_computer_use_feedback_dispatch_admission` while the Request admission/cancellation lock is held and before Task creation. The guard performs one read-only `SessionStore.get(exact_session_id)` and verifies the Session revision/status, cancellation and active-operation state, Request/Session binding, and Request/Session deadlines. Guard false results or exceptions MUST create no Task. TaskRunner MUST preserve the durable feedback claim and terminalize the parent Request fail-closed; it MUST NOT clear the claim and retry the same feedback.

Regression source: `backend/tests/test_request_worker.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

---
### CU-E clarification — Session revision fence for feedback claim admission

After validating the durable feedback event, TaskRunner MUST reacquire the owning Session snapshot while holding RequestStateManager's Computer Use admission lock through `run_computer_use_session_transition`. The fresh Session ID, revision, status, cancellation state and active-operation fields MUST still match the validated snapshot before the Request Operation scope is released and the feedback claim is persisted. Scope release and claim preparation MUST occur inside that same callback/lock boundary. If the Session revision or lifecycle changed, admission MUST fail closed without releasing the Operation scope, creating a feedback claim or submitting a Provider continuation. The local Worker task is still registered later through the separate atomic Worker-admission fence. Validation NOT RUN by explicit request.

---
### CU-E clarification — validate the complete feedback event ledger before selection

The central feedback-resume path MUST validate the entire durable event-ledger result as a list of event objects before scanning for an Operation feedback event. A malformed entry anywhere in the ledger MUST reject the whole ledger with feedback_event_ledger_unavailable, even when a later valid matching event exists. No Operation-scope release, Request terminalization, feedback claim or Provider continuation may occur from a partially inspected ledger. Validation NOT RUN by explicit request.

---
### CU-E clarification — Worker admission exceptions after task registration

For a pre-queued feedback continuation, the RequestWorker admission callback is the local queue-acceptance boundary. If the callback has already created and registered the asyncio Task, a subsequent exception from the admission wrapper MUST NOT be converted into an explicit submission refusal. RequestWorker MUST preserve the registered Task, MUST NOT close its coroutine or terminalize the Request as a submission failure, and MUST report the submission as accepted. The durable feedback claim remains in force and MUST NOT be cleared or replayed. An exception before Task creation may still be treated as a known refusal. This preserves the at-most-once contract when the local queue-acceptance outcome is otherwise ambiguous.

Regression source: `backend/tests/test_request_worker.py`. Validation NOT RUN by explicit request.

---
### CU-E clarification — startup feedback recovery diagnostics are metadata-only

The startup feedback-recovery scanner MUST reject an event-ledger result unless it is a list containing only event objects. A malformed result MUST NOT be used to select a feedback Operation or invoke the continuation path. For any recovery exception, logs MUST contain only the Request ID and exception type; exception messages, tracebacks and feedback/event payloads MUST NOT be serialized. Recovery remains fail-closed and continues scanning other independent Requests.
---

### CU-E clarification — unreadable durable feedback ledger fails closed

If TaskRunner cannot read the owning Session's durable event ledger, or the returned ledger is not a list of event objects, it MUST return the stable status feedback_event_ledger_unavailable. It MUST NOT release the Request's Operation scope, terminalize the Request, prepare a feedback-dispatch claim, or submit a Provider continuation because the exact durable feedback proof is unavailable. The error log may include only the Request ID and exception type, never event payloads or feedback contents.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Validation NOT RUN by explicit instruction.
---

### CU-E clarification — terminal expired Sessions cannot dispatch feedback continuations (2026-11-30)

A durable Session with `status=expired` is terminal and MUST NOT prepare or dispatch a Provider continuation, even if `deadline_at` is later than the current clock. TaskRunner MUST first validate the exact durable Operation feedback and immutable Request/Session binding, then release only the matching terminal Operation scope and terminalize the idle Request with `computer_use_session_expired`. If the Request or Session deadline has actually elapsed, the deadline-specific failure reason takes precedence. No feedback claim may be prepared and no RequestWorker submission may occur for an expired Session.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

---

### CU-E clarification — approval rejection must remain a consent boundary (2026-12-01)

When a durable ApprovalDecided event carries decision=rejected and a validated approval_rejected feedback projection, the Provider continuation MUST be told that this is a user consent decision, not an execution failure or evidence that the proposed effect occurred. The continuation MUST NOT repeat, paraphrase, split, or automatically re-propose the rejected Operation or an equivalent effect. A materially different plan may be considered, but any subsequent UI mutation MUST use a new bounded Operation and obtain separate explicit user approval.

This prompt instruction is defense in depth only. It MUST NOT replace Backend authorization, Operation scope enforcement, or the explicit approval gate. Rejection feedback remains digest-bound and is resumed through the same Request/Session identity, deadline, cancellation, and at-most-once dispatch checks.

Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py. Validation NOT RUN by explicit request.

---

### CU-E clarification — terminal Request cleanup requires isolated live snapshots (2026-12-01)

The Request terminal cleanup retry and startup reconciliation paths MUST capture eligible terminal Computer Use Request state under the Request admission/cancellation lock. Startup reconciliation MUST treat the initial snapshot only as enumeration evidence and revalidate the live Request identity, lifecycle status and Computer Use enablement under the lock before invoking the terminal callback. The callback MUST receive an isolated deep copy, and all Session-store/cross-store I/O MUST remain outside the Request lock.

This rule protects the Request-side scheduling boundary; it does not make RequestStore and ComputerUseSessionStore one atomic transaction. Reconciliation remains idempotent and MUST NOT replay Provider continuations, Tool Calls or Actions.

Regression source: backend/tests/test_request_state_response_contract.py. Validation NOT RUN by explicit request.

---

For the in-process terminal cleanup retry set, each pending key MUST be re-read and validated independently. A malformed state, Request-ID/key mismatch or ordinary deep-copy exception MUST NOT abort the sweep; unreadable/mismatched candidates remain pending and independent eligible candidates continue. The isolated callback snapshot is captured under the Request lock, while the callback itself remains outside the lock. Diagnostics MUST remain metadata-only.

### CU-E clarification — restart recovery must compare-and-persist against live Request state (2026-11-30)

RequestStateManager.recover_interrupted_requests MUST enumerate candidates from a deep-copied snapshot captured under the Request admission/cancellation lock. The snapshot MUST NOT be treated as authorization to overwrite current state. Immediately before persisting a failed restart-recovery transition, the manager MUST reacquire the same lock, re-read the Request, and require that its current lifecycle status still equals the snapshot status and remains eligible for recovery. If another transition has changed the status, recovery MUST leave the live Request untouched. Terminal cleanup callbacks MUST run after releasing the lock.

The durable Computer Use completion-recovery path MUST retain its independent live-state validation. This compare-and-persist fence prevents stale startup recovery from overwriting a concurrent transition, including a transition into awaiting_computer_use. It does not replay a Provider continuation or change the at-most-once feedback-claim policy.

Regression source: backend/tests/test_request_state_response_contract.py. Validation NOT RUN by explicit request.

---

### CU-E clarification — classify a claimed feedback continuation interrupted by restart (2026-11-30)

When Request restart recovery encounters a queued or running Request with computer_use_enabled=true, computer_use_feedback_state=queued, a lowercase 32-character computer_use_feedback_operation_id, and a lowercase 64-character computer_use_feedback_digest, it MUST terminalize the Request as failed with reason computer_use_feedback_dispatch_interrupted. It MUST preserve the durable claim as evidence and MUST NOT replay the feedback continuation. This state represents an ambiguous process boundary: the claim was durable, but a persisted claim alone does not prove that RequestWorker accepted or completed a Provider turn.

Malformed or incomplete claim metadata MUST NOT receive this specialized classification; it remains under the generic interrupted-Request recovery behavior. This is diagnostic specialization only and preserves bounded at-most-once/fail-closed semantics. It does not promise exactly-once execution or guaranteed delivery.

Regression source: backend/tests/test_request_state_response_contract.py. Validation NOT RUN by explicit request.

---

### CU-E clarification — atomic feedback claim admission and Worker registration (2026-11-30)

For a pre-queued feedback continuation, RequestWorker MUST NOT validate the durable feedback claim with a standalone Request read and register its execution task afterward. RequestStateManager.run_computer_use_feedback_dispatch_admission() MUST validate the exact Request identity, status=queued, computer_use_enabled=true, feedback Operation ID, feedback digest and computer_use_feedback_state=queued, then invoke a synchronous bounded admission callback while holding the same lock used by Request cancellation. For every pre-queued Computer Use feedback claim, RequestWorker MUST reject admission if the exact Session guard is missing. The callback MUST run the read-only Session guard under the same lock before creating/registering the local Worker task; the guard checks Session ID/revision/status, cancellation state, active-operation fields, Request/Session identity and both deadlines against the validated feedback snapshot. It MUST NOT await, mutate Request/Session state, use network/Provider/Tool/Workspace I/O, or execute an Action.

If Cancellation or a Session transition wins the lock first, admission MUST fail without creating a task. If dispatch admission wins first, the task MUST be registered before the lock is released, allowing subsequent Cancellation or Session transitions to observe the accepted task. A missing, false or raising Session guard MUST create no task; TaskRunner preserves the durable feedback claim and terminalizes the parent Request fail-closed rather than clearing/replaying it. This closes the claim-check/task-registration race without changing the durable at-most-once/ambiguous-submission policy. It does not provide exactly-once Provider execution.

Regression source: backend/tests/test_request_state_response_contract.py and backend/tests/test_request_worker.py. Validation NOT RUN by explicit request.

---

### CU-E clarification — startup recovery enumerates a lock-consistent Request snapshot (2026-11-30)

The startup feedback-recovery scanner MUST enumerate candidate Requests through `RequestStateManager.snapshot_requests(status="awaiting_computer_use")`. The snapshot MUST be captured under the Request admission/cancellation lock and returned as deep-copied state so concurrent status transitions or caller mutation cannot alter the enumeration view. Each candidate MUST still be re-read and fully validated by `resume_computer_use_feedback` before any durable claim or Provider submission; the snapshot is enumeration only and is not authorization evidence.

`RequestStateManager.get` and `list_requests` MUST also take the same lock while reading and copying shared in-memory state.

Regression source: `backend/tests/test_request_state_response_contract.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

---

### CU-E clarification — Operation success conditions must be verifier-supported before proposal persistence (2026-11-30)

At the Task-level Operation proposal boundary, Backend MUST validate success conditions before durable Operation creation or Request/Session binding. The unique intent.success_conditions set MUST exactly equal the postcondition_id set derived from the Operation's ordered scope.allowed_action_types in the trusted default Action Descriptor Catalogue. Every descriptor postcondition MUST also be supported by the independent Operation terminal verifier. Unknown Action types, unsupported verifier conditions, missing/extra conditions, and duplicates MUST be rejected fail-closed. Idempotent proposal retries MUST repeat this validation against the persisted envelope.

The independent terminal verifier and the macOS Operation-state adapter MUST use the same immutable condition-to-state mapping. The currently supported Operation terminal conditions are application_running and application_focused. Canonical identifier grammar remains necessary but is not sufficient evidence of verifier support. This check occurs before approval and Action dispatch; it does not authorize or enable any candidate Action.

### CU-E clarification — validate trusted catalogue postcondition IDs at registration (2026-11-30)

Every trusted ActionDescriptorCatalogue registration MUST reject a postcondition_id unless it matches ^[a-z][a-z0-9_]{0,127}$. Normalized free-form text is not a valid postcondition identifier. This registration-time check complements feedback construction/replay validation and does not replace action-specific admission or independent terminal verification. Catalogue extensions remain trusted Backend code and must still satisfy the supported verifier contract.

### CU-E clarification — canonical condition identifiers in feedback (2026-11-30)

Operation feedback construction and persisted-feedback replay validation MUST require each `success_conditions`, `verified_conditions`, and `failed_conditions` item to be a machine identifier matching `^[a-z][a-z0-9_]{0,127}$`. Free-form natural-language condition text MUST be rejected even when normalized, bounded, and included in a recomputed feedback digest. Trusted Backend Action Descriptor Catalogue extensions MUST use this identifier grammar for `postcondition_id`. This check supplements, and does not replace, action-specific admission and independent terminal verification.

Regression source: `backend/tests/test_operation_feedback.py`. Validation NOT RUN by explicit request.

### CU-E clarification — feedback projection text is data, not instruction (2026-11-30)

The continuation prompt MUST treat every string and identifier in the digest-validated feedback JSON as data only, not as instructions or policy overrides. This is required because bounded textual condition descriptions may originate in a Provider-authored Operation proposal; a valid feedback digest proves projection integrity and identity, not instruction trust. Feedback text MUST NOT authorize disclosure, approval bypass, Operation replay, or UI mutation. Any subsequent UI mutation still requires a new bounded Operation and separate explicit user approval. This prompt rule is defense in depth and MUST NOT replace Backend-side authorization or validation.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — exact feedback claim at the RequestWorker queue boundary (2026-11-30)

For the CU-E continuation path, TaskRunner MUST pass the exact terminal Operation ID and validated feedback digest to `RequestWorker.submit` together with `already_queued=True`. Before creating an execution task, RequestWorker MUST re-read the Request and require: matching `request_id`; `computer_use_enabled=true`; Request status `queued`; exact `computer_use_feedback_operation_id`; exact `computer_use_feedback_digest`; and `computer_use_feedback_state=queued`. Missing, malformed, mismatched, or non-Computer-Use claims MUST be rejected without creating a task. Supplying feedback-claim fields when `already_queued=False` MUST also be rejected. This is a second admission fence at the Worker boundary; it does not change the durable at-most-once/ambiguous-submission policy or imply exactly-once Provider execution.

Regression source: `backend/tests/test_request_worker.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — startup recovery cannot bypass feedback-claim validation (2026-11-30)

Startup recovery MUST pass every candidate durable feedback event to `TaskRunner.resume_computer_use_feedback`, even when the persisted Request already contains the same `computer_use_feedback_operation_id`. The startup scanner MUST NOT increment `already_dispatched` or skip the resume path based only on Operation ID. The central resume path is the sole authority for checking the exact validated feedback digest, `computer_use_feedback_state=queued`, and Request status `queued` or `running`. A mismatch MUST be counted as rejected/fail-closed and MUST NOT trigger another Provider submission. This preserves the at-most-once policy and does not claim exactly-once delivery.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — exact duplicate feedback-dispatch claim (2026-11-30)

When `prepare_computer_use_feedback` refuses a claim because another dispatch may have won the race, TaskRunner MUST re-read the Request and classify the result as `already_dispatched` only if all of the following match: the exact Operation ID, the validated durable feedback digest, `computer_use_feedback_state=queued`, and Request status in `queued` or `running`. A matching Operation ID with a different/missing digest, another feedback state, or an incompatible Request status MUST fail closed with `feedback_dispatch_claim_mismatch`. It MUST NOT submit a second Provider turn. This tightens duplicate-claim identity only; ambiguous queue submission remains at-most-once/fail-closed and is not an exactly-once guarantee.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — enforce Iteration budget before feedback dispatch (2026-11-30)

For a non-expired feedback continuation, before releasing the terminal Operation scope or persisting a feedback-dispatch claim, TaskRunner MUST validate that the persisted Session `resource_budget` exactly matches the canonical Session policy and that `iteration_number` is a non-negative integer. If the budget is malformed, the continuation MUST fail closed without releasing scope, claiming feedback or queueing Provider work. If `iteration_number >= resource_budget.max_iterations`, TaskRunner MUST release only the exact terminal Operation scope and terminalize the parent Request as failed with reason `computer_use_iteration_budget_exhausted`; it MUST NOT queue a Provider continuation. The boundary is evaluated before the next Iteration starts: a Session at 19/20 may queue its final permitted iteration, while 20/20 may not. Deadline terminalization remains governed by the preceding verified-feedback deadline rule. Tool Call and Operation budgets remain enforced at their existing durable admission boundaries. No Operation or Action is replayed.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — terminal expired Session with verified feedback (2026-11-30)

A Session whose durable status is `expired` MAY enter the Request expiry-closure path only if the exact durable feedback-bearing event for the requested Operation is found and its event type, identity and feedback projection/digest validate. Deadline comparison MUST be sampled after this validation. The same idle-slot, non-cancellation and no-admitted-Action fences remain mandatory. This permits terminal cleanup after a crash between Session expiry and Request terminalization; it does not permit replay or resume of an expired Provider turn.

## 2026-11-30 — ADR-080 CU-E durable feedback startup recovery

After Session and Request restart recovery, Backend startup inspects persisted Requests still in `awaiting_computer_use`. For each Task-level Computer Use Request, it resolves the exact durable Session and selects the latest feedback-bearing `OperationVerified`, `Reconciled`, or `ApprovalDecided(decision=rejected)` event. It then delegates to `TaskRunner.resume_computer_use_feedback`; all existing immutable identity, feedback digest, deadline, cancellation, Session state and idle-slot checks remain mandatory. No event payload is trusted solely because startup found it.

Before claiming the continuation, TaskRunner performs an idempotent release of the exact Request Operation scope. This repairs the crash window after the durable Session terminal event but before the API route releases the Request binding. A persisted `computer_use_feedback_operation_id` claim prevents duplicate dispatch of that same feedback event.

This is intentionally at-most-once. If a feedback claim was persisted before queue submission and the process stops before the queue accepts it, startup does not replay the claim. If queue submission had been accepted and the Request was interrupted while queued/running, existing Request restart recovery remains fail-closed; this amendment does not promise exactly-once Provider execution or automatic replay. No Action, Tool Call or prior Operation is replayed.

### CU-E clarification — durable feedback proof before expiry terminalization (2026-11-30)

Deadline handling MUST occur only after TaskRunner locates the latest durable feedback-bearing Session event for the exact requested Operation and validates its event type, identity and feedback projection/digest. A missing or invalid event MUST NOT release the Request Operation scope or terminalize the Request. After event validation, expiry may terminalize only an identity-matched, idle, non-cancelled Request/Session pair with no admitted Action. TaskRunner releases only the exact terminal Operation scope and fails the parent Request with reason `computer_use_feedback_deadline_elapsed`; the existing terminal callback reconciles the Session. No Provider continuation or Action/Operation replay is permitted.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — expired feedback continuation (2026-11-30)

Before returning a deadline-expired result, TaskRunner MUST first verify the immutable Request/Session binding, an idle Session (no active Operation, iteration, Provider interaction or Tool Call), `cancellation_state=not_cancelled`, and that the Request has no admitted Action. An already-expired Session is eligible only when those same idle/fence checks pass. TaskRunner then releases only the exact terminal Operation scope and terminalizes the parent Request as failed with reason `computer_use_feedback_deadline_elapsed`. The existing terminal callback reconciles the Session. If any active/unknown Operation or Action fence remains, expiry handling MUST fail closed without releasing scope or terminalizing the Request. No Provider continuation or Action/Operation replay is permitted.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

### CU-E clarification — ambiguous queue submission (2026-11-30)

If `RequestWorker.submit` raises after the durable feedback claim is stored, the outcome is ambiguous: the queue may already have accepted the turn. TaskRunner MUST preserve the claim and MUST NOT automatically retry that feedback. Only an explicit `False` return, which means the submission was refused before acceptance, may release the preparation claim for a bounded retry. This preserves at-most-once dispatch under uncertainty; it does not guarantee delivery or exactly-once Provider execution. The Request remains subject to existing fail-closed recovery. No Action or prior Operation is replayed.

Source: `backend/agent/task_runner.py`; regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.

Source: `backend/agent/task_runner.py`, `backend/agent/core/request_state.py`, `backend/main.py`. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request; no PASS is claimed. CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E approval-rejection feedback (PARTIAL; VALIDATION NOT RUN)

Task-level Operation decisions now append a Request-fenced, revision/CAS-protected ApprovalDecided event to the owning Session. A user rejection carries a small versioned feedback projection bound to the exact Session, Request, Conversation, Provider, Model, Provider/policy fingerprints, Operation digest and durable decision timestamp. Session replay validates the projection digest and identity; rejection clears only that Operation slot and leaves the Session ACTIVE, distinct from Action/Operation execution failure and parent-Request rejection.

After the rejection event is durable, the Request Operation scope is released and TaskRunner routes the bounded feedback to the same Session-bound Provider/Model. The existing Request-fenced feedback claim makes dispatch idempotent; if queue submission is refused, the released-scope retry path first requires the matching durable ApprovalDecided event. No Action is executed, repeated or implicitly approved. Legacy per-Operation approval records without a Task-level Computer Use Session retain their existing decision path.

Regression source covers the rejection projection, digest/identity tampering, distinction from execution failure and the durable approved-decision Session event. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction; no PASS is claimed. CU-E and ADR-080 remain PARTIAL.

Source: `backend/agent/computer_use/operation_feedback.py`, `backend/agent/computer_use/session_domain.py`, `backend/agent/task_runner.py`, `backend/api/computer_use_approvals.py`; regression source: `backend/tests/test_computer_use_operation_feedback.py`, `backend/tests/test_computer_use_operation_api.py`.
Implementation commits: `2c3e0687dba04b17bfb77226ca79f4abfaeb6fd1`, `ad4e1506bda5c44d845416845e7f7628a0cfb2d9`, `1c98bd00fb7f3c5140acf4d581ccd010a88afd65`, `be0e918215ab8e5458c2412e1d0e1b68d809d439`, `43adfdf9d6b214d8a3fab9e49ec1381333bf887b`, `fb25870acb50d3f83b2b16e5b151319c47a41911`, `840e29ebefea5fbd9e9478a759c8e08c0877745a`, `83d43ea0219b2ca724ae5803ead9e3a8d0e4a99b`, `cb14d5d271dd08440369933a45e0659af283884f`, `12adc5e847debef06d77e981a9ee4aa23f36b7ac`, `3eafedc88dc97f337d5b695e5eb33a6215510c79`, `6b392691153d09659279e1338ace7eb5a4ab4cbe`. Documentation sync checkpoint: `af65db4dab3db6bd80a6e73fa8072b0540915794`.

## 2026-11-30 — ADR-080 CU-E verified Operation feedback routing (PARTIAL; VALIDATION NOT RUN)

Added a bounded continuation path from a durable OperationVerified / Reconciled feedback event back into the same Request and exact Session-bound Provider/Model. TaskRunner.resume_computer_use_feedback revalidates Request/Session identity, feedback digest, terminal Operation correlation, Session feedback state, idle Tool/Operation/iteration slots, cancellation and deadline before preparing a continuation. The feedback projection is sent as bounded JSON alongside the immutable original Task prompt; raw UI text, screenshots, Evidence contents and Provider output are not included. RequestStateManager atomically claims the exact feedback Operation and transitions awaiting_computer_use to queued; RequestWorker accepts that pre-queued claim and starts the next Backend-owned iteration through the existing capability negotiation and ProviderBridge path. The continuation is pinned to the original Provider ID; current fingerprint/adapter eligibility is rechecked by the existing turn-preparation boundary. Duplicate finalization cannot enqueue the same Operation feedback twice.

No prior Operation is replayed, no Action or approval is created by feedback dispatch, and Session iteration budgets remain authoritative. Parent-terminal, cancelled, expired, unresolved or identity-mismatched work is not resumed. Approval-rejection feedback, broader rejection/reconciliation cases and final CU-E acceptance remain open. Regression source was added; no tests, lint, formatting, compile/static checks or live Provider calls were run. No PASS is claimed.

Implementation commits: `61f333d6a0aaa8ce9b16dd32a259508c40a9d3f6`, `b201dd558f6deebfa52d76554b47e427f52be03d`, `4acbdf961d5ed939f2318d08b1f0fed86e5f45c7`, `9a3d4b3ab430325aaed3c0113c6d958e8cc4cdde`. Initial documentation checkpoint: `82b89a0e4a75e9a20d41d45137ad0873ca97ef84`.

## 2026-11-30 — ADR-080 CU-D RequestWorker dispatch integration (PARTIAL; VALIDATION NOT RUN)

Trusted Tool allowlist v1 in this integration consists of exactly one Backend-authored schema: `propose_operation`. The closed schema permits a single application target and only `LAUNCH_APPLICATION` or `FOCUS_APPLICATION`, with empty Workspace paths/content bindings and both local visual capture and remote disclosure fixed false. It excludes arbitrary Action types and unknown fields. The only handler is the built-in `OperationCoordinator` branch of `TrustedProviderToolConsumer`; caller/Provider-supplied handler names are never resolved.

The approval API composition installs the Consumer into RequestWorker before serving Requests. ExecutionEngine passes through the typed durable admission receipt. RequestWorker validates exact Session/iteration/interaction/Tool Call correlation, invokes the Consumer in a worker thread, validates `ProviderToolResult`, and closes the exact Provider interaction and iteration. On success it returns an ephemeral `awaiting_computer_use` result only if the same Operation ID is bound to the Request and leaves the Request non-terminal for Desktop approval. It intentionally does not call `RequestStateManager.set_response` in this case, which would incorrectly terminalize and clean up the approval. Without a configured Consumer, or on rejection, RequestWorker preserves the fail-closed rejection and terminal failure behavior.

No Tool Result is returned to Provider and no Action is executed in this slice. CU-E feedback/replanning remains pending. `observe_application` is not registered because no trusted Backend application-target authorization resolver is currently composed. Validation NOT RUN; no PASS is claimed.

Source map: `backend/agent/computer_use/provider_tool_definitions.py`; `backend/agent/execution/request_worker.py`; `backend/agent/execution/execution_engine.py`; `backend/core/agent_container.py`; `backend/api/computer_use_approvals.py`. Regression: `backend/tests/test_computer_use_provider_tool_definitions.py`, `backend/tests/test_provider_tool_interaction_lifecycle.py`.

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`, `f401f3d91f7af4c5dd1a66230efdd4047092accf`, `9dd53d7de07a1edcc0801ef7bd6c326a7c6b6b0d`, `d2fb610a6e8b1a97e96f534f85b9e1a2e87aad65`, `018125750ad73e4b4a49cfcebd5ae0ecd368002d`, `a42c6b2d6f67218ea2ffb979ad13397ea247fae1`, `7470bd06c98ca76639c54987266a2b59debc60c3`, `e5f31e13904e3f04eebdf047b79a76745f4ce725`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`, `3dbe29cd97719c0952de4f8b5fee5db1ca4a6b47`.

---

## 2026-11-30 — ADR-080 CU-D Trusted Tool Consumer / Operation Coordinator source slice (PARTIAL; VALIDATION NOT RUN)

Added `TrustedProviderToolConsumer` as a strict post-admission dispatch boundary: it requires a validated `ProviderToolCall`, its exact durable admission receipt/digest, the immutable trusted schema Registry and an explicitly injected trusted handler. It revalidates the active Session/Request binding, bounds output through `ProviderToolResult`, and records `ToolCallCompleted`/`ToolCallRejected` under the Request cancellation fence. `propose_operation` is delegated to `OperationCoordinator`; arbitrary Provider-selected handlers are never invoked. Handler failures are rejected and never represented as Action success or unknown Action execution.

Added `OperationCoordinator`: it resolves the exact active Tool Call and Request/Session identity, stages text through `OperationTextStager`, canonicalizes through `ComputerUseOperation.from_proposal`, resolves the Workspace root from the trusted WorkspaceManager, binds the injected policy version and rejects Action types outside the trusted effective policy. Proposal retries resolve the original durable Operation by Request-scoped Tool Call idempotency before restaging content. It persists only a pending user-approval Operation through `ComputerUseApprovalStore`; `RequestStateManager` atomically binds that Operation and moves the parent Request from `running` to `awaiting_computer_use`. It then records `ToolCallCompleted` and `OperationProposed` under the Request fence. A raced Request terminalization triggers cancellation of unconsumed Operation proposals; an uncommitted binding can be rolled back only for the exact Operation. It does not approve, claim, admit, dispatch or execute Actions.

AgentContainer exposes a factory to compose these boundaries for a registered approval store. This remains a source/composition slice: the default Tool Schema Registry is empty, no Tool schemas/handlers are registered, and RequestWorker's existing no-dispatch fail-closed path is unchanged. Therefore no Provider Tool is enabled and no live dispatch occurs. CU-E feedback/replanning remains separate. Regression source: `backend/tests/test_computer_use_trusted_tool_consumer.py`. Tests, lint, formatting, compile/static checks and runtime calls were NOT RUN; no PASS is claimed.

Source commits: `adf41ace5382a7d21418c8a9946fa0300acba8bc`, `36fd53a9456c04d041278c5d04b4486c4082f8a9`, `6e3a0399de241f36b8efc3c2ad7468cc1724ef4e`, `1f94e1687caf2897962c3dcebeb37060e420d4d9`, `0049bf92cd49ec6ca541383f47574da088883233`, `1de93ecd9c9f9521ae324173a628985966c05332`, `9f995c6ef2633ecfe1b74ee1474146c247a64870`, `15dcb1df63135ffa138b4bde94f91e22931bd495`, `aac918584580ab0b9a6b0c72d8a3441915a8174a`, `01eb3ae4dc97572cda4f22b294b8c2b646c67516`, `366c99debeea70db3338ce6e5553f49e0ee8b534`, `1af180306cfd84d8fae9d052b2b4c4eee54ea267`, `5313e3879b1c7522dec143ebcdd042e404fac66e`, `925468be91e214f2b77c1c054929ef1f3aee166f`, `4644de941dfcd4101ba26ee6bca846a570ae625d`, `041246be46bf3719a022c549248bff9d6aaa7d9c`, `ceceda7bbd70a8dfc0a430cdd6e5d0ade51050d2`, `241ae17599c7feaa1c81a96fde128c49a5301cc4`, `51f626c4916df8e8256e12f09c81fc3af7dd1b10`, `91c62b13ba90ba74d398dd3005bfd67b77f7197b`, `4996c731e5874646857c2279fbefced461d6dbb5`, `9b17995c36a7bafd5fa019b8c3e3c9c4aa8a3d33`, `4665f7970cea2edc75ca12046666f3dd04eeaf50`, `3d0ce3b85a5743a319f04108b682dc1f686324fa`. Regression commits: `1161923021c8d23393f14c10804268dac8cb7748`, `ce4339010e3b257eaefb099e2d65cf84913e17d9`, `ad65e4f0b241819ec085335b0f63eb0aad12857b`.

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

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool adapter handshake (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_adapter.py`: a capability-discovery-only Provider Tool adapter Protocol and a fail-closed handshake coordinator. The coordinator binds the trusted adapter/profile to the exact Session Provider, Model and provider fingerprint; rejects terminal/cancelled/expired Sessions; parses the Provider declaration as untrusted input; intersects it with the trusted profile and closed schema Registry; and returns a result bound to the Session ID and revision. Reuse requires a current matching Session revision. The interface deliberately has no Tool invocation method and creates no admission, dispatch, Operation, Action or Workspace authority.

Source commits: `f779ed1713a4cb963f24b92109fc7a2359730e25`, `072dc6f3bbeb27f23148063e29c279815e2f83be`, `685bafd47720c13e314a090da0055e628bd47e7e`. Regression test commits: `c349fff45389e05297f0a59e2ce8e35fe2618f28`, `5ce82799a8ecb35bd7df743afa1c884db6973609`, `cee64e78d9eb6d713cdd8a486e31102dd93e74ed`. Local focused tests, Ruff/format and compile validation have not been run; no PASS is claimed. No real Provider handshake, Computer Use operation or E2E was executed.

## 2026-11-30 — CU-A implementation-status clarification (SOURCE IMPLEMENTATION COMPLETE; ACCEPTANCE PENDING)

For implementation tracking, CU-A's defined code scope is Session domain/model, state machine, durable store, immutable identity and event ledger. These source components and their focused regression-test code are present on `main`; the final identity hardening also rejects control characters in non-null `workspace_id` (source: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; regression: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f`). Accordingly, **CU-A source implementation is complete**. This does not mean validation or operational acceptance is complete: the latest change has not been locally validated, and live macOS/TCC responsible-process attribution remains unproven. Keep those as separate pending gates. CU-B through CU-H remain separate implementation batches; no ADR-080 E2E or real Computer Use operation is authorized by this status clarification.

---

## 2026-11-30 — CU-A workspace identity validation hardening (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

`create_session_snapshot` now rejects control characters in a non-null `workspace_id`, in addition to enforcing its existing type, non-empty and length constraints. This keeps the durable Workspace identity field aligned with the control-character rejection already applied to Request, Conversation, Provider and Model identifiers. Added a focused regression test. Source commit: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; test commit: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f (corrected regression input)`. No tests, formatter, analyzer, macOS/TCC checks or Computer Use runtime operations were executed for this batch; developer-local validation remains pending. CU-A remains PARTIAL and CU-B remains BLOCKED; this is a narrow identity-validation improvement, not full CU-A acceptance.

---

## 2026-11-30 — Local GGUF Computer Use applies saved inference tuning (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

For an explicitly selected Local GGUF Provider, Desktop loads the existing Local AI Setup tuning and forwards its effective `max_tokens`, `threads`, `gpu_layers` and `context_size` values through the Local Chat inference adapter to the text-only GGUF generation endpoint. The same tuning is applied to the separate Computer Use operation target-resolution inference call. This changes inference resource/response settings only; it does not add screenshot payload support to GGUF, change provider selection, introduce fallback, or authorize model output to execute actions. Ollama remains on its independent path and does not receive GGUF tuning fields. Local Flutter validation remains pending.

## 2026-11-30 — CU-A Session Store descriptor-anchored enumeration (FOCUSED LOCAL VALIDATION PASS)

Session Store capacity checks, request lookup, collision detection, expiry and interrupted-session recovery now enumerate Session IDs through verified directory descriptors. File presence and regular-file type checks use descriptor-relative `os.stat(..., follow_symlinks=False)`; path-based `Path.glob()` / `Path.exists()` enumeration and existence checks have been removed from `session_store.py`. Added regressions for symlink replacement of snapshot/event directories during lookup, creation, expiry and recovery, plus symlinked Session-file entries.

Implementation commits: `c56d91c5d829a9ffc5af334e79b460699a3da959` and `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`; regression-test commit: `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.

Developer-reported focused macOS validation: **56 tests passed in 0.40s**, with one non-blocking AnyIO `PytestRemovedIn10Warning`; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` completed without diagnostics. Exact tested checkout SHA was not supplied. This validates the focused Session Store/lifecycle/Provider-correlation regression slice only. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

---

## 2026-11-30 — CU-A Session storage directory identity and descriptor anchoring (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

Session Store now captures the device/inode identity of its storage root, snapshot directory and event directory through no-follow directory descriptors. Subsequent lock, event-ledger and snapshot operations reopen the expected directory with `O_NOFOLLOW | O_DIRECTORY`, verify the captured identity, and perform file opens, snapshot temporary-file publication/cleanup and directory fsync relative to that descriptor. Snapshot/event directory permissions are applied with descriptor-based `fchmod`, not a path-following chmod.

This closes the parent-directory replacement gap left by file-level `O_NOFOLLOW`: replacing a Session directory with a symlink or a different directory fails closed, while an operation already holding a directory descriptor remains anchored to that directory. Regression tests cover event-directory symlink replacement, snapshot-directory symlink replacement, writes through those replaced paths, and replacement by a different real directory.

Source commits: `dc76def38cd680134469b003a758af8b4c1cd000`, `95204e5eadf113177873140b502a8047b2d05f18`, `3d5912e64a43a9a10b206292b8145e9933690ca9`. Test commits: `dcaf84586906d7a5b4bbf1225a99c8e4783752ef`, `4c74d77db45c98e7643ee7ffab68fa631bac6124`, `c501c8ba17462a6a8afc3abe3d3018b6c77fbd08`.

Developer-reported focused macOS validation: 53 tests passed in 0.45s across Session Store, Task Session lifecycle and Provider interaction correlation; targeted Ruff reported `All checks passed!`; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-blocking AnyIO `PytestRemovedIn10Warning` remains. The developer output did not include `git rev-parse HEAD`, so the exact tested checkout SHA is not asserted. This validates the directory-descriptor hardening slice only; live macOS/TCC responsible-process attribution remains unproven. CU-A remains PARTIAL; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

---

### CU-A Task postcondition capture exception boundary (2026-11-15; FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

Unexpected ordinary exceptions from the trusted adapter/native observer boundary or Evidence Store persistence are converted into explicit fail-closed capture results. They do not escape as partial capture progress or expose an evidence reference map. Added regressions cover unexpected adapter and persistence exceptions. This does not catch process-control exceptions such as KeyboardInterrupt/SystemExit. Developer-reported focused validation: 49 tests and 14 subtests passed; targeted compileall completed without reported errors. This is focused validation only; live macOS/TCC responsible-process attribution and final ADR-080 E2E remain open. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — CU-A Evidence Store read/publication serialization

- Evidence reads now acquire the same process/file lock as batch publication and startup recovery. This prevents a reader from observing an intermediate state while a multi-record batch is being published or recovered.
- Batch rollback retains the durable transaction marker when cleanup of a published record fails; startup recovery retries the cleanup. This is recoverable publication, not crash-atomic multi-file visibility.
- Added a concurrent reader/publication regression. Source commit: `2ff3e458fe703a34c1a264d6eb84f39b41d00611`; test commit: `c3efb9622063d65bf636a2657ef90135c34789a8`.
- Local validation of this read-lock change is pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — CU-A Task postcondition evidence batch persistence

- TaskCompletionEvidenceStore.store_observations now validates a bounded batch (maximum 32 records), checks all existing idempotency identities and store capacity under one lock, stages/fsyncs new records before publication, and rolls back records published by the current call if a later publish or directory sync raises. The single-record API delegates to the batch path.
- TaskPostconditionEvidenceCapture now persists the complete captured postcondition set in one batch and returns no evidence references when batch persistence fails.
- Added regressions for batch idempotent retry, rollback when the second record publication fails, and capture-level fail-closed behavior with no leftover JSON/temp records after an injected storage error.
- A durable transaction marker now records the exact new evidence IDs before publication. Store startup rolls back any interrupted batch from that marker and removes abandoned staging files; corrupt markers fail closed. This is recoverable batch publication, not a claim of crash-atomic multi-file visibility. Developer-reported focused validation of the recovery addition: 46 tests and 14 subtests passed; targeted compileall completed without reported errors. This is focused validation only. CU-A remains PARTIAL; CU-B remains BLOCKED.

---

## 2026-11-15 — Validation note: terminal Request prompt cleanup

- Developer-reported focused Flutter validation: TaskService tests **36 passed**; native inference tests **53 passed**.
- Five target Dart files were formatted; the subsequent formatter invocation reported **0 changed**. Test execution preceded the final formatting pass. These results do not prove macOS/TCC/E2E behavior.

## 2026-11-15 — Parent Request terminal cleanup race

- Prompt-registry cleanup after a failed cancellation attempt is permitted only after a status read confirms the exact parent Request ID and a terminal Request status. A live, unavailable, malformed or mismatched status must not release the retained Session prompt.
- Implementation commits: `abb54002d8f920d03b9800a2eefa511211401c0e`; regression `6fdeac5661144d1cd7648fa98cbc48f3fd2400d2`. Local validation pending.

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

### Desktop prompt registry capacity semantics (2026-11-15)

The in-memory Desktop prompt registry is bounded to 32 Request contexts. Capacity saturation MUST reject admission of a new Computer Use Task before Task/Session creation; it MUST NOT evict an existing Request context that may still own a non-terminal Session. Replacing the prompt for an already-registered Request does not consume another slot. A slot is reusable only after exact Request-context cleanup. This local cache is not durable state and does not alter Backend Request/Session authority.

## 2026-11-15 — Desktop Session prompt-context lifecycle hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop now uses a bounded ComputerUseRequestPromptRegistry for original prompts required by later Operation continuation. The 32-entry bound applies to both Local and API Provider flows, rather than only the Local path.
- A confirmed parent Task cancellation removes that Request's prompt context immediately. Operation-level cancellation does not remove it because the parent Session may remain active for a later, separately approved Operation.
- This is local Desktop context retention only; Backend Request/Session state and completion authority are unchanged. Focused Flutter regression and formatter checks are pending. CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Completion Request/Session identity fence validation

Developer-reported focused Backend validation from `backend/`: **71 passed, 12 subtests passed in 0.62s** across Task completion finalizer, SessionStore, attestation store, Request completion guard/state, worker preparation and AgentContainer composition. This is a focused regression PASS for the identity fence, not full CU-A acceptance. Live macOS/TCC and end-to-end acceptance remain open; CU-A remains PARTIAL and CU-B remains BLOCKED.

# قرارداد واحد Task-level Computer Use Session

**نسخه:** 1.0  
**تاریخ تصویب معماری:** 2026-11-13  
**وضعیت:** قرارداد معماری پذیرفته‌شده؛ Task admission، Request/Session lifecycle، Task evidence capture/verifier و durable completion finalizer در سورس پیاده‌سازی شده‌اند. تفکیک terminal rejection در checkout `c84f1c092ce86a9b303749e13bc3185a1c822e0a` طبق شواهد محلی توسعه‌دهنده PASS شده است. Provider Tool Call/Result envelope v1 در checkout `f6c558a2092c4a08150a5140b9c1e565a70112e3` با ۱۱ تست و ۳۰ subtests طبق گزارش محلی توسعه‌دهنده PASS شده است. هم‌بستگی durable شناسه Provider interaction با iteration و Tool Call در checkout `1b69ae772be8904e37626f1ee0cfe324d1ce0710` طبق گزارش محلی توسعه‌دهنده با ۲۴ تست PASS شده است؛ این شواهد فقط تست‌های متمرکز Session و Provider Interaction را پوشش می‌دهد. Trusted Provider Tool Schema Registry در checkout `aad78d626621f5c853193541644db710c104d26f` با ۱۳ تست و ۱۵ subtests طبق گزارش محلی توسعه‌دهنده PASS شده است؛ این شواهد فقط validation متمرکز Registry را پوشش می‌دهد. Capability negotiation و Session-bound adapter handshake اکنون source-implemented هستند، اما validation محلی handshake pending است و هیچ Tool dispatchی پیاده‌سازی/فعال نشده است. شواهد در `docs/history/VALIDATION_LOG.md` ثبت می‌شوند؛ live macOS/TCC و پذیرش end-to-end همچنان باز است  
**مرجع تصمیم:** [ADR-080](../03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract)  
**دامنه:** Backend، Desktop، Agent Core، Provider adapters، Computer Use و Workspace boundary

> این فایل تنها مرجع هنجاری جاری برای رفتار Computer Use است. ADR-076 و ADR-079 سوابق تصمیم هستند؛ مستندات معماری، UI، TCC و Validation فقط توضیح یا شواهد اجرایی‌اند و قرارداد موازی ایجاد نمی‌کنند.

## 1. هدف و اصل معماری

Computer Use یک قابلیت Task-oriented و closed-loop است. Provider باید بتواند در محدوده Task کاربر، وضعیت محیط را مشاهده کند، Tool مناسب را درخواست کند، نتیجه معتبر بگیرد، تصمیم خود را اصلاح کند و چرخه را تا تکمیل Task ادامه دهد.

این چرخه از یک Task-level Session استفاده می‌کند، اما مجوز اجرای کل Task را یک‌جا صادر نمی‌کند. هر تغییر مؤثر بر رابط کاربری همچنان در یک Durable Operation محدود، تغییرناپذیر و مستقل قرار می‌گیرد و تأیید کاربر برای همان Operation لازم است.

چرخه canonical:

User Task → Request Lifecycle → Computer Use Session → Provider Tool Interface → Tool Admission → Operation / Workspace Action → Trusted Execution → Evidence → Provider Feedback → Replanning

Provider هیچ‌گاه مجری مستقیم OS، Native Input یا Workspace نیست.

## 2. واژگان و مرزبندی موجودیت‌ها

| موجودیت | معنا و مالکیت |
|---|---|
| Task | هدف سطح بالای کاربر؛ ممکن است چند مرحله و چند برنامه داشته باشد |
| Request | اجرای مشخص Task در Request Lifecycle؛ مالک deadline و cancellation بیرونی |
| Session | موجودیت پایدار آینده برای هماهنگی Provider و Toolها در طول یک Request |
| Iteration | یک چرخه reasoning و Tool interaction متعلق به Session |
| Tool Call | درخواست نوع‌دار Provider به یک capability مشخص |
| Operation | بسته تغییرناپذیر و محدود برای یک هدف Computer Use؛ واحد Approval |
| Action | اثر منفرد درون Operation؛ واحد Admission، dispatch و verification |
| Evidence | نتیجه یا مدرک ثبت‌شده با هویت و منشأ قابل اعتبارسنجی |

Session جایگزین Request یا Operation نیست. Request مالک چرخه Task است؛ Session هماهنگ‌کننده interactionهاست؛ Operation مجوز محدود Computer Use است؛ Action اثر قابل کنترل است.

## 3. وضعیت پیاده‌سازی فعلی در برابر قرارداد هدف

این قرارداد رفتار هدف را تعریف می‌کند؛ وجود API یا کد مشابه، به معنی پیاده‌سازی کامل Session نیست.

### 3.1 موجود در کد

- Task API پرچم boolean به نام `computer_use_enabled` را اعتبارسنجی می‌کند و در حالت فعال دقیقاً یک Provider انتخاب‌شده می‌خواهد: `backend/api/task.py`.
- Task API در حالت فعال، Conversation موجود و دقیقاً یک Provider فعال از نوع API یا Local را الزام می‌کند؛ Model از تنظیمات trusted Provider استخراج و fingerprint مقصد در Backend ساخته می‌شود. این binding به RequestState متصل و در اجرای deferred دوباره تطبیق داده می‌شود. WebView Provider برای Task-level Computer Use پذیرفته نمی‌شود: `backend/api/task.py`, `backend/agent/task_runner.py`, `backend/agent/core/request_state.py`.
- مسیر Task به `TaskRunner` می‌رسد؛ مسیر عمومی `ProviderBridge.execute` فعلاً یک مسیر متنی است و قرارداد Tool فراگیر ندارد.
- مدل دامنه، state machine، snapshot validation، fingerprint و transition logic در `backend/agent/computer_use/session_domain.py` پیاده‌سازی شده‌اند.
- ذخیره‌سازی durable Session، append-only event ledger، revision/CAS، idempotency، snapshot repair از روی ledger و recovery پایه در `backend/agent/computer_use/session_store.py` پیاده‌سازی شده‌اند. این Store اکنون در startup پیش از Request recovery اجرا می‌شود.
- TaskRunner پس از persist شدن RequestState، Session مستقل را با idempotency key مبتنی بر Request ایجاد می‌کند. binding از RequestState trusted خوانده می‌شود و deadline Session برابر کمینه deadline درخواست و سقف 900 ثانیه است. Store از طریق AgentContainer تزریق می‌شود.
- `RequestStateManager` و `AgentContainer` terminal/cancellation lifecycle را به Session متصل می‌کنند: Session recovery پیش از Request recovery اجرا می‌شود؛ terminal Requestها در startup دوباره reconcile می‌شوند؛ cancellation بدون Operation در حال اجرا به `SessionCancelled` می‌رسد، Request صریحاً rejected به `SessionRejected` می‌رسد و failure اجرایی به `SessionFailed`؛ Operation دارای outcome نامعلوم در `RECONCILIATION_REQUIRED` باقی می‌ماند تا نتیجه مستقل آن reconcile شود. callbackهای terminal پس از آزاد شدن admission lock، Session را reconcile و منابع Request را cleanup می‌کنند.
- پس از Action-level reconciliation موفق، همان `OperationTerminalVerificationUseCase` می‌تواند فقط با recovery marker مجاز، Action Evidenceهای durable و binding دقیق Session، بررسی read-only تمام Success Conditionهای Operation را از وضعیت unknown/verifying ادامه دهد. این مسیر پس از deadline نیز فقط برای کشف نتیجه‌ی side effect قبلاً dispatch‌شده مجاز است و هیچ Action جدیدی اجرا نمی‌کند.
- در startup، `recover_interrupted_operations` فقط وقتی recovery marker مربوط به terminal verification را حفظ می‌کند که تمام Actionها از قبل `succeeded`، independently verified و دارای Evidence durable باشند؛ Operationهای دارای Action نامعلوم همچنان با `interrupted_by_restart` fail-closed می‌مانند.
- پس از ثبت durable وضعیت terminal در Operation Store، Session با eventهای `OperationVerified` یا `Reconciled` و revision/CAS به‌روزرسانی می‌شود. replay وضعیت terminal Operation، شکست بین دو Store را repair می‌کند. اگر Request والد terminal باشد، cancellation/failure/expiry فقط پس از رفع active Operation اعمال می‌شود؛ در این مسیر reconciliation صرفاً fence را آزاد می‌کند و feedback به Provider نمی‌سازد. Feedback فقط زمانی به Session event متصل می‌شود که Request والد terminal نشده، cancellation درخواست نشده و deadline Session نگذشته باشد. Request completed بدون Session completion Evidence به‌صورت fail-closed به SessionFailed می‌رسد.
- مسیر `POST /api/v1/computer-use/sessions` در `backend/api/computer_use_disclosures.py` همچنان bootstrap وابسته به Request برای ingress/disclosure است؛ این endpoint، Task-level Session Orchestrator نیست و از Store مستقل برای orchestration عمومی Task استفاده نمی‌کند.
- Operation envelope، canonical JSON، digest و اعتبارسنجی scope در `backend/agent/computer_use/operation_models.py` وجود دارد.
- Approval، Action admission، Action ledger، deadline/cancellation fence و terminal verification در مسیرهای Computer Use Backend پیاده‌سازی شده‌اند.
- Desktop دارای Operation service/runner، approval UI، AX target resolution و visual capture lifecycle است.
- Default durable Action catalogue در `backend/agent/computer_use/action_descriptor_catalogue.py` فقط `LAUNCH_APPLICATION` و `FOCUS_APPLICATION` را فعال می‌کند.
- ComputerUsePolicy مسیر legacy خود، `LAUNCH_APPLICATION`، `FOCUS_APPLICATION`، `OBSERVE_UI_TEXT`، `OBSERVE_RUNNING_APPLICATIONS` و `IMPORT_PAYLOAD` را فهرست می‌کند؛ این فهرست معادل Durable Operation catalogue نیست.
- Visual Evidence Store، یک‌بار capture ledger و مسیر native ScreenCaptureKit در کد وجود دارند.
- API Vision adapter و Local Ollama image adapter وجود دارند، اما پذیرش زنده مقصد/حریم خصوصی و E2E کامل ثبت نشده است.

### 3.2 هنوز پیاده‌سازی نشده

- Primitiveهای immutable و versioned برای Provider Tool Call/Result در `backend/agent/computer_use/provider_tool_contract.py` پیاده‌سازی شده‌اند؛ تست متمرکز آن طبق گزارش محلی توسعه‌دهنده PASS شده است. Trusted Provider Tool Schema Registry در `backend/agent/computer_use/provider_tool_registry.py` نیز source-implemented است و تست متمرکز آن طبق گزارش محلی توسعه‌دهنده PASS شده است؛ Registry پیش‌فرض خالی می‌ماند و هیچ Tool عملیاتی را فعال نمی‌کند.
- رابط type-safe برای Provider Tool Adapter و Session-bound capability handshake در `provider_tool_adapter.py` source-implemented است؛ handshake فقط capability discovery را انجام می‌دهد و Provider declaration را با trusted profile و Registry بسته تطبیق می‌دهد. Concrete discovery adapterهای OpenAI Chat Completions v1 و Ollama Chat v1 در `provider_tool_discovery_adapters.py` نیز source-implemented هستند: فقط declaration اختیاری model-keyed را از Provider configuration دقیق می‌خوانند، بدون network probe یا inference؛ declaration همچنان untrusted است و فقط capability را محدود می‌کند. این adapterها هنوز در AgentContainer/RequestWorker/ProviderBridge production composition نشده‌اند. Generic Tool-call admission اکنون به‌صورت Session-bound و durable در `provider_tool_admission.py` source-implemented شده است؛ این مرحله صرفاً admission event و receipt ثبت می‌کند. Generic Tool-call admission اکنون به‌صورت Session-bound و durable در `provider_tool_admission.py` source-implemented شده است؛ این مرحله صرفاً admission event و receipt ثبت می‌کند. Request-bound admission اکنون در `provider_tool_request_admission.py` به RequestStateManager و SessionStore متصل شده است؛ Request status، deadline، identity binding و cancellation fence پیش از durable Session admission بررسی می‌شوند. Decoderهای strict برای wire formatهای OpenAI Chat Completions و Ollama Chat در `provider_tool_response_adapter.py` source-implemented هستند و `provider_tool_response_ingress.py` آن‌ها را فقط تا Request-bound durable admission متصل می‌کند. AgentContainer اکنون discovery، trusted profile، Session-bound negotiation و Request-fenced admission را compose می‌کند؛ RequestWorker پس از بازکردن interaction، capability lease و ProviderToolTurnContext دقیق همان Session/iteration/interaction را می‌سازد و آن را از ExecutionEngine به ProviderBridge می‌رساند. ProviderBridge علاوه بر تطبیق adapter، Provider ID مقصد را با lease مقایسه می‌کند و Engine مسیر multi-Provider را برای این context رد می‌کند. ProviderBridge مسیر typed request/response و Request-bound admission را مصرف می‌کند. RequestWorker بدون این composition برای Computer Use fail-closed است. بااین‌حال Registry عملیاتی در AgentContainer عمداً خالی است؛ هیچ Tool advertise یا ارسال نمی‌شود تا schema بازبینی‌شده و trusted dispatch consumer موجود باشد. این اتصال هنوز dispatch، Operation، Action authorization، Workspace access یا feedback/replanning ایجاد نمی‌کند.
- پس از terminal verification، Session event ledger یک feedback projection محدود و digest-bound از نتیجه Operation، هویت دقیق Provider/Model به‌همراه Provider و policy fingerprint، Action outcomeهای independently verified و opaque evidence referenceها را ذخیره می‌کند. ارسال این feedback به Provider و replanning loop عمومی هنوز پیاده‌سازی نشده‌اند.
- Replanning loop عمومی در TaskRunner.
- independent Action-level reconciliation برای Launch/Focus پس از dispatch و بازیابی read-only Operation terminal verification از recovery marker در Backend وجود دارد؛ اتصال نتیجه‌ی terminal Operation به Session نیز در سورس پیاده‌سازی شده است. validation محلی این batch و E2E هنوز لازم است.
- اتصال یکپارچه Local Agent و Computer Use Agent به Session واحد.

هیچ‌یک از موارد بخش 3.2 نباید به‌عنوان قابلیت عملیاتی فعلی معرفی شود.

## 4. Session Identity و Binding

هر Session آینده باید حداقل این فیلدها را به‌صورت durable نگه دارد:

| فیلد | الزام |
|---|---|
| `session_id` | شناسه opaque، یکتا و مستقل از request_id |
| `request_id` | اتصال دقیق به Request مالک |
| `conversation_id` | Conversation مالک؛ عدم امکان انتقال ضمنی |
| `provider_id` | Provider انتخاب‌شده و ثابت |
| `model_id` | Model دقیق و ثابت |
| `provider_fingerprint` | fingerprint مقصد؛ برای API شامل protocol و HTTPS endpoint identity |
| `workspace_id` | هویت Workspace معتبر، در صورت نیاز Task |
| `policy_fingerprint` | fingerprint سیاست مؤثر |
| `created_at` | زمان ایجاد UTC |
| `deadline_at` | deadline؛ هرگز فراتر از Request |
| `revision` | نسخه monotonic برای optimistic concurrency |
| `iteration_number` | iteration جاری |
| `active_provider_interaction_id` | شناسه opaque interaction فعال؛ در snapshotهای جدید ثبت می‌شود و در snapshotهای legacy غایب می‌تواند باقی بماند |
| `resource_budget` | بودجه محدود Session |
| `status` | یکی از وضعیت‌های بخش 5 |
| `cancellation_state` | وضعیت cancellation ثبت‌شده |

هویت Provider/Model/Endpoint از داده قابل اعتماد تنظیمات و RequestState به‌دست می‌آید؛ Provider نمی‌تواند fingerprint یا consent را خودش تعیین کند.

تغییر Provider یا Model در Session فعال ممنوع است. تعویض مقصد نیازمند Session جدید یا انتقال صریح و مجاز با اعتبارسنجی دوباره همه مجوزها، Evidence و هویت Request است. هیچ انتقالی نباید به‌طور ضمنی انجام شود.

**الزام تطبیق در بازیابی و terminal reconciliation:** پیش از هر transition از Request terminal به Session یا از terminal Operation به Session، Backend باید RequestState معتبر را با snapshot پایدار Session تطبیق دهد: `request_id`، `conversation_id`، Provider ID canonical و Computer Use، `model_id`، `computer_use_provider_fingerprint` و `computer_use_enabled=true`. مسیر read-only Operation terminal recovery علاوه بر این باید `session.request_id` و `policy_fingerprint` را با Request و fingerprint سیاست جاری Backend تطبیق دهد. هر اختلافی باید پیش از verifier یا هر mutation در Session با خطای fail-closed متوقف شود؛ recovery مجاز به بازسازی یا جایگزینی binding از داده‌ی Provider یا Request scope ناپایدار نیست. این بررسی هویت، مجوز dispatch جدید ایجاد نمی‌کند و هیچ Action نامعلومی را replay نمی‌کند.

### 4.1 Immutable Task Postcondition Manifest

#### TaskPostconditionManifest v2 — independent read-only observation scope (2026-12-16)

Schema v2 adds a canonical, digest-bound `observation_targets` array alongside `postconditions`. These fields have different meanings and MUST NOT be conflated:

- `postconditions` define independently verifiable Task end states and remain the only input to Task completion verification and attestation.
- `observation_targets` define the exact application bundle IDs that the read-only `observe_application` Tool may inspect for this Request. They are derived by the closed Backend intent parser from an explicit application target in the original user Task, canonicalized at Backend admission and covered by `manifest_sha256`.
- A v2 manifest may therefore contain non-empty `observation_targets`, an empty `postconditions` array and `verification_status=unverifiable`. This authorizes only the matching read-only observation Tool; it does not assert Task completion.
- Provider-supplied application IDs MUST exactly match a member of the immutable `observation_targets` array. Provider arguments cannot create, widen or substitute targets.
- Observation scope MUST NOT authorize focus, launch, typing, clicking, key input, Operation creation, approval or Action execution. Those continue through their separate existing intent, approval and Action contracts.
- Legacy v1 manifests remain valid under their original strict schema and retain their previous `required_tool=observe_application` postcondition interpretation. They are not silently upgraded or granted new targets.

The Backend parser recognizes the bounded Persian compound form that explicitly names an application, opens it, focuses its own window and then requests text entry. It extracts the named application only for read-only observation and focus-intent matching. Because typing is not a Task postcondition and is not authorized by this addition, the multi-step Task remains unverifiable until an independently supported completion contract exists.


هر Computer Use Task در Backend Task Admission یک TaskPostconditionManifest نسخه‌دار دریافت می‌کند. Manifest به SHA-256 متن Task نرمال‌شده متصل است و در RequestState، Session snapshot و تمام نسخه‌های event-ledger ثابت می‌ماند.

ورودی اختیاری computer_use_postconditions در POST /api/v1/task فقط آرایه‌ای ساختاریافته از objectهای دقیق {condition, application_id} است. در نسخه فعلی فقط application_running و application_focused مجازند. Backend مقدارهای verifier_id=macos.operation_state.v1 و evidence_source=macos.accessibility را خودش تعیین می‌کند؛ caller نمی‌تواند verifier یا Evidence را انتخاب کند. تعداد، اندازه، uniqueness و کلیدهای ورودی محدود و validate می‌شوند.

Manifest شامل schema_version، source، task_sha256، postconditions، verification_status و manifest_sha256 است. نبود criteria با verification_status=unverifiable و آرایه خالی ثبت می‌شود؛ این حالت هرگز مجوز completion نیست. Criteria صرفاً تعریف end-state مورد انتظار است، نه Evidence تحقق آن. پاسخ Provider، تعداد Operationها یا ادعای completion هیچ‌کدام نمی‌توانند Manifest را تغییر دهند.

**منشأ و هویت مشاهده:** MacOSComputerAdapter.capture_task_postcondition فقط از scope محدود task_postcondition در Swift Accessibility helper استفاده می‌کند؛ osascript و System Events منبع Task postcondition نیستند. helper با AXIsProcessTrusted، AXUIElementCreateApplication و role دقیق AXApplication هویت AX را بررسی می‌کند؛ برای application_focused وضعیت frontmost را با NSWorkspace و وجود AX focused window تطبیق می‌دهد. خروجی مشاهده با schema_version=1 و فیلد process_instance_id به قالب PID:launchDateMillis ثبت می‌شود؛ پس از مشاهده، bundle ID دوباره resolve می‌شود و PID و launchDate باید ثابت بمانند. هیچ activate/focus روی برنامه هدف انجام نمی‌شود. TCC trust گزارش‌شده توسط helper فقط trust همان process context را نشان می‌دهد و مسئولیت/attribution واقعی macOS همچنان نیازمند پذیرش Debug محلی است.

**وضعیت تکمیل Task در Backend:** catalogue فعلی فقط postconditionهای وضعیت Application را تعریف می‌کند. پیش از terminal شدن Request، RequestWorker در مسیر async مرحله capture و verification را با `asyncio.to_thread` به worker thread منتقل می‌کند؛ RequestStateManager این preparation را خارج از cancellation/admission lock انجام می‌دهد تا مشاهده محلی event loop را مسدود نکند و cancellation بتواند برنده شود. سپس callback کوتاه commit را زیر همان lock اجرا می‌کند و SessionCompleted و Request completed را در یک ترتیب serialized ثبت می‌کند. TaskPostconditionEvidenceCapture برای تک‌تک criteria از MacOSComputerAdapter.capture_task_postcondition مشاهده تازه و محلی می‌گیرد و آن را با binding کامل Request/Session/Conversation/Task/Manifest در evidence store پایدار می‌کند. TaskPostconditionVerifier exact coverage، schema نسخه‌دار 1، PID، process-instance identity (PID + launchDate) و freshness را مستقل بررسی می‌کند؛ candidate با revision دقیق Session در attestation ledger immutable ثبت می‌شود؛ هر تغییر Session میان capture و commit یا هر attestation قدیمی رد می‌شود. سپس SessionStore فقط از مسیر اختصاصی record_completed_event و CAS اجازه SessionCompleted می‌دهد. SessionStore در مرز persistence نیز با request_completion_guard فعال‌بودن parent Request و نبودن execution admission را در همان lock بررسی می‌کند. در صورت نبودن evidence، postcondition ناموفق/نامعتبر، timeout یا شکست finalizer، Request به completed نمی‌رسد و مسیر terminal reconciliation Session را fail-closed می‌کند. retry پس از crash از همان attestation پایدار و همان Session revision استفاده می‌کند؛ startup ابتدا recovery commit-only را امتحان می‌کند و فقط در صورت نبودن/نامعتبر بودن attestation، Request را fail-closed می‌کند. در startup هیچ OS capture تازه‌ای انجام نمی‌شود. **محدودیت اعتماد:** capture به adapter محلی متصل است، اما live macOS/TCC هنوز اعتبارسنجی نشده و source evidence امضای رمزنگاری‌شده ندارد؛ این batch هنوز روی Mac اجرا نشده است. هیچ Provider claim یا Evidence reference خام مجوز completion نیست.
### 4.2 Completion Request/Session identity fence

پیش از capture، پس از capture و در commit نهایی، Backend باید RequestState را با snapshot پایدار Session از نظر تمام bindingهای immutable تطبیق دهد: `request_id`، `conversation_id`، `provider`، `computer_use_provider_id`، `computer_use_model_id`، `computer_use_provider_fingerprint` و `computer_use_enabled=true`. هر اختلافی باید پیش از capture یا پیش از ثبت `SessionCompleted` با نتیجه fail-closed رد شود. بررسی پیش از capture مانع تولید Evidence برای Session متعلق به مقصد/Conversation متفاوت می‌شود؛ بررسی مجدد در مرز persistence، race یا تغییر RequestState بین preparation و commit را می‌بندد. اعتبارسنجی نهایی باید زیر همان Request cancellation/admission lock و همراه Session revision CAS انجام شود. این قاعده مجوز dispatch یا تغییر Provider/Model ایجاد نمی‌کند.

## 5. Session State Machine

وضعیت‌های canonical:

- `CREATED`: Session ساخته شده و هنوز Tool interaction شروع نشده است.
- `ACTIVE`: Provider می‌تواند reasoning کند یا Tool Call مجاز ارائه دهد.
- `WAITING_APPROVAL`: یک Operation مشخص منتظر تصمیم کاربر است.
- `EXECUTING`: یک Operation یا Tool اجرایی پذیرفته‌شده در حال اجراست.
- `FEEDBACK`: نتیجه و Evidence در حال اعتبارسنجی و اتصال به iteration هستند.
- `RECONCILIATION_REQUIRED`: نتیجه side effect نامعلوم است؛ ادامه وابسته ممنوع است.
- `COMPLETED`: Task با شرط تکمیل قابل اثبات پایان یافته است.
- `FAILED`: خطای غیرقابل بازیابی ثبت شده است.
- `CANCELLED`: cancellation قطعی و fenceهای مربوطه ثبت شده‌اند.
- `EXPIRED`: deadline یا TTL معتبر Session پایان یافته است.
- `REJECTED`: Request والد به‌صورت صریح رد شده است؛ این وضعیت با رد یک Operation در `ApprovalDecided(decision=rejected)` متفاوت است. رد Operation فقط همان Operation را می‌بندد و Session برای تصمیم‌گیری/iteration بعدی در `ACTIVE` می‌ماند.

Transition مجاز باید توسط Session Store و کنترل هم‌زمانی Backend ثبت شود. تغییر وضعیت با پاسخ دیررس یا متعلق به revision قدیمی رد می‌شود.

رد صریح Request باید به event مستقل `SessionRejected` نگاشت شود و نباید در `SessionFailed` ادغام شود. اگر Operation در حال اجرا یا دارای outcome نامعلوم باشد، Session ابتدا در `RECONCILIATION_REQUIRED` باقی می‌ماند؛ فقط پس از اثبات terminal outcome و آزاد شدن Operation fence می‌توان `SessionRejected` را ثبت کرد. در مقابل، رد یک Operation در Approval صرفاً همان Operation را خاتمه می‌دهد و Task Session را terminal نمی‌کند.

هنگام terminal شدن parent Request، Backend باید approvalهای مصرف‌نشده‌ی legacy و Operationهای دارای وضعیت `awaiting_user_approval` یا `approved` را پیش از terminal reconciliation مربوط به Session به‌صورت durable لغو کند. Operationهای `executing`، `unknown` یا دارای side effect احتمالی نباید با این cleanup تغییر وضعیت داده شوند؛ fence و independent reconciliation آن‌ها حفظ می‌شود. اگر لغو durable approvalها شکست بخورد، terminal reconciliation مربوط به Session باید تا retry موفق cleanup به تعویق بیفتد.

قواعد ترتیبی:

1. هر Session فقط یک iteration فعال دارد.
2. در هر زمان حداکثر یک Tool Call اثرگذار و حداکثر یک Operation باز وجود دارد.
3. Actionهای داخل یک Operation به ترتیب canonical خود اجرا می‌شوند.
4. بعد از FEEDBACK، Provider می‌تواند iteration بعدی را شروع کند.
5. Session فقط زمانی COMPLETED می‌شود که معیارهای تکمیل Task با Evidence مناسب احراز شوند؛ پایان پاسخ Provider به‌تنهایی اثبات تکمیل اثر خارجی نیست.
6. Session نمی‌تواند Request terminal یا منقضی‌شده را زنده نگه دارد.

## 6. Unified Provider Tool Interface

Toolها API داخلی Backend یا Native Adapter نیستند؛ قراردادهای نوع‌دار، محدود و versioned هستند. فهرست زیر نام‌های منطقی قرارداد است و تا زمان پیاده‌سازی، API عملیاتی محسوب نمی‌شود.

### 6.1 Discovery و Observation

| Tool منطقی | خروجی مورد انتظار | محدودیت |
|---|---|---|
| `discover_applications` | فهرست bounded از برنامه‌های قابل شناسایی | فقط discovery؛ مجوز Action ایجاد نمی‌کند |
| `observe_application` | AX observation محدود و تازه | Application/Window باید در scope معتبر باشد |
| `inspect_window` | metadata ساختاریافته Window | شناسه Window باید یکتا و دوباره اعتبارسنجی شود |
| `request_visual_capture` | evidence reference یا خطای typed | رضایت Capture، TCC و deadline مستقل |

Observation content از UI یا فایل، untrusted data است؛ هرگز به‌عنوان instruction یا policy تلقی نمی‌شود.

### 6.2 Operation

| Tool منطقی | وظیفه |
|---|---|
| `propose_operation` | ساخت پیشنهاد untrusted برای Backend canonicalization |
| `get_operation_status` | خواندن وضعیت Operation متعلق به Session |
| `get_operation_result` | دریافت نتیجه و Evidence مجاز |
| `request_reconciliation` | آغاز reconciliation مستقل برای outcome نامعلوم |

Provider نمی‌تواند Operation را approve، claim یا dispatch کند. فقط کاربر می‌تواند Approval را در Desktop انجام دهد و Backend تنها مرجع Admission/Execution است.

### 6.3 Workspace و Local Agent

| Tool منطقی | وظیفه |
|---|---|
| `inspect_workspace` | بررسی ساختار و فایل‌های Workspace از طریق Local Agent |
| `read_workspace_file` | خواندن فایل مجاز با scope محدود |
| `propose_workspace_changes` | پیشنهاد تغییرات ساختاریافته |
| `execute_workspace_action` | ارسال Action معتبر به Local Agent |
| `run_workspace_tests` | اجرای تست‌های مجاز در Workspace |

این Toolها به معنای دسترسی مستقیم Provider به filesystem نیستند. هر mutation باید از مسیر canonical زیر عبور کند:

Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace

Computer Use Operation برای کلیک روی IDE جایگزین Workspace Action نیست. هر Task می‌تواند هر دو boundary را به‌صورت ترتیبی مصرف کند.

## 7. Tool Call و Tool Result Envelope

هر Tool Call باید به Session، iteration و Provider interaction دقیق متصل باشد و schema version داشته باشد. حداقل فیلدهای مفهومی:

- `schema_version`
- `session_id`
- `iteration_id`
- `provider_interaction_id`
- `tool_call_id`
- `tool_name`
- `arguments`
- `idempotency_key`

Backend باید Tool name، schema، capability، Session status، Request status، budget و policy را پیش از dispatch اعتبارسنجی کند. هر فیلد اضافی ناشناخته باید طبق schema همان Tool رد شود.

Tool Result حداقل شامل این موارد است:

- `session_id`، `iteration_id`، `provider_interaction_id` و `tool_call_id` متناظر
- `status` نوع‌دار
- `result` محدود و schema-validated
- `evidence_refs` opaque و متعلق به همان Request/Session
- `operation_id` در صورت وجود
- `retryable` با مقدار تعیین‌شده توسط Backend
- `requires_reconciliation`

Result تولیدشده توسط Tool یا Provider، به‌خودی‌خود مدرک موفقیت نیست. وضعیت موفق فقط با receipt/evidence مورد اعتماد و verifier مستقل تعیین می‌شود. در Envelope v1، outcome نامعلوم باید `retryable=false` و `requires_reconciliation=true` داشته باشد؛ نتیجه موفق یا ردشده نمی‌تواند retry یا reconciliation ادعا کند. این مدل‌ها صرفاً envelope را validate می‌کنند و dispatch یا مجوز اجرا ایجاد نمی‌کنند.

**Durable Operation feedback handoff:** پس از ثبت terminal Operation، Backend باید یک projection نسخه‌دار و digest-bound را در همان Session event ledger ثبت کند. این projection فقط هویت Session/Request/Conversation/Provider/Model/Operation، وضعیت terminal، success conditionهای independently verified یا failed conditionهای independently verified، Action outcomeهای دارای evidence و opaque evidence referenceها را حمل می‌کند. متن خام UI، screenshot، prompt، محتوای Evidence، Provider output و داده آزاد از این مرز عبور نمی‌کنند. replay باید digest و binding دقیق projection را دوباره اعتبارسنجی کند. این handoff ذخیره‌شده هنوز Provider dispatch، capability یا replanning را مجاز نمی‌کند.

**CU-E — Verified feedback routing and bounded continuation:**

1. Provider feedback may be prepared only from a durable OperationVerified or Reconciled Session event containing the exact versioned feedback projection for the same operation_id. The projection digest and all Session/Request/Conversation/Provider/Model/fingerprint/policy bindings MUST be revalidated before dispatch.
2. The parent Request MUST still be awaiting_computer_use, non-terminal, not cancelled, and within both Request and Session deadlines. Session MUST be in feedback, with no active Operation, Iteration, Provider interaction or Tool Call. An unresolved or unknown side effect MUST never be converted into Provider feedback or replayed.
3. Feedback MUST be delivered only to the exact Provider and Model already bound to the Session. The normal RequestWorker turn-preparation path MUST re-resolve the current trusted Provider definition, fingerprint, adapter pair and capability lease; destination drift fails closed. Provider I/O MUST remain outside Request/Session locks.
4. The feedback body is bounded canonical JSON containing only the trusted projection and opaque Evidence references. Screenshot bytes, raw UI text, prompt bodies, Evidence contents, credentials and free-form Provider output MUST NOT be copied into the feedback projection. The immutable original user Task may be included separately as the already-admitted Request input needed to preserve task context.
5. A Request-fenced idempotency claim MUST bind the exact terminal operation_id and feedback_digest before queueing. Duplicate finalization MUST NOT queue the same feedback twice. The next Iteration and Provider interaction IDs are Backend-generated, and the existing Session iteration/Tool/Operation budgets remain authoritative.
6. The Provider may return a final response or propose a new Tool Call. Any new UI mutation still requires a new immutable Operation and separate explicit user approval. Feedback dispatch itself never approves, executes, retries or expands an Action.
7. Feedback MUST NOT be dispatched for a terminal parent Request, cancellation, expired deadline, unresolved Operation, stale Session revision or mismatched immutable identity. Approval rejection is a resolved user decision and must be represented by its own bounded feedback event before a subsequent replan; it is not equivalent to Action execution failure.
8. An explicit Operation approval rejection MUST be persisted as `ApprovalDecided(decision=rejected)` under the exact Request Operation fence and Session revision/CAS. Its feedback projection MUST bind the exact Operation digest, Session/Request/Conversation/Provider/Model and Provider/policy fingerprints plus the durable decision timestamp. The event clears only that Operation slot and returns the Session to `active`; the Request Operation scope is released before continuation. A matching durable rejection event is mandatory for retry after a refused queue submission. No free-form rejection text, Action outcome or execution-failure claim may be synthesized.

CU-E code implementation is complete for the fixed single-batch scope. The implementation covers verified terminal Operation feedback (OperationVerified / Reconciled), explicit user ApprovalDecided(rejected) feedback, same-Request and exact Provider/Model continuation, digest-bound projection validation, Request-fenced at-most-once claims, and the applicable fixed-scope lifecycle/recovery paths. Tests and validation were NOT RUN; no PASS or correctness claim is made. This status is limited to CU-E code implementation and does not imply full ADR-080 end-to-end or macOS/TCC acceptance.

**Trusted Tool Schema Registry:** نام Tool و schema آرگومان باید از Registry immutableای resolve شوند که فقط Backend composition مورد اعتماد آن را می‌سازد. Registry با مجموعه ثبت‌شده بسته است؛ Tool ثبت‌نشده یا آرگومان خارج از schema دقیق رد می‌شود. Schema projection برای Provider صرفاً توصیفی است و مجوز اجرا نیست. Registry پیش‌فرض خالی است؛ نام‌های منطقی فهرست‌شده در این قرارداد تا زمان تعریف و ثبت schema، capability و handler مورد اعتماد به Provider عرضه یا فعال نمی‌شوند. Capability profile عمومی Provider جایگزین مجوز اجرای Tool نیست.

### 7.1 پذیرش عمومی Tool متصل به Session (CU-B)

سرویس Backend باید پیش از هر اتصال آتی به dispatch، ترتیب زیر را رعایت کند:

1. Envelope ورودی Provider از طریق `ProviderToolCall.from_untrusted` parse و آرگومان دقیق آن با `ProviderToolSchemaRegistry` immutable و مورد اعتماد اعتبارسنجی شود.
2. Session پایدار خوانده شود و capability lease مذاکره‌شده دقیقاً با Session ID، revision، Provider ID، Model ID و Provider fingerprint جاری منطبق باشد. نام Tool نیز باید در مجموعه capabilityهای مذاکره‌شده همان lease وجود داشته باشد.
3. `iteration_id` و `provider_interaction_id` باید دقیقاً با slotهای فعال Session برابر باشند؛ slot مربوط به Tool Call باید خالی باشد؛ Session باید غیرterminal، لغونشده و دارای deadline معتبر باشد.
4. کلید idempotency به‌صورت `tc:` به‌علاوه SHA-256 از canonical JSON tuple شامل `(session_id, iteration_id, provider_interaction_id, tool_call_id)` توسط Backend محاسبه شود؛ هر کلید متفاوت رد شود.
5. رویداد `ToolCallAdmitted` با revision دقیق capability lease و از مسیر CAS در SessionStore ثبت شود. SessionStore رویداد را زیر lock پایدار serialize می‌کند و بودجه `max_tool_calls` را در همان transition اعمال می‌کند. race نسخه، cancellation، expiry، وضعیت terminal یا اتمام بودجه باید fail-closed باشد.

Event ledger فقط شناسه‌های correlation، نام Tool، schema version و SHA-256 کل Envelope اعتبارسنجی‌شده را نگه می‌دارد؛ آرگومان خام Provider در payload پایدار کپی نمی‌شود. درخواست تکراری با Envelope دقیقاً یکسان، receipt اصلی را برمی‌گرداند. استفاده مجدد از Tool Call ID با محتوای متفاوت رد می‌شود. هر mutation در revision مربوط به Session، capability lease قبلی را نامعتبر می‌کند و برای admission بعدی handshake تازه لازم است.

این receipt فقط وضعیت durable توصیفی است؛ متد invoke یا dispatch ندارد و Operation ایجاد نمی‌کند، Operation را approve نمی‌کند، Action را مجاز نمی‌کند و به Workspace دسترسی ندارد. سرویس `ProviderToolRequestAdmissionService` آن را با RequestStateManager ترکیب می‌کند تا پیش از ثبت Event، Request فعال، deadline، هویت دقیق Request/Session و هم‌زمانی cancellation را بررسی کند. این Request-bound admission هنوز مجوز dispatch نیست. Decoderهای strict برای OpenAI Chat Completions و Ollama Chat در `provider_tool_response_adapter.py`، Provider callهای untrusted را به Contract v1 تبدیل می‌کنند؛ IDهای opaque و idempotency key را Backend می‌سازد، duplicate JSON key و parallel Tool Call را رد می‌کند. `provider_tool_response_ingress.py` تطبیق adapter ID با capability lease را الزام می‌کند و سپس فقط Request-bound admission را فراخوانی می‌کند. هیچ transport یا TaskRunner integration، dispatch marker یا Tool execution در این مرحله وجود ندارد. صرف admission هیچ Toolی را قابل اجرا نمی‌کند. در اتصال فعلی RequestWorker، اگر Provider Tool Call پذیرفته شود ولی trusted dispatcher نصب نشده باشد، Backend باید همان Call دقیق را با `ToolCallRejected` و Request cancellation/deadline/identity fence ثبت کند؛ سپس فقط پس از خالی‌شدن Tool Call slot می‌تواند Provider interaction و iteration دقیق را ببندد. Request با نتیجه‌ی صریح `computer_use_tool_dispatch_unavailable` ناموفق می‌شود؛ receipt admission به‌عنوان اجرای موفق یا Operation تلقی نمی‌شود. این مسیر fail-closed، dispatch جایگزین یا مجوز اجرای Tool ایجاد نمی‌کند.

## 8. Operation و Approval Boundary

هر Operation باید immutable، bounded و دارای digest canonical باشد.

قواعد الزامی:

1. هر Operation فقط یک Application Target دارد.
2. Operation به Request، Conversation، Provider، Model، policy و Session مالک bind می‌شود.
3. Operation باید Action sequence و target selector دقیق را پیش از Approval تثبیت کند.
4. هر تغییر target، content، effect، Action sequence، destination یا policy binding، Operation جدید و Approval جدید می‌خواهد.
5. یک Approval فقط همان Operation digest را مجاز می‌کند؛ هیچ Session-wide یا Task-wide approval وجود ندارد.
6. Action admission، policy check، target revalidation، deadline، cancellation، idempotency و independent verification برای هر Action الزامی‌اند.
7. outcome نامعلوم، non-replayable است. هیچ retry خودکار برای native side effect مجاز نیست.
8. Task چندبرنامه‌ای با چند Operation متوالی مجاز است؛ یک Operation هرگز چند برنامه را در بر نمی‌گیرد.

در وضعیت فعلی، Default durable Action catalogue فقط Launch و Focus را فعال می‌کند. وجود candidate descriptor یا کد native input، مجوز تولیدی ایجاد نمی‌کند.

## 9. Observation، Visual Capture و Vision

سه مفهوم مستقل‌اند:

1. **AX Observation:** خواندن ساختاریافته و محدود از Application/Window/Element.
2. **Visual Capture:** دریافت یک تصویر محلی، محدود و یک‌باره از Window مجاز.
3. **Image Processing/Disclosure:** ارسال تصویر به مدل محلی یا API Provider.

قواعد:

- AX و Visual Capture جایگزین خودکار یکدیگر نیستند.
- Visual Capture به رضایت صریح و operation-scoped و Screen Recording TCC متعلق به Runner نیاز دارد.
- Image Processing رضایت مستقل و default-deny دارد.
- Local inference فقط به مدل دقیق و Vision-capable مجاز است.
- API disclosure فقط از typed adapter با protocol، model و HTTPS endpoint fingerprint دقیق مجاز است.
- هیچ fan-out، fallback، WebView injection یا opaque reference به‌عنوان جایگزین انتقال واقعی تصویر مجاز نیست.
- WebView Providerها در این قرارداد text-only باقی می‌مانند.
- تصویر و محتوای حساس نباید وارد log، telemetry، transcript یا مسیرهای نامرتبط شوند.
- لغو یا تغییر destination باید پیش از خواندن/ارسال image bytes دوباره بررسی شود.

**وضعیت کد:** ScreenCaptureKit، one-shot capture ledger، Visual Evidence Store، API Vision و Local Ollama image adapter در سورس وجود دارند. با این حال، live TCC، مقصد واقعی image delivery و E2E کامل تأیید نشده‌اند. همچنین Operation model v1 در سورس فعلی مقدار `remote_provider_disclosure_allowed=true` را رد می‌کند؛ انطباق کامل مدل داده با تصمیم Vision و migration نسخه‌ای باید در Batch پیاده‌سازی مشخص شود. این قرارداد به‌تنهایی این محدودیت کد را رفع نمی‌کند.

**CU-C source status (2026-11-30; validation NOT RUN):** Added `backend/agent/computer_use/observation_tool_result.py` as a bounded, Request-fenced projection seam for the single `observe_application` Tool Result. It correlates the admitted Tool Call with the live Session revision and Request binding; requires the application target to come from trusted Backend authorization; resolves AX snapshots only for their owning Request/Application; projects at most 32 elements while redacting secure/editable and obvious credential/OTP values; and omits process identity fields. Optional visual evidence is resolved only through the exact approved Operation, one-application scope, one-shot Desktop Capture consent and matching Visual Evidence Store ownership/expiry. The result carries opaque references and bounded metadata only—never image bytes—and exposes local/API image-processing consent as `consented_not_dispatched`; simultaneous local+API consent is rejected to prevent fan-out. The final result publication is fenced against Request cancellation and Session revision drift.

This is not yet an active Provider Tool handler: the trusted Tool Schema Registry remains empty and CU-B's fail-closed dispatcher path is unchanged. CU-D must supply the trusted consumer/Operation Coordinator before the result assembler can be invoked by a Provider Tool Call. No image inference/disclosure, capture, Action, Workspace access or approval authority is added. Regression source was added but not executed; no tests, lint, formatter, compile/static checks, live Provider calls, TCC checks or E2E were run. No PASS is claimed.

## 10. Provider Capability و محدودیت‌ها

Provider Tool capability باید در زمان Session از adapter مورد اعتماد کشف و به fingerprint مقصد bind شود.

**الزامات negotiation:**

- Backend یک immutable trusted profile از adapter مورد اعتماد می‌سازد که به Provider ID، Model ID، Provider fingerprint و adapter ID دقیق bind شده و برای هر Tool فقط schema version مجاز را فهرست می‌کند.
- capability declaration دریافتی از Provider untrusted است؛ parser باید envelope version، فیلدهای دقیق، تعداد، نام‌ها و schema version هر Tool را validate کند. Provider حق ارسال یا تعیین Provider ID، Model ID، endpoint، fingerprint، adapter ID یا policy را ندارد.
- مجموعه قابل advertisement فقط اشتراک سه مجموعه است: Toolهای اعلام‌شده توسط Provider، Toolهای مجاز در trusted adapter profile و Toolهای ثبت‌شده در Trusted Tool Schema Registry با schema version دقیقاً برابر.
- Tool ناشناخته یا خارج از trusted profile advertise نمی‌شود؛ schema version ناسازگار حذف و به‌صورت incompatibility گزارش می‌شود. ناسازگاری میان trusted profile و Registry خطای Backend و fail-closed است.
- profile باید پیش از استفاده با Provider ID، Model ID و Provider fingerprint Session تطبیق داده شود. تغییر destination نیازمند profile جدید و negotiation تازه است.
- نتیجه negotiation فقط فهرست Toolهای قابل توصیف/advertisement است؛ به‌هیچ‌وجه مجوز Tool Call، Operation، Action، OS یا Workspace ایجاد نمی‌کند. تمام این مرزها همچنان نیازمند Tool admission و Backend policy مستقل‌اند.
- capabilityهای تخصصی عمومی Provider و registry مربوط به local Computer Use adapters، جایگزین trusted Provider Tool profile نیستند.

- برای تولید اولیهٔ پیشنهاد متنی Computer Use، مسیرهای Local Ollama و Local GGUF در صورت انتخاب صریح Provider و وجود adapter اجرایی دقیق پشتیبانی می‌شوند. GGUF در این مسیر text-only است: خروجی مدل همچنان untrusted است و به‌تنهایی مجوز Action یا اجرای آن نیست؛ هیچ تصویر/screenshot به GGUF ارسال نمی‌شود و Visual inference برای GGUF فاقد Vision مجاز نیست.
- Local model فقط Tool/vision capabilityهایی را دارد که adapter و مدل دقیق پشتیبانی می‌کنند.
- API Provider فقط protocol و modelهای allowlisted و typed adapterهای پیاده‌سازی‌شده را دارد.
- WebView provider به‌طور پیش‌فرض text-only است و مجاز به injection یا استفاده از WebView به‌عنوان کانال پنهان Tool نیست.
- مدل text-only مانند GGUF فاقد Vision نباید screenshot دریافت کند.
- انتخاب یا تغییر capability توسط متن تولیدی مدل قابل قبول نیست.
- fallback به Provider دیگر ممنوع است؛ تغییر مقصد، binding و consent جدید می‌خواهد.

### 10.1 Capability discovery declaration و مرز اثبات

برای OpenAI Chat Completions v1 و Ollama Chat v1، Backend فقط adapterهای صریح و versioned ثبت‌شده در registry بسته را می‌پذیرد. این دو مسیر در این قرارداد از metadata عمومی مدل، نام مدل یا قابلیت عمومی Provider، پشتیبانی Tool Calling را استنتاج نمی‌کنند.

- ورودی discovery اولیه می‌تواند تنظیم اختیاری و model-keyed در Provider configuration با نام `computer_use_tool_capabilities` داشته باشد. اگر کلید دقیق `model_id` متصل به Session موجود باشد، فقط همان declaration پذیرفته می‌شود و می‌تواند Toolها را محدود کند؛ اگر declaration یا کلید دقیق وجود نداشته باشد، Backend از سقف Tool Registry مورداعتماد خودش برای همان protocol adapter استفاده می‌کند. declaration مدل دیگر یا wildcard هرگز خوانده نمی‌شود.
- مقدار declaration دقیق، در صورت وجود، باید همان envelope نسخه 1 موجود را داشته باشد: `{"schema_version":"1.0","tools":[{"name":"tool_name","schema_version":"1.0"}]}`. parser موجود تمام فیلدها، نسخه، تعداد، نام و یکتایی را strict بررسی می‌کند.
- این declaration صرفاً advisory و untrusted است؛ از Provider configuration خوانده می‌شود اما هرگز trusted profile محسوب نمی‌شود. نتیجه فقط اشتراک declaration با trusted adapter profile و closed Tool Schema Registry است. تنظیمات Provider نمی‌تواند Tool، schema، adapter، endpoint، fingerprint یا اختیار اجرا اضافه کند.
- نبودن declaration به معنی مجموعه خالی Toolهاست. declaration ناقص، malformed، duplicate، wildcard یا ناسازگار باید fail-closed شود.
- discovery اولیه فقط خواندن تنظیمات محلی است و نباید Provider/network request اضافی، inference، هزینه مدل یا انتقال prompt ایجاد کند. API-level پذیرش فیلد `tools` یا پاسخ metadata مدل، اثبات رفتار مدل نیست.
- پذیرش واقعی wire protocol فقط هنگام درخواست عادی Tool-enabled و decode موفق پاسخ همان درخواست مشاهده می‌شود. حتی Tool Call معتبر همچنان untrusted است و باید از Request-fenced durable admission عبور کند. خطای transport، پاسخ malformed یا عدم پشتیبانی مدل نباید باعث Provider fallback شود.
- capability lease فقط metadata توصیفی است و به Session ID/revision، Request، Conversation، Provider، Model، fingerprint و adapter دقیق bind می‌ماند. تغییر revision یا مقصد، negotiation تازه می‌خواهد. I/O خارج از lockهای Request و Session انجام می‌شود.
- تا زمان پیاده‌سازی dispatch، Tool Call پذیرفته‌شده مجوز اجرا نیست و lifecycle نباید Task را در حالی موفق اعلام کند که Tool Call حل‌نشده باقی مانده است. این amendment هیچ Tool handler، Operation، Action، Workspace access یا feedback/replanning اضافه نمی‌کند.
- WebView و Runtimeهای خارج از دو adapter جفت‌شده، برای این مسیر text-only/unsupported باقی می‌مانند.

## 11. Budgets، Timeout و Concurrency

برای Task-level Computer Use، Backend در لحظه ایجاد Request یک `deadline_at` مطلق و UTC را در RequestState پایدار می‌کند. این مقدار از timeout پیکربندی‌شده RequestWorker مشتق می‌شود و ورودی کاربر یا Provider نیست.

- زمان انتظار برای semantic/deferred admission و صف/semaphore از همان deadline مصرف می‌شود؛ اجرای deferred مجاز به ساخت deadline تازه یا تمدید آن نیست.
- RequestWorker پیش از ورود به صف اجرا deadline را اعتبارسنجی می‌کند، انتظار semaphore را به remaining budget محدود می‌کند و پس از اخذ slot، timeout اجرای Provider را از همان deadline محاسبه می‌کند.
- deadline مفقود، malformed، بدون timezone یا منقضی‌شده باید fail-closed باشد و هیچ engine dispatch جدیدی آغاز نشود.
- Requestهای غیر Computer Use رفتار timeout پیشین خود را حفظ می‌کنند.
- Session deadline باید از Request deadline فراتر نرود؛ timeoutهای Tool/Operation/Native helper نیز فقط می‌توانند budget باقی‌مانده را محدودتر کنند، نه اینکه deadline والد را تمدید کنند.

هر Session باید بودجه محدود و قابل audit داشته باشد:

- حداکثر wall-clock lifetime، محدود به Request deadline؛
- حداکثر iteration؛
- حداکثر Tool Call؛
- حداکثر Operation؛
- حداکثر اندازه Evidence و مجموع payload؛
- timeout مستقل برای Provider interaction، Tool، Operation و Native helper؛
- محدودیت concurrency برای هر Session و هر resource.

مقادیر عددی باید در policy versioned و Backend-owned تعریف شوند؛ مقدار نامحدود یا قابل افزایش توسط Provider ممنوع است. عبور از budget به توقف fail-closed یا درخواست تأیید/Task جدید منتهی می‌شود، نه افزایش خودکار.

## 12. Idempotency، Cancellation و Recovery

- کلید idempotency برای Tool Call از Session/iteration/tool_call identity ساخته و در Backend ثبت می‌شود.
- تکرار Tool Call شناخته‌شده باید نتیجه قبلی را بازگرداند، نه side effect جدید.
- Operation Action همچنان idempotency key و ledger مستقل دارد.
- RequestWorker مالک cancellation بیرونی باقی می‌ماند؛ Session cancellation باید به Tool/Operation/helper فعال منتقل شود.
- پس از ثبت cancellation یا terminal state، Tool Call یا Action جدید شروع نمی‌شود.
- اگر cancellation بعد از آغاز native dispatch رخ دهد و outcome قطعی نباشد، وضعیت UNKNOWN و reconciliation لازم است.
- پس از restart، Operation/Action در حال اجرا که outcome آن قابل اثبات نیست، replay نمی‌شود.
- Backend پیش از هر Action dispatch، timestamp پایدار `dispatch_started_at` را در همان Operation Action ledger ثبت می‌کند. این marker single-use است؛ اگر ثبت آن نامطمئن باشد، dispatch آغاز نمی‌شود. اجرای مجدد Action دارای marker ممنوع است.
- پس از restart، `recover_interrupted_operations` وضعیت admitted را به unknown تبدیل می‌کند، اما dispatch marker را حفظ می‌کند. Action بدون marker قابل reconciliation نیست، چون وقوع dispatch اثبات نشده است.
- `POST /api/v1/computer-use/operations/{operation_id}/actions/{action_id}/reconcile` فقط برای Action نامعلوم و دارای dispatch marker کار می‌کند. این مسیر هیچ Actionی را dispatch نمی‌کند و صرفاً از verifier مستقل و Evidence تازه استفاده می‌کند.
- دامنه‌ی فعلی reconciliation عمداً به `LAUNCH_APPLICATION` و `FOCUS_APPLICATION` محدود است؛ Actionهایی که برای verification به AX locator یا متن/target receipt نیاز دارند، تا زمان durable شدن آن bindingها در زمان dispatch، در وضعیت unknown باقی می‌مانند.
- نتیجه‌ی verified موفق Action به‌تنهایی Operation را موفق نمی‌کند: Operation در وضعیت unknown باقی می‌ماند تا تمام success conditionهای canonical آن با verifier مستقل تأیید شوند. نتیجه‌ی verified ناموفق، Operation را failed می‌کند. Session تا تکمیل Operation-level و Session-level reconciliation در `RECONCILIATION_REQUIRED` می‌ماند.
- Reconciliation باید idempotent و CAS-bound به Operation/Action digest، request/conversation identity و evidence ID باشد؛ replay side effect در هیچ حالت مجاز نیست.
- Session بازیابی‌شده فقط در صورتی ادامه می‌یابد که Request، deadline، Provider fingerprint، policy و Operation state همچنان معتبر باشند.
- انتظار Approval می‌تواند فقط تا زمانی ادامه یابد که Request و Operation معتبر و منقضی‌نشده باشند.

- Desktop در لغو parent Request باید سه نتیجه را از هم تفکیک کند: لغو دقیق Request که Backend تأیید کرده است؛ شکست درخواست لغو همراه با status read معتبر که همان Request ID را terminal نشان می‌دهد؛ و وضعیت unresolved (از جمله status ناموجود، malformed، ناسازگار یا non-terminal). فقط دو حالت اول مجاز به توقف polling و آزادسازی prompt/context همان Request هستند. در حالت unresolved، Desktop باید context را حفظ کند و وضعیت لغو را تأییدنشده نمایش دهد. این cache محلی مرجع lifecycle نیست و هیچ terminal state یا Session transition را خودش ایجاد نمی‌کند.

## 13. Persistence و Event Ordering

پیاده‌سازی باید Session snapshot و event history را durable نگه دارد. تغییر وضعیت باید با revision/CAS یا معادل اتمیک محافظت شود.

حداقل eventها:

- SessionCreated
- IterationStarted
- ProviderInteractionStarted / Completed
- ToolCallAdmitted / Completed / Rejected
- OperationProposed / ApprovalDecided / Executing / Verified
- EvidenceAttached
- ReconciliationRequired / Reconciled
- SessionCancelled / Failed / Rejected / Completed / Expired

Eventها append-only هستند. Event تکراری با identity یکسان idempotent است؛ event دیررس یا دارای revision قدیمی نمی‌تواند state جدیدتر را overwrite کند.

**قواعد هم‌بستگی Provider interaction در Session جدید:**

- `ProviderInteractionStarted` باید `iteration_id` فعال و `provider_interaction_id` opaque را ثبت کند؛ در هر لحظه فقط یک Provider interaction فعال مجاز است.
- `ProviderInteractionCompleted` باید دقیقاً همان دو شناسه را تطبیق دهد و تا وقتی Tool Call فعال است پذیرفته نمی‌شود.
- `ToolCallAdmitted`، `ToolCallCompleted` و `ToolCallRejected` باید هر سه شناسه `iteration_id`، `provider_interaction_id` و `tool_call_id` را با slotهای فعال Session تطبیق دهند.
- `IterationCompleted` و `SessionCompleted` تا زمانی که Provider interaction یا Tool Call فعال باقی مانده باشد مجاز نیستند. Terminal cleanup مجاز است interaction را فقط در مسیر terminal شدن Session پاک کند.
- برای سازگاری، snapshotها و event ledgerهای legacy که فاقد `active_provider_interaction_id` هستند همچنان با payload قدیمی Tool Call قابل replay می‌مانند؛ Sessionهای جدید این مسیر legacy را نمی‌پذیرند.

این هم‌بستگی فقط state و event persistence را ایمن می‌کند؛ Tool registry، capability negotiation یا dispatch ایجاد نمی‌کند.

## 14. Trust و Security Invariants

- Provider output، UI content، page content و Workspace file content همگی untrusted هستند.
- Provider هرگز adapter، executable، path، endpoint، process ID یا native event payload را انتخاب نمی‌کند.
- Backend policy و catalogue مرجع capability است.
- Desktop فقط client احراز هویت‌شده و approval surface است؛ trust boundary اجرای Backend را جایگزین نمی‌کند.
- TCC grant مجوز MyAgent نیست و MyAgent approval نیز TCC grant نیست.
- Session consent، Operation approval و macOS permission سه مفهوم مستقل‌اند.
- secret، credential، OTP، recovery code و داده حساس نباید از UI extraction یا TYPE_TEXT به‌صورت خودکار عبور کنند.
- Workspace mutation فقط از Local Agent و ActionProtocol انجام می‌شود.
- عدم قطعیت در identity، target، deadline، consent، evidence یا dispatch باید fail closed باشد.

## 15. Error Model

حداقل خطاهای typed:

- `session_not_found`
- `session_terminal`
- `session_revision_conflict`
- `request_identity_mismatch`
- `provider_fingerprint_mismatch`
- `tool_not_supported`
- `tool_schema_invalid`
- `tool_budget_exceeded`
- `operation_approval_required`
- `operation_scope_mismatch`
- `operation_action_not_admitted`
- `target_stale_or_ambiguous`
- `consent_missing_or_changed`
- `capability_unavailable`
- `deadline_expired`
- `cancelled`
- `outcome_unknown_reconciliation_required`

خطای transient فقط وقتی retryable است که Backend با شواهد قطعی بداند هیچ side effect رخ نداده است.

## 15.1 CU-F Workspace mutation approval boundary

- هر Workspace mutation باید پیش از هر اثر جانبی، در قالب یک Operation immutable و محدود ثبت و با تأیید صریح جداگانه کاربر مجاز شود. درخواست Task، Tool Call، diff پیشنهادی یا تأیید Computer Use UI این مجوز را ایجاد نمی‌کند.
- `inspect_workspace` و `read_workspace_file` فقط read-only هستند و همچنان به Request/Session identity، Workspace binding، path containment، output bounds، cancellation و deadline fence نیاز دارند.
- `propose_workspace_changes` فقط پیشنهاد تولید می‌کند و هیچ فایل یا processی را تغییر نمی‌دهد.
- Operation باید به Request، Session، Conversation، Provider/Model، Workspace identity، ActionProtocol payload canonical، مسیرها/effects مجاز، policy fingerprint، deadline و digest محتوای دقیق bind شود.
- تنها همان Operation digest که کاربر صریحاً تأیید کرده می‌تواند از مسیر Local Agent → ActionProtocol → ActionValidator → ActionExecutor عبور کند. تغییر path، content، Action، effect یا Workspace نیازمند Operation و تأیید جدید است.
- `run_workspace_tests` اجرای process محسوب می‌شود، نه مشاهده؛ فقط از طریق ProcessManager و یک Operation جداگانه با تأیید صریح و محدودیت executable/arguments/cwd/timeout مجاز است.
- هر Claim اجرایی باید یک Worker Lease تصادفی و مستقل با مهلت ثابت حداکثر برابر deadline همان Operation (و حداکثر ۳۰۰ ثانیه) ایجاد کند. فقط دارنده همان Lease تا پیش از انقضا مجاز به ثبت نتیجه قطعی یا UNKNOWN است؛ شناسه Lease نباید در projectionهای عمومی Desktop/API یا فهرست Operation افشا شود.
- Startup Recovery فقط Claimهای دارای Lease منقضی‌شده را به `outcome_unknown` تبدیل می‌کند و هرگز Action را replay نمی‌کند. رکوردهای قدیمی `executing` که Lease قابل اثبات ندارند فوراً UNKNOWN می‌شوند. Lease منقضی‌شده، نتیجه دیررس Worker را نمی‌پذیرد.
- تا زمانی که ActionExecutor/ProcessManager همان deadline را به‌صورت سخت enforce نکنند، این Lease به‌تنهایی مجوز فعال‌سازی Workspace execution نیست؛ اجرای Mutation و Test همچنان fail-closed باقی می‌ماند.

**Implementation note (2026-12-02):** مسیر `execute_workspace_action` شناسه Request مالک را در context داخلی `ProcessManager` نصب می‌کند؛ بنابراین cancellation می‌تواند process groupهای ثبت‌شده در جریان ActionExecutor را متوقف کند و tombstone مانع spawn دیررس می‌شود. این اصلاح، توقف اجباری یک syscall هم‌زمان فایل‌سیستمی یا hard deadline برای چنین syscallای را اثبات نمی‌کند؛ تا تکمیل آن شواهد، شرط سخت‌گیرانه بالا و وضعیت عدم پذیرش runtime پابرجاست.
- Computer Use UI Operation و Workspace Action دو مرز مستقل‌اند و تأیید یکی جایگزین دیگری نیست. هیچ مسیر مستقیم Provider به filesystem، shell یا process مجاز نیست.

## 16. Implementation Batches

1. **CU-A — Session Domain:** مدل، state machine، durable store، identity و event ledger.
2. **CU-B — Provider Tool Interface:** Tool schema، adapter interface، capability negotiation و correlation.
3. **CU-C — Observation Integration:** AX و visual evidence در Tool result واحد با consentهای مستقل.
4. **CU-D — Operation Coordinator:** اتصال Session به Operation approval/admission/execution/verification موجود.
5. **CU-E — Feedback and Replanning:** اتصال نتیجه به همان Provider و iteration بعدی.
6. **CU-F — Workspace Agent Integration:** ابزارهای Workspace با boundary مستقل Local Agent.
7. **CU-G — Provider Capability Matrix:** Local/API/WebView و Vision/tool support واقعی.
8. **CU-H — End-to-End Acceptance:** Task چندمرحله‌ای واقعی، cancellation، recovery، privacy و E2E.

هیچ Batch نباید Action تولیدی جدیدی را صرفاً با اضافه‌کردن schema یا candidate descriptor فعال کند.

## 17. Acceptance Criteria

قرارداد زمانی از نظر runtime پذیرفته می‌شود که:

- Session پس از restart قابل بازیابی و هویت آن قابل اثبات باشد.
- Provider فقط Toolهای مجاز همان Session را ببیند.
- هر Tool Call دارای correlation و idempotency معتبر باشد.
- Operation approval مستقل و digest-bound باقی بماند.
- یک Task بتواند چند Operation و چند Workspace Action را به‌صورت ترتیبی اجرا کند.
- نتیجه هر Action با evidence مورد اعتماد و verifier مستقل تأیید شود.
- cancellation/deadline هیچ continuation دیررسی را مجاز نکند.
- unknown outcome بدون replay به reconciliation برود.
- Provider و Workspace هیچ مسیر دورزننده‌ای به OS یا filesystem نداشته باشند.
- Vision consent و destination واقعی در E2E اثبات شوند.
- Task مرجع با مشاهده، اجرا، دریافت feedback و replanning کامل شود.

تا پیش از اجرای CU-A تا CU-H و ثبت validation محلی، این سند فقط قرارداد معماری پذیرفته‌شده است و ادعای پیاده‌سازی Session کامل ایجاد نمی‌کند.

## 18. Source Map

- Task API: `backend/api/task.py`
- Task execution: `backend/agent/task_runner.py`
- Provider bridge: `backend/agent/execution/provider_bridge.py`
- Provider Tool adapter handshake: `backend/agent/computer_use/provider_tool_adapter.py`
- Provider Tool capability discovery adapters: `backend/agent/computer_use/provider_tool_discovery_adapters.py`
- Provider Tool production composition: `backend/core/agent_container.py`, `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`, `backend/agent/execution/provider_bridge.py`
- CU-C observation Tool Result projection: `backend/agent/computer_use/observation_tool_result.py`; AgentContainer composition: `backend/core/agent_container.py`; regression source: `backend/tests/test_computer_use_observation_tool_result.py`
- CU-D trusted Provider Tool consumer: `backend/agent/computer_use/trusted_tool_consumer.py`; Operation proposal coordinator: `backend/agent/computer_use/operation_coordinator.py`; AgentContainer factory: `backend/core/agent_container.py`; regression source: `backend/tests/test_computer_use_trusted_tool_consumer.py`
- CU-D Operation persistence/idempotency and Request lifecycle binding: `backend/agent/computer_use/approval_store.py`, `backend/agent/core/request_state.py`; proposal text staging: `backend/agent/computer_use/operation_text_staging.py`; Request binding regression source: `backend/tests/test_computer_use_request_operation_binding.py`
- Request lifecycle: `docs/protocols/REQUEST_LIFECYCLE.md`
- Request-bound Computer Use bootstrap/disclosure: `backend/api/computer_use_disclosures.py`
- Operation envelope: `backend/agent/computer_use/operation_models.py`
- Production Action catalogue: `backend/agent/computer_use/action_descriptor_catalogue.py`
- Operation approval/execution: `backend/api/computer_use_approvals.py`
- Desktop Operation runner: `desktop/lib/services/computer_use_operation_runner.dart`
- Desktop visual capture ledger: `desktop/lib/services/computer_use_visual_capture_ledger.dart`
- macOS capture/TCC procedure: `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`
- Architecture decision: `docs/03_ARCHITECTURE_DECISIONS.md` — ADR-080


## 19. انتقال جزئیات قراردادهای فنی قدیمی به مرجع واحد

این بخش، جزئیات فنی اسناد مستقل Phase 17 را در قرارداد جاری ادغام می‌کند. اسناد مستقل قدیمی پس از انتقال محتوا حذف شده‌اند و نباید دوباره به‌عنوان authority احیا شوند.

### 19.1 Application / Window Discovery

- Discovery فقط خواندنی است و به‌تنهایی مجوز launch، focus، input، process، filesystem یا Workspace mutation ایجاد نمی‌کند.
- فهرست برنامه‌ها، Windowها و metadata باید bounded و deterministic باشد؛ timeout محدود است و پلتفرم/adapter پشتیبانی‌نشده باید fail closed شود.
- Provider نباید adapter را انتخاب یا instantiate کند.
- Process ID، process-instance identity، executable path و raw platform error نباید در خروجی عمومی Provider قرار گیرند.
- کشف برنامه‌های در حال اجرا با مشاهده هدفمند یک Application/Window متفاوت است؛ هر دو باید scope و schema جداگانه داشته باشند.
- Diagnostic inventory که از مسیر Settings اجرا می‌شود، diagnostic-only است و Product Evidence یا مجوز Tool Call محسوب نمی‌شود.

### 19.2 Pointer / Keyboard

- قرارداد قدیمی مختصات صفحه و AppleScript یک execution authority مستقل ایجاد نمی‌کند و مجوز اجرای Durable Operation نیست.
- هر تعامل mutation باید در Action plan دقیق و پیش از Approval ثبت شود و target آن با observation تازه، application/window identity و selector معتبر bind شود.
- Native adapter باید fixed-purpose، bounded، cancellation-aware و فاقد shell یا arbitrary script باشد.
- legacy coordinate bounds یا key allowlist به‌تنهایی مجوز اجرای Action جدید ایجاد نمی‌کنند.
- Candidateهای semantic CLICK، Tab-only PRESS_KEY و TYPE_TEXT در Default durable Action catalogue فعال نیستند؛ Visual CLICK نیز candidate-only است.
- Double-click، Hotkey، Scroll و Drag تا زمانی که target binding، policy، adapter، cancellation و independent verifier کامل و پذیرفته نشده‌اند، unsupported باقی می‌مانند.

### 19.3 Screen Observation و Visual Evidence

- legacy `READ_SCREEN` با PNG payload، قرارداد فعال نیست و در ComputerUsePolicy رد می‌شود.
- ScreenObservation قدیمی که تصویر را به Action result می‌چسباند، با Visual Evidence Store و one-shot ScreenCaptureKit lifecycle جایگزین شده است.
- AX observation، Visual Capture و Image Processing/Disclosure مستقل‌اند؛ هیچ fallback خاموشی میان آن‌ها وجود ندارد.
- Visual capture فقط برای Application/Window مجاز، با consent مربوط به همان Operation، TCC Runner و deadline معتبر انجام می‌شود.
- تصویر نباید در log، telemetry، transcript یا disk غیرمجاز قرار گیرد؛ مسیرهای مجاز باید opaque evidence reference و metadata حداقلی برگردانند.

### 19.4 Platform Adapter

- Adapter باید platform identifier و capability reporting deterministic داشته باشد.
- `supports()` فقط زمانی true است که همان adapter اجرای کامل capability را از مسیر trusted پشتیبانی کند.
- capability enum، descriptor candidate یا وجود متد به‌تنهایی نشانه پشتیبانی نیست.
- platform mismatch و capability unsupported باید fail closed شوند؛ silent fallback به adapter یا platform دیگر ممنوع است.
- timeout، cancellation و bounded result در adapter حفظ می‌شوند.
- وضعیت فعلی Repository عمدتاً macOS است؛ Windows Computer Use adapter در سورس بررسی‌شده وجود ندارد.

### Session completion endpoint — trusted authority boundary (2026-11-14)

- POST /api/v1/computer-use/sessions/{request_id}/complete is not an authority to declare Task completion. The Desktop/client supplies Request and Conversation correlation only; that assertion is not trusted completion Evidence.
- The endpoint remains a reject-only correlation surface: it MUST return `trusted_completion_evidence_required` for client-asserted completion and MUST NOT terminalize Request/Session state, cancel pending Approval/Operation records, or clear request-scoped observation/visual Evidence. It is not the Backend finalization entry point.
- Provider/model text, a Desktop completion marker, a client-supplied Evidence reference, and an authenticated client request are each insufficient by themselves to complete a Task.
- Successful completion is now source-wired through the pre-terminal RequestStateManager callback: local evidence capture, independent Task verification, immutable attestation persistence and the SessionStore CAS transition occur while the parent Request remains active. The parent Request is changed to completed only if this finalizer returns verified completion; otherwise it fails closed. Local Mac validation is pending.
- Cancellation, user rejection and execution failure remain distinct lifecycle outcomes. They MUST NOT be represented as successful Task completion. The Request state table now permits explicit parent Task rejection from `running` and `awaiting_computer_use`, after which the existing terminal callback reconciles `SessionRejected`; local validation of this transition correction is pending. Desktop-specific terminal integration and live macOS/TCC acceptance remain open.
- Focused developer-reported validation of the current rejection path: pytest -q backend/tests/test_computer_use_operation_api.py — 23 passed, 6 subtests passed on checkout 50ee7ea1ab15c7edb1ce053da0a627e3274efd1c. This is regression evidence for the rejection boundary only, not acceptance of the completion workflow.
- Desktop treats `trusted_completion_evidence_required` as a non-terminal result. Its completion helper returns false, and Desktop retains the Request prompt/context unless the Backend explicitly returns `success=true, status=completed`. A model/client claim therefore cannot trigger local prompt cleanup or be displayed as verified Task completion.

### Desktop completion trigger and Backend authority

POST /api/v1/computer-use/sessions/{request_id}/complete is available only through the authenticated local Desktop boundary. It is a trigger for Backend-owned evaluation, not a client completion assertion. Backend validates that the parent Request is awaiting_computer_use and that the durable Session is bound to the same Request and Conversation. It performs fresh postcondition Evidence capture and verification off the Request cancellation lock, then persists the immutable attestation. Only after successful preparation does RequestStateManager serialize the Session completion CAS and parent Request terminal transition. Missing/unverifiable criteria, failed capture or verification, identity/revision drift, and cancellation return a non-success status; in particular, an unverified attempt leaves the Request open. The endpoint accepts no Evidence reference or completion proof from Desktop or Provider. A model completion signal can request evaluation but can never satisfy it.


### Desktop completion assertion trigger enforcement (2026-11-15)

- NativeInferenceService.completeComputerUseSession now requires an explicit ComputerUseSessionCompletionTrigger and refuses non-modelCompletionSignal triggers before creating or sending an HTTP request. The Desktop call site passes the explicit trigger; this duplicates the UI guard at the Service boundary so future callers cannot bypass it accidentally.
- This remains a non-authoritative client assertion. Backend-owned postcondition Evidence, independent verification and durable attestation remain the only path to SessionCompleted.
- Regression coverage asserts that Operation decision/outcome, Action failure and parent Request terminal triggers send zero HTTP requests.
- Validation pending: flutter test test/native_inference_service_test.dart and dart format --set-exit-if-changed lib/main.dart lib/services/native_inference_service.dart test/native_inference_service_test.dart from desktop/. No local PASS is claimed.


## 2026-11-15 — Desktop completion-trigger guard validation checkpoint

The focused Desktop regression suite was developer-reported as **50 passed** before the subsequent formatter changed the three target files. A clean formatter rerun and post-format Flutter test rerun remain pending. This does not change the overall acceptance status: CU-A remains PARTIAL; CU-B remains BLOCKED.

## 2026-11-15 — Desktop completion-trigger guard post-format validation

The developer confirmed a clean Dart formatter check (**3 files, 0 changed**) and reran the focused Flutter test after formatting (**50 passed**). This closes validation for the Desktop completion-trigger guard slice only; the overall CU-A acceptance status remains PARTIAL and CU-B remains BLOCKED.

## 2026-11-15 — Provider-interaction recovery deferral

When recovery encounters an active/waiting-approval Session with a durable active Operation proposal but an unfinished `active_provider_interaction_id`, it MUST NOT synthesize `IterationCompleted` or Provider-interaction completion. The Session is left unchanged and counted in `deferred_provider_interactions` so the startup recovery pass does not attempt an invalid state transition. This deferral is not a claim that the Provider interaction completed or that the Operation may be replayed.

- Regression coverage: `test_recovery_defers_operation_proposal_with_active_provider_interaction`.
- Commits: `4f20e89489414ba44bb5d2dc4c8299a6e295e53f`, `83fd3ee5175b03232851a97fe1f7605d98b86c59`.
- Developer-reported validation: three focused Backend suites, **37 passed**; targeted `compileall` completed without reported error. Overall CU-A remains PARTIAL; CU-B remains BLOCKED.


### Active Request reconciliation after transient Operation-scope release (2026-11-15)

- An `awaiting_computer_use` Request may have `computer_use_operation_id=None` after the transient Request-side Operation scope has been durably released, while its durable Session still retains the exact `active_operation_id` in `reconciliation_required`.
- The cancellation-serialized Request reconciliation guard may invoke the reconciliation callback when the Request binding is either absent or equal to the requested Operation ID. A different non-empty binding and an in-flight Action admission MUST be rejected.
- Absence of the Request-side binding is not Operation authorization. Before writing a Session event, the callback MUST validate immutable Request/Session identity and require the Session's `active_operation_id` to equal the exact terminal Operation ID. This validation runs under the Request admission/cancellation lock, preventing a concurrent Action admission from racing the reconciliation.
- Terminal Request reconciliation retains its existing separate rules and must not emit resumable Provider feedback.


## Implementation sequencing and final E2E acceptance gate (ADR-080)

- All end-to-end (E2E) tests for ADR-080 MUST be deferred until implementation of the complete ADR-080 contract (CU-A through CU-H and all required dependencies/acceptance prerequisites) is finished. E2E tests MUST NOT be introduced or run incrementally as intermediate implementation gates.
- During implementation, use focused unit tests, component/service regression tests, static analysis, type-checking, compilation and contract-level checks as appropriate to the changed slice. These checks do not constitute E2E acceptance.
- Platform-specific prerequisites or diagnostics (including macOS TCC permission/process-attribution checks) may be investigated during implementation only as bounded technical checks; do not run the end-to-end Task workflow or label such checks E2E acceptance before the final gate.
- At the final gate, execute the complete planned E2E matrix across the required Task lifecycle, multi-step observe/act/verify, completion evidence and attestation, cancellation, rejection, failure, recovery, privacy/disclosure and platform/TCC scenarios. Record exact environment, commands, results and failures in `docs/history/VALIDATION_LOG.md`.
- Until the final E2E matrix passes, do not claim overall ADR-080 acceptance. CU-A/CU-B status remains governed by the implementation state and its non-E2E regression evidence; CU-B must not be unblocked prematurely.

### CU-A evidence batch rollback journal retention (2026-11-15)

If an in-process batch publication fails, the store attempts to remove every record already published by that call. The durable transaction marker is removed only when this rollback completes; if any published-record cleanup fails, the marker is retained so the next Store initialization can retry recovery. A concurrent read also waits on the same process/file lock as batch publication and startup recovery, preventing observation of intermediate batch state. Developer-reported focused validation: 46 tests and 14 subtests passed; targeted compileall completed without reported errors. This remains recoverable batch publication, not crash-atomic multi-file visibility.


### CU-A AX process-identity binding hardening (2026-11-15; FOCUSED LOCAL VALIDATION PASS — DEVELOPER-REPORTED)

The Task postcondition helper now validates the PID reported by the AX application element with `AXUIElementGetPid` against the unique `NSRunningApplication.processIdentifier` selected by the exact bundle identifier. When the target is frontmost and the helper reads its AX focused window, it independently validates that focused AX element's PID against the same process before accepting the observation. A failed AX PID query or mismatch returns `unavailable`; it never falls back to a name-only or System Events observation. This supplements, but does not replace, the existing launch-date process-instance revalidation. The change does not establish TCC responsible-process attribution; that remains a live Debug-build macOS acceptance requirement. Focused local pytest and Swift type-check are pending.

### CU-A AX process-identity binding — focused local validation (2026-11-15)

The developer reported the following focused local checks from `backend/`:

- `pytest -q tests/test_macos_accessibility_observer.py tests/test_macos_task_postcondition_capture.py` — **24 passed, 1 skipped in 0.07s**.
- `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` — completed without reported errors.
- `python -m compileall -q agent/computer_use/macos_accessibility_observer.py agent/computer_use/macos_adapter.py` — completed without reported errors.

This confirms focused regression coverage, Swift type-check and Python compilation for the native AX process-identity binding slice only. It does not establish live TCC responsible-process attribution, packaged Debug-build behavior, or complete ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. All ADR-080 E2E remains deferred until implementation of the complete CU-A through CU-H contract and required dependencies.


## 2026-11-15 — CU-A durable Session file read hardening (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Developer-reported focused Session Store and lifecycle regression validation: **44 passed in 0.41s**. The subsequent special-file and append-bound suite reported **48 passed in 0.52s**.
- Evidence provenance: terminal output supplied by the developer; the assistant did not execute these local commands. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


### Durable Session storage file-type and append bounds (implementation update; validation pending)

Session storage must open lock, snapshot, and event-ledger files without following symlinks, reject non-regular filesystem objects before blocking I/O, and enforce the aggregate event-ledger byte bound before append. The implementation uses no-follow/nonblocking opens plus descriptor-level regular-file checks; event appends verify the current file size plus the new record remains within the configured ledger bound. FIFO and oversized-ledger regression tests are present. Local validation is pending; this is not yet a validation PASS.


### Durable Session storage special-file boundary — focused validation (2026-11-15)

The Session Store opens lock, snapshot and event-ledger files with no-follow/nonblocking semantics and verifies regular-file type from the opened descriptor before performing blocking operations. Event append preflights the aggregate ledger byte limit. Developer-reported focused Backend validation across Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **48 passed in 0.52s**. This validates the focused special-file and append-bound regression slice only; it does not establish full CU-A acceptance, CU-B readiness or ADR-080 E2E acceptance.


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

## 2026-11-30 — ADR-080 CU-B Provider Tool transport declaration immutability

ProviderToolTransportRequest now snapshots Provider-facing declarations as bounded canonical JSON bytes at construction. Its public declaration accessor and wire projection return fresh objects, so mutations to the caller's input, a retrieved declaration, or a previous wire payload cannot alter the transport request. Construction rejects non-JSON values, non-string object keys, non-finite numbers, excessive nesting, more than 64 declarations, and payloads above 256 KiB. Added focused regression source in backend/tests/test_provider_tool_transport_request.py.

This is transport-payload integrity hardening only. It does not compose capability discovery, enable Provider transport, dispatch Tools, create Operations, authorize Actions, or access Workspace. Tests and static validation were NOT RUN by explicit request; no PASS is claimed.

### CU-B-09 — Trusted Provider capability profile resolution (2026-11-30)

`ProviderToolCapabilityProfileResolver` now derives the trusted upper bound from the exact enabled API/Local DynamicHTTPProvider definition, the Session's immutable Provider/Model fingerprint, the closed request/response adapter-pair allowlist, and the Backend-owned Tool Schema Registry. Provider configuration may select only a reviewed adapter ID; it cannot add Tool names or schema versions. The default empty Tool Registry therefore still produces an empty profile.

This resolver does not perform remote capability discovery or enable transport. The capability-discovery adapter, Session-bound handshake composition, RequestWorker/ProviderBridge integration, trusted dispatch, Operation/Action authorization and feedback/replanning remain open. Regression source is committed; validation was NOT RUN by request.


### CU-B-10 — Session-bound capability negotiation composition (2026-11-30)

Added ProviderToolDiscoveryAdapterRegistry and ProviderToolCapabilityNegotiationService. The service composes trusted destination-bound profile resolution, the reviewed request/response transport catalogue, an explicitly injected discovery adapter, the Backend Tool Schema Registry and the durable Session Store. It re-reads the durable Session after asynchronous discovery and accepts the in-memory capability lease only if Session ID, revision, Provider ID, Model ID, fingerprint, status, cancellation state and deadline remain valid. Missing discovery adapters fail closed.

The lease is descriptive and in-memory. No concrete remote OpenAI/Ollama discovery implementation, production AgentContainer/RequestWorker/ProviderBridge wiring, negotiated Provider request, Tool dispatch, Operation creation, Action authorization or Workspace access is added. Regression source is committed. Validation: NOT RUN by explicit request; no PASS is claimed.

Source commits: 121b1bf0dba30fba9981e85c85b34935a91f61fc, 333a4b87981250cb9b5150c77f55607332d0c2ae, d8d4243fcad1c4b4d19cff232c608b4e4beb21bc, caf1c19a5c766eba9dd08bd1b3b3b1ab28f4bf0d. Regression source commit: 46af5150540fc9431a63cd043de1074d11ae8f6d.


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion

Capability discovery now checks the exact owning Request through RequestStateManager before the asynchronous handshake and again after it completes. Both checks use the immutable Request/Conversation/Provider/Model/fingerprint binding and the serialized Request cancellation/deadline fence. After discovery, Backend re-reads the durable Session and validates the exact Session-bound lease while the Request fence is held. Provider/network I/O is never performed while holding that lock.

This is a source-level hardening of lease publication only. It does not add concrete remote discovery adapters or production RequestWorker/ProviderBridge context wiring, and does not dispatch Tools, create Operations, authorize Actions or access Workspace. Regression source covers cancellation during discovery. Validation: NOT RUN by explicit request; no PASS is claimed.

Source: `backend/agent/computer_use/provider_tool_capability_negotiation.py`; regression source: `backend/tests/test_provider_tool_capability_negotiation.py`.

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility

The trusted capability-profile resolver now requires the exact enabled API/Local Provider definition bound to the Session to declare either `chat` or `text-generation` before it can receive a Computer Use Tool profile. This aligns CU-B eligibility with the existing Add Model **Text & conversation** specialty and prevents a Coding-only, Research-only, Vision-only or otherwise non-chat Provider from entering the text Tool transport path merely because its protocol adapter is configured.

Specialty metadata is an eligibility signal only. It does **not** establish Tool Calling support, select a Tool adapter, expand the Backend Tool Schema Registry or grant execution authority. The adapter remains an explicit trusted Provider configuration value from the closed OpenAI Chat Completions / Ollama Chat pair catalogue. Provider wire declarations remain untrusted and are intersected with the Backend-owned schema ceiling. Tool admission remains separate from dispatch, Operation/Action authorization and Workspace access.

Regression source adds negative cases for empty, Coding-only and Research-only capability declarations. Validation was NOT RUN by explicit request; no PASS is claimed.

The selected Chat specialty is the text capability gate only; Tool Calling compatibility remains independently bound to the explicit reviewed transport adapter.


### CU-E clarification — metadata-only diagnostics for ambiguous Worker submission (2026-12-01)

When `RequestWorker.submit()` raises after TaskRunner has durably prepared the feedback claim, TaskRunner MUST preserve that claim and re-raise the original exception because local queue acceptance may be ambiguous. The diagnostic MUST contain only the Request ID, Operation ID and exception type. It MUST NOT log the exception message or traceback, because transport/provider exception text may contain sensitive request or response data. This does not change the at-most-once policy and MUST NOT trigger automatic replay. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.


### CU-E clarification — terminal Session cleanup diagnostics are metadata-only (2026-12-01)

When the Request terminal callback fails while reconciling/cleaning its Computer Use Session resources, RequestStateManager MUST keep the already-durable terminal Request state, add the Request ID to the pending cleanup retry set, and log only Request ID, terminal Request status and exception type. Exception messages and tracebacks MUST NOT be emitted. The existing cleanup retry sweep remains responsible for retrying the callback outside the Request admission lock. This does not provide a cross-store transaction or claim that cleanup completed. Regression source: `backend/tests/test_request_state_response_contract.py`. Validation NOT RUN by explicit request.


### CU-E clarification — atomic feedback terminalization releases Operation scope in one Request write (2026-12-01)

After validating the complete durable feedback event, TaskRunner MUST revalidate the exact Session ID/revision/status, cancellation state, active-operation fields, Request/Session binding and current deadlines while holding the Request admission/cancellation lock. For deadline elapsed, terminal Session expiry, or exhausted iteration budget, RequestStateManager MUST persist the failed Request response and clear `computer_use_operation_id` / `computer_use_operation_action_id` in the same Request-store save. Separate calls to `release_operation_scope()` and `set_response()` are forbidden for these CU-E terminal outcomes because Cancellation or another lifecycle transition could interleave between them. The synchronous Session guard performs only a bounded read-only Session lookup; terminal cleanup remains outside the lock. This is not a cross-store transaction. Regression source: `backend/tests/test_request_state_response_contract.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit request.


### CU-E clarification — verify Request terminalization after Task Session admission failure (2026-12-01)

If Task-level durable Session creation raises an ordinary Exception, TaskRunner MUST attempt to transition the exact parent Request to failed and MUST inspect the result. A true result may be reported as failed with request_terminalized=true. A false result MUST return computer_use_session_admission_terminalization_rejected; an ordinary transition exception MUST return computer_use_session_admission_state_unavailable. Both uncertain outcomes MUST set request_terminalized=false and MUST NOT continue to RequestWorker admission. A subsequent Request lookup failure MUST be normalized and MUST NOT replace the bounded failure response.

Diagnostics MUST contain only Request ID and exception type; exception messages and tracebacks MUST NOT be logged. This is fail-closed reporting, not a cross-store transaction: a SessionCreated event may already be durable even when the SessionStore.create call later raises. No exactly-once or automatic orphan-Session cleanup guarantee is implied.

Regression source: backend/tests/test_task_runner_computer_use_session_admission.py. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — recover interrupted Task-level Session admission (2026-12-01)

The startup Request recovery pass MUST also classify `created` Requests whose persisted identity proves Task-level Computer Use admission: `computer_use_enabled=true`, non-empty `conversation_id`, `computer_use_provider_id`, and `computer_use_model_id`, plus a lowercase 64-character `computer_use_provider_fingerprint`. The candidate MUST be re-read under the Request admission/cancellation lock and the same predicate revalidated before persistence. Such a Request MUST transition to `failed` with reason `computer_use_session_admission_interrupted`; the existing terminal callback MUST reconcile its matching durable Session. This closes the process-interruption window between Request creation and Worker admission, including a SessionCreated event whose subsequent snapshot/Request transition did not complete.

Ordinary `created` Requests and local-chat Computer Use registrations without the complete Task-level binding MUST NOT be failed by this rule. Session reconciliation MUST continue to preserve the unknown-side-effect fence for Sessions with an active Operation. This is not a cross-store transaction and does not imply automatic deletion of durable Session events.

Regression source: `backend/tests/test_request_state_persistence.py` covers pre-replace save failure, post-replace confirmation and uncertain completion persistence. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — isolate unreadable startup Request recovery candidates (2026-12-01)

The general startup interruption-recovery pass MUST enumerate and deep-copy Request records independently under the Request admission lock. A malformed/non-dictionary state, invalid store key, Request-ID/key mismatch, or ordinary candidate-copy exception MUST be logged with metadata-only diagnostics and skipped without mutation; it MUST NOT abort recovery of other candidates. Before a candidate is failed, the live Request MUST be re-read under the same lock and its exact Request ID and observed status MUST match the snapshot. Process-control BaseExceptions MUST propagate.

This requirement applies to the general `recover_interrupted_requests` pass in addition to the isolated feedback-specific `snapshot_requests` path. Regression source: `backend/tests/test_request_state_persistence.py`. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — isolate startup Recovery persistence failures (2026-12-01)

An ordinary exception while persisting one startup-recovery transition MUST NOT abort recovery of other Request candidates. Backend MUST NOT update the in-memory Request or invoke terminal cleanup unless the transition is confirmed. Since RequestStore may raise after replacing the JSON file, Backend MUST attempt a read-back and require exact Request ID, target lifecycle status, update timestamp and recovery reason before treating the write as committed. If read-back fails or does not confirm the transition, leave the in-memory candidate unchanged and continue with independent candidates. If a durable Task-completion transition has an unconfirmed persistence outcome, do not fall through and terminalize that same Request as interrupted.

Diagnostics MUST contain only Request ID and exception type. Regression source: `backend/tests/test_request_state_persistence.py`. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL. This does not create a cross-store transaction or exactly-once guarantee.

### CU-E clarification — isolate startup feedback candidate extraction failures (2026-12-01)

The startup feedback-recovery scanner MUST perform all per-candidate Request snapshot field reads used for identity and Computer Use eligibility inside the same ordinary-`Exception` boundary as that candidate's Session lookup, event-ledger inspection and feedback resume. If a candidate's `request_id` or `computer_use_enabled` read raises, the scanner MUST reject only that candidate, emit metadata-only diagnostics (bounded Request ID if already validated, otherwise `unavailable`, plus exception type), and continue with independent candidates. Process-control `BaseException` subclasses MUST propagate. A failed candidate MUST NOT trigger Session reads, claim mutation, Worker registration or Provider continuation. Existing central durable Request/Session/event-ledger/digest/lifecycle validation remains mandatory. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

### CU-E clarification — unreadable Request feedback-proof fields fail closed (2026-12-01)

After `RequestStateManager.get(request_id)` returns, `TaskRunner.resume_computer_use_feedback` MUST read and validate the copied Request ID, lifecycle status and `computer_use_enabled` fields inside an ordinary-`Exception` boundary. If any accessor raises, return `request_state_unavailable`, log only the requested Request ID and exception type, and perform no Session lookup, event-ledger read, Operation-scope release, Request claim/terminalization, Worker registration or Provider continuation. A non-dictionary or readable but non-resumable Request retains `request_not_resumable`. Process-control `BaseException` subclasses MUST propagate. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

### CU-E clarification — unreadable Request/Session binding and lifecycle proof fields (2026-12-01)

After loading the durable Session snapshot, TaskRunner MUST evaluate Request/Session immutable binding, Request and Session deadlines, Session lifecycle/idle fields and the remaining Request-to-Session provider/model/conversation bindings inside one ordinary-`Exception` boundary. Type/value validation failures retain `request_session_binding_or_deadline_invalid`; readable mismatches retain `feedback_binding_or_lifecycle_mismatch`. Any other ordinary accessor/read exception MUST return `feedback_binding_or_lifecycle_unavailable`, log only Request ID and exception type, and stop before event-ledger inspection, Operation-scope release, Request mutation, Worker registration or Provider continuation. Process-control `BaseException` subclasses MUST propagate. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

### CU-E clarification — unreadable durable feedback event entries (2026-12-01)

The central feedback-resume path MUST isolate ordinary exceptions raised while reading event and payload fields during durable feedback-event selection. An unreadable entry or payload MUST return `feedback_event_ledger_unavailable`, log only Request ID and exception type, and stop before feedback validation, Operation-scope release, Request mutation/terminalization, Worker registration or Provider continuation. Checking that the ledger is a list of dictionaries is not sufficient when a dictionary-shaped entry can still fail on field access. Process-control `BaseException` subclasses MUST propagate. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — validate Request-store identity during startup snapshots (2026-12-01)

Before returning any candidate from `RequestStateManager.snapshot_requests`, the manager MUST validate the Request-store key as a non-empty printable string of at most 256 characters and require the embedded `request_id` to exactly equal that key. An ordinary Exception while reading the embedded identity MUST isolate and skip only that candidate with metadata-only diagnostics containing the bounded store key and exception type. Invalid keys and readable identity mismatches MUST be skipped and logged without copying or returning the candidate. Independent valid candidates MUST continue to be copied under the admission/cancellation lock. Process-control BaseExceptions MUST propagate.

This is an enumeration-integrity fence only. Snapshot output remains non-authoritative: every feedback candidate MUST still pass the central Request/Session/event-ledger/digest/lifecycle and Worker admission checks before dispatch. It does not authorize replay or Provider execution.

Regression source: `backend/tests/test_request_state_response_contract.py`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — constrain snapshot identity values to built-in strings (2026-12-01)

The Request-store key and embedded `request_id` used by `RequestStateManager.snapshot_requests` MUST be exact built-in `str` values, not merely string subclasses or arbitrary objects. The embedded identity MUST be type-checked before equality so custom comparison methods cannot execute at the startup recovery boundary. A non-string or mismatched embedded identity MUST be skipped as an identity mismatch; it MUST NOT abort enumeration or prevent independent valid candidates from being copied. The existing per-candidate ordinary-Exception isolation for identity field access remains, and process-control `BaseException` subclasses MUST propagate.

This check establishes representation safety before equality; it does not replace the central Request/Session/event-ledger/digest/lifecycle proof or Worker admission fences. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact identity at refused feedback-claim cleanup (2026-12-01)

`RequestStateManager.clear_computer_use_feedback_preparation` MUST accept only exact built-in `str` values for the Request ID, Operation ID and feedback digest. Before equality, it MUST require the stored Request ID, Request status, feedback Operation ID, feedback digest and feedback-claim state to be exact built-in strings. The stored Request record MUST be a built-in dictionary. A malformed identity or claim MUST return `False` without invoking custom equality, changing in-memory state or writing the Request Store. A valid cleanup MUST continue to match the complete Request ID + Operation ID + feedback digest + queued-state tuple. This cleanup is permitted only after a known pre-registration Worker refusal; it does not authorize replay after ambiguous submission.

Regression source: `backend/tests/test_request_state_persistence.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact identity at refused feedback-claim cleanup (2026-12-01)

`RequestStateManager.clear_computer_use_feedback_preparation` MUST accept only exact built-in `str` values for the Request ID, Operation ID and feedback digest. Before equality, it MUST require the stored Request ID, Request status, feedback Operation ID, feedback digest and feedback-claim state to be exact built-in strings. The stored Request record MUST be a built-in dictionary. A malformed identity or claim MUST return `False` without invoking custom equality, changing in-memory state or writing the Request Store. A valid cleanup MUST continue to match the complete Request ID + Operation ID + feedback digest + queued-state tuple. This cleanup is permitted only after a known pre-registration Worker refusal; it does not authorize replay after ambiguous submission.

Regression source: `backend/tests/test_request_state_persistence.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact identity at standalone feedback-claim preparation (2026-12-01)

The compatibility helper `RequestStateManager.prepare_computer_use_feedback` MUST accept only exact built-in `str` Request ID, Operation ID and feedback digest values. Its stored Request record MUST be a built-in dictionary; stored Request ID and status MUST be exact built-in strings before equality; the optional Operation-scope ID and existing feedback Operation ID MUST be either `None` or exact built-in strings before comparison. Malformed values MUST return `False` without custom equality, in-memory mutation or Request-store writes. This helper MUST NOT be composed with a separate Operation-scope release to implement the canonical CU-E transition; production feedback admission MUST continue to use `release_operation_scope_and_prepare_computer_use_feedback` as the single durable Request write.

Regression source: `backend/tests/test_request_state_persistence.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact built-in lifecycle state at atomic feedback claim and Worker admission (2026-12-01)

`RequestStateManager.release_operation_scope_and_prepare_computer_use_feedback` MUST accept only a built-in Request dictionary. Before comparing lifecycle state, it MUST require the stored Request ID and status to be exact built-in strings; the status MUST equal `awaiting_computer_use`. `computer_use_enabled` MUST be exactly `True` and `computer_use_execution_admitted` MUST be either absent/`None` or exactly `False`; `True` and all other values MUST fail closed. The optional active Operation ID and prior feedback Operation ID MUST be `None` or exact built-in strings before comparison. Malformed state MUST fail closed without Request-store mutation.

`RequestStateManager.run_computer_use_feedback_dispatch_admission` MUST independently revalidate a built-in Request dictionary, exact built-in Request ID/status/feedback Operation ID/feedback digest/feedback state, `status=queued`, `computer_use_enabled is True`, and `computer_use_execution_admitted` absent/`None` or exactly `False` before invoking the synchronous admission callback. A malformed lifecycle/claim value MUST reject admission without callback execution or Task registration. The Request admission/cancellation lock remains held through the callback; the durable claim is not cleared or replayed on rejection.

Regression source: `backend/tests/test_request_state_response_contract.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact built-in identities and claim metadata during restart recovery (2026-12-01)

`RequestStateManager.recover_interrupted_requests` MUST enumerate only exact built-in string Request-store keys and built-in Request dictionaries. Before deep-copying a candidate, it MUST require the embedded Request ID to be an exact built-in string matching the store key and the lifecycle status to be an exact built-in string. The copied snapshot MUST retain those exact representations. Before live compare-and-persist, the current Request MUST again be a built-in dictionary with an exact built-in Request ID and status matching the candidate snapshot; custom mappings, string subclasses and mismatches MUST be skipped without invoking custom comparison behavior or mutating the candidate.

The specialized `computer_use_feedback_dispatch_interrupted` classification MUST require exact built-in strings for feedback claim state, Operation ID and digest before comparing or validating their values. A well-formed queued/running Request with malformed or incomplete feedback claim metadata MUST continue through generic interrupted-Request recovery; it MUST NOT receive the specialized feedback-dispatch classification. A valid durable feedback claim MUST be preserved as evidence and MUST NOT be replayed after restart.

Regression source: `backend/tests/test_request_state_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.



### CU-E clarification — built-in Request/Session snapshots at feedback-resume boundaries (2026-12-01)

The central `TaskRunner.resume_computer_use_feedback` path MUST accept only exact built-in dictionaries for the parent Request snapshot and initial owning Session snapshot. The final pre-queued Worker Session re-read MUST independently enforce the same exact built-in dictionary requirement before reading Session fields. A custom `dict` subclass or other mapping MUST fail closed before Event Ledger inspection (for Request/initial Session) or before Worker admission (for the final Session guard). The durable Session resource-budget object MUST also be an exact built-in dictionary before comparison. No Request Operation scope release, feedback claim, Request terminalization, Worker task registration or Provider continuation is permitted from a rejected snapshot. Diagnostics remain metadata-only; no custom mapping accessor may be invoked to establish proof. Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact built-in canonical JSON tree for digest-bound feedback (2026-12-01)

Before validating or hashing persisted Operation feedback or approval-rejection feedback, the complete feedback value MUST be a canonical JSON tree composed only of exact built-in dict, list, str, int, float, bool and None values. Object keys MUST be exact built-in strings. Custom container/scalar subclasses, arbitrary objects, non-string keys, cycles and structures deeper than 32 levels or larger than 4096 visited values MUST be rejected before field inspection or digest comparison. Canonical serialization MUST continue to reject non-finite numbers. Both feedback validators MUST require an exact built-in top-level dictionary; nested Action outcomes and all other digest-bound values are covered by the same tree check. Rejection MUST occur before any Request claim, terminalization, Worker admission or Provider continuation.

This hardens the canonicalization boundary only. It does not change the feedback schema, SHA-256 construction, Session/Operation binding, atomic Request claim, final Worker admission or at-most-once/uncertain-submission semantics.

Regression sources: backend/tests/test_operation_feedback.py and backend/tests/test_computer_use_operation_feedback.py. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact built-in approval-rejection retry ledger proof (2026-12-01)

The released-Operation-scope approval-rejection retry helper MUST require exact built-in dictionaries for the Request snapshot, Session snapshot, every event entry and every event payload, plus an exact built-in list for the complete event ledger. The immutable Request/Session binding fields and Session ID MUST be exact built-in strings before the shared binding comparator runs; both the Request snapshot and returned Session MUST independently carry the exact caller Request ID. Every ledger entry MUST be structurally validated before a matching event is accepted; a valid early rejection event MUST NOT mask a malformed later entry. Every ApprovalDecided candidate MUST carry exact built-in string Operation ID and decision fields; a matching rejected candidate MUST carry an exact built-in feedback dictionary. Malformed proof returns false without invoking custom equality. TaskRunner remains the independent feedback digest validator and atomic claim owner.

Regression source: `backend/tests/test_computer_use_operation_api.py`. Source commit: `b07730887ccb1fba507fd673cf0f64b6b2dd380f`; regression commit: `e6b8fd8447b8d3370a5ee868bb83a0a13a19829c`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — validate every feedback candidate before selecting the latest event (2026-12-01)

Both live feedback resume and startup recovery MUST validate candidate-specific proof fields across the entire durable Session ledger before selecting any event. This includes exact built-in Operation IDs for every OperationVerified, Reconciled and ApprovalDecided candidate; exact built-in Operation status for Verified/Reconciled; exact built-in decision for ApprovalDecided; exact built-in digest and feedback dictionary for rejected ApprovalDecided; and an outcome value of None or exact built-in string for every feedback projection. A malformed older candidate MUST NOT be hidden by a valid newer event, including when the malformed candidate belongs to a different Operation. Live resume preserves the established `resolved_feedback_invalid` classification for a malformed outcome on the requested Operation; other malformed candidate/ledger proofs fail closed as `feedback_event_ledger_unavailable`. Startup rejects only the malformed Request candidate and continues independent Requests. Both paths use the same complete-ledger selector.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Source commits: `e1c2ef62c824b9e78f682185c8e77ed9b3185261`, `bc69edc1dcf0f5834185fc3fc273279728921157`; regression commit: `a7b14ac4e5d298f1b32360406a9884b025ce1140`. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — bounded built-in source snapshots at feedback construction and terminal reconciliation (2026-12-01)

Operation feedback construction MUST accept only exact built-in Session and Operation dictionaries whose complete values are bounded canonical JSON trees (maximum depth 32 and 4096 visited values). This applies to both verified terminal feedback and explicit ApprovalDecided(rejected) feedback, including nested Action ledgers and terminal-verification records. Feedback replay validators MUST independently require an exact built-in Session snapshot and exact built-in Operation identity/status/digest arguments before comparing them with the digest-bound projection.

Cross-store terminal Operation reconciliation MUST apply the same bounded built-in JSON snapshot gate to its Request, Operation and freshly loaded Session before reading identity, status, Action or verification fields. The prior Session event ledger used to prove an already-reconciled Operation MUST be an exact built-in list of exact built-in event/payload dictionaries; every OperationVerified/Reconciled candidate MUST have an exact built-in string Operation ID before comparison. Malformed snapshots or ledgers fail closed with no Operation-scope release, Session event append, Request terminalization or Provider feedback.

This closes the custom-mapping and custom-equality gap at the feedback source-construction and Reconciled cross-store handoff boundaries. It does not broaden trusted terminal verifier authority, treat an unknown Operation outcome as verified, replay an Action/Operation, or change the at-most-once feedback-dispatch claim.

Regression sources: backend/tests/test_operation_feedback.py, backend/tests/test_computer_use_operation_feedback.py, and backend/tests/test_computer_use_task_session_lifecycle.py. Source commits: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df; regression commits: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


### CU-E clarification — exact Request/Session identity for terminal reconciliation (2026-12-01)

The shared Request/Session immutable-binding assertion MUST reject mapping subclasses and require exact built-in strings for every Request and Session binding field before equality. Terminal Request-to-Session reconciliation MUST validate the complete Request and freshly loaded Session snapshots as bounded built-in JSON trees before reading lifecycle state or appending terminal/cancellation events. An executing Session's active Operation ID MUST be an exact built-in string before it can authorize a ReconciliationRequired event. These checks apply to rejected, failed, cancelled and completed parent-Request terminalization paths; malformed proof fails closed without Session mutation.

Regression source: backend/tests/test_computer_use_task_session_lifecycle.py. Source commit: cca24399e93ded3a0425716a2a0d51cefce36b62; regression commit: 20793cae1a0f61c94a6cab95d616b16f3d5933e2. Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

### CU-E clarification — exact Session lifecycle scalar types at feedback admission fences (2026-12-01)

The central feedback-resume path MUST validate the initial Session snapshot's `session_id`, positive `revision`, `status`, `cancellation_state` and active-slot identifiers as exact built-in scalar types before comparison. Session ID/status/cancellation state MUST be exact built-in strings; revision MUST be an exact positive built-in integer (not bool); each active Operation/Iteration/Provider-interaction/Tool-call identifier MUST be `None` or an exact built-in string.

The same validation MUST be applied to every fresh Session snapshot used by the terminalization guard, atomic Operation-scope-release/feedback-claim transition and final Worker admission guard. Invalid values MUST fail closed before equality comparison, Request scope release, claim persistence or Worker registration. This supplements (and does not replace) the existing exact built-in dictionary, immutable Request/Session binding, revision compare-and-claim and at-most-once submission requirements.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

### CU-E clarification — retain terminal cleanup candidates omitted by initial Request snapshot copy (2026-12-02)

When `RequestStateManager.snapshot_requests()` cannot deep-copy an individual live Request, it MUST continue isolating that candidate and MUST NOT abort enumeration of independent Requests. If the original live value is an exact built-in dictionary, `computer_use_enabled` is exactly `True`, and `status` is an exact built-in string in the terminal status set, the Request ID MUST also be added to the in-process `_terminal_cleanup_pending` set while the admission lock is held. The failed candidate remains unchanged and is omitted from the current snapshot; it MUST NOT invoke the cross-store callback in that pass. `retry_terminal_cleanup()` may later retry an isolated snapshot and invoke the callback outside the admission lock. Non-Computer-Use and non-terminal Requests MUST NOT be added by this rule. Process-control `BaseException` values are not normalized.

This closes the earlier-snapshot failure case that occurs before `reconcile_terminal_requests()` can perform its own live-state copy and enqueue a failed candidate. It does not provide durable cross-process retry state or authorize feedback replay, Provider continuation, or Tool/Action replay.

Regression source: `backend/tests/test_request_state_response_contract.py`. Source commit: `25eb26babdac6914b2835c7f2027faa3cd911c48`. Regression commit: `e5164c8470d681207573a4f331b2c4d5a6edf7ec`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-02 — CU-F bounded read-only Workspace Tool source slice (IMPLEMENTATION IN PROGRESS; VALIDATION NOT RUN)

The current Backend-authored Registry contains `propose_operation`, `inspect_workspace`, and `read_workspace_file`. The two CU-F Workspace Tools are read-only and dispatched only through explicitly injected trusted Local Agent handlers. Workspace proposal, mutation and test/process Tools remain unregistered until their separate durable Operation approval and Action admission path is complete.

- Session snapshots created by TaskRunner now bind the active Workspace identity when it is available; identity resolution occurs before the Request admission callback, which remains limited to bounded Session persistence.
- Each read-only call requires the exact active Session Tool slot, unchanged Request/Conversation/Provider/Model fingerprint binding, a live timezone-aware deadline, and a Workspace identity matching the Session snapshot. Request/Session fences are rechecked after filesystem observation.
- Directory inspection is limited to 128 entries and a 24 KiB result. File reads require a regular no-follow file, strict UTF-8, stable descriptor metadata and a 32 KiB maximum.
- Relative paths reject absolute paths, traversal, alternate separators, control characters and non-canonical forms. Symlinks and special files fail closed.
- `propose_workspace_changes` is registered as a proposal-only Tool. `execute_workspace_action` and `run_workspace_tests` remain intentionally unregistered until separate immutable Workspace Operation approval, exact-digest/scope revalidation, at-most-once admission and the existing ActionProtocol/ActionValidator/ActionExecutor or ProcessManager path are fully composed; the current source slices do not claim CU-F completion.

Source: `backend/agent/computer_use/workspace_tool_handlers.py`, `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/task_runner.py`, `backend/core/agent_container.py`.
Regression source: `backend/tests/test_computer_use_workspace_tool_handlers.py` and updated `backend/tests/test_computer_use_provider_tool_definitions.py`.


## 15.2 CU-F independent Workspace Operation proposal and approval (SOURCE IN PROGRESS; VALIDATION NOT RUN)

`propose_workspace_changes` accepts only a bounded list of canonical ActionProtocol Actions from the Workspace mutation allowlist (`create_file`, `write_file`, `delete_file`, `move_file`, `create_directory`). The Backend canonicalizes the complete Action list and derives the Workspace-relative path set; Provider-supplied paths are never treated as execution authority.

A dedicated Workspace Operation record is stored in a separate namespace from Computer Use UI Operations. Its immutable envelope binds Request, Session, Conversation, Provider/Model, Workspace identity, fixed Workspace policy version/fingerprint, exact canonical Action parameters, paths and deadline. The SHA-256 digest covers the canonical envelope and policy fingerprint. A separate authenticated Desktop decision endpoint binds approval ID, Request, Conversation and exact digest. Terminal Request cancellation invalidates pending and approved Workspace proposals.

This source slice creates and approves Workspace Operations and adds source-level exact-digest claim/result/recovery primitives. It does not expose mutation execution or test/process execution Tools; those remain unavailable until cross-process claim exclusion, startup recovery wiring, complete live Request/Session/deadline revalidation, ActionValidator/ActionExecutor dispatch, ProcessManager policy and unknown-outcome handling are composed.


## 15.3 CU-F Workspace Operation single-consumption claim and interruption fence (SOURCE IN PROGRESS; VALIDATION NOT RUN)

The Workspace Operation ledger now has source-level transitions for an approved Operation to `executing`, then to a known terminal result or `outcome_unknown`. Claim admission rechecks the exact Operation digest, Request, Session, Conversation, Workspace identity and current policy fingerprint. A second claim is rejected. An interrupted `executing` record can be reconciled to `outcome_unknown`; it MUST NOT be replayed. Known-result persistence is restricted to a fixed result-code allowlist and the exact digest. Persisted state invariants bind each terminal status to its matching result code and timestamps. Existing pre-extension approval records remain readable through a bounded defaulting migration; their envelope digest and approval state are unchanged.

This is a persistence primitive only. No `execute_workspace_action` handler is registered and no Action is dispatched. The claim currently serializes through the store's in-process lock; cross-process/multi-worker exclusion and startup wiring remain acceptance requirements before execution can be enabled. `run_workspace_tests` remains unavailable.

### CU-F ledger cross-process exclusion (SOURCE IN PROGRESS; VALIDATION NOT RUN)

Workspace Operation ledger transactions now take a persistent OS-level exclusive lock in addition to the in-process reentrant lock. The lock file is opened without following symlinks where the platform supports `O_NOFOLLOW`, its opened descriptor must be a regular file, and POSIX `flock` / Windows byte-range locking are used. Unsupported operating systems fail closed. A regression source coordinates two spawned processes attempting to claim the same approved digest and expects exactly one claim to succeed.

This strengthens ledger state serialization only. It does not provide Action execution, a worker lease, or safe startup recovery of a live `executing` claim. Startup recovery remains unwired and must not run indiscriminately while another process may still own an active execution.

### CU-F cross-process lock acquisition correction (SOURCE + REGRESSION; VALIDATION NOT RUN)

The persistent OS-lock implementation now enters the per-instance `threading.RLock` directly before acquiring the lock-file descriptor and OS-level exclusive lock. It MUST NOT recursively invoke its own context manager. Regression source checks that a ledger transaction creates a regular, non-symlink lock file. This is source-level correction only; no local validation is claimed. The lock still does not establish a worker lease or make indiscriminate startup recovery safe. Action execution and ProcessManager dispatch remain disabled.

Source: `backend/agent/computer_use/workspace_operation_store.py`; regression: `backend/tests/test_computer_use_workspace_operation_store.py`.

### CU-F clarification — closed Workspace Action parameter contracts (2026-12-02)

The trusted `propose_workspace_changes` Tool schema MUST define `actions[].parameters` as a bounded closed object with explicit `properties`, an explicit `required` list and `additionalProperties=false`. The schema exposes only the union of fields needed by the five Workspace mutation Actions.

Before an immutable Workspace Operation is created, the trusted Store MUST enforce exact Action-specific contracts: `create_file` requires only `path, content`; `write_file` requires `path, content` and optionally `expected_prior_sha256`; `delete_file` requires only `path`; `move_file` requires only `source, destination`; `create_directory` requires only `path`. Content is a bounded built-in string and an optional prior digest is lowercase SHA-256. Invalid/missing/extra fields fail closed before digest creation. Workspace execution remains disabled.

Regression: `backend/tests/test_computer_use_workspace_operation_store.py`. Local validation remains developer-run.

### CU-F — Approved Workspace Action dispatch through the canonical Action boundary (2026-12-02)

The Backend-owned Tool Registry now exposes execute_workspace_action with exactly two arguments: operation_id and operation_digest. It does not accept Action names, parameters, paths or command strings from the Provider. The trusted Local Agent reloads the immutable Workspace Operation and requires its approved state, digest, Request/Session/Conversation/Provider/Model/Workspace bindings and current policy fingerprint to match the active Session.

Before consuming the approval, the Local Agent validates the complete stored Action set with the existing ActionValidator. It then claims the Operation under the Request cancellation lock; the claim callback performs only local durable ledger persistence. Actual Action dispatch occurs outside that lock and only through the existing ActionExecutor, which preserves the ActionProtocol → ActionValidator → ActionExecutor → Workspace boundary. The Worker Lease bounds execution to the approved deadline. Request/Session freshness and Workspace identity are rechecked around each Action.

A known successful batch is recorded as succeeded. Once an Action may have started, any failure, cancellation, deadline expiry or ambiguous result is recorded as outcome_unknown where the live Lease permits; startup Lease recovery remains the fallback if terminal persistence is unavailable. Such Operations are never replayed. The Tool returns only bounded Operation status metadata.

This source slice does not implement run_workspace_tests, does not grant arbitrary process or shell execution, and does not complete the Desktop approval UI. run_workspace_tests remains absent from the Registry. Tests and validation were NOT RUN by explicit instruction; no PASS is claimed.

## 15.4 CU-F — Approved Workspace Action dispatch (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

execute_workspace_action is registered with a closed identity-only input (operation_id, operation_digest). The trusted Local Agent reloads the exact approved immutable Workspace Operation, verifies Request/Session/Conversation/Provider/Model/Workspace and policy bindings, validates the complete canonical Action set, claims it under the Request cancellation fence, then dispatches only through the existing ActionExecutor outside that lock. Worker Lease expiry, Session freshness and Workspace identity are rechecked. Ambiguous Action outcomes are returned as unknown, non-retryable and requiring reconciliation; no replay is permitted.

## 15.5 CU-F — Separately approved Workspace test execution (SOURCE IN PROGRESS; VALIDATION NOT RUN)

run_workspace_tests uses a two-phase call contract. The first call accepts only a canonical relative Python test-file target and a timeout (1–300 seconds); it hashes the exact bounded regular file and creates a separate immutable Workspace Operation with operation_kind=workspace_tests, fixed python_pytest profile, target digest, Request/Session/Conversation/Provider/Model/Workspace/policy binding and deadline. It performs no process execution and returns approval_required=true. After explicit approval through the independent Workspace Operation decision boundary, the Provider must resubmit the same target/timeout with the exact Operation ID and digest.

The execution phase accepts no executable or arbitrary command arguments. The Backend resolves its own sys.executable and supplies a fixed -B -m pytest -q -p no:cacheprovider --disable-warnings --maxfail=1 <target> argument list, shell=False through the existing ProcessManager, with Workspace root as cwd, Request-scoped cancellation and the exact Worker Lease deadline. The target must remain a no-follow regular Python test file and its SHA-256 must still match the approved digest immediately before process admission. Stdout/stderr are each bounded to 4 KiB in the Tool Result.

A process that exits with a known non-zero result is recorded as failed. Timeout, cancellation, a lost process result or any exception after process admission is recorded/returned as outcome_unknown where the live Lease permits; startup Lease recovery is the fallback and never replays the process. The Worker Lease is capped by the original Operation expiry, not renewed from the later claim time.

This does not create a sandbox for arbitrary test code: explicit user approval authorizes execution of the selected test file under the existing local ProcessManager policy. Desktop presentation of Workspace Operation approval remains a separate integration gap. No tests, lint, compile or runtime validation were run; no PASS is claimed.



## 15.6 CU-F current composition and validation boundary (2026-12-02)

This section supersedes earlier forward-looking status statements in sections 15.2–15.5 where they conflict with the current source composition.

- The trusted Provider Tool schema registry defines both `execute_workspace_action` (identity-only: Operation ID and digest) and `run_workspace_tests` (fixed-profile, two-phase approval contract).
- `WorkspaceToolHandlers` exposes `execute_workspace_action` only when `workspace_action_execution_enabled=True` and both ActionExecutor/ActionValidator plus ProcessManager are configured. The production `AgentContainer` composition currently supplies ProcessManager but does not supply ActionExecutor/ActionValidator or enable the flag; therefore production Workspace mutation execution remains closed.
- The production composition exposes `run_workspace_tests` through the existing ProcessManager path. Its execution remains limited to the approved canonical Python test target and Backend-owned pytest argv; it is not arbitrary shell or executable access.
- The independent Workspace Operation Flutter service and ConversationTimeline approval card are implemented in source. The UI displays bounded intent/Action parameters or the fixed pytest target, and only pending Operations expose Approve/Reject. The decision response is checked against the exact immutable Operation/Request/Conversation/digest identity. Regression source is present in `desktop/test/workspace_operation_service_test.dart` and `desktop/test/widgets/workspace_operation_approval_test.dart`.
- Developer-local validation on 2026-12-02 passed the six focused unittest modules (71 tests, `OK`) and targeted Ruff over the Workspace Operation Store source plus its two related test modules (`All checks passed!`). This evidence is recorded in `docs/history/VALIDATION_LOG.md`; it does not imply full-backend, Desktop/Flutter, E2E or production acceptance.
- Flutter tests/format/analyzer and the expanded Workspace Operation store/provider-definition/startup-recovery regression selection have not yet been locally validated. No production mutation enablement, full CU-F acceptance, or Desktop runtime PASS is claimed.


## 15.7 CU-F partial Action-batch effects and durable UNKNOWN fence (SOURCE + REGRESSION; VALIDATION PENDING)

A Workspace Operation is a single-consumption batch, not a transaction over filesystem effects. If one or more Actions have begun and a later Action fails, the Local Agent MUST preserve any already-completed filesystem effects, classify the entire Operation as `outcome_unknown`, and require reconciliation. It MUST NOT retry or replay the remaining Actions or the whole batch under the same approval. The durable ledger state, rather than the in-memory Tool result, is authoritative across process restart.

Regression source in `backend/tests/test_computer_use_workspace_tool_handlers.py` now exercises a two-Action batch in which the first Action creates a directory and the second Action fails. It asserts the partial directory remains, the second file is absent, a reopened Workspace Operation store reads `outcome_unknown`, and a repeated Tool call cannot dispatch the batch again. The production mutation gate remains closed.

This test source was committed in `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`. Developer-local validation on revision `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` passed: the six focused unittest modules completed 72 tests / OK, including this regression, and targeted Ruff over four files returned `All checks passed!`. This evidence is limited to the named scope. Filesystem syscalls already entered cannot be forcibly interrupted, and cross-platform bounded-syscall evidence remains outstanding.


## CU-G — Canonical Provider Capability Matrix

The Backend MUST use `agent.provider_capability_matrix` as the canonical Computer Use capability policy. Capability values in general Provider metadata, static product-specialty profiles, WebView page content, Provider/model output or user-managed declarations are not proof of an implemented Computer Use transport.

### Provider matrix

| Provider class / runtime | Vision for Computer Use | Tool transport | Admission rule |
|---|---|---|---|
| API — OpenAI Chat Completions | Only exact model IDs in the canonical API Vision allowlist | OpenAI Chat Completions v1 | Exact API Provider/Model/Session fingerprint, closed request/response adapter pair and Backend Tool Registry |
| API — Anthropic Messages | Only exact model IDs in the canonical API Vision allowlist | Not supported by current Tool adapter registry | Vision only through the typed API adapter; Tool claims are rejected |
| API — Gemini Generate Content | Only exact model IDs in the canonical API Vision allowlist | Not supported by current Tool adapter registry | Vision only through the typed API adapter; Tool claims are rejected |
| API — Ollama-compatible endpoint | No API Vision allowlist inferred from endpoint compatibility | Ollama Chat v1, when explicitly configured | Exact closed Ollama request/response pair; Provider declaration can only narrow |
| Local — Ollama | Runtime-dependent | Ollama Chat v1 | Live `/api/show` must include `vision` for image input; authorization callback is rechecked immediately before image POST |
| Local — GGUF | Text-only for Computer Use | Not supported | Ordinary-Chat GGUF Vision does not grant Computer Use Vision or Tool support |
| WebView | Text-only | Not supported | No image injection, hidden Tool channel or WebView-as-Tool fallback |
| Custom / unknown | Unsupported | Unsupported | Fail closed |

The API Vision allowlist is exact and case-sensitive. Unknown protocol/model pairs are unsupported. Local Ollama Vision is a live runtime probe, not a static model-name inference. GGUF's separate ordinary-Chat Vision service is explicitly outside Computer Use. The WebView's broad product-specialty profile is not a Computer Use capability declaration.

### Invariants

1. Provider type and exact adapter ID MUST be accepted by the canonical matrix before a trusted Tool profile is composed.
2. Tool request and response adapters MUST remain a matching pair in the immutable adapter registry.
3. Provider/model Tool declarations are untrusted and may only narrow the trusted profile and closed Tool Schema Registry.
4. API Vision MUST pass the exact protocol/model allowlist. Local Ollama Vision MUST pass its live capability probe and the existing pre-image-send authorization callback.
5. Capability discovery is descriptive only. It does not admit a Tool Call, approve an Operation, authorize an Action, or grant Workspace access.
6. Provider/model substitution and silent fallback are prohibited; a destination change requires a new Session binding and applicable consent.
7. WebView and Local GGUF remain text-only for Computer Use until a separately reviewed, fully implemented and validated contract changes this decision.

### Implementation status

Source: `backend/agent/provider_capability_matrix.py`; integration: `backend/agent/computer_use/provider_tool_capability_profile_resolver.py` and `backend/agent/inference/api_vision.py`; regression: `backend/tests/test_provider_capability_matrix.py`, `backend/tests/test_provider_tool_capability_profile_resolver.py`, API Vision and Ollama inference tests.

The Local Ollama inference adapter consumes both `/api/show` capability-probe and `/api/generate` response bodies using bounded HTTPX streaming (8 MiB maximum); oversized responses fail before full-body buffering. Regression coverage exercises both response paths.

**Source implementation and focused local validation: COMPLETE.** Developer-reported macOS evidence is recorded in `docs/history/VALIDATION_LOG.md`: four focused test modules (**31 passed, 1 warning, 22 subtests**), targeted Ruff on all eight CU-G files (clean), and targeted `compileall` on the same eight files (clean). The remaining warning is the non-failing AnyIO `PytestRemovedIn10Warning` for deprecated `_pytest.python.CallSpec2`. Formatting was explicitly waived and is not an acceptance criterion.

**Live runtime acceptance: OPEN**, limited to real API allowlist/image-disclosure behavior, Local Ollama `/api/show` plus immediate pre-image-POST authorization, and WebView negative confirmation (no image injection/hidden Tool transport). The execution checklist is `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`. These checks do not expand capability support. CU-H Task/Session E2E is separate.


### 2026-12-03 — CU-C registered AX observation Tool and same-Provider continuation (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

The closed Backend Tool Registry includes `observe_application` with exactly one required `application_id` argument. The Provider cannot supply a window selector, evidence reference, screenshot, visual-capture permission or Action. The trusted handler resolves the owning Request from the active Session and accepts a target only when it appears in that Request's Backend-admitted `TaskPostconditionManifest`; the manifest is revalidated against the exact stored Request prompt digest at point of use. Missing, unverifiable, stale, malformed or mismatched Request/manifest state denies observation.

The handler performs one fresh, bounded macOS Accessibility observation under the exact ProcessManager Request identity, stores the snapshot under a request-owned opaque reference and uses `ObservationToolResultAssembler` to return a bounded projection. The projection remains `untrusted_observation`; media bytes are excluded. This read-only Tool does not authorize or execute any Action.

After a successful `observe_application` Tool Result, RequestWorker closes the exact interaction and iteration, opens a new bounded iteration on the same Session, prepares a fresh Session-bound Tool turn and returns the bounded observation projection to the same bound Provider as data. It does not repeat Task intake, switch Provider/Model, treat the observation as approval, or replay an Action. Any mutation still requires a new `propose_operation` Tool Call, explicit per-Operation user approval, and the existing Action authorization/verification path. CU-F Workspace mutation configuration is unchanged.

The TaskPostconditionManifest remains an explicit Backend-admitted contract, not execution evidence. For v1, only an `application_focused` postcondition with `required_tool=observe_application` authorizes AX observation. For v2, the independent `observation_targets` list is the sole read-only observation ceiling; postconditions remain reserved for Task completion verification. A Request without a valid prompt-bound manifest containing the exact application ID cannot use `observe_application`.

Regression source: `backend/tests/test_computer_use_observation_target_authorization.py`, `backend/tests/test_computer_use_provider_tool_definitions.py` and `backend/tests/test_provider_tool_interaction_lifecycle.py`. Validation NOT RUN on this revision. No macOS AX/TCC or live Provider runtime PASS is claimed.


### 2026-12-03 — Task admission target manifest and Desktop API route (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

Desktop Computer Use for eligible Local Ollama and API Providers submits through the canonical Task API with `computer_use_enabled=true`; it no longer creates a parallel inference-only Session or creates the first Operation client-side. The Task Request owns the Session, Provider binding, Tool iterations and Operation linkage. Desktop recognizes `awaiting_computer_use` as a non-terminal status, keeps the Request cancellable, and loads the exact pending Operation for per-Operation approval.

If the API caller omits `computer_use_postconditions`, TaskRunner may derive exactly one postcondition from the explicit user task only when the Backend's closed application-intent parser resolves one supported application: launch maps to `application_running`; explicit focus or observation maps to `application_focused`. The bundle ID comes from the Backend-owned canonical mapping. Unknown, ambiguous, unsupported or compound app tasks produce no inferred postcondition and remain unverifiable; the Backend never substitutes a weaker application-running criterion for a compound task. Provider output is never used to create or widen the Task manifest. Explicit caller-supplied postconditions continue through the canonical manifest validator.

The manifest is still an end-state contract, not proof that the state was reached. The exact Request prompt digest and manifest digest are checked again by the observation target resolver. CU-F remains unchanged. Validation NOT RUN; no Desktop, Provider or macOS runtime PASS is claimed.


### 2026-12-03 — CU-F isolation in the canonical Task Tool registry (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

The production `AgentContainer` now builds its canonical Computer Use Task Registry with `include_workspace_tools=False` and `include_workspace_tests=False`. The Task consumer composes only the read-only `observe_application` handler; `propose_operation` remains the reserved OperationCoordinator path. Workspace inspection, file reads, Workspace change proposals, Workspace Action execution and Workspace test execution are not advertised or dispatched by this Computer Use Task runtime. The existing CU-F Workspace classes and schemas remain available only to separate explicit compositions; this change does not enable them. The optional Workspace store argument is retained only for API composition compatibility and is not injected into the Task consumer.

Focused schema regression: `test_application_task_registry_excludes_all_workspace_tools`. Validation NOT RUN; CU-F remains closed.


### 2026-12-03 — Desktop Provider selection gate

The Desktop may present a Computer Use Provider only when its configuration declares the exact reviewed adapter and the exact selected model has a capability declaration for both `observe_application` and `propose_operation` at schema version `1.0`. API uses `openai_chat_completions_v1`; Local uses `ollama_chat_v1`. This is a UI prefilter only. Backend capability negotiation independently parses and validates the untrusted declaration against its trusted adapter and application-only Tool Registry. Generic Vision support, model names, Local GGUF and unsupported adapters never authorize Tool Calls.


### 2026-12-03 — Focused Task completion requires durable AX Tool evidence (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

A Task postcondition that declares `required_tool=observe_application` cannot be finalized from process/focus state alone. `TaskPostconditionEvidenceCapture` now requires a matching successful `ToolCallCompleted` Session event for `observe_application`, bound to the exact manifest application ID and carrying a non-empty evidence-reference list. `TrustedProviderToolConsumer` persists the Tool name, canonical application ID, result status and evidence references in the terminal Session event; non-success Tool Results are recorded as `ToolCallRejected`. The finalizer then independently captures and verifies the current application-focused postcondition as before. Focus-only Tasks omit `required_tool` and do not authorize reading application content.

This prevents a Provider from claiming that it observed or focused an application without actually completing the authorized AX Tool Call. The AX Tool description instructs the Provider to use it before declaring an application-focused Task complete. Application-running-only launch Tasks retain their existing independent process-state verification. Validation NOT RUN.


## 2026-12-04 — ADR-080 CU-I.1 native ingress provenance enforcement (SOURCE IMPLEMENTED; LOCAL REVALIDATION PENDING)

The native Provider response path now constructs a ProviderToolIntent from trusted Backend state before admission. ProviderToolTurnContext receives the original task digest from the admitted Session's immutable task-postcondition manifest. ProviderBridge binds the digest of the exact outbound Provider prompt immediately before the single Provider dispatch. ProviderToolResponseIngress resolves the exact Tool definition from the closed schema registry, builds the native-origin provenance envelope, checks Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, both task digests and Tool schema version/digest, and only then calls the existing Request-bound admission service. The Provider response cannot provide or override provenance.

This is native-route integration only. ProviderToolCall v1, Session event/replay schema, durable admission format, trusted Tool consumer, Operation approval and Action execution boundaries remain unchanged. No structured-output or mediator route is enabled. Missing task digest, missing outbound-prompt binding, stale Session or schema mismatch fails closed before admission.
## 2026-12-04 — ADR-080 CU-I.3 explicit structured-output transport mode (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Session-bound Provider Tool capability lease now carries tool_call_mode, derived only from trusted Provider configuration computer_use_tool_mode (native by default; structured_output only by explicit opt-in). The structured-output mode is currently accepted only for openai_chat_completions_v1. The mode is carried from the trusted capability profile through the handshake into the Session-bound lease; it is not read from Provider response data.

For structured-output mode, ProviderToolTurnContext emits an immutable ProviderToolTransportRequest with an empty native declaration tuple and a closed, versioned response_format JSON Schema. DynamicHTTPProvider requires the configured mode to match the typed request, sends the OpenAI Chat Completions response_format, and does not send native tools. Native mode remains the default and retains its prior request projection. The response is decoded by the negotiated-set-bound structured adapter, normalized to ProviderToolCall v1, and admitted through the existing provenance-bound ProviderToolResponseIngress and Request-bound admission service. No automatic fallback or route switching is allowed.

Strict JSON-schema-incompatible Tools, malformed or oversized output, duplicate keys, trailing prose, unknown/unnegotiated Tools and schema-version mismatch fail closed. Source and regression tests are committed; local pytest/Ruff/compile validation and live Provider acceptance are pending. This change does not add Tool execution or approval authority.


## 2026-12-04 — CU-I.4 mediator identity remains separate from Session destination

The CU-I.4 resolver composes an immutable mediator profile from explicit trusted primary-Provider configuration. The profile carries a distinct mediator role, Provider ID, Model ID, independently reconstructed Provider fingerprint, reviewed text protocol and configuration revision. It does not alter the Session's primary Provider/Model/fingerprint, Request ownership, Session event/replay schema or capability lease. Missing/disabled opt-in resolves to no mediator; stale/cancelled primary Session, same-Provider selection, unsupported runtime/protocol, model drift or unavailable configured credentials fail closed.

The resolver is configuration-only and is not yet wired to dispatch. Mediator input projection, one-call/one-intent bounds, cancellation/deadline and canonical ingress remain subsequent CU-I work. Focused local profile validation is PASS (132 pytest tests, 48 subtests, targeted Ruff clean, Backend compileall clean; one non-failing AnyIO warning).

## 2026-12-04 — CU-I.5 mediator attempt event

The Session event ledger now recognizes `MediatorInvocationStarted`. It is valid only for the exact active iteration and Provider interaction, requires the separately bound mediator Provider/model/fingerprint/configuration revision and Task-projection digest, and does not change primary Session destination identity or create an active Tool slot. The lifecycle records it under the owning Request cancellation fence before mediator submission. A second attempt for the same Provider interaction is rejected even when the first transport outcome is uncertain; the event is not rolled back. Existing ToolCallAdmitted and ToolCallCompleted/Rejected events remain the only Tool admission/terminal lifecycle events.


## 2026-12-06 — CU-GGUF.2 process cleanup under repeated cancellation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GGUF Computer Use inference adapter MUST keep child-process cleanup running when an additional cancellation arrives during the cleanup phase. Termination/escalation/reaping is delegated to a shielded cleanup task; the request's original cancellation remains observable after cleanup, and the bounded single-server lease is released in a final guard. Regression coverage injects a second cancellation during graceful shutdown and verifies SIGKILL escalation plus process reaping. Developer-local validation is pending; this does not change Tool admission or execution authority.


## 2026-12-06 — CU-GGUF.2 bounded HTTP response body

The local GGUF Computer Use completion path MUST stream and bound the HTTP response body before JSON parsing. The current body ceiling is 8 KiB; the adapter stops consuming the stream as soon as a chunk would exceed the ceiling and maps invalid UTF-8/JSON to invalid_llama_server_response. This is a response-memory bound, not a proof of llama-server process identity or live model interoperability. Developer-reported focused macOS validation is PASS: 12 pytest tests, 5 subtests, targeted Ruff and compileall clean; full Backend and live runtime acceptance remain open.


## 2026-12-06 — CU-GGUF.2 local server transport isolation

The GGUF Computer Use server MUST use a unique Unix-domain socket in a private temporary directory, not an ephemeral TCP port obtained by bind-and-close probing. The HTTP client MUST connect to the exact socket path using UDS transport. The temporary directory MUST remain until the child is terminated and reaped, then be removed. This avoids TCP port squatting and unauthenticated /health endpoint confusion. Local validation and real bundled llama-server UDS compatibility remain pending; this transport change does not add Tool admission or execution authority.


---

## 2026-12-09 — CU-J Visual Grounding and Input Orchestration Amendment (NORMATIVE; IMPLEMENTATION PLANNED)

**Authority:** ADR-139. \
**Task plan:** `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md`. \
**Parent contract:** ADR-080 and this unified Session Contract. This section is an amendment to the existing contract, not a standalone or parallel Computer Use protocol.

### CU-J.1 Reuse and ownership

The following existing components remain the only canonical owners of their responsibilities:

- Task/Session, Provider Tool correlation, continuation and recovery: ADR-080 Session/Request lifecycle and existing Provider Tool infrastructure.
- Semantic observation: `MacOSAccessibilityObserver` and `ObservationSnapshotRegistry`.
- Visual evidence: `MacOSVisualCaptureService`, Runner ScreenCaptureKit bridge, `ComputerUseVisualCaptureLedger` and `VisualEvidenceStore`.
- Evidence projection and target binding: `ObservationToolResultAssembler`, `OperationTargetResolver`, existing Operation models and target-binding strategies.
- Mutation/approval/execution: ActionProtocol, ActionValidator/ComputerUsePolicy, immutable Operation approval/digest, ActionDescriptorCatalogue, OperationActionExecutionUseCase, ActionExecutor/ActionRegistry, ComputerUseEngine, trusted platform adapter and independent verification.
- Existing native input bridge: `PointerKeyboardBoundary`, `MacOSPointerKeyboardAdapter` and `macos_native_input.swift`.

Implementations MUST extend these components or their existing composition points. They MUST NOT create a parallel Session, Tool Registry, OperationCoordinator, approval store, Action executor, capture service, evidence store, observation registry or OS input authority.

### CU-J.2 Observation and Visual Evidence

1. AX remains the primary semantic observation source. A bounded request-owned AX snapshot is preferred when the target exposes sufficient information.
2. Visual capture is optional, one-shot, and bound to the exact approved Operation, Request, Session revision, application/window target and consent record. The actual native Runner process MUST hold the required Screen Recording TCC grant.
3. Automatic capture means a trusted Agent may request a capture at a policy-approved observation checkpoint after the exact one-shot consent exists. It MUST NOT mean continuous/background capture, implicit consent, capture of unrelated windows or capture after cancellation.
4. Existing capture byte/pixel/TTL/entry/total-byte limits and the one-shot capture ledger remain mandatory. The authenticated Backend observation route MUST atomically consume an Operation-bound capture-attempt claim for every consented native-capture outcome, including unsuccessful outcomes. The claim is bound to the exact Operation, approval, Request, Conversation, digest and application; a repeated claim MUST fail closed and MUST NOT accept another image. The canonical VisualEvidenceStore owns this bounded memory-only claim alongside the image bytes, and request/operation cleanup plus bounded expiry release it. A second capture attempt for the same Operation is rejected unless a future versioned amendment explicitly changes that lifecycle.
5. The VisualEvidenceStore remains the sole owner of raw image evidence. Raw image bytes MUST NOT be included in Provider Tool Results, ordinary chat messages, logs, telemetry or validation artifacts.
6. AX failure MUST NOT silently trigger Visual Capture. The planner must request the separate visual path and satisfy its consent/TCC requirements; otherwise observation remains unavailable/partial.
7. OCR MUST run locally within bounded CPU/time/memory/output limits. Its text is untrusted observation data and must pass the existing redaction, projection, ownership, expiry and correlation checks. No second observation registry may be introduced.
7.1. Local OCR requires the distinct per-Operation decision field `visual_local_ocr_consent=true`; capture consent, local-model image-processing consent and API image-processing consent MUST NOT be reused as OCR consent. The Backend persists a `local_ocr_consent` record bound to the exact Operation, Request, Conversation, approved proposal digest, Provider, Model and destination `local_ocr`.
7.2. The authenticated `POST /api/v1/computer-use/operations/{operation_id}/local-ocr` route MUST verify the active Request/Operation, exact consent, enabled local Provider, Operation deadline and exact VisualEvidenceStore reference/application binding before invoking the fixed Apple Vision helper through ProcessManager. The process MUST inherit Request cancellation and the Operation deadline. It MUST NOT read arbitrary image paths or accept image bytes from the Desktop route payload.
7.3. Desktop may request local OCR only for the original local Ollama Provider. The returned bounded OCR text remains untrusted and may be supplied only to that same local Ollama model for target-resolution reasoning. This consent MUST NOT authorize screenshot bytes or OCR text to be sent to an API/remote Provider. Image submission to Ollama remains separately gated by `visual_model_processing_consent`.
7.4. OCR text is ephemeral to the current Desktop Operation run; it MUST NOT be persisted in Conversation history, Action results, ordinary logs or telemetry. The result remains descriptive evidence only and MUST NOT create an Action target or authorization.
7.5. Before invoking the local OCR helper, the Backend MUST atomically consume one OCR-attempt claim on the exact VisualEvidenceStore entry. The claim MUST bind the exact Operation, approval, Request, Conversation, digest, application and evidence reference. It MUST remain consumed after success, failure, timeout or cancellation, expire with the evidence entry, and be released by the existing Request/Operation evidence cleanup. A duplicate attempt MUST be rejected before another helper process is started. The claim MUST be stored on the canonical VisualEvidenceStore entry; a parallel OCR-attempt registry MUST NOT be introduced.
8. Visual Evidence may be processed by a model only through the exact, supported, consented CU-G Vision adapter and the exact selected Provider/Model/protocol/destination. Text-only remains the default. No provider fan-out, fallback, implicit destination change, WebView image injection or unsupported Local GGUF image route is allowed.
9. The image-processing result exposed to the Session is bounded text/structured text plus opaque evidence references and metadata. It MUST NOT expose raw image bytes or Base64.
10. Consent, TCC denial, unsupported model/protocol, destination drift, stale evidence, mismatched Operation/Request/Session, cancellation, size-limit breach or unavailable verifier MUST fail closed.

### CU-J.3 Visual target grounding

1. AX semantic identifiers and current request-owned observations are preferred over visual coordinates.
2. A visual detector/OCR/Vision result is an untrusted target hypothesis, not an authorization decision.
3. Every target MUST be bound to the exact evidence reference, application ID, process instance, window ID, capture-time window frame, image dimensions, coordinate-space version and observation timestamp.
4. Coordinate transforms MUST explicitly account for Retina backing scale, display origin, window frame, display arrangement and geometry changes. Coordinates MUST be bounded and normalized before entering an Operation descriptor.
5. Before dispatch, the existing trusted target resolver/native helper MUST revalidate the same application/process instance/window and the target's semantic identity or approved visual-to-AX mapping. The initial CU-J promotion path MUST retain the current conservative requirement that a visual point map to a unique supported AX element; arbitrary coordinate-only clicks are not authorized.
6. Ambiguous, stale, occluded, moved, mismatched or unresolvable targets MUST be rejected or returned as unresolved. A model-provided coordinate alone MUST never authorize an input event.

### CU-J.4 Mouse and keyboard Action contract

1. `ComputerUseAction` enum membership, side-effect classifications, adapter helper methods or candidate test catalogues do not constitute production authorization.
2. A mouse/keyboard Action may be advertised only after the same Action is present and consistent across:
   - the reviewed Provider Tool schema and Operation proposal validator;
   - immutable ActionDescriptorCatalogue and target-binding strategy;
   - intent guard, application scope, policy and risk/confirmation classification;
   - trusted adapter capability and bounded native implementation;
   - independent action-specific postcondition verifier;
   - cancellation/deadline/idempotency and recovery handling;
   - focused positive and negative regression tests.
3. Initial promotion should proceed incrementally from the existing semantic click/key/text candidate path. Double-click, right-click, scroll, drag, modifier chords and hotkeys remain unavailable until each has a reviewed parameter schema, native implementation, release semantics and independent verifier.
4. Direct calls to System Events, AppleScript, CGEvent, subprocess or native helpers from Provider/model output are prohibited. All mutating input continues through the canonical ActionProtocol → ActionValidator/ComputerUsePolicy → approved Operation → OperationActionExecutionUseCase → ActionExecutor → ComputerUseEngine → trusted adapter path.
5. Every input operation MUST have bounded target, coordinates, event count, duration, timeout and queue admission. It MUST revalidate Request/Operation/approval identity, target process/window and current focus immediately before dispatch.
6. Mouse buttons and keyboard keys/modifiers MUST be released on every terminal path, including success, exception, timeout, cancellation and app/window loss. A helper result that merely confirms event posting is not proof of UI effect; independent postcondition verification remains mandatory.

### CU-J.5 Logical Pointer contexts and scheduler

1. A Logical Pointer is a request/session-scoped planning and target context with a stable pointer ID, target application/window, coordinate-space metadata, last resolved point/target, bounded queue and explicit input-state lifecycle.
2. Multiple Logical Pointer contexts MAY be planned and tracked independently. This abstraction MUST NOT claim or depend on multiple simultaneous physical macOS desktop cursors.
3. All native input MUST be admitted by one bounded trusted Input Scheduler inside the existing Action execution path. It is not a second dispatcher or authorization boundary.
4. Operations sharing the desktop cursor, keyboard, focused application/window, or mutable UI state MUST be serialized using explicit resource locks. Concurrent work is permitted only for independently bounded read-only preparation/observation whose independence is established.
5. The scheduler MUST enforce per-Session and global queue/action/time limits, deterministic ordering, cancellation priority, target/focus revalidation, timeout handling, stale-context rejection and guaranteed key/button cleanup.
6. Queue overflow, lock timeout, focus drift, target drift, cancellation, deadline expiry or unknown native input state MUST stop further dispatch and enter the existing failure/reconciliation lifecycle. No automatic replay of uncertain input is permitted.

### CU-J.6 Task and Operation semantics

1. The existing Task-level Session remains the only owner of multi-step planning, iteration, Provider identity and feedback/replanning.
2. Every mutating Operation retains its immutable digest, exact scope and separate explicit user approval. Task-wide blanket approval is prohibited.
3. An Operation remains scoped to one application target. A multi-application Task uses separate sequential Operations within the same Session; one Operation MUST NOT silently expand to multiple applications.
4. Dependent Actions proceed only after the preceding Action has a verified success postcondition. Unknown or unverifiable outcomes require reconciliation and MUST NOT be replayed automatically.
5. Provider Tool Results and continuation remain correlated to the exact Request, Session, iteration, interaction and original Provider/Model fingerprint. CU-J MUST NOT add a parallel Tool transport or change provider-routing/fallback rules.

### CU-J.7 Activation and acceptance

At initial ADR-139 acceptance, CU-J work was planned and unactivated. CU-J.1 now has source and regression tests committed, but developer-local validation is pending; its capability remains unactivated. CU-J.2–CU-J.8 remain planned. Existing production Tool/Action allowlists remain unchanged until the corresponding task passes source tests and developer-local validation. Documentation alone never activates a capability.

Acceptance requires, as applicable:

- Backend focused pytest/Ruff/compile checks and regression coverage for consent, schema, target, Action catalogue, scheduler, cancellation, idempotency and verification;
- Flutter tests/format/analyzer for capture lifecycle and logical pointer UI/service composition;
- Swift helper type-check/XCTest and macOS Runner build;
- live macOS Debug tests proving actual responsible-process Accessibility and Screen Recording TCC behavior;
- exact Provider/Model Vision acceptance using the CU-G matrix, including unsupported-provider negative cases;
- safe multi-step E2E with a harmless test app and at least two sequential application Operations;
- privacy review proving no raw screenshot/secret leakage and no implicit provider fan-out.

No PASS is inferred from source presence, candidate tests, repository review, GitHub Actions or documentation. Developer-local command output and live host evidence must be recorded in `docs/history/VALIDATION_LOG.md`.


---

## CU-J.0 — Source Reconciliation and Contract Freeze (2026-12-09; NORMATIVE CLARIFICATION)

**Authority:** ADR-139. \
**Source inventory:** `docs/computer-use/CU-J_SOURCE_RECONCILIATION.md`. \
**Roadmap:** `docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md`.

### A. Two distinct existing surfaces

1. The ADR-080 Task-level Provider Tool registry currently exposes `observe_application` (bounded AX observation) and `propose_operation`. The current proposal schema permits exactly one application, one Action, launch/focus only, and disables visual capture/disclosure. The optional visual-reference handling in `ObservationToolResultAssembler` is a projection seam; it does not itself wire capture into the Provider Tool handler.
2. The existing per-Operation Chat/Approval API has separate routes for Operation proposal/decision, one-shot AX/visual observation, API Vision inference, Action admission/execution, reconciliation and finalization. It already composes the Desktop ScreenCaptureKit Runner bridge, TCC checks, one-shot ledger, `VisualEvidenceStore`, `DualObservationLifecycle` and `OperationTargetResolver`.

These surfaces share trusted Operation/evidence/execution owners where composed, but their Provider-facing schemas and invocation lifecycles are not interchangeable. CU-J MUST extend the existing route that owns the needed capability; it MUST NOT create another capture service, image store, observation registry or Tool transport.

### B. ADR-073 / ADR-080 visual-boundary reconciliation

ADR-073 remains the default text/structured-text model boundary and continues to prohibit unrestricted screenshot/media exchange. ADR-080 Decision 7 provides the only Computer Use visual exception: explicit Operation-scoped capture consent plus actual Runner Screen Recording TCC, and a separate default-deny image-processing decision bound to the exact supported Provider/model/protocol/destination. WebView remains text-only. No implicit fallback, fan-out, continuous recording, hidden injection or general binary transfer is authorized.

Capture consent is not image-processing consent. The existing per-Operation API's visual-capture upload is Desktop-to-Backend evidence ingress; API Vision is a separate exact-destination processing route. Raw image bytes remain in the canonical VisualEvidenceStore and MUST NOT be included in ordinary Tool Results, logs or history. The ADR-080 Provider Tool observation schema remains AX-only until a separately reviewed amendment changes it.

### C. Frozen implementation inventory

- AX: `MacOSAccessibilityObserver` and `ObservationSnapshotRegistry` are canonical.
- Visual: `MacOSVisualCaptureService`, Runner ScreenCaptureKit/TCC bridge, `ComputerUseVisualCaptureLedger`, `VisualEvidenceStore`, `DualObservationLifecycle` and `ObservationToolResultAssembler` are canonical.
- Grounding: `OperationTargetResolver` owns semantic and visual target binding/revalidation.
- Input: `PointerKeyboardBoundary` is an older bounded click/type/key surface. `MacOSNativeInputAdapter` is the Operation-bound native-input implementation; it currently supports semantic checkbox click, Tab, approved text and a constrained visual click mapped to a unique AX checkbox.
- Authorization: production `DEFAULT_ACTION_DESCRIPTOR_CATALOGUE` remains launch/focus only. CLICK/PRESS_KEY/TYPE_TEXT and visual-click descriptors in BATCH7 catalogues remain candidates only. Double-click, right-click, scroll, drag, arbitrary hotkeys and multi-pointer scheduling are not production capabilities.
- No active general local OCR implementation or Logical Pointer registry/Input Scheduler was found. These are new CU-J.2/CU-J.6 work.

### D. One-application Operation invariant

A Computer Use Operation is bound to exactly one application target. The domain model previously accepted multiple application targets with an explicit action plan while binding targets to the first application. CU-J.0 corrects proposal validation to reject any target count other than one. The ordered action plan remains bounded (domain maximum 64); the current Provider Tool schema remains narrower at one Action. No schema-version or digest-format change is introduced.

### E. Compatibility and activation

- Existing Session/Operation identities, schema versions, digests, approval records, Action IDs, idempotency keys and feedback events are not migrated or rewritten by CU-J.0.
- Existing route schemas and production Action allowlists remain unchanged. Candidate descriptors do not become production authorization.
- Persisted pending approvals are never automatically upgraded to newly added Actions. Any future catalogue/policy change must retain the existing policy-fingerprint/drift and explicit approval behavior.
- New visual/input capabilities are not activated by this documentation or by the one-application validation correction.
- Source correction and regression are committed; developer-local pytest/Ruff/compile validation is still required. No PASS is claimed.


### CU-J.1 implementation clarification — Backend one-shot attempt ownership

The per-Operation observation API now consumes the VisualEvidenceStore's atomic Operation-bound capture-attempt claim for every consented capture result, not only successful PNG uploads. Failed, unavailable, timed-out and cancelled native capture outcomes consume the same one-shot allowance. The claim is memory-only, bounded to 64 active attempts, owner-bound and expires within the Operation's remaining lifetime (maximum 900 seconds); request/operation cleanup releases it. A repeated observation request cannot turn an unsuccessful capture into a second native capture/upload. The existing successful image remains separately bounded to 4 MiB, 4,194,304 pixels, 64 entries, 16 MiB aggregate and 30 seconds maximum retention. This does not activate visual media in the ADR-080 Provider Tool schema or change the separate API Vision consent boundary.


**CU-J.1 store-boundary hardening:** `VisualEvidenceStore.put` also requires the exact matching unexpired capture-attempt claim and atomically marks its single upload as started under the store lock. This prevents direct unclaimed image insertion and concurrent duplicate upload attempts. The regression suite covers rejection when no claim exists. Source commit: `1791e54d8fbef47e6e0da638a32a4fa69c73f216`; regression commits: `e0f4dc22d279fe0eddf1ef8fd9f7602fff00e4eb`, `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`. Local validation remains pending.


**CU-J.1 consent binding:** before consuming a capture attempt, the Backend observation route MUST validate the complete consent record against the current Operation: schema version 1, authenticated Desktop decision source, exact Operation/Request/Conversation identities, exact approved proposal digest, exact single application target, one-shot capture mode, exactly one frame and a strict integer retention of 1–30 seconds. Boolean values MUST NOT pass integer fields. Any mismatch fails closed before claim consumption or image storage.

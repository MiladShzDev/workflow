# Context Ownership and Provider Isolation Contract

**Contract ID:** COC-001  
**Status:** ACCEPTED FOR IMPLEMENTATION / SOURCE VALIDATION PENDING  
**Date:** 2026-12-03  
**Related:** `docs/backend/CONVERSATION_MEMORY_CONTRACT.md`, `docs/protocols/PROVIDER_CONTRACT.md`, ADR-131

## 1. Purpose

Define one deterministic ownership model for conversational context, project/workspace context, and Provider execution. This contract closes the gap between MYAGENT's Backend-owned Conversation/Project stores and browser-based Provider UIs that can retain their own remote conversation history.

The contract does not introduce a parallel execution path. Requests continue through the existing Flutter Desktop → Bridge → FastAPI → Agent Core / TaskRunner / RequestWorker → Provider Router path. Workspace mutations remain exclusively behind Local Agent → ActionProtocol → ActionValidator → ActionExecutor.

## 2. Normative language

The terms MUST, MUST NOT, SHOULD, SHOULD NOT and MAY are normative requirements.

## 3. Context ownership

### 3.1 Conversation scope

- The exact server-issued `conversation_id` is the sole durable memory key for a Main Chat conversation.
- Its ordered transcript is persisted under `data/conversations/{conversation_id}.json` by ConversationStore.
- Context assembly MUST read only the exact requested Conversation ID, enforce the existing bounded-context budget, and exclude pending, failed and cancelled turns according to the Conversation Memory Contract.
- A new Chat MUST create/use a new Conversation ID and MUST NOT inherit another conversation's transcript or Provider-side thread.
- Switching conversations MUST load the selected transcript and subsequent submissions MUST carry that exact ID.
- A Conversation-owned Request MUST NOT read or write ProjectContext or project execution history.

### 3.2 Project scope

- The exact explicit `project_id` is the sole durable memory key for project/workspace context.
- Project context remains persisted through ProjectContext under `data/projects/{project_id}.json`.
- Project tasks MAY use only the ProjectContext resolved for that exact Project ID.
- A missing project identity MUST NOT silently resolve to the process-wide/default ProjectContext for a Provider-panel or unscoped request.
- A Project-scoped Request MUST NOT inherit a Main Chat transcript unless a future, separately versioned contract explicitly introduces a user-visible and testable linking operation.
- Project deletion and Conversation deletion remain independent lifecycle operations. Deleting either scope MUST NOT delete or recreate the other scope.

### 3.3 Ephemeral / unscoped requests

- A Provider-panel request without an explicit Conversation ID or Project ID is an ephemeral, request-local operation.
- It MUST receive no durable Conversation or Project memory and MUST NOT create durable context records.
- It MUST NOT be assigned `project_id="default"` as an implicit memory namespace.
- Request-local execution metadata MAY exist for lifecycle and diagnostics, but MUST be discarded at terminal completion and MUST NOT become cross-request memory.

### 3.4 No implicit cross-scope merge

A Request has one authoritative memory owner: Conversation, Project, or Ephemeral. The owner is resolved locally from validated request identity before Provider dispatch. Conversation and Project contexts MUST NOT be merged implicitly. Any future cross-scope feature requires an explicit product interaction, a versioned contract and dedicated isolation tests.

## 4. Provider boundary

- A Provider is an execution endpoint for reasoning, planning, coding, research, analysis and response generation. It is not a memory owner.
- Provider identity, account, model, browser profile, cookies, remote thread IDs and Provider connection sessions MUST NOT select or own MYAGENT memory.
- MYAGENT MUST assemble the permitted context projection from the authoritative owner scope and send only that bounded projection with the current request.
- A Provider MUST NOT receive unrelated Conversation transcripts, unrelated Project records, global task history, or another Provider's prior context.
- Provider output remains untrusted and cannot directly mutate Workspace. Existing ActionProtocol → ActionValidator → ActionExecutor enforcement is unchanged.

## 5. WebView Provider conversation isolation

A browser-based Provider UI may preserve a remote thread even when MYAGENT's Backend context is correctly isolated. Therefore:

1. Each independent MYAGENT Request MUST be dispatched into a fresh Provider-side conversation/thread, or an equivalent Provider-specific isolated execution surface that is proven to contain no prior user/assistant turns.
2. The Desktop WebView bridge MUST NOT silently reuse the last active Provider conversation for a new MYAGENT Request.
3. Before dispatch, the bridge MUST establish and record request-scoped isolation state. The state is transient and keyed by the active Backend `request_id`; it is not durable memory.
4. The bridge MUST verify that the outbound Provider payload contains the exact current request/context projection expected for that Request. A mismatch MUST fail closed; it MUST NOT retry by reusing a stale thread or weaken prompt verification.
5. Completion capture MUST be correlated to the same Request and fresh Provider conversation generation. Stale DOM nodes, stale network responses and previous assistant messages MUST be rejected.
6. If a Provider integration cannot reliably establish a fresh conversation or correlate its output, it MUST fail with a typed isolation/dispatch error. It MUST NOT fall back to a potentially contaminated conversation.
7. Provider-side remote history may remain stored by the Provider service under that service's own retention policy. MYAGENT MUST NOT rely on it as memory. MYAGENT MUST NOT claim that deleting a MYAGENT Conversation also deletes remote Provider history unless a separately verified Provider API actually performs that deletion.

A fresh Provider-side thread is a transport isolation mechanism only; it does not become a MYAGENT memory store.

## 6. Request identity and admission

- Backend-issued `request_id` remains the correlation key for one execution lifecycle.
- `conversation_id` and `project_id` are optional, mutually exclusive memory-owner selectors for this contract version.
- When `conversation_id` is supplied, Backend MUST validate its format and existence before dispatch; invalid and missing IDs fail closed.
- When `project_id` is supplied, Backend MUST validate its format/existence under the existing project admission rules before dispatch.
- Provider-panel requests MUST explicitly declare Ephemeral scope unless a future UI action deliberately binds them to a Conversation or Project.
- Desktop MUST NOT infer scope from the currently selected Provider, Provider login state, browser URL, or last-used project.
- Backend MUST persist the resolved owner in Request state as the closed value `memory_owner_scope={kind, owner_id}`, where kind is exactly `conversation`, `project`, or `ephemeral`. Ephemeral requires `owner_id=null`; the other kinds require their exact validated ID.
- An omitted owner on the generic Task API resolves to Ephemeral. A supplied Project ID is path-safe validated and checked for existence before dispatch. Provider Panel direct-send admission explicitly creates Ephemeral scope.
- RequestWorker MUST derive execution ownership from the immutable Request state, not from a caller-supplied fallback Project ID. Only Project scope may pass its exact Project ID to durable ProjectContext execution; Conversation and Ephemeral use transient execution context with no Project ID.
- All bridge capture, outbound verification, cancellation, timeout and terminal persistence operations MUST remain bound to the same `request_id` and its resolved owner scope.

## 7. Persistence and lifecycle

| Data | Owner | Durable location | Deletion boundary |
|---|---|---|---|
| Chat transcript and eligible turn context | Conversation ID | `data/conversations/{id}.json` | Delete that Conversation transcript |
| Project decisions/tasks/changed files/provider events | Project ID | `data/projects/{id}.json` | Delete that Project context |
| Provider login/connection state | Provider connection manager | Existing credential/session storage | Connection lifecycle only; not memory |
| Provider-side remote thread | Provider service | Provider-controlled | Outside MYAGENT deletion guarantees |
| Ephemeral request metadata | Request ID | Existing bounded Request lifecycle store | Terminal retention/recovery policy; never promoted to Conversation/Project memory |

No migration or destructive cleanup of existing Conversation or Project records is authorized by this contract. Existing data MUST be preserved unless the user explicitly requests deletion through the owning lifecycle.

## 8. Required failure behavior and observability

- Missing/invalid owner IDs, stale conversation generations, outbound prompt mismatch, stale response capture and inability to create an isolated Provider thread MUST produce typed, request-correlated failures.
- Failures MUST NOT fall back to `default` ProjectContext or reuse a previous Provider thread.
- Logs/telemetry MAY include bounded IDs, Provider ID, isolation generation, stage and error code. They MUST NOT include credentials, cookies, raw prompt text, transcript contents or sensitive Provider payloads.
- Cancellation and timeout MUST terminate the exact Request and its transient Provider interaction; no later response may be attached to a different Request.

## 9. Implementation work packages

### COC-001 / T1 — Scope audit and baseline
Inventory all request entry points (Main Chat, MyAgentWorkspace, Provider Panel, task API, direct Provider send), context reads/writes, default-project fallbacks, and Desktop WebView conversation reuse. Record the concrete call graph and current behavior. No code change until the inventory is complete.

### COC-001 / T2 — Canonical memory-owner admission
Introduce or complete a typed, validated owner-scope value (Conversation / Project / Ephemeral) at Backend admission. Reject simultaneous Conversation and Project IDs for this contract version. Remove implicit default-project selection from unscoped Provider requests. Preserve existing RequestWorker / ExecutionEngine lifecycle and Action execution path. Source implementation and developer-reported focused local validation PASS are recorded in `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md` and `docs/history/VALIDATION_LOG.md`.

### COC-001 / T3 — Context projection enforcement
Centralize context selection in `backend/agent/context/memory_context_projection.py` around the persisted MemoryOwnerScope. A definitively response-only CHAT/QUESTION turn in Conversation scope may receive only the bounded transcript from its exact ConversationStore ID, limited to complete/partial turns with verified context budget metadata; TASK/PROJECT execution intents do not inherit Chat history. Project scope resolves only the exact ProjectContext; Conversation and Ephemeral execution metadata uses a request-local transient context and never resolves ProjectContext. Bind the typed owner from RequestWorker through ExecutionEngine and reject owner/project/persistence mismatches. Keep any projected provider prompt transient and separate from the original Request prompt, routing, logs and response metadata. Single- and multi-Provider paths use the same projection; do not copy Provider/action telemetry into a global default Project. Source and regression evidence: `docs/history/COC-001_T3_CONTEXT_PROJECTION.md`; developer-reported focused local validation PASS (150 tests, Ruff, compileall and diff-check).

### COC-001 / T4 — WebView fresh-thread isolation
For each supported cloud WebView Provider, navigate the persistent authenticated WebView to its Provider-specific canonical new-thread route before every Backend Request. Establish a request-scoped proof only when the HTTPS host and route match, the active conversation has no visible user/assistant turns, and the composer is available and empty. Bind the in-runtime per-Provider fresh-thread generation to the exact Backend Request ID. Arm Fetch/XHR request-body observation before submission and require an exact occurrence of the projected prompt in a same-origin POST body; do not log prompt or payload content. Bind DOM/SSE response observation and generated-media provenance to the same Request ID and fresh-thread generation. If route, empty surface, outbound body or capture identity cannot be proven, fail closed with no reuse or retry in the prior thread. Preserve WebKit login cookies and credentials; do not change Workspace execution authority. Source evidence: `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md`; local Flutter and live macOS WebView validation remain pending.

### COC-001 / T5 — Desktop lifecycle and UI correlation
Ensure New Chat creates a new Conversation; switching/opening a Chat restores its transcript and ID; project workspace requests carry the explicit Project ID; Provider Panel defaults to Ephemeral scope. Surface typed isolation failures without silently retrying in an old Provider thread.

### COC-001 / T6 — Regression and acceptance
Add Backend API/RequestWorker/ExecutionEngine tests, Flutter bridge/widget tests and supported live WebView acceptance. Execute local tests and static checks on the developer machine. Validate two Chat IDs, two Project IDs, Chat-vs-Project separation, Ephemeral Provider Panel isolation, Provider switching, stale response rejection, deletion independence, cancellation and outbound mismatch. Record exact commands and evidence in `docs/history/VALIDATION_LOG.md`.

### COC-001 / T7 — Documentation and release gate
Synchronize Conversation Memory, Provider, Desktop Bridge and System Architecture docs; update Project Context, Current Phase, Changelog and root index. Do not mark accepted until local Backend + Desktop checks and live WebView acceptance pass.

## 10. Acceptance criteria

The contract is accepted in implementation only when all of the following are demonstrated:

1. Chat A cannot read Chat B context, including after app restart and conversation switching.
2. Project A cannot read Project B context; Project requests never resolve another/default ProjectContext.
3. Conversation-owned requests do not read/write ProjectContext; Project-owned requests do not read ConversationStore; Ephemeral requests read neither.
4. Provider Panel requests cannot inherit the prior browser conversation, prior Provider turn, default project history or another Provider's state.
5. Each supported WebView Provider request uses a fresh isolated thread/generation and captures only its own response.
6. A failed isolation or outbound-prompt check fails closed with no stale-thread fallback.
7. Provider switching preserves MYAGENT owner context while not importing the previous Provider's remote conversation.
8. Conversation deletion and Project deletion remain independent and cannot be undone by stale in-flight writes.
9. Existing ActionProtocol → ActionValidator → ActionExecutor, cancellation, timeout and exactly-once execution invariants remain intact.
10. Backend tests, Flutter tests/analyzer and supported live WebView acceptance are run locally and recorded with exact evidence. Documentation-only/source-review status is not acceptance.

## 11. Out of scope

- Automatic summarization or semantic long-term memory extraction.
- Cross-Conversation user profile memory.
- Automatic Chat-to-Project or Project-to-Chat memory synchronization.
- Deleting remote Provider-side chat history.
- Changing Provider credentials, login persistence or capability profiles except where needed to establish isolated request dispatch.
- Changing Workspace mutation authorization or Action execution semantics.

## 12. Current status

**T1 COMPLETE; T2 source implementation and focused local validation COMPLETE; T3 source implementation and focused local validation COMPLETE; T4 source implementation COMPLETE / local validation PENDING.** T2 adds typed Request owner identity and explicit Ephemeral/Project/Conversation admission. T3 centralizes bounded Conversation prompt projection, exact ProjectContext selection and transient Conversation/Ephemeral execution metadata; it also binds the projected provider prompt to response-only Conversation scope and keeps it out of durable Request metadata. T4 adds per-request canonical new-thread navigation, request/generation-bound outbound prompt verification and response-capture fencing for the five supported cloud WebView Providers. T4 Flutter validation, live authenticated WebView acceptance, Desktop lifecycle acceptance and full COC-001 acceptance remain OPEN. Evidence: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`, `docs/history/COC-001_T3_CONTEXT_PROJECTION.md`, `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md`, and `docs/history/VALIDATION_LOG.md`.

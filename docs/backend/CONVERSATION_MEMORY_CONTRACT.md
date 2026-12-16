## COC-001 / T3 — Backend context projection enforcement (2026-12-03)

The Backend uses the persisted Request MemoryOwnerScope as the single context-selection authority:

- A Conversation-owned response-only CHAT/QUESTION turn may receive a bounded 12,000-character transcript projection from the exact ConversationStore ID. The returned conversation identity, 12,000-character budget accounting, message shape and complete/partial eligibility are checked; a missing, malformed or mismatched projection fails closed.
- TASK/PROJECT execution intents do not receive Chat transcript history. Project and Ephemeral scopes do not query ConversationStore.
- ExecutionEngine resolves ProjectContext only for the exact Project owner. Conversation and Ephemeral Requests use request-local transient execution metadata and never resolve the process-wide/default ProjectContext.
- RequestWorker forwards the immutable owner scope to ExecutionEngine. Owner/project/persistence mismatches fail closed.
- A projected provider prompt is transient and separate from the original Request prompt, routing/capability selection, event metadata and response envelope. It is accepted only for response-only Conversation scope.
- Multi-Provider aggregation uses the same bounded prompt and owner projection as single-Provider dispatch. Project telemetry remains in the exact ProjectContext; Conversation/Ephemeral telemetry remains transient. Response-only aggregation does not write Project task/provider history or execute returned Action proposals.

Implementation: backend/agent/context/memory_context_projection.py, TaskRunner, RequestWorker and ExecutionEngine. Regression source: backend/tests/test_memory_context_projection.py, test_request_worker_context_scope.py and test_execution_engine_context.py. Detailed scope and commands: docs/history/COC-001_T3_CONTEXT_PROJECTION.md.

**Validation:** source implementation is committed on main; developer-local unittest, Ruff, compileall and diff-check are PENDING. This does not claim Desktop, Flutter or live WebView acceptance.

---

## COC-001 extension — Provider-side thread isolation (2026-12-03)

This contract remains the canonical Backend definition for ConversationStore and ProjectContext ownership. Its existing rules are extended by ADR-131 and `docs/protocols/CONTEXT_OWNERSHIP_AND_PROVIDER_ISOLATION_CONTRACT.md` to cover the third, Ephemeral request scope and remote WebView Provider threads:

- A request with `conversation_id` remains Conversation-owned and MUST NOT read/write ProjectContext.
- A Project-scoped request uses only its explicit, validated, existing Project ID; a missing Project ID never falls back to the process-wide default ProjectContext.
- A Provider-panel request is explicitly admitted as Ephemeral and receives no durable Conversation or Project context.
- The generic Task API resolves omitted owner IDs to Ephemeral, validates Project ID existence when supplied, and rejects simultaneous Conversation and Project IDs. Request state persists the canonical `{kind, owner_id}` owner value; RequestWorker selects durable ProjectContext only for the exact Project owner.
- RequestWorker passes no Project ID and disables ProjectContext persistence for both Conversation and Ephemeral requests.
- Provider identity/session and browser-side remote threads do not own MYAGENT memory. Every independent WebView dispatch must use a fresh isolated remote thread/generation and correlate outbound verification and response capture to the same Request ID; otherwise it fails closed.
- Provider-service remote history is outside MYAGENT's deletion guarantees.

Implementation tasks and acceptance criteria are maintained in COC-001. T2 wires the owner identity through the existing TaskRunner/RequestWorker path without introducing a parallel execution path or changing the Action execution boundary. Source evidence and validation boundary: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`.

# Conversation Memory Contract

# Conversation Memory Contract


## Conversation-owned execution metadata routing (2026-12-02)

A Request carrying a non-null `conversation_id` is a main-screen Chat turn. `RequestWorker` passes `persist_project_context=False` to `ExecutionEngine` for that Request. The Engine uses a request-local, non-persistent execution-metadata context instead of resolving or writing any `ProjectContext`. This applies independently of Provider identity and independently of whether the normal Provider/Action execution lifecycle is used.

This is deliberately not semantic intent classification: it does not convert an execution request into a response-only request, bypass ActionProtocol/ActionValidator/ActionExecutor, or change the cloud Provider's normal `execution` transport contract. Conversation transcript/context remains owned by the exact Conversation ID. A request without a Conversation ID is Project-owned only when it carries an explicit validated Project ID; otherwise it is Ephemeral and does not resolve or persist ProjectContext. The focused regression sources are `backend/tests/test_request_worker_context_scope.py` and `backend/tests/test_execution_engine_context.py`; local validation is pending.


**Status:** Backend owner admission (T2) and context projection (T3) are implemented in source; T2 focused local validation is PASS, while T3 developer-local unittest/Ruff/compileall validation remains PENDING. Desktop/Flutter and live WebView acceptance remain separate gates. Phase 25.7 remains OPEN / NOT ACCEPTED.

## Boundary

Conversation transcripts are separate from ProjectContext, task history, provider connection sessions, and the existing mission/task/provider memory store. This contract does not create a parallel agent execution path. Existing task execution remains on FastAPI → Agent Core / TaskRunner → Provider Router.

## Deletion lifecycle hardening (2026-12-02)

Deleting a Conversation removes its single Conversation-ID transcript file; context assembly, transcript reads and subsequent message appends then return not-found rather than reusing prior messages. No Provider-owned memory is involved.

Deleting a Project now runs through the ExecutionEngine's project-context lifecycle lock. The cached ProjectContext is invalidated before the durable Project record is removed, and new context resolution cannot reload the record until deletion completes. A stale in-flight reference may finish its computation but cannot persist or recreate the deleted Project context. Workspace files remain outside this deletion boundary and are preserved.

Focused regression source covers Conversation context becoming unavailable after deletion and stale cached ProjectContext writes being fenced. Local validation is pending; this change is not yet accepted as validated.

## API

- POST /api/v1/conversations — create a conversation with stable ID.
- GET /api/v1/conversations — list non-archived conversations by default; bounded pagination.
- GET /api/v1/conversations/{id} — explicitly open and return transcript.
- PATCH /api/v1/conversations/{id} — rename.
- POST /api/v1/conversations/{id}/archive — archive/unarchive.
- DELETE /api/v1/conversations/{id} — delete transcript.
- POST /api/v1/conversations/{id}/messages — append user/assistant/system message with status.
- POST /api/v1/conversations/{id}/context — assemble recent completed/partial messages within a character budget.

## Persistence and isolation

Records are stored in data/conversations/{conversation_id}.json. Writes use a temporary file and atomic replacement. IDs are server-generated UUID hex strings and validated before path use. Context is loaded only for the requested conversation ID; there is no implicit cross-conversation or project-context inheritance. Failed/cancelled/pending messages remain in transcript but are excluded from model context. Context assembly takes newest eligible turns first and respects a bounded character budget.

## Terminal persistence and validation gate

The task endpoint accepts an optional `conversation_id`, allocates one `request_id` for the user turn and Runner request, and stores the user message as `pending`.
Task submissions with a supplied Conversation ID validate the ID format and existence before dispatch. A malformed ID returns `invalid_request`; a missing Conversation returns `not_found`. The user-message append result is also checked so a Conversation deleted between lookup and append is not dispatched as if transcript correlation succeeded.
 `TaskRunner` assembles bounded transcript context only after the local intent boundary definitively classifies a Conversation-owned request as response-only CHAT/QUESTION; TASK/PROJECT execution intents do not receive Chat transcript history. The exact Conversation ID defines memory ownership and does not classify the request or choose its Provider/Action execution route. `RequestWorker` forwards the persisted owner scope to `ExecutionEngine`, which prevents ProjectContext reads/writes for Conversation/Ephemeral turns and resolves only the exact ProjectContext for Project-owned turns. A request without a Conversation ID is Project-owned only when it carries an explicit validated Project ID; otherwise it is Ephemeral. Desktop creates a new Conversation, passes its ID with submissions, and can list/open saved transcripts.

Terminal transcript persistence is currently triggered by task status polling and cancellation handling. It uses request-ID/role idempotency in `ConversationStore`. Source review identified and corrected an envelope mismatch: `TaskRunner.get_status()` exposes the stored response under `data`, while the persistence helper previously read only `response`; it now accepts both shapes. This correction has a focused regression test, but the test has not been run locally. Exactly-once behavior under concurrent processes, process restart, storage errors, and all terminal lifecycle branches still requires validation.

## Validation

Local Python tests, API contract tests, Flutter formatter/analyzer/widget tests, and live Desktop E2E have not been run in this environment. Do not claim end-to-end acceptance from source review alone. Phase 25.7 remains OPEN / NOT ACCEPTED.


## Desktop/task lifecycle integration (2026-10-22)

`POST /api/v1/task` accepts optional `conversation_id`. When present, the backend validates the conversation, allocates a request ID, and records the user message as `pending` with that correlation ID before submitting through the existing `TaskRunner` path. Terminal status polling and cancellation finalize the correlated user message and append one assistant terminal message; `ConversationStore` deduplicates assistant writes by request ID and role. The request-to-conversation lookup is transcript-backed, so no separate in-memory conversation registry is required.

After `ApplicationIntentIntegrationBoundary` definitively classifies a request as CHAT/QUESTION, `TaskRunner` may prepend bounded transcript context (12,000 characters) to the response-only provider prompt. TASK and PROJECT do not receive transcript history and retain the existing task/project execution path. The current Desktop UI creates conversations, sends their ID with task requests, and offers a history picker with transcript viewing.

Validation status: code and focused regression test were updated, but local Python tests, Flutter formatting/analyzer/widget tests, and live desktop E2E have not been run in this environment. This integration is therefore not accepted as fully validated. 

## Ownership correction — Project and Conversation context isolation

**Decision:** A Provider is an execution endpoint and MUST NOT own or persist conversation/project memory. Main-screen Chat history is owned by the exact Conversation ID and stored in `data/conversations/{conversation_id}.json`. Deleting a Conversation deletes its transcript and therefore its future context. Project execution history is owned by the exact Project ID and stored through `ProjectContext` under `data/projects/{project_id}.json`.

The ExecutionEngine now resolves its durable context by the incoming `project_id`, rather than using one process-wide default ProjectContext for every project. CHAT/QUESTION response-only requests, including multi-Provider response aggregation, do not create or update Project task-history entries and do not return unrelated Project context in their response envelope. Response-only multi-Provider output is never sent through the action-execution path; any returned action proposal is rejected. Their prior-turn context is assembled only from the supplied Conversation ID. Project/task execution continues to update the owning Project context. Provider selection does not select a memory namespace.

The production-wide ContextEventListener subscription was removed because it previously wrote Provider/action events from every request into the single default Project context. ExecutionEngine now records the corresponding project-scoped provider/action metadata through the context selected for that execution.

**Validation:** Regression source added for cross-project isolation and response-only Chat exclusion. Local Backend tests have NOT been run for this change. Conversation deletion cascade remains bounded to the Conversation transcript store; no Provider-owned memory store is introduced.

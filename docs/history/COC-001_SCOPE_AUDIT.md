# COC-001 / T1 — Scope Audit

**Contract:** COC-001 — Context Ownership and Provider Isolation  
**Decision:** ADR-131  
**Audit status:** COMPLETE — source inventory and call-graph review  
**Implementation status:** T1 documentation only; T2 not started  
**Audited branch:** main  
**Audit baseline commit:** 931c2d5fcb5cc6ccc4b5ab6d1807c689014af438  
**Date:** 2026-12-03

## 1. Executive result

The repository already has meaningful separation between Main Chat transcripts and project execution history, but the ownership model is incomplete at request admission and the cloud WebView boundary.

**Confirmed contract violations / gaps:**

1. **Provider Panel cloud send is not Ephemeral.** Desktop sends only a prompt field to POST /api/v1/providers/{provider}/send. Backend creates a Request without conversation_id and submits it to RequestWorker with project_id="default". RequestWorker disables ProjectContext persistence only when the Request state contains a Conversation ID. Therefore this path enters the default ProjectContext path. This is the direct source-level explanation for the default-project history visible in the supplied Provider Panel trace.
2. **The normal TaskRunner path also hardcodes project_id="default".** Conversation-owned Main Chat requests are protected by the RequestWorker Conversation-ID check, but unscoped requests are not distinguishable from Project-owned work and continue to use default ProjectContext.
3. **Request state has no canonical owner-scope field.** RequestStateManager.create accepts conversation_id and Computer Use identity fields, but not project_id or a typed Conversation/Project/Ephemeral owner. Worker receives project_id as a separate submission argument and infers only the Conversation exception from Request state.
4. **Task API does not admit Project ownership.** POST /api/v1/task validates optional conversation_id, but does not parse or validate project_id. MyAgentWorkspace's durable project execution is instead entered through the explicit Project resume/control-plane path.
5. **Cloud WebView thread reuse is not isolated per Request.** Desktop resolves the already registered controller by Provider ID, snapshots the existing page, and submits into that page's composer. It tracks a fresh DOM response baseline and request/capture generation, but the active generic send path does not create or switch to a fresh Provider-side conversation. Response freshness/correlation is not input-context isolation.

**Confirmed existing protections:**

- ConversationStore is separate from ProjectContext and stores transcripts under data/conversations/{conversation_id}.json.
- Main Chat sends the exact active Conversation ID through TaskService and Task API.
- Task API validates that Conversation ID and attaches the user turn to it.
- TaskRunner loads bounded prior-turn context only from that exact Conversation ID.
- RequestWorker sets persist_project_context=False for a Request with a Conversation ID; ExecutionEngine then uses _TransientExecutionContext.
- ExecutionEngine resolves ProjectContext instances by the explicit project_id, and ProjectContext persists under data/projects/{project_id}.json.
- Provider SessionStore persists connection metadata (Provider, connected state, login time, update time), not MYAGENT user/assistant transcript turns.
- Provider response capture is request-correlated. This does not isolate the remote Provider conversation itself.

## 2. Scope map and source call graphs

### 2.1 Main Chat — Conversation-owned

**Desktop entry:**
- desktop/lib/main.dart: active Conversation lifecycle and Conversation ID binding.
- desktop/lib/services/task_service.dart:264-300: queueTask builds the Task API payload and adds conversation_id when present.

**Backend path:**

    Main Chat
      → TaskService.queueTask(task, conversationId)
      → POST /api/v1/task
      → api/task.py:create_task
          validate exact conversation exists
          ConversationStore.append_message(user, pending, request_id)
          TaskRunner.run(conversation_id=...)
      → RequestStateManager.create(conversation_id=...)
      → TaskRunner loads ConversationStore.context(conversation_id, max_chars=12000)
      → RequestWorker.process
          sees Request state conversation_id
          persist_project_context=False
      → ExecutionEngine.execute
          _TransientExecutionContext (no ProjectContext persistence)
      → terminal Task reconciliation
          ConversationStore assistant turn, idempotent by request_id

**Source evidence:**
- backend/api/task.py:86-125, 221-240: Task API validates optional Conversation ID and builds TaskRunner arguments.
- backend/agent/task_runner.py:1271: Request is created with conversation_id; 1424-1437: bounded Conversation transcript context is loaded.
- backend/agent/execution/request_worker.py:151-212: Request state is read and Conversation-owned Requests disable ProjectContext persistence.
- backend/agent/execution/execution_engine.py:164-177: explicit false selects _TransientExecutionContext; response-only intent avoids task-history insertion.
- backend/agent/storage/conversation_store.py:42-50, 123-147, 217-250: transcript create/append/context assembly and bounded eligible-message selection.
- backend/api/task.py terminal persistence helpers: Request-to-Conversation correlation is resolved from the transcript and assistant terminal turns are appended idempotently.

**Assessment:** Conversation ownership is materially implemented for Main Chat. This is not proof of end-to-end acceptance; the existing focused regression source is present, while current local validation remains the developer's responsibility.

### 2.2 MyAgentWorkspace — Project-owned

**Desktop entry:**
- desktop/lib/screens/project_overview.dart:121-146: selected Project ID is passed to ProjectService for Resume Build and Project detail loading.
- desktop/lib/services/project_service.dart:77-110: Project detail and Resume Build URLs contain the explicit Project ID.

**Backend path:**

    MyAgentWorkspace / Project Overview
      → ProjectService.getProject(project_id)
      → GET /api/v1/project/{project_id}
      → Project manager / durable project control-plane detail

    Resume Build
      → ProjectService.resumeProject(project_id)
      → POST /api/v1/project/{project_id}/resume
      → api/project.py:resume_project(project_id)
      → TaskRunner.resume_project(project_id)
      → ProjectExecutionApplication / ProjectExecutionLoop

**Project memory storage:**
- backend/agent/context/project_context.py:8-20: ProjectContext is constructed with a Project ID and loads that ID from ContextStore.
- backend/agent/context/project_context.py:44-136: task/decision/file/provider event mutations are persisted through the same owning ProjectContext.
- backend/agent/storage/context_store.py:6-62: JSON-backed Project records are saved/loaded/deleted by Project ID under the projects storage root.
- backend/agent/execution/execution_engine.py:97-109: ExecutionEngine validates and caches ProjectContext by Project ID.
- backend/api/project.py:64-80, 227-232: Project detail and Resume Build are addressed by explicit Project ID.

**Assessment:** The dedicated MyAgentWorkspace project-control-plane/Resume Build path is explicitly Project-ID scoped. It is separate from the generic Task API; the generic Task API currently has no Project ID admission field. The full ProjectExecutionApplication/Loop and control-plane persistence remain their own project-owned stores, distinct from ConversationStore.

### 2.3 Provider Panel — Cloud direct-send path

**Desktop path:**

    ProviderPanel.runPrompt()
      → ProviderService.sendPrompt(provider, prompt)
      → POST /api/v1/providers/{provider}/send
          JSON body: { "prompt": prompt }

**Backend path:**

    api/providers.py:send_prompt
      → RequestStateManager.create(request_id, provider, prompt)
          no conversation_id
          no project_id / owner_scope
      → local ApplicationIntentIntegrationBoundary
      → (project-plan special case may create a durable Project and stop for review)
      → ordinary request:
          RequestWorker.submit(project_id="default", ...)
      → RequestWorker.process
          no conversation_id in Request state
          persist_project_context remains default True
      → ExecutionEngine._context_for_project("default")
      → ProjectContext("default") / data/projects/default.json

**Source evidence:**
- desktop/lib/screens/provider_panel.dart:1433-1517: cloud Provider Panel calls ProviderService directly.
- desktop/lib/services/provider_service.dart:103-125: POST body contains only prompt; no Conversation ID, Project ID or owner scope.
- backend/api/providers.py:232-243: direct Provider send creates Request state without a Conversation ID.
- backend/api/providers.py:355-363: ordinary direct send submits with project_id="default".
- backend/agent/execution/request_worker.py:211-212: only a Request state with a Conversation ID disables ProjectContext persistence.
- backend/agent/execution/execution_engine.py:97-109, 164-180: default ProjectContext is resolved and task history is started when persistence is enabled and intent is not response-only.

**Assessment:** **Confirmed COC-001 violation.** Provider Panel has no request-local Ephemeral owner scope and is implicitly attached to the default Project. Depending on the local semantic intent, Engine can read default context and can append/update task history. Even a response-only request currently resolves the selected ProjectContext before response-only branching; successful response-only output avoids task-history insertion, but that is not equivalent to no durable Project-context read. The supplied screenshot's context.project.tasks is consistent with the non-response-only/default path.

**Separate Local Provider branch:** ProviderPanel.runPrompt routes local GGUF and Ollama definitions through NativeInferenceService methods rather than the cloud /providers/{provider}/send route. The Provider Panel does not attach a Conversation ID or Project ID to those local calls either. Their native inference/request-scoped lifecycle is separate and must be included in T2/T6 only where it shares the COC memory contract; this audit does not infer that those calls write ProjectContext.

### 2.4 Generic Task API and TaskRunner

- backend/api/task.py:86-125 accepts optional conversation_id, validates it and attaches a pending user turn. The payload parser does not accept/validate project_id.
- backend/agent/core/request_state.py:67-80 stores conversation_id and Computer Use identity but has no project_id or typed memory_owner_scope.
- backend/agent/task_runner.py:1152+ is the generic TaskRunner entry. Its ordinary RequestWorker submission uses project_id="default" (line 1698). When a Conversation ID is in Request state, RequestWorker currently suppresses ProjectContext persistence, which is why Main Chat avoids that default.
- backend/agent/task_runner.py:971-982 also uses project_id="default" for Computer Use feedback continuation. This continuation reuses the original Request ID/state and therefore inherits the original Conversation ID guard; it is not evidence that the continuation should create a new Project memory owner.
- backend/agent/execution/request_worker.py:151-212 receives Project ID separately from Request state and has a binary rule: Conversation ID present → transient execution context; absent → persist ProjectContext.
- backend/agent/execution/execution_engine.py:97-109, 164-180 validates/caches by Project ID and selects durable or transient execution context from a boolean flag.

**Assessment:** Request admission does not yet express the contract's mutually exclusive Conversation / Project / Ephemeral owner. The current boolean Conversation exception plus a default Project ID cannot safely represent all three scopes. The missing Project ID on generic Task API is a separate integration decision for T2: project execution may remain on its dedicated ProjectExecutionApplication route, or a future explicitly Project-scoped Task API may be introduced under the contract; it must not be inferred from UI selection.

### 2.5 Provider connection state vs Provider-side remote conversation

**MYAGENT connection state:**
- backend/agent/providers/core/session_manager.py:7-64 caches Provider objects and persists connection metadata on attach.
- backend/agent/storage/providers/session_store.py:20-55 persists the Provider session record. The SessionManager writes Provider ID, connected flag and login time; this is not a user/assistant transcript store.

**Desktop WebView:**
- desktop/lib/services/webview_bridge_service.dart:614-678 resolves the already registered _controllers[provider] and reads the current page response snapshot before submission.
- desktop/lib/services/webview_bridge_service.dart:702-775 injects the current prompt into the existing page and records the existing assistant DOM baseline.
- The rest of the send lifecycle tracks the current Request ID, capture generation, outbound prompt verification and response provenance, then clears only the per-request capture/observer state. It does not establish a fresh Provider-side conversation for the next generic Request.
- backend/agent/execution/provider_bridge.py:484-510 sends the composed prompt to the same Provider session using provider.send(response_prompt, request_id); no MYAGENT Conversation ID or Project ID is used to select Provider memory.
- docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md:1-5 explicitly states that legacy fresh-conversation helpers are historical compatibility code and not the active generic request path.
- docs/protocols/PROVIDER_CONTRACT.md describes the generic output-only execution transport; request IDs are transport correlation, not remote thread identity.

**Assessment:** **Confirmed COC-001 gap.** The current capture generation is a freshness/provenance fence for the answer being read; it is not a fresh remote thread and does not prevent the Provider service from seeing previous turns in the same page conversation. The Provider Panel and Main Chat can also share the same Provider WebView/controller infrastructure, so Provider page state is not partitioned by MYAGENT Conversation ID.

## 3. Context/data ownership inventory

| Data | Current owner / store | Read/write path | T1 finding |
|---|---|---|---|
| Main Chat transcript | Conversation ID / ConversationStore | Task API + terminal reconciliation | Separate and ID-scoped |
| Chat prompt context | Exact Conversation ID | TaskRunner → ConversationStore.context | Bounded; no Project merge in this path |
| Project task/decision/file/provider history | Project ID / ProjectContext | ExecutionEngine → ContextStore | ID-scoped when explicit; generic paths still fall back to default |
| Project plan/TaskGraph/lifecycle | Project control plane | Project admission and Resume Build | Explicit Project ID path |
| Request lifecycle | Request ID / RequestStateManager | TaskRunner, RequestWorker, status/cancel | Execution metadata, not a memory owner; lacks Project/Ephemeral scope |
| Provider connection | Provider ID / SessionManager + ProviderSessionStore | attach/status/disconnect | Connection metadata only |
| Provider-side remote turns | Provider account + WebView page/thread | Persistent WebView controller and Provider composer | Remote memory remains reused; not partitioned by Conversation |
| Local Provider inference | Native inference request/runtime | ProviderPanel local branch | Separate path; no scope ID passed from Provider Panel |

## 4. Default/fallback call-site inventory

| Call site | Default behavior | Effect / qualification |
|---|---|---|
| backend/api/providers.py:355-363 | project_id="default" | **Direct Provider Panel root cause**; Request has no Conversation ID |
| backend/agent/task_runner.py:1696-1708 | project_id="default" | Generic TaskRunner path; Conversation guard protects Chat, unscoped requests remain ProjectContext-backed |
| backend/agent/task_runner.py:971-982 | project_id="default" | Computer Use feedback continuation; same Request ID/state and Conversation guard retained |
| backend/agent/context/project_context.py:11-12 | Constructor defaults to default | Convenient legacy default; must not be used as an implicit scope decision |
| backend/core/agent_container.py | Initial ProjectContext constructed for default | Seeds ExecutionEngine's ProjectContext cache; not itself a Provider-owned memory rule |

## 5. Existing regression coverage identified

| Test | Existing coverage | Missing coverage for COC-001 |
|---|---|---|
| backend/tests/test_conversation_store.py | Independent transcripts, bounded context, pending/failed filtering, idempotency, deletion | Cross-scope admission and Project/Ephemeral |
| backend/tests/test_request_worker_context_scope.py | Conversation disables ProjectContext; unscoped request preserves default ProjectContext | Ephemeral must disable ProjectContext; explicit Project must use only its ID |
| backend/tests/test_execution_engine_context.py | Project ID isolation, response-only history behavior, Conversation-scoped no-read/no-write | Explicit typed owner scope and Ephemeral |
| backend/tests/test_conversation_terminal_persistence.py | Request/Conversation correlation and terminal/restart persistence | Project/Ephemeral owner correlation |
| desktop/test/services/provider_service_test.dart | Direct send/status API shape and request ID validation | Scope is absent from send payload; no Ephemeral contract assertion |
| desktop/test/services/webview_bridge_service_test.dart | Provider session serialization, capture Request ID/generation, response provenance and host checks | No fresh remote thread creation/verification or stale-thread isolation acceptance |

The test files above were inspected as source. Their tests were **not executed** for this T1 audit.

## 6. Findings to carry into T2

### P0 — Provider Panel default ProjectContext inheritance

The direct cloud Provider Panel path supplies neither owner identity nor Ephemeral intent and hardcodes project_id="default". T2 must make Ephemeral an explicit, validated owner scope and ensure the Engine receives no durable ProjectContext for it. Do not solve this by deleting data/projects/default.json; existing data must be preserved.

### P0 — Remote Provider thread reuse

The same WebView page/controller is reused across requests. T4 must introduce Provider-specific fresh-thread creation (or a proven isolated execution surface), bound to Request ID/generation. A response capture baseline is insufficient. Unsupported Providers must fail closed rather than continue in a contaminated page thread.

### P1 — Owner identity absent from Request state

Add a typed, validated owner-scope identity at admission and carry it through RequestWorker and Engine. Conversation, Project and Ephemeral must be mutually exclusive. Avoid inferring owner from Provider ID, current UI selection, browser URL or default Project.

### P1 — Generic Task API has no Project ID

Decide and document whether Project-scoped generic Tasks remain prohibited and only ProjectExecutionApplication can execute Project tasks, or whether the Task API gains an explicit validated Project ID. Either way, no implicit default Project fallback is allowed for unscoped requests.

### P1 — Engine resolves ProjectContext before response-only branching

ExecutionEngine selects _context_for_project(project_id) at entry when persist_project_context=True, before it checks response-only intent. Response-only paths may avoid task-history writes, but this does not establish Ephemeral no-read semantics. T2/T3 should make context projection depend on the resolved owner scope, not on semantic intent alone.

### P2 — Internal feedback continuation default argument

The Computer Use feedback continuation reuses the original Request and Conversation ID guard, but still supplies the default Project ID argument. Preserve its Request/Session/Conversation identity and verify that it cannot become a new Project owner during T2/T6.

## 7. Recommended T2/T3/T4 sequencing

1. Introduce canonical typed MemoryOwnerScope (Conversation, Project, Ephemeral) at Backend admission and persist the validated identity with Request state.
2. Make Main Chat admission Conversation-owned; make Project execution admission Project-owned; make Provider Panel direct-send explicitly Ephemeral.
3. Reject simultaneous Conversation and Project IDs. Reject missing/invalid owner IDs for scopes that require them. Never silently coerce absent owner to default.
4. Refactor RequestWorker/ExecutionEngine so Ephemeral does not instantiate, read, return or persist ProjectContext; Project resolves only the exact Project ID; Conversation resolves only the exact Conversation ID.
5. Keep ProjectExecutionApplication/ProjectExecutionLoop and ActionProtocol → ActionValidator → ActionExecutor authority unchanged.
6. Implement fresh Provider-side WebView thread adapters separately in T4; do not treat Request ID/capture generation as a remote conversation ID.
7. Add route-level regressions for POST /api/v1/providers/{provider}/send, Task API owner validation, RequestWorker scope matrix, Engine context reads/writes, and bridge fresh-thread failure/correlation.

## 8. Validation boundary

- **Performed:** read-only source inspection on GitHub main; source call-graph tracing; line-level inventory; cross-check against COC-001, Conversation Memory Contract, Provider Contract and Desktop WebView Bridge documentation; test-source inventory.
- **Not performed:** local Backend unittest/pytest, Ruff, compileall, Flutter tests/analyzer, live WebView/macOS run, Git checkout/status/diff checks.
- **Reason:** this T1 work package is a source audit/documentation deliverable; this environment did not execute the developer's local repository/test environment. No test PASS or runtime acceptance is claimed.
- **No application source code changed.** No Conversation, Project or Provider records were read from runtime storage, deleted, migrated or rewritten.

## 9. T1 disposition

**T1 — Scope Audit: COMPLETE (source review).** The direct Provider Panel default-project fallback and remote WebView thread reuse are confirmed; Conversation/Project separation already exists in bounded parts of the Backend; owner-scope admission and Ephemeral handling are not implemented end-to-end.

**Next work package:** COC-001 / T2 — Canonical memory-owner admission.  
**Overall COC-001 status:** IN PROGRESS; implementation acceptance remains OPEN.

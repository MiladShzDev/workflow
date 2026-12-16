# Architecture Alignment Audit — Phase 25, Project Creation, Native Inference, and UI/UX

**Date:** 2026-10-22  
**Status:** AUDIT RECORDED — proposed sequencing decision; no implementation or acceptance claimed.

## Sources reviewed

- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
- `docs/00_PROJECT_CONTEXT.md`
- `docs/02_SYSTEM_ARCHITECTURE.md`
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `docs/roadmap/CURRENT_PHASE.md`
- `docs/protocols/PROVIDER_CONTRACT.md`
- `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`
- `docs/history/VALIDATION_LOG.md`

The current repository records Phase 25.7 as OPEN / NOT ACCEPTED. Recent entries include source-level changes with local Flutter tests/analyzer and live macOS E2E still pending, alongside a focused successful Tesla QUESTION regression. The focused pass does not close Phase 25.7. The roadmap says no subsequent Phase is currently defined and that a new phase must not be invented without a fresh bounded gap established by repository/code/contract evidence.

The Provider contract documents request-scoped classification and separate interactions for CHAT/QUESTION, TASK and PROJECT. PROJECT uses a dedicated planning interaction, request-correlated markers, plan validation and a durable admission boundary; project execution is not authorized by provider output and remains gated behind explicit Project Resume Build and the canonical ActionProtocol → ActionValidator → ActionExecutor path. The system architecture notes that `ProjectExecutionLoop` remains the sole project orchestration authority and that project lifecycle has its own canonical subflow.

The Native Inference contract is currently PROPOSED. It defines a provider/runtime capability, not a parallel agent/execution authority; proposes GGUF/llama.cpp first and Safetensors/ONNX only after validation; requires explicit model lifecycle, resource planning, bounded telemetry and Windows/macOS validation; and explicitly keeps WebView/bridge changes out of scope.

## Shared dependencies and architectural joins

1. **Presentation / interaction state:** Flutter must present chat, request classification outcome, provider/model selection, local-model lifecycle, project planning/review, task execution state, cancellation, errors and monitoring consistently. This is a cross-cutting UI contract, not a reason to duplicate backend authority.
2. **Backend API boundary:** model/system-profile/inspection/activation/download operations and request/task/project operations must follow existing FastAPI conventions, typed schemas, correlation identities and stable error semantics. The native API excerpts in project materials must be checked against actual source before implementation.
3. **Provider Router and provider identity:** API-key providers and local runtimes should be selectable/routable through the existing provider abstraction. Runtime adapters must not bypass routing or create a second agent pipeline.
4. **Request classification and response admission:** CHAT/QUESTION, TASK and PROJECT retain the existing isolated classification and dedicated follow-up interaction contracts. Local and API providers supply content/proposals; they do not independently determine execution authority.
5. **Project lifecycle:** Project planning, validation, durable admission, review/approval, task graph, dependencies and Resume Build continue to use the canonical Project Creation / ProjectExecutionLoop boundaries. The Native Inference engine is only one possible provider capability for these stages.
6. **Security and mutation boundary:** model/provider output remains untrusted. All workspace mutations continue through ActionProtocol → ActionValidator → ActionExecutor; project execution authority remains with the existing canonical loop.
7. **Lifecycle/correlation:** provider, model activation, generation, task and project states need distinct but correlated IDs; terminal-once semantics, cancellation and stale-event rejection must be consistent without conflating their state machines.
8. **Platform and resources:** the model manager needs platform capability and memory-plan results from the native service, but must not duplicate resource detection or infer that a model is runnable based on filename.
9. **WebView:** existing behavior and bridge remain out of scope for the native engine and must not be redesigned as part of this workstream.

## UI/UX prerequisite

**Decision:** before implementation of any new backend/runtime component represented in the proposed comprehensive architecture, establish and implement a coherent Flutter UI/UX shell aligned to that architecture. This is a sequencing gate, not permission to rewrite unrelated existing features or WebView internals.

The UI/UX work must begin with a source-based inventory of existing screens/routes/state/API bindings, then produce an approved information architecture, design system, screen/state matrix and navigation flow. Implement incrementally against existing backend contracts where possible; for not-yet-implemented capabilities, use explicit unavailable/disabled states rather than fabricated success. Preserve working behavior and the WebView bridge. UI implementation must be tested with the repository's Flutter test/analyzer commands and focused interaction tests; visual polish alone is not acceptance evidence.

Minimum UI areas to reconcile with the comprehensive architecture:
- Chat and response rendering, including loading/streaming/cancelled/error/empty states.
- Provider selection and API-key configuration with secrets kept out of ordinary configuration/logs.
- Local Model Manager: discovery/download progress/cancel, inspection, compatibility, resource estimate, activation/deactivation and actionable errors.
- Project planning/review and approval, task graph/status, Resume Build gate and failure/retry affordances consistent with the existing project contract.
- Settings, system/resource monitoring, accessibility, keyboard navigation, responsive desktop layouts and clear empty/loading/error states.

Visual goals: professional, consistent, accessible desktop UX; clear hierarchy and density, consistent spacing/typography/color/tokens, restrained motion, explicit focus/hover/disabled states, high-contrast readable content and responsive behavior. These are design goals; exact choices must be validated against the existing Flutter stack and repository conventions.

## Sequencing decision

Do **not** declare the Native Inference Engine a new numbered Phase yet. The canonical roadmap explicitly says the next Phase is NOT DEFINED and prohibits inventing one before a bounded gap is evidenced. This audit establishes a cross-cutting prerequisite and proposes the following order, subject to the repository/code inventory:

1. **UI/UX architecture and implementation slice first** — map current UI to the comprehensive architecture, define design system/navigation/screen states, then implement and validate the shell without changing WebView behavior.
2. **Phase 25.7 closure work remains separately governed** — resolve its existing acceptance checklist using actual source and validation evidence; do not use UI work or the focused Tesla pass to claim closure.
3. **Native inference foundation** — after UI/API seams are mapped, audit actual provider factory/router, model-management APIs, dependency/packaging constraints and platform support; implement GGUF vertical slice.
4. **Project/API provider integration and multi-format expansion** — use the existing request classification/project lifecycle contracts, then add Safetensors/ONNX only after evidence.
5. **Cross-platform validation and design acceptance** — focused tests, Flutter analyzer/tests, backend tests, live platform E2E, accessibility/visual review and performance benchmarks.

If the code inventory confirms that UI/UX work is a bounded independent deliverable, create a separately named workstream/batch under the roadmap's rules. Do not renumber or close Phase 25.7, and do not claim this audit itself created or activated a new Phase.

## Explicit non-goals

- No WebView/bridge rewrite or removal.
- No parallel project executor, task scheduler or Workspace mutation path.
- No claim that the Native Inference contract is implemented.
- No claim that Safetensors/ONNX or all models are supported.
- No Phase 25.7 closure based solely on this audit.
- No acceptance without executable validation evidence.

## Desktop source inventory — 2026-10-22

**Scope:** read-only source inventory of the current Flutter desktop/lib screen files, app shell and task/conversation service. This is not visual acceptance; no local source checkout, formatter, analyzer, or screenshot capture was available through this repository inspection.

### Existing routes/screens found in the current desktop/lib/screens directory

| Source | Current responsibility evidenced in source | Architecture area |
|---|---|---|
| agent_shell_navigation.dart | Floating navigation entry points for Projects, Providers and Task History; shared guard prevents concurrent route pushes | Desktop shell/navigation |
| project_overview.dart | Project detail, plan/task graph, execution, verification and observability sections; exposes existing project lifecycle evidence | Project & Task UI |
| provider_panel.dart | Provider management/configuration UI | Provider selection/configuration |
| task_history_viewer.dart | Recent task history and selection | Task status/history |
| task_execution_viewer.dart | Selected execution/result detail | Task execution/result rendering |
| workspace_explorer.dart | Workspace file listing and selected-file content | Workspace/context inspection |
| capability_profile_screen.dart | Provider capability evidence, manual override and probe controls | Provider capability management |
| metrics_panel.dart | Metrics panel | Monitoring (scope requires follow-up inspection) |

The primary shell is composed in desktop/lib/main.dart: AgentSidebar, TopBar, AgentHome, WorkspaceExplorer, optional TaskExecutionViewer, and StatusBar. Conversation HTTP operations are wrapped in TaskService; the main screen owns conversation selection and task polling state.

### Confirmed UI gaps and risks from source inspection

1. **Chat is still primarily a request composer, not a conversation surface.** AgentHome renders a prompt composer, backend/workspace status and active-task progress; it does not render the active conversation's message list or the terminal answer as a normal chat turn.
2. **Opening history does not restore the transcript into the main Chat surface.** openConversationPicker loads the selected transcript and displays it in a separate modal. It also changes activeConversationId, but AgentHome does not receive/render the transcript. The next prompt can therefore be correlated with a prior conversation while its prior turns are not visible in the active chat surface.
3. **Result presentation is detached from the chat conversation.** Task completion updates selectedExecution and a status snackbar; response data is not appended to a first-class in-window conversation timeline. This makes response-only answers and task/project outcomes harder to distinguish and revisit in context.
4. **Native Model Manager is not represented by a dedicated screen in the inspected screen directory.** A capability-profile screen exists, but source inventory does not establish local model discovery, download lifecycle, compatibility/resource estimates, activation or deactivation UI. Those capabilities must be checked against actual service/API implementations before adding controls.
5. **Settings and system resource monitoring are not confirmed as dedicated routes in the inspected screen directory.** metrics_panel.dart exists, but this inspection does not prove the comprehensive architecture's full real-time CPU/GPU/RAM/storage and runtime reporting is implemented.
6. **Responsive shell work remains only partially validated.** Recent compact navigation and composer overflow fixes have focused test evidence supplied by the developer, but formatter, analyzer cleanup, full-suite rerun and visual narrow/wide desktop acceptance remain outstanding. The reported analyzer output contains 110 lint/info findings, including one warning; it does not itself establish runtime failure.

### Next bounded UI implementation slice

Implement a first-class active Conversation surface before starting Native Inference Engine runtime work:

- Maintain a typed/presentation-safe list of messages for the selected conversation_id; load it when a conversation is opened and clear it only when New Chat succeeds.
- Render user and assistant turns in the main Chat pane with readable wrapping, selection/copy, empty/loading/error states and stable scrolling.
- Append the submitted user turn and reconcile the assistant turn from the authoritative persisted transcript after terminal completion; do not infer a successful answer from task status alone.
- Keep task/project lifecycle details in the existing execution/project views, linked to the originating conversation rather than duplicating execution authority in the UI.
- Add focused widget tests for transcript loading, New Chat isolation, failed/missing transcript handling, long messages and narrow window constraints. Run formatter, focused tests, analyzer and full tests in the developer environment; perform visual acceptance before marking the slice complete.

**Safety boundaries:** this slice is presentation and conversation-state integration only. It must not change Provider classification, TaskRunner/ProjectExecutionLoop authority, Workspace mutation, API contracts without a separate contract change, or WebView/Bridge behavior. Phase 25.7 remains OPEN / NOT ACCEPTED; Native Inference remains PROPOSED.

## Conversation surface implementation — 2026-10-22 (VALIDATION PENDING)

- Added `ConversationTimeline` for persisted user/assistant turns, plus empty, loading, error/retry states and selectable message text.
- History selection now loads the transcript into the main Chat pane instead of a modal.
- After task completion, refreshes the persisted transcript for the submitted conversation only when that conversation remains active, avoiding cross-chat result display.
- New Chat clears visible transcript state only after the server successfully creates the new conversation.
- Added focused widget tests for empty state, user/assistant turns, and loading/error retry states.
- Commits: main integration `31887ecf0574c8d1bb65dfbf1f162108b0d7021f`; selection isolation `5e65bc310fa479c9ece5e0368f23ad6a15bc50dc`; widget `992045b6b643f45752fa22bedb1fff7f2d1eaec3`; tests `45dc529752ce71086319a32f4076521bc21afb36`.
- Validation pending: Flutter format, focused widget tests, full Flutter tests, analyzer, and visual acceptance have not been run in the developer environment. Provider E2E remains deferred; Phase 25.7 remains OPEN / NOT ACCEPTED.
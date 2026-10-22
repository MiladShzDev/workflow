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

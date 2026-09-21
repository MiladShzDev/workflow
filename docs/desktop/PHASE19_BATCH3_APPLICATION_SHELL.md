# Phase 19 Batch 3 — Application Shell + Core Workflow UX

## Status

Implementation slice established: application-shell presentation state is now separated from the Flutter entry-point widget.

## Scope

Included:
- Dedicated AgentShellController for Desktop presentation state.
- Separation of shell state and interaction orchestration from desktop/lib/main.dart.
- Preservation of existing TaskService and WorkspaceService boundaries.
- Preservation of task submission, cancellation, task selection and workspace flows.
- Existing responsive composition retained as the first Batch 3 migration slice.

Excluded:
- Backend lifecycle changes.
- Provider/routing changes.
- Workspace authority changes.
- Action execution changes.
- Persistence redesign.
- New navigation semantics.
- Broad visual redesign beyond the Batch 2 design-system foundation.

## Presentation boundary

Stable Backend/API Contracts
→ Desktop Services
→ AgentShellController
→ AgentShell / Screen Composition
→ User Interaction

AgentShellController is presentation orchestration only. It does not own backend execution authority and does not directly mutate the filesystem.

## State classification

| State | Owner | Reason |
|---|---|---|
| connected | Shell controller | presentation connection indicator |
| sidebarCollapsed | Shell controller | shell layout state |
| workspace | Shell controller | current presentation context |
| selectedTask | Shell controller | current presentation selection |
| workspaceEntries | Shell controller | workspace presentation data |
| tasks | Shell controller | recent-task presentation data |
| openedFilePath / openedFileContent | Shell controller | current file presentation state |
| selectedExecution | Shell controller | selected execution detail |
| activeRequestId | Shell controller | current UI request tracking |
| taskRunning | Shell controller | presentation lifecycle indicator |
| TextEditingController | AgentShell widget | ephemeral text-input ownership |

Generation guards remain controller-owned because they protect presentation state from stale asynchronous responses.

## Acceptance criteria

- [x] AgentShell no longer owns service calls or shell lifecycle state fields.
- [x] Task and Workspace semantics remain behind existing services.
- [x] No backend/API contract changes.
- [x] No second execution/provider authority introduced.
- [x] Responsive shell composition remains behaviorally equivalent.
- [ ] Local Flutter analyze passes.
- [ ] Focused controller/widget tests pass.
- [ ] Full Flutter test suite passes.
- [ ] git diff --check passes.
- [ ] Real macOS desktop interaction/rendering validation passes.

## Next slice

After local validation, the next Batch 3 slice should extract shell navigation/screen composition into explicit presentation-level boundaries and migrate Home/Workspace/Execution surfaces onto the shared design-system primitives.

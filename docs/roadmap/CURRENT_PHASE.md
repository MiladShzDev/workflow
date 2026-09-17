# Current Phase

## Phase 11 — Product E2E Completion and Controlled Computer Use

**Status:** Phase 11 is active. The repository has already merged the Dynamic Provider Desktop lifecycle, runtime provider authentication lifecycle, Secret Store/native credential boundaries, and the cross-platform Computer Use execution boundary. macOS application lifecycle and screen observation are also merged. Guarded macOS input automation is implemented in PR #42 but is still awaiting executable CI evidence.

### Phase 11 Objective

Complete the product-level execution surface without weakening the canonical security boundary. The target is a bounded workflow in which MYAGENT can create or modify a project inside the selected Workspace, launch an allowlisted IDE, run an allowlisted process, observe results, and handle cancellation/failure while preserving immutable execution evidence and provider isolation.

### Completed Areas

- Dynamic persisted Provider definitions and Desktop Provider lifecycle.
- Provider/WebView runtime lifecycle hardening.
- Explicit Web Provider authentication lifecycle.
- Platform-neutral SecretStore abstraction and OS-native secret adapters.
- Runtime Provider credential resolution with secret-value isolation.
- Cross-platform Computer Use request/policy/adapter/engine contracts.
- macOS application launch/focus/close adapter.
- macOS screen observation with bounded capture and fail-closed permission behavior.
- Workspace Explorer manual file/directory create, edit/save, rename/move, delete and refresh through the existing WorkspaceService boundary.
- Task History metadata operations: rename, annotation, archive/unarchive and remove-from-history without deleting execution evidence.
- Bounded process execution for allowlisted `flutter` and `dart` commands with workspace containment, concurrency limits, timeout handling and process-group cancellation.
- Allowlisted macOS Android Studio project launch through the existing process boundary.

### Main Computer Use Commits

- `c201d296cfca4dbdc7fef18a49e5b7ae39627585` — cross-platform Computer Use execution boundary.
- `b9009f6103af8ea64450f181879a87fbbb47362a` — trusted macOS application adapter.
- `8e348645bc7906b209210ad76d08d185d8244882` — guarded macOS screen observation.

### PR #42 — Guarded macOS Input Automation

Head:
- `b4408c14c47905f2e11275798ec7d6bcc0afe3fa`

Adds:
- bounded `CLICK`
- bounded `TYPE_TEXT`
- allowlisted `PRESS_KEY`
- `osascript` argument-vector execution
- timeout/error handling
- no Accessibility permission bypass

Local validation already performed:
- input automation: **5/5 passed**
- screen observer: **2/2 passed**
- macOS application adapter: **4/4 passed**
- `python -m compileall agent`: passed
- `git diff --check`: passed

CI blocker:
- Backend run `35202282791` and Desktop run `35202282913` repeatedly terminate before the first executable workflow step.
- Exposed jobs have `steps=[]` and `logs_url=null`.
- Issue #43 tracks this CI infrastructure/evidence blocker.

No application-source change should be made speculatively in response to these pre-step/no-log failures.

### Product-Level E2E Requirements

1. Prove deterministic file creation/write semantics: requested content must reach the selected Workspace file.
2. Prove manual Workspace editing operations through the existing Local Agent/Action execution security boundary.
3. Preserve immutable execution/audit evidence while allowing history metadata management.
4. Expose guarded Computer Use only through explicit contracts and trusted adapters.
5. Prove a bounded project workflow: create project → open allowlisted IDE → run allowlisted process → observe result → cancel/fail safely.
6. Provider runtime must expose loading/ready/error/auth-required states and user-driven login where applicable.

### Phase 10 Release Gate

Phase 10 implementation is complete, but its release/closure gate remains separate from Phase 11:

- current-main Backend CI must execute its workflow steps and pass;
- current-main Desktop CI must execute its workflow steps and pass;
- any real step-level failure must be fixed from concrete evidence;
- pre-step/no-log CI failures must not drive speculative source changes.

### Phase 11 Guardrails

- Provider must not directly mutate Workspace.
- All Workspace mutation remains behind `Local Agent → ActionProtocol → ActionValidator → ActionExecutor → Workspace`.
- Provider output remains untrusted.
- Computer Use adapter selection is trusted application configuration, not provider-controlled input.
- OS actions are allowlisted and parameter-bounded.
- Process execution remains non-shell, allowlisted, workspace-contained, bounded and cancellable.
- Secrets are never persisted, serialized, logged or returned in action results.
- Destructive operations require explicit policy/confirmation.
- No Phase 11 slice is complete without focused validation and repository evidence.

### Current Next Action

First, obtain executable CI evidence for PR #42 and resolve any concrete step-level failure. In parallel, continue repository-backed product E2E hardening for the bounded project workflow. The next implementation slice must be derived from an actual missing contract/test/evidence, not from assumptions.

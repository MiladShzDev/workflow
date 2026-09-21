# Phase 20 — Application Shell Presentation Boundary

## Status

This implementation was originally prepared as former Phase 19 Batch 3. Following the Phase 19 scope realignment on 2026-09-21, it is reassigned to the Phase 20 UI/UX workstream.

## Scope

Extract Desktop application-shell presentation state and shell interaction orchestration into `AgentShellController` while preserving the existing backend/API and execution boundaries.

Included:
- presentation state extraction from `AgentShell`;
- shell interaction orchestration through the existing services;
- generation guards for asynchronous presentation updates;
- focused controller regression coverage;
- responsive composition preservation.

Excluded:
- backend/API contract changes;
- provider/routing authority changes;
- Workspace mutation authority;
- Action execution changes;
- persistence changes;
- new execution semantics;
- broad visual redesign.

## Validation

Acceptance requires:
1. `cd desktop && flutter analyze`
2. `cd desktop && flutter test test/app/agent_shell_controller_test.dart`
3. `cd desktop && flutter test`
4. `cd desktop && git diff --check`
5. real macOS rendering and interaction validation covering task submission, cancellation, recent task, workspace/file interaction, sidebar behavior and execution presentation.

The implementation must not be merged solely from source inspection or test source review.

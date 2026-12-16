# Phase 19 — Batch 3: App Shell and Task Composer UX

**Status: IMPLEMENTATION STARTED — VALIDATION PENDING**

## Scope of this slice

This first implementation slice improves the shared Material 3 theme and the primary task-entry surface. It is intentionally bounded and does not change backend contracts, request classification, provider routing, project admission, task execution authority, Workspace mutation, or WebView/Bridge behavior.

## Implemented

- Expanded the canonical Material 3 dark theme with semantic surface levels, consistent typography roles, accessible minimum button targets, clearer input focus/error states, and shared styling for cards, tooltips, dialogs, snackbars, navigation rail, progress indicators and scrollbars.
- Reshaped `AgentHome` into a focused task composer with stronger hierarchy, bounded desktop content width, improved spacing, clearer backend connectivity status, and a unified input/action surface.
- Kept the existing `onSend`, `onCancel`, backend status, workspace opening, and active-task progress callbacks as the source of behavior. The UI does not create or infer task lifecycle states.

## Explicit non-goals

- No WebView/Bridge changes.
- No new provider/model/project backend capability.
- No change to the canonical Project Creation admission or `ProjectExecutionLoop` boundaries.
- No claim of completed redesign across every screen.
- No test/analyzer/visual acceptance is claimed until commands are executed in the repository environment.

## Required validation

Run formatter, Flutter analyzer, existing Flutter tests and focused task-composer/widget regressions in the project environment. Verify the shell at minimum and wide desktop window sizes, keyboard submission/focus behavior, connected/offline state, task-running/cancel behavior, and the existing WebView route/bridge. Record exact commands and outcomes in `docs/history/VALIDATION_LOG.md` after execution.

## Follow-up slice — shared visual language on Projects

- Replaced hard-coded text contrast colors in `ProjectOverviewScreen` with the canonical `MyAgentTokens` semantic text colors. This keeps project metadata, lifecycle labels, section headings and empty states aligned with the shared desktop palette while preserving the Projects information architecture.
- Project API calls, selection, error handling, and the explicit `Resume Build` gate are unchanged.
- Commit: `4c802d872ed2997077a2240bbbef749b74ebfb34`.
- Validation remains pending: no Flutter formatter, analyzer, widget test or visual desktop run was executed in this environment.

## Next

Audit the existing request/chat UI and backend contracts before implementing a dedicated conversation experience. Continue to preserve existing routes and backend lifecycle semantics.


## Conversation history integration (2026-10-22)

The Desktop Chat now uses the conversation API for New Chat, loads a bounded recent-conversation list, opens a saved transcript for review, and sends the active `conversation_id` with task submissions. This is transcript/history integration; it does not modify WebView or Bridge. Flutter format, analyzer, widget tests, and live desktop E2E remain unrun, so UI validation is pending.

## Responsive app-shell navigation follow-up (2026-10-22)

- The top-level navigation now switches to icon-only controls on narrow windows while preserving tooltips and stable widget keys.
- Project, Provider, and Task History routes now share one route-open guard, preventing competing navigation pushes from the floating shell controls.
- Added a narrow-window widget regression test for the compact navigation presentation.
- Implementation commit: `ef85794bfa880803de80b80e6f7666feda238369`; test commit: `03ee822f750683c0ed8224058f4737697e37e309`.
- Flutter format, focused widget tests, analyzer, and visual desktop acceptance have **not** been run for this follow-up. Validation remains pending; no provider/runtime or backend behavior changed.

# Phase 19 Batch 2 — Design System Foundation

## Scope

- centralize Desktop visual tokens;
- establish a reusable Material 3 theme;
- establish presentation-only lifecycle vocabulary;
- add reusable surface, section-label and lifecycle-status primitives;
- integrate the foundation into the existing Desktop entry point;
- enforce a minimum usable native macOS Desktop window size.

## Changed implementation

- `desktop/lib/design_system/myagent_tokens.dart`
- `desktop/lib/design_system/myagent_theme.dart`
- `desktop/lib/design_system/myagent_components.dart`
- `desktop/lib/main.dart`
- `desktop/macos/Runner/MainFlutterWindow.swift`
- `desktop/test/design_system/myagent_theme_test.dart`

## Architectural constraints preserved

No backend/API contract, execution semantics, provider authority, Workspace mutation, routing, verification/recovery, persistence or orchestration authority changed.

The native window-size boundary is a Desktop presentation/usability safeguard only. The minimum window size is 1180 × 720 logical pixels, while resizing remains available above that boundary.

## Validation

Local validation was completed from the developer checkout.

| Command / Check | Result |
|---|---|
| `cd desktop && flutter analyze` | PASS — No issues found |
| `cd desktop && flutter test` | PASS — 173 tests passed |
| `cd desktop && flutter test test/design_system/myagent_theme_test.dart` | PASS — 3 tests passed |
| `git diff --check` | PASS — no output |
| Real macOS Desktop rendering at representative normal size | PASS — shell and design-system surfaces rendered correctly; no visible clipping/overflow |
| Real macOS Desktop rendering at enforced minimum size | PASS — window remained usable at 1180 × 720 logical pixels |
| Attempt to resize below 1180 × 720 | PASS — native minimum boundary prevented undersized window |
| Resize above minimum size | PASS — larger window sizes remained available |

The earlier narrow-width Flutter test overflow in `StatusCard` was corrected before final validation. The final full Flutter suite passed.

## Status

**PASS — Batch 2 implementation and acceptance validated locally.**

The batch is ready for merge. The native window-size boundary remains presentation-only and does not change backend, execution, provider, Workspace or lifecycle authority.

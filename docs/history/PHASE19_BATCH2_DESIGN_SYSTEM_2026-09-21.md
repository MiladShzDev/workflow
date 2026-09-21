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

Local Flutter validation is required before Batch 2 is accepted as PASS.

Required commands from the developer checkout:

```bash
cd desktop
flutter analyze
flutter test
```

Focused command:

```bash
cd desktop
flutter test test/design_system/myagent_theme_test.dart
```

Source-level checks:

```bash
git diff --check
```

Real desktop rendering must be checked at both the representative normal window size and the enforced minimum window size. The manual check must confirm that resizing cannot reduce the window below 1180 × 720 and that the shell remains usable at that boundary.

## Status

Implementation complete on `phase19-batch2-design-system`. **Acceptance pending local validation evidence for the minimum native window boundary.**

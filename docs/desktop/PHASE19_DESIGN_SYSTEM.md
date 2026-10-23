# Phase 19 — Desktop Design System Foundation

## Status

Batch 2 establishes the first product-wide Flutter design-system foundation. The implementation is presentation-only and does not add execution, provider, Workspace, routing, verification, recovery or persistence authority.

## Boundary

`Stable Backend/API Contracts → Desktop Presentation → Design System / App Shell / Screen Models → User Interaction`

The design system sits inside Desktop Presentation. It consumes no backend authority and defines no backend lifecycle behavior.

## Foundation

### Tokens

`desktop/lib/design_system/myagent_tokens.dart` is the canonical source for:

- product colors and semantic color roles;
- spacing scale;
- corner radii;
- desktop shell dimensions;
- focus and motion durations;
- presentation vocabulary for lifecycle states.

### Theme

`desktop/lib/design_system/myagent_theme.dart` provides the canonical Material 3 dark theme:

- typography hierarchy;
- semantic color scheme;
- input decoration;
- filled/outlined buttons;
- icon buttons;
- list tiles;
- focus treatment.

### Reusable primitives

`desktop/lib/design_system/myagent_components.dart` currently provides:

- `MyAgentSurface`;
- `MyAgentSectionLabel`;
- `MyAgentStatusPill`.

These primitives are intentionally presentation-only.

## Lifecycle presentation

`MyAgentLifecycleState` is a UI presentation vocabulary only. It maps already-defined product lifecycle concepts to stable labels and semantic colors. It must not be used to make execution decisions or to synthesize backend state.

## Desktop window sizing

The macOS Desktop shell enforces a minimum native window size of **1180 × 720 logical pixels** through `MainFlutterWindow.swift`.

This boundary is a presentation/usability safeguard:

- the user may resize the window freely above the minimum;
- the window cannot be reduced below the minimum usable composition size;
- an initially undersized frame is clamped to the minimum dimensions;
- no backend, execution, provider, Workspace or lifecycle behavior is affected.

The minimum dimensions must be validated on a real macOS Desktop run, including a manual attempt to resize below the boundary and a check that the main shell remains usable at the minimum size.

## Integration

The existing Desktop entry point now consumes `MyAgentTheme.dark` and the shared shell tokens. Existing task submission, cancellation, workspace access and execution selection logic remain unchanged.

This batch does not attempt the broader screen redesign; that belongs to later Phase 19 batches.

## Visual refresh (ink and teal-glow theme)

The palette, component themes and shell chrome were restyled to an "ink-black with teal glow" look: near-black surfaces, translucent glass panels, pill and circular controls, an iridescent orb mark and a bottom radial glow.

- `MyAgentTokens` gained glass, backdrop, inset-surface and large/pill radius tokens; borders are now translucent white hairlines.
- `MyAgentBackdrop`, `MyAgentGlass` and `MyAgentOrb` were added to `myagent_components.dart`. They are decorative only and hold no state or behavior.
- Secondary screens (Projects, Settings, Task History, Capability Profile) render over the same backdrop; hard-coded neutral greys were mapped to tokens.
- The home composer Send/Cancel actions are now round icon buttons. Their callbacks, enabled state and Tooltips ('Send', 'Cancel') are unchanged.

This refresh is presentation-only: no backend, lifecycle, routing, provider or Workspace behavior changed, and no widget keys, tooltips or callbacks were removed.

## Next

Batch 3 will use the foundation to reshape the application shell and core workflow presentation without moving backend authority into the UI.

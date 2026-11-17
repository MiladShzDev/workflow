# Unified Chat Model Selection — Desktop Design

**Contract:** `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`
**Decision:** ADR-085
**Status:** Contract, picker, conversation-scoped selection, capability fail-closed rules and focused widget coverage committed on `main`; local Flutter validation and macOS visual QA pending.

## Information architecture

The Composer owns three model-selection surfaces:
1. **Add Model action** — a compact outlined action in the existing Composer toolbar.
2. **Specialty picker dialog** — searchable, scrollable groups. Sections are stable even when empty. Each model row shows its display name, provider/local marker, capability summary and whether this Chat build can execute it.
3. **Selected model rail** — wrapping specialty-coloured chips below the prompt field and above attachment/image controls. The active model is visually stronger and drives the next ordinary message; other chips remain selected but inactive.

## State ownership

`AgentShell` owns the enabled Provider inventory, selected Provider ID set and one active Provider ID. `AgentHome` receives immutable values and callbacks. The dialog owns only transient search text and temporary presentation state. Provider selection is not persisted in global Provider definitions.

## Classification

Use canonical Provider capability IDs. One Provider can be displayed in multiple specialty sections; its stable Provider ID prevents duplicate selection. Unknown capabilities do not imply support. Local GGUF auxiliary projector files remain excluded by the existing artifact policy.

## Execution compatibility

The current ordinary message path still dispatches one selected Provider. Existing image generation remains on its exact local image model path. Image understanding continues through the current attachment policy. Speech, audio, video and embeddings groups remain unavailable until their request/response and adapter contracts exist. Computer Use remains separate.

## Visual language

- Dark raised modal surface with a subtle border and low-opacity backdrop.
- Specialty accents from the Chat Model Selection Contract.
- Selected chip: 1 px accent outline, restrained accent shadow, specialty icon/label and close affordance.
- Active chip: stronger outline/glow plus selected semantics; not colour-only.
- Model rows have clear hover/focus/selected/disabled states.
- Chips wrap on narrow widths; dialog content scrolls independently.

## Interaction/state matrix

| State | Picker | Chips | Send |
|---|---|---|---|
| Loading providers | Add action disabled with loading feedback | Existing valid selection retained | Disabled until active Provider exists |
| No enabled Providers | Empty guidance with Settings route hint | Empty | Blocked |
| Enabled Providers, no supported capability | All specialty sections shown with unavailable explanations | Empty | Blocked |
| Models available | Search and specialty groups | Added models shown once per selection | Requires one active model |
| Multiple selected | Add remaining models; selected rows marked | One active chip, others inactive | Sends only to active model |
| Request running | Add/activate/remove disabled | Stable snapshot | Existing cancel lifecycle retained |
| Provider removed/disabled | Refresh removes stale model | Stale chips removed | Active cleared; explicit reselection required |

## Out of scope

No Backend routing, Provider schema migration, model runtime installation, STT/TTS/audio/video/embedding inference, automatic model selection, multi-provider fan-out, or Computer Use changes.

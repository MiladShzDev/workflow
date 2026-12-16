
## 2026-11-30 — Neon frame and wave intensity refinement (LOCAL VALIDATION PENDING)

- Add a 1.4 px rounded (14 px radius) border around the transparent image-generation loader, using `MyAgentTokens.primaryBright` and a matching soft glow.
- Increase dot-wave phase rates by approximately 30%; preserve the monotonic, non-resetting elapsed-time ticker.
- Increase glow blur and opacity without changing runtime progress or glass transparency.
- Verify border radius/color in the focused widget test. On macOS, visually inspect the frame, neon intensity, edge clipping, RTL/LTR placement and long-duration continuous motion.
- Flutter format/test/analyzer and manual visual acceptance have not been run; no PASS is claimed.

## 2026-11-30 — Neon frame and wave intensity refinement (LOCAL VALIDATION PENDING)

- Add a 1.4 px rounded (14 px radius) border around the transparent image-generation loader, using `MyAgentTokens.primaryBright` and a matching soft glow.
- Increase dot-wave phase rates by approximately 30%; preserve the monotonic, non-resetting elapsed-time ticker.
- Increase glow blur and opacity without changing runtime progress or glass transparency.
- Verify border radius/color in the focused widget test. On macOS, visually inspect the frame, neon intensity, edge clipping, RTL/LTR placement and long-duration continuous motion.
- Flutter format/test/analyzer and manual visual acceptance have not been run; no PASS is claimed.
## 2026-11-30 — FLUX loader correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the loading placeholder from independent center alignment to the conversation-wide side: right for Persian/RTL and left for English/LTR. It uses the same alignment rule as the completed assistant image.
- Increased wave-centre travel, diagonal ridge displacement and ripple amplitude so the blue dot field visibly moves through the 4.2-second animation cycle while preserving the reference's black background, blue palette, title and lower-right percentage pill.
- FLUX progress now accepts the selected model's MLX-Gen JSONL runtime events using progress when supplied, or step / total_steps when the runtime omits progress. Both paths are runtime-derived; no time-based percentage is permitted.
- Desktop performs an immediate progress read followed by non-overlapping 350 ms polling. Backend progress remains scoped to the exact request/conversation pair, monotonic, capped at 99 until asset registration, and 100 only after success.
- Automated regression source now checks step-only FLUX events, monotonic percentages, LTR/RTL placement and painter updates. Developer-local Backend/Flutter tests, formatter, analyzer and macOS visual acceptance remain PENDING.

## 2026-11-20 — Conversation-wide language direction (AUTOMATED VALIDATION PASS; VISUAL ACCEPTANCE PENDING)

- Conversation direction is inferred from non-empty user-authored message text. Arabic-script characters (including Persian) are compared with Latin-script characters; the majority determines RTL/LTR for the entire transcript. If there are no user text messages, assistant text is the fallback; ties/default are LTR.
- Every user and assistant text bubble uses the same conversation-wide alignment and explicit text direction. User image attachments and generated assistant images follow that same side. Image-generation loading placeholder follows the same conversation-wide alignment: right for RTL and left for LTR; it is not independently centered.
- Regression tests cover Persian RTL and English LTR.
- Fresh isolated-worktree validation: formatter check **PASS** (0 changed files); focused timeline Widget tests **22/22 PASS**; scoped analyzer reports no errors or warnings, with three info-level interpolation lints.
- Manual macOS visual acceptance remains **PENDING**. Verify both languages, user/assistant turns, image placement, and wide/narrow window behavior.
## 2026-11-30 — Image-generation dot-matrix reference and live progress (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the previous 3D particle morph with the supplied reference appearance: pure black square frame, light-gray **Sketching it out** title at the upper-left, regular blue dot matrix with a softly moving wave-shaped size/opacity field, and a dark rounded percentage pill with bright-blue numerals at the lower-right.
- The dot field is 28 × 26 and animates through a 4.2-second smooth cycle. The frame remains 1:1, follows the conversation-wide direction (RTL right / LTR left), and is at most 380 logical pixels wide. The completed image keeps its existing save affordance and conversation-direction alignment.
- The percentage comes from MLX-Gen runtime JSON events for the selected FLUX model. Use progress when present and step / total_steps when that field is omitted. It must not be simulated from elapsed time: progress stays monotonic, is capped at 99 while the task/asset registration is active, and reaches 100 only after the Backend successfully registers the transient image asset.
- Desktop polls the authenticated, request/conversation-scoped progress endpoint every 350 ms and cancels polling on all terminal paths and disposal.
- Automated regression coverage: streamed JSON event parsing, request/conversation isolation, Desktop progress API decoding, and timeline title/percentage/dot-matrix rendering.
- Developer-local commands and manual macOS acceptance remain **PENDING**. Verify the screenshot match, continuous wave motion, real percentage changes, 100% only on successful completion, failure/cancellation cleanup, 380-pixel sizing, wide/narrow windows, Persian RTL and English LTR, and no frame drops.

## 2026-11-20 — Ephemeral New Chat until first submitted operation (SOURCE COMMITTED; VALIDATION PENDING)
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- App startup and New Chat now show an in-memory draft without creating a Backend conversation or adding a History row. The first valid submitted prompt creates the conversation lazily.
- Attachment selection and model assignment alone do not create History entries. Existing empty Backend records are hidden, not deleted.
- Source commits: Desktop `d1aaef53c33759bf029d2ed0a1e065ea5842889d`, lifecycle cleanup `640b866119aaae5e77fe445750087b7c9d466493`; Backend history filter `29b7a7aacda33922d618a6fc8fba049ba9eede54`; store regression test `5e0f8237457b119ee78c8b5ea1f7253eb83f9857`.
- Manual acceptance: launch app and verify History is unchanged; click New Chat and verify no row appears; select/remove an attachment without sending and verify no row appears; submit a valid prompt and verify exactly one row appears and subsequent turns reuse it. Local validation and macOS visual QA are pending.

## 2026-11-19 — Show Chat model-chip close action only on hover

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame

- Selected Chat model chips render in a separate rail immediately below the glass Composer frame, outside its surface.
- Chip wrapping, specialty styling, accessibility and remove actions are preserved.
- Local formatter, focused Widget test, scoped analyzer and macOS visual QA remain pending; no PASS is claimed.
## 2026-10-31 — Animated welcome-to-conversation layout (SOURCE UPDATED; VALIDATION PENDING)

- The centered welcome state (orb, greeting, helper text and initial composer) now transitions into an expanded conversation pane when the first message is submitted or a saved conversation is opened.
- The welcome content fades and slides upward while the conversation pane enters. The black composer is moved out of the scrolling transcript and anchored at the bottom of the chat area.
- The expanded transcript fills the available vertical space and scrolls independently; New Chat resets the screen to the centered welcome state.
- Provider selection, prompt routing, backend task lifecycle and message persistence are unchanged.
- Source commits: `f453a4b62ee7a4d63943d0186bc54fd9a674f6a8`, `b92368cae943274abcfb55aa7101bbd20f3c7987`, `3653aab3ba079ffdbe68e8b4722836543275b737`, `ab4e33114b16dbbf9ad8513dd2608b79b483d2e5`, `7c3d0884e74adbefc4add0d476f82f6f11153aab`, `bcc2ad4b576e48736922561d52a36dd94d7044d0`; widget test commit: `540e27278575d242d5eb8ac3d468dc66afe39d83`.
- NOT RUN: Dart format, focused/full Flutter tests, analyzer, macOS build, and manual desktop visual QA. No validation PASS is claimed.

## Model selector returned beside Computer Use (SOURCE UPDATED; VALIDATION PENDING)

- Moved the borderless model selector back into the left composer control cluster, immediately after the Computer Use toggle (8 px Wrap spacing); it no longer sits beside Voice/Send.
- Reduced the selector trigger's inner padding to exactly 4 logical pixels on all four sides. The text-to-chevron gap is 4 px. Its existing sidebar-tinted fill/accent and popup styling remain.
- Regression assertions now check the 4 px all-around padding and 8 px gap after Computer Use. The cluster wraps on narrow widths to avoid horizontal overflow.
- Source commit: `d7e6cdc06d020851c941a4cdebcfebc300e5e242`; test commit: `ef0c76245f6606816bf7ab448035ce02b83ff481`.
- NOT RUN: Dart format, focused/full Flutter tests, analyzer, macOS build, and manual visual QA.

## Model selector current placement

- The borderless trigger sits beside the Computer Use toggle in the left composer control cluster; Voice and Send remain grouped at the right.
- Trigger content padding is 4 logical pixels on all four sides, with a 4 px gap between model text and chevron. The cluster wraps on narrow widths.
- Automated assertions cover trigger border/padding and 8 px spacing after Computer Use. Manual visual verification remains pending.

# Conversation Desktop Visual Acceptance

Status: **PENDING — requires a local desktop run and human visual confirmation**.

This checklist covers the chat-first Desktop shell and its Projects/Settings navigation. It does not accept Phase 25.7 or Provider E2E.

## Run locally

From `desktop/`:

1. Run `dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart test/screens/agent_home_provider_selector_test.dart` to check formatting without rewriting files.
2. Launch the desktop app using the repository's normal local run procedure and ensure the backend is available.
3. Capture or inspect the Chat surface at a wide desktop window and a narrow window.

## Acceptance checks

- [ ] **Reference layout:** near-black top surface with subtle dark-teal lower gradient, cyan accent, centered greeting/composer and a narrow icon-only sidebar.
- [ ] **Sidebar scope:** only New chat, Chat history, Projects and Settings icons appear. No workspace root, file list, recent task list, or task-history button appears in the sidebar.
- [ ] **Chat-only composer:** primary action is Send (or Cancel while a request is running), never “Run task”. No WorkspaceExplorer, “Files”, or “Select a file” controls appear on Chat.
- [ ] **New Chat / empty state:** a newly created conversation shows the empty-state guidance in the main Chat pane; no stale messages from the previously selected conversation remain.
- [ ] **Welcome transition:** submitting the first valid message fades/slides the Orb and welcome copy upward and opens the expanded conversation pane.
- [ ] **Anchored composer:** after chat starts, the black composer remains fixed at the bottom while the transcript scrolls independently.
- [ ] **Reset transition:** selecting New Chat returns the main pane to the centered welcome state and clears the previous transcript.
- [ ] **History selection:** selecting a conversation loads its persisted user and assistant turns into the main Chat pane, not a modal.
- [ ] **Long content:** a long user prompt and long assistant response remain readable; text wraps and the transcript area scrolls without covering the composer or navigation.
- [ ] **Loading:** while a conversation is loading, the loading indicator is visible and old transcript content is not mistaken for the selected conversation.
- [ ] **Retryable error:** a failed history load displays a clear error and Retry action; retry is usable.
- [ ] **Selection race:** switch conversations while a task is finishing; the old task's terminal result must not replace the currently selected conversation's transcript.
- [ ] **Responsive layout:** at narrow width, Chat, navigation, transcript and composer remain usable without horizontal overflow or overlapping controls.
- [ ] **Visual consistency:** surfaces, borders, spacing, text contrast and buttons match the existing MyAgent dark theme.
- [ ] **Projects ownership:** Task History is reachable from Projects. The MyAgentWorkspace file explorer appears in project details, not on Chat/sidebar; verify it points at the selected project's folder rather than an unrelated workspace root.
- [ ] **Settings ownership:** provider configuration is reachable from Settings and its page title says Settings.
- [ ] **Regression smoke:** opening history and starting New Chat do not break project navigation or the settings/provider surface.

- [ ] **Selected model rail:** after adding Text and Vision models, the specialty chips appear below and fully outside the glass Composer frame, wrap at narrow widths, and retain their remove actions.
- [ ] **Selected model-chip removal:** close icon is absent at rest, appears as an overlay at the chip's upper-right corner on hover, and disappears on pointer exit; selecting it removes only that model.

## Record the result

Record the OS, window sizes, pass/fail for each item, and any screenshot or reproduction notes in `docs/history/VALIDATION_LOG.md`. Keep this status pending until a real local visual check has been completed. Automated widget tests alone do not establish visual acceptance.


## Main chat model selector sidebar color alignment (SOURCE UPDATED; VALIDATION PENDING)

- The selected model label, selected menu item, dropdown chevron, and popup outline now use the exact shared sidebar accent token, MyAgentTokens.primaryBright (#3DB1EA), replacing the previous neon turquoise.
- The selector trigger uses the sidebar selected-button treatment: MyAgentTokens.primary at 22% opacity for its fill and MyAgentTokens.primaryBright at 80% opacity for its outline. Its rounded pill shape is retained.
- Added regression assertions for the shared token colors, fill, and border. Provider selection and routing are unchanged; formatting, Flutter tests/analyzer, macOS build, and visual QA remain pending.

## Main chat model selector visual refinement (SOURCE UPDATED; VALIDATION PENDING)

- The model selector uses a compact popup trigger with the chevron immediately beside the selected model label.
- The selected model label and chevron use neon turquoise (#39F5E9). The menu is a narrow portrait popup (190–220 px wide, 240–360 px high) with an 18 px rounded outline, dark raised surface, and vertically stacked model rows.
- Provider IDs, selection callback, and routing semantics are unchanged. Widget assertions cover the selected-label color and popup dimensions/shape.
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and desktop visual verification remain pending.

## Main chat composer and model selector (SOURCE UPDATED; VALIDATION PENDING)

- The bolt heading reads `Chat with powerful cloud and local ai models`.
- The model/provider selector is inside the black prompt composer beside Computer Use; there is no provider refresh button. Selection still routes through the provider ID.
- The visible model label strips provider/library suffixes and prefixes (including Ollama in forms such as `dolphin3-ollama`) and common model-file extensions for every provider item; provider IDs remain unchanged for routing.
- The black prompt inset keeps a uniform 6 px glass-frame gap on all four sides; its horizontal inset margin is zero so left/right spacing matches the bottom spacing.
- The full operational control row (attachment, web search, Computer Use, Add Model, image actions, Voice and Send/Cancel) is nested inside the black inset below the prompt field. Selected-model chips appear in a separate rail below and outside the glass frame; attachment/source previews remain inside the glass frame but outside the black inset.
- Check both wide and narrow layouts for clipping/overflow, including the compact stacked control arrangement.
- Automated widget regression coverage was updated. Formatting, focused/full Flutter tests, analyzer, macOS build, and visual acceptance remain pending.


## Source repair follow-up (2026-10-31; VALIDATION PENDING)

- A developer-reported analyzer run exposed malformed/duplicated Dart source from an earlier edit. The chat screen file has been restored from the last clean revision and the intended model-label and inset changes reapplied.
- Structural checks on the remote source show a single declaration for each chat screen class and no truncated helper fragment. This does not replace local Dart/Flutter validation; rerun formatting, analyzer, focused tests, and macOS visual acceptance.


## Main screen header connection controls removal (SOURCE UPDATED; VALIDATION PENDING)

- The home header retains the MYAGENT brand only. The Connected/Offline indicator and adjacent Refresh connection icon are removed.
- The home screen no longer performs the header-triggered health check; backend availability continues to be surfaced by actual request outcomes and existing retry/error flows.
- A focused widget test asserts the brand remains visible and both status labels and the refresh control are absent.
- Dart formatting, focused/full Flutter tests, analyzer, macOS build, and visual QA remain pending.


## Sent image attachment presentation (2026-11-18; LOCAL VALIDATION PENDING)

- In the active Chat timeline, a user-attached image is rendered directly on the timeline, outside any message bubble/card. Keep the existing rounded image crop and 176×176 display size.
- If the user supplied text, render that text in its own user message bubble below the image; do not wrap the image in the bubble.
- The Composer's pending image preview remains unchanged and may retain its existing frame styling.
- Sending an image requires a non-empty user-authored prompt. Never synthesize or append a default image-analysis sentence.
- Verify image-only rendering is not wrapped in a message card, prompt text remains separate, and the Composer preview is unchanged.

## Image-generation loading frame

- While a local image-generation or image-edit request is active, the timeline shows a square 1:1 placeholder frame sized to the generated-image display frame (maximum 420 logical pixels wide).
- The frame uses the dark inset surface, rounded 18 px corners, a subtle teal/blue border and restrained glow consistent with `MyAgentTokens`.
- The placeholder contains a continuous, non-numeric animation: rotating orbital rings, a subtle radial glow, a low-contrast technical grid, a sweeping arc and a small shimmer indicator. The current image-generation stage may be shown beneath the title.
- The user prompt remains visible. No generic assistant spinner is shown alongside the image-generation frame.
- When the assistant image for the active request arrives, it occupies the same timeline item and same square bordered frame; an `AnimatedSwitcher` fades the animated placeholder into the image. The image is clipped to the frame's rounded corners and the existing Save-on-hover control remains available.
- Text-only requests and other task loading states retain the existing generic loading indicator.
- Automated widget coverage verifies the placeholder frame dimensions, theme labels, status text and replacement by the generated image. Manual macOS visual acceptance remains required.

## 2026-11-20 — Image-generation loading visual revision

- Replaced the previous orbital/scanning/shimmer composition with one soft, blurred light moving in randomized directions beneath a semi-transparent frosted-glass layer. Each travel segment uses a medium 4.6–6.8 second duration with smooth easing; the 1:1 frame, rounded 18 px corners, subtle themed border/glow and same-frame generated-image replacement remain.
- Manual macOS visual acceptance is pending. Confirm the light remains visibly diffused beneath the glass, moves at a comfortable medium pace, stays within the rounded frame and does not jump at segment changes.


## 2026-11-30 — Glass-native neon image-generation wave (MAIN SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Removed the opaque black square fill and the decorative **Sketching it out** heading. The loading area is transparent, allowing the existing conversation glass surface and frame to remain visible behind the animation.
- Recolored the 28 × 26 dot matrix with the existing `MyAgentTokens.primaryBright` cyan-blue accent and added a restrained neon halo. The percentage pill now uses the glass surface token, matching luminous border and accent typography.
- Replaced the finite 4.2-second repeating controller with a monotonic elapsed-time ticker. Wave phase is not normalized or reset at a cycle boundary, so movement continues without a visible start/stop/replay.
- Preserved the 1:1 size cap, RTL/LTR conversation alignment, live MLX-Gen progress semantics and success-only 100% behavior.
- Regression assertions check title removal, absence of the opaque black frame and animation advancement beyond the former 4.2-second cycle.
- Developer-local Flutter formatting, focused widget tests, scoped analyzer and manual macOS visual acceptance remain **PENDING**. Verify glow/performance, wide/narrow sizing, Persian RTL, English LTR, and uninterrupted motion during a long generation.

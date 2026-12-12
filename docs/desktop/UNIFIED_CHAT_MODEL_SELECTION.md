## 2026-12-12 — ADR-144 Batch E CogVideoX Chat bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat's video Provider picker now distinguishes the persisted application-owned Driver identity from the legacy Wan readiness flags. A registered CogVideoX candidate is preflighted through the Backend readiness endpoint before the shared inline preflight panel is shown. The panel consumes a generic `driver_preflight` descriptor (title, summary and typed parameter defaults) rather than hard-coding a CogVideoX-specific form. The confirmation snapshot retains the exact model-manifest and signed Runtime-candidate fingerprints; the dedicated CogVideoX request submits both and Backend dispatch rejects drift with `VIDEO_CAPABILITY_CHANGED`. The existing Wan form/request profile remains unchanged. Progress polling, request/conversation ownership, transient asset retrieval and Chat timeline insertion reuse the existing video path.

This is a restricted CogVideoX Chat bridge, not full cross-Driver UI/API unification or production qualification. Provider readiness and generation still fail closed unless the exact Linux x86_64 generic CUDA target and signed Diffusers Runtime are ready. Source commit: `e84029b17ce3c432408f65d0abe6b7450b366e55`. Focused Flutter tests, formatter/analyzer and Backend regression validation are pending; no PASS is claimed.
## 2026-12-10 — Video progress semantics test API correction (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The video progress widget regression now checks container and excludeSemantics on the Semantics widget, rather than on SemanticsProperties. This corrects the Flutter API usage without changing the production accessibility node or weakening the exact progress-label assertion. Test commit: 8dd23c5dae13671fa8d5fccfb2bdf02f5c418859. Local focused Flutter rerun is pending; no PASS is claimed.

---

## 2026-12-10 — Video progress semantics test teardown correction (TEST COMMITTED; LOCAL RERUN PENDING)

The conversation timeline regression no longer creates a `SemanticsHandle` or relies on a generated semantics-tree finder. It locates the explicit `Semantics` widget wrapping the keyed video frame and asserts the exact progress label, `container` and `excludeSemantics` configuration. This avoids leaking a semantics handle at test teardown while still verifying the production accessibility contract. Test commit: `3fcada1f35bbf6a6269bfaf82b99e869be2883f7`. Focused Flutter rerun remains pending; no PASS is claimed.

---

## 2026-12-10 — Generation progress accessibility semantics correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The image/video generation frame exposes its progress description as a dedicated semantics container. Decorative descendants are excluded from that node so assistive technology receives one stable status label rather than a merged/duplicated label. The widget regression enables the semantics owner and checks the exact video progress description. A developer-local rerun showed the prior test-only semantics-owner change was insufficient; production source correction is committed as `86da189bd55db4d7c1be025cf0b83064dd2b5cf2`. Focused Flutter rerun is pending; no PASS is claimed.

---

## 2026-12-10 — Responsive inline video preflight panel (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The inline video preflight panel now derives the profile form's maximum scroll height from its available vertical constraints, reserving space for the fixed header and action row. The form scrolls independently while Cancel/Confirm remain in the visible action area. When the panel is hosted in an unbounded vertical parent, the existing 460 px content cap remains. Widget regressions exercise Cancel and Confirm in a bounded 760 × 560 desktop viewport and assert that layout completes without a rendering exception. Local Flutter validation is pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-10 — Video output format controls (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The inline video preflight panel now defaults to MP4/H.264 and exposes AVI/MJPEG, MP4/H.264 and MP4/H.265 Main10. AVI selection forces and disables MJPEG; returning to MP4 resets H.264. The confirmed values flow through NativeInferenceService and Backend. The generated asset card accepts both container signatures and saves with the metadata-provided .mp4 or .avi extension. Focused widget/service tests and flutter analyze remain pending.

---

## 2026-12-10 — Inline video preflight state ownership correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The inline preflight panel's stateful lifecycle now remains in the owning Chat State rather than the StatelessWidget AgentHome. The parent builds the optional configuration panel and supplies it to AgentHome through a widget property; AgentHome only places that widget in the welcome/active conversation layouts. This preserves the existing cancel/confirm callbacks and request flow while respecting Flutter state ownership. The widget-test helper's async return type now accurately represents the result closure returned after mounting.

Source commit: 39dd778c22a2c6c15c028d0762f945fe7a209caa; widget-test correction: e40faf7e5ac3a2c856f2b07253f74aab43752f7f. Developer-local focused widget test and analyzer rerun are pending. No validation PASS is claimed for this correction.



## 2026-12-10 — Video generation wave animation and live progress (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Chat reuses the image-generation dot-matrix composition for video generation with a separate four-color palette (teal, indigo, amber, magenta). Video wave colors transition smoothly on a three-second cycle without restarting the animation. The same in-frame progress pill displays the request-owned Backend percentage. Desktop polls the exact request/conversation pair every 350 ms with non-overlapping requests; it cancels the timer when the request ends or the widget is disposed.

The Backend derives denoising progress only from explicit step/total records emitted by the managed CLI. Queue, output inspection, asset registration and completion are represented as lifecycle phases. This is not a measured stage-time estimate; when no parseable denoising step is emitted, the UI remains at the last confirmed percentage. Local Flutter tests/analyzer and Backend focused tests/Ruff/compileall are pending.

---

## 2026-12-10 — Inline video-generation configuration in Chat (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The video profile editor is now designed to render as an inline Chat panel instead of a modal dialog. It appears in the conversation flow after the selected Video Provider and Backend capabilities have been validated. The original prompt remains in the Composer until the user confirms. Cancel returns to the Composer without creating a conversation turn, allocating a request/client, clearing text or invoking generation. Confirm forwards the same versioned profile through the existing NativeInferenceService and Backend request contract. No Backend schema, model routing or generation lifecycle changes are intended.

The panel uses the active MyAgent theme surface, outline, typography and primary action styling. Local Flutter formatting, focused widget tests, analyzer and macOS visual QA are pending; no validation PASS is claimed.

---

## 2026-12-09 — VG-02.5 Chat resource profile

The video-generation preflight now includes a request-scoped Resource profile selector. Balanced is the default; Performance uses a lower memory reserve and a longer generation deadline; Quiet requests a larger memory reserve and lowers the local CLI process priority. The selected value is passed unchanged through NativeInferenceService.generateVideo to the strict Backend request contract and is retained with the effective generation profile/asset metadata. The Backend remains authoritative for queue, memory and thermal admission; UI selection does not bypass those checks. Performance does not imply Metal/GPU acceleration.

Local Flutter formatting, focused Widget tests, analyzer and macOS Debug verification are pending.

---

## 2026-12-09 — VG-02.1 video-generation preflight

When a ready Video Provider is selected in Chat, submitting a prompt opens a compact confirmation dialog before any video request lifecycle starts. It shows the exact selected model label and original prompt. Return to Chat dismisses the dialog without creating a conversation turn, allocating a video request/client, clearing the Composer, or calling the generation API. Confirm and generate continues through the existing local T2V lifecycle. Barrier dismissal is also treated as cancellation. The selected model and prompt are validated before the dialog; the exact selection is retained for the ensuing dispatch.

This is a preflight/confirmation step, not the later quality-settings form. Resolution, duration, FPS, detail and resource profiles are not exposed by this slice. No Backend endpoint or video request schema changed.

Source: desktop/lib/main.dart, desktop/lib/widgets/video_generation_preflight_dialog.dart. Widget regression: desktop/test/widgets/video_generation_preflight_dialog_test.dart. Local validation remains pending.

### Add Model image-inventory refresh regression — 2026-11-19

Opening Chat → Add Model refreshes both the Provider inventory and the downloaded local image-generation inventory before constructing `ChatModelSelectionDialog`. The returned image-model list, rather than the potentially stale `AgentHome.imageModels` snapshot, is supplied to the dialog. This closes the stale-inventory UI path when a local model folder is copied into managed storage while Chat remains open.

The Widget regression `Add Model refreshes the downloaded image-model inventory` verifies the refresh callback and the appearance of a FLUX-like local model under Image generation & editing. Developer-local focused result: **12/12 tests passed** on `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`. This does not establish actual Backend discovery or runtime activation; see `docs/history/VALIDATION_LOG.md` for the exact scope and remaining gates.


### Selected Chat model-chip spacing refinement — 2026-11-19

Increased the selected-model rail's top inset from 8 px to 14 px, adding 6 logical pixels between the glass Composer frame and the selected model chips. The rail remains a sibling below and outside the glass frame; horizontal/bottom insets, chip styling, wrapping, hover removal, semantics and Provider routing are unchanged. The focused Widget regression now requires at least 14 px of separation. Local formatter, focused test, scoped analyzer and macOS visual QA are pending.

### Selected Chat chip visual refinement — 2026-11-19

Selected-model Composer chips use a 12 px corner radius and the exact `MyAgentTokens.glassFrame` fill used by the Composer glass frame. Specialty neon accents are removed from the chip fill, border and task-role text; the border uses `MyAgentTokens.glassBorder`, task-role text uses `MyAgentTokens.textSecondary`, and no chip shadow is rendered. The hover-only remove overlay remains unchanged; its close glyph uses the neutral secondary text token. Focused Widget assertions cover these visual tokens; local validation is pending.

## 2026-11-19 — Show Chat model-chip close action only on hover

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame

- The selected-model rail is a sibling immediately below `chat-composer-frame`; it remains wrapped, specialty-coloured, accessible and removable.
- Prompt input, operational controls, attachment/source previews, Provider assignment state and exact task-role dispatch remain unchanged.
- The Widget regression asserts that the rail is outside and below the glass frame.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.
## 2026-11-18 — Remove task-selection guidance beneath the Chat prompt

- Removed the redundant sentence `Select one model per task type to keep routing unambiguous.` from the Chat Composer, including its conditional empty-selection presentation. The black prompt inset, selected-model chips, Add Model action, explicit task-role assignment and routing behavior are unchanged.
- Updated the focused Agent Home Provider-selector Widget regression to require that the sentence is absent.
- Source commit: `3be3bdbfb6a770934bc2e801324c56e7ad54075c`; test commit: `b1c6ffaca66da7c1f23acf8bd6cbe5aaa553d363`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## Composer presentation

The Composer does not display the generic task-role selection guidance beneath the black prompt inset. Model assignment remains explicit through `+ Add Model` and the selected-model chips; removing this sentence does not change role requirements or dispatch behavior.

### Selected Chat chip accessibility regression setup — 2026-11-18

The selected-model chip exposes an explicit semantics label in production. Widget regressions that query it with `find.bySemanticsLabel` must enable the semantics tree with `tester.ensureSemantics()` and dispose the returned handle during teardown. This preserves the accessibility assertion rather than weakening it. Test-only commit: `a5cabfba572d2b56d35e7a00c965a78b8a6e4af0`; local revalidation pending.

### Vision selected-model chip Widget assertion — 2026-11-18

The selected Vision model chip is validated through its stable Provider-keyed `ChatModelChip` contract: `specialty.id == 'vision'` and `taskRoleSummary == 'Image understanding'`. Widget tests must not assert that the rendered phrase occurs exactly once globally, because the specialty/task-role presentation can expose repeated Text widgets. The accessible chip label remains `model name, Image understanding`. Test-only correction: `54eb52a183d9a93c4826fad81326af583ae65b3d`; local revalidation pending.

### Desktop Chat source repair — 2026-11-18

The model-label update previously expanded `desktop/lib/main.dart` with duplicated widget/class sections and malformed multiline regular expressions. The file was restored from the last known-good parent snapshot and the intended label normalization was reapplied in the existing `_providerModelLabel` method only. GGUF labels prefer the configured main-model path basename and omit quantization/instruction/file metadata. Local formatter, focused test, analyzer and visual QA remain pending.

### Selected model chip naming — 2026-11-18

Selected-model chips use a short, human-readable model name on line one and the assigned task specialty on line two. For GGUF Providers, Desktop prefers the configured main-model filename and removes repository namespace, file extension, instruction/quantization tags and package/projector metadata. The accessible label follows the same concise `model name, specialty` format. Provider IDs and exact paths remain unchanged for selection and dispatch. Local Flutter validation and visual QA pending.

### Stable specialty results scroll target — 2026-11-18

The active Provider-backed specialty results `ListView` exposes the stable key `chat-model-picker-list`. This identifies the results scrollable independently from the specialty-navigation sidebar and lets Widget tests reliably scroll to off-screen candidate rows before interacting with them. The separate downloaded image-generation inventory uses its own list. Source fix: `8b254b28ad372e622e870238b5349b846c5143c3`; local validation pending.

### Multi-specialty picker test follow-up — 2026-11-18

The vertical specialty picker renders only the active specialty's candidate list. A Provider with multiple declared capabilities is therefore verified by switching between its specialty pages, not by expecting duplicate simultaneously visible rows. The Widget regression now checks the same model in Text and Coding independently and returns to Text before assignment. Test-only commit: `7c43932a7e50781dce7b1f8f6f7ad2e45860ae85`; local rerun pending.

### Add Model image-selection Widget test follow-up — 2026-11-18

Developer-reported test output exposed an ambiguous `Text & conversation` finder (sidebar label plus active heading) and a `pumpAndSettle()` timeout during Add Model dialog entry. The test now scopes the label to the sidebar and uses bounded transition pumps. These are test-only changes; rerun and formatter/analyzer validation remain pending. Commits: `11c4d42c3bc6e14db917d7c36ffb6ff86d52701b`, `ee64cf639b52eca6135b28566cb84f65318f77df`.

## 2026-11-18 — Image-generation selection consolidated in Add Model

The Image generation & editing specialty now lists downloaded local image-generation models from the managed inventory. Selecting one stores its exact model ID for the active conversation. The Composer image-model dropdown and its empty No image model hint are removed. The unused legacy image-controls widget no longer exposes a model dropdown either; it directs users back to Add Model while retaining the independent image-task selector. Generate/Edit remains gated on an explicit selection. Image understanding remains a separate Provider role.

Add Model now returns both Provider task-role assignments and the selected image-generation model. Focused Widget coverage exercises selecting an image model through the specialty picker and verifies that the Composer dropdown is absent. Local Flutter validation, formatting, analyzer and macOS visual QA remain pending.

### Sidebar validation follow-up — 2026-11-18

The first developer-reported local run of the shared sidebar redesign exposed an ambiguous Provider-panel test finder: the specialty label appears both in the navigation rail and as the active results heading. The Provider Widget test now scopes navigation-label assertions to the sidebar subtree. The shared sidebar separator callback was also simplified to use Dart's wildcard parameter. Commits: `959d6373ee88a81d05ed20947e7743da678ab038` and `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`. Focused rerun and analyzer validation remain pending.

The Settings → Providers setup dialog repeats this distinction beside Vision-projector choices, so users do not mistake the required main-model/projector pair for a restriction on the independent Chat roles.

## 2026-11-18 — Clarify independent Text and Vision assignments

The Add models to Chat dialog explicitly explains that Text & conversation and Image understanding are independent Provider assignments and may use different model families. The GGUF main model and its `mmproj` remain a compatibility pair belonging only to the selected Vision Provider. This is presentation guidance; routing remains exact and role-specific.

# Unified Chat Model Selection — Desktop Design

**Contract:** `docs/protocols/CHAT_MODEL_SELECTION_CONTRACT.md`
**Decision:** ADR-085
**Status:** Task-role picker, deterministic text/vision routing, and local image-generation controls committed on `main`; local Flutter validation and macOS visual QA pending.

## Information architecture

The Composer owns three model-selection surfaces:
1. **Add Model action** — a compact outlined action in the existing Composer toolbar.
2. **Specialty picker dialog** — searchable, scrollable groups. Sections are stable even when empty. Text/Vision rows represent enabled Providers; the Image generation & editing section is populated from the downloaded local image-generation inventory and selects one exact model revision. Image-generation inventory entries are not treated as Text/Vision Providers. The Coding section remains informational until a dedicated coding task control exists.
3. **Selected model rail** — wrapping specialty-coloured chips immediately below and outside the glass Composer frame. The rail is a sibling of the frame, not part of its decorated surface. Each selected Provider is assigned to one or more task roles. All assigned models remain available; the next operation uses the exact model assigned to its task role.

## State ownership

`AgentShell` owns the enabled Provider inventory, a task-role-to-Provider-ID map (`text`, `vision`), the unique selected Provider ID set, and the exact selected local image-generation model ID. `AgentHome` receives immutable values and callbacks. The dialog owns only transient search text and temporary presentation state. Provider selection is not persisted in global Provider definitions. Text/vision assignments and image-generation/source selection reset when switching conversations.

## Classification

Use canonical Provider capability IDs. One Provider can be displayed in multiple specialty sections; its stable Provider ID prevents duplicate selection. Unknown capabilities do not imply support. Local GGUF projector files remain excluded as standalone models. When exactly one regular adjacent `mmproj` sidecar exists, Desktop attaches its path as separate Provider metadata and shows its filename in Provider management and the Add Model picker. Settings → Providers also lists discovered projectors as selectable pairing choices only when exactly one main GGUF is associated through that unique-adjacent-sidecar check; choosing the projector creates the main-model Provider, never a projector Provider.

## Execution compatibility

Plain text and supported text-file messages dispatch to the exact Provider assigned to `text`. Image attachments dispatch to the exact local Provider assigned to `vision`; a GGUF target is eligible only with its separate adjacent `mmproj` sidecar. Image generation/editing uses the exact local model revision selected in Add Model → Image generation & editing and the existing native inference/asset lifecycle. There is no separate image-model dropdown in the Composer, and image generation never uses the text Provider endpoint. Speech, audio, video and embeddings groups remain unavailable until their request/response and adapter contracts exist. Computer Use remains separate.

## Composer layout

The dark inset surface contains the prompt field and the complete operational control row: attachment, web-search and Computer Use toggles, Add Model, Generate/Edit and reuse-image actions, Voice and Send/Cancel. Image model selection is performed only inside Add Model → Image generation & editing; no image-model dropdown is rendered in the Composer. The row stays inside the black surface on both wide and compact layouts. The selected-model rail is a separate sibling immediately below and outside the glass frame. Task-role labels and activation guidance are not rendered as extra Composer copy; attachment/source previews remain within the glass frame but outside the black inset.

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
| Loading providers | Add action disabled with loading feedback | Existing valid role assignments retained | Disabled until matching task role exists |
| No enabled Providers | Empty guidance with Settings route hint | Empty | Blocked |
| Enabled Providers, no supported capability | All specialty sections shown with unavailable explanations | Empty | Blocked |
| Models available | Search and specialty groups | Assigned Providers shown once; role assignments are retained | Requires the matching task-role assignment |
| Multiple task roles selected | One exact Provider per role; a Provider may fill multiple roles | Every assigned Provider remains available | Text, vision and image-generation actions route to their assigned exact model |
| Request running | Add/remove/role assignment disabled | Stable task-role snapshot | Existing cancel lifecycle retained |
| Provider removed/disabled | Refresh removes stale model | Stale role assignments/chips removed | Only affected task role is blocked until reassigned |

## Out of scope

No Backend routing, Provider schema migration, model runtime installation, STT/TTS/audio/video/embedding inference, automatic model selection, multi-provider fan-out, or Computer Use changes.


### Focused validation — 2026-11-18

The developer's five-target Flutter regression suite passed **105/105 tests** on main revision prefix `d74bf0bc3`. This validates the selected Chat model-routing and Provider-related regression scope only; full Desktop tests and other acceptance gates remain distinct. See Validation Log.


Selected-model Composer chips display the model name and task-role/specialty text only; they do not render a specialty icon. The close action remains a hover-only overlay at the chip's upper-right corner.

Both Chat and Settings model pickers use a vertical specialty sidebar beside the model-results pane; the horizontal TabBar has been removed. The shared sidebar uses the Desktop design-system surface, border, typography and primary-accent tokens, with specialty-specific icons/colors, a persistent selected state and live candidate counts. Selecting a specialty shows only that specialty's candidates. Search filters candidates within the active specialty, and the model-results pane scrolls independently.

The Chat picker dialog is responsive and uses up to 1040 logical pixels of width on desktop, with a bounded height and a fixed-width 224 px specialty rail. The dialog retains the independent Text/Vision role assignments, selected-model summary and existing GGUF projector pairing behavior.

### Sidebar redesign validation — 2026-11-18

The shared specialty sidebar and widened Chat dialog are source/test committed on `main`. Focused Flutter tests, Dart formatting, analyzer and macOS visual QA for this layout are **pending**. The earlier 105/105 test result validates a prior picker revision and is not evidence for this redesign. See `docs/history/VALIDATION_LOG.md`.

### Vision specialty Widget test navigation — 2026-11-18

The Chat model picker mounts only the active specialty's Provider list. A multi-capability Provider therefore has a Text row while Text is active and a separate Vision row after switching to Image understanding. The Widget regression now follows this UI state transition before selecting the Vision role. Test-only commit: `f66bd44356096109fb314c34020afba7979c10df`; local revalidation pending.


### Picker test scroll-finder scope correction — 2026-11-18

The Chat model-picker Widget test reuses the stable `chat-model-picker-list` key to locate the scrollable for subsequent Speech specialty assertions. Restored the local finder declaration after the test's Vision specialty navigation section; no runtime behavior changed. Test-only commit: `24ee8e83ac29cef7bd064b4782ec92ae088dad7b`; local revalidation pending.


### Selected-model chip role assertion — 2026-11-18

A selected Text `ChatModelChip` renders both its specialty label and task-role summary, which can intentionally be identical. Widget tests should assert the chip's semantic `specialty.id` and `taskRoleSummary` fields rather than assume that the visible phrase occurs exactly once. Test-only commit: `517076149cde6d86277557e06ccc3b9909014d1e`; local revalidation pending.


### Speech specialty Widget-test navigation — 2026-11-18

The picker renders one active specialty results list at a time. Tests for Speech-to-text and Text-to-speech must select the `stt` and `tts` sidebar entries respectively, then scope assertions to the active results list. They must not scroll a Text specialty list expecting Speech sections from the former stacked layout. Test-only correction: `8946628c860642168548b69ac9fc950ae9ec93d0`; local revalidation pending.


### Focused Chat picker validation — 2026-11-18

The developer-reported four-target Flutter regression suite passed **21/21 tests** on main revision `e6fe8495362110cadf723f3c1a83765131813291`, covering Chat model routing, image-generation controls, Agent Home Provider selection and unified image-chat controls. The scoped analyzer over six production/test paths reported **No issues found**. The Speech specialty test file was formatted during the handoff (`dart format` reported one file changed); no separate formatter check-only result was supplied. This closes the focused test and scoped analyzer gates only. Full Desktop tests, macOS visual QA and real local image-generation/inference acceptance remain separate. Exact evidence: `docs/history/VALIDATION_LOG.md`.


### Selected Chat chip semantics matcher follow-up — 2026-11-18

Flutter's composed semantics tree may expose the chip label as part of a merged label rather than an exact standalone string. The Widget test now uses a regular-expression semantics finder for the intended `Gemma 3 4B, Image understanding` label, while retaining direct assertions on the keyed chip's specialty and task-role fields. Test-only commit: `46f5fd3b224c78baa6531a6869e323e8b6ef36e3`; local revalidation pending.


### Selected Chat chip accessibility semantics — 2026-11-18

The selected-model chip now exposes its label and selected state as an explicit semantics container, with explicit child nodes so its nested remove button retains a distinct accessible action. This prevents the nested interactive semantics from obscuring the chip's own accessible label. Production fix: `ff1b98ec0f6f6e769a69c287be10c0c08cf29027`; local Widget test, formatter and analyzer revalidation pending.


### Chat chip semantics regression assertion — 2026-11-18

The Widget regression now inspects the keyed chip's own `Semantics` widget and verifies its exact accessible label, explicit container and explicit child-node configuration. It no longer relies on `find.bySemanticsLabel` discovering a node through Flutter's merged test semantics tree. The nested remove action remains a separate child semantics node. Local revalidation pending.


### Semantics widget property access correction — 2026-11-18

The keyed chip semantics regression reads the configured accessible label from `Semantics.properties.label` (the Flutter widget's public properties object), while continuing to assert the explicit container and child-node flags. Local revalidation pending.


### Selected Chat chip remove-overlay alignment — 2026-11-19

A developer-reported Widget run reached the hover remove-control geometry assertion and found its right edge 4 logical pixels short of the test's upper-right alignment threshold (735.5 measured versus >739.5 required). Shifted the hover-only overlay 8 logical pixels outward using `Positioned.right: -8`. Production commit: `35c6948af8df237a913ed7134a628c1183bfbfc2`. Local formatter, focused Widget test and scoped analyzer revalidation are pending; this is not a validation PASS.


### Selected Chat chip raw-identifier assertion scope — 2026-11-19

The developer-reported focused test passed the remove-overlay geometry check after production commit `35c6948`, then failed because a global text finder found the Provider's original display name elsewhere in the widget tree. The privacy/display contract applies to selected Composer chips, not every Provider row in the screen. Scoped the raw repository identifier and projector filename assertions to the selected-model rail. Test-only commit: `abd540ee471901d43f76ea984a699d376d09b296`. Local formatter, focused test and scoped analyzer revalidation pending; no PASS is claimed.

### Chat model picker semantics-handle teardown correction — 2026-11-19

The focused Widget test reads the selected chip's `Semantics` widget configuration directly (`Semantics.properties.label`, `container` and `explicitChildNodes`); it does not query the generated semantics tree. Removed the unnecessary `tester.ensureSemantics()` handle and its teardown registration so the test does not leave a semantics handle active at completion. Test-only commit: `4ed920d5a797f484e22acdf6dd03907cc0a9cec1`. Local formatter, focused test and scoped analyzer revalidation pending.

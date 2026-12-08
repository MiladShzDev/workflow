## 2026-11-30 — Preserve single-provider Chat response-only routing (SOURCE + REGRESSION CODE COMMITTED; LOCAL VALIDATION PENDING)

- Ordinary Chat selects exactly one Provider and must submit it as `provider_name`, not as a one-element `provider_names` collection. The latter is reserved for explicit Multi-Provider execution and enters the multi-provider action path before CHAT/QUESTION response-only routing.
- Desktop `TaskService` now supports the mutually exclusive single-provider and multi-provider request fields. The Chat Composer dispatches its exact selected Provider through `provider_name`; explicit multi-provider callers retain `provider_names`.
- Added request-payload regressions for valid single-provider selection, blank IDs and conflicting selection fields. Local Flutter tests, formatter and analyzer have not been run; no PASS is claimed.
- Source commits: `be10770b5d8042e987f1a8602e8cfe5819b6da99`, `be90da56e43c93373018a9c0ec8477e394590aea`; regression commit: `73870c050b638e78ad413666b6603a91db9be40c`.



## 2026-11-20 — Constrained image-intent recovery through the selected text model (FOCUSED AUTOMATED VALIDATION PASS)

- Direct image intent is classified before ordinary text dispatch. Persian image-delivery phrases such as «یک تصویر ... به من بده» are now recognized as image-generation requests.
- If first-pass classification misses, an eligible local text model may return a strict internal image-task handoff envelope. Desktop accepts only generate/edit, validates schema and exact original-prompt equality, and routes to the exact local image model already selected in Add Model.
- The image model is never auto-selected or substituted. Computer Use and text-file disclosure flows are excluded. Edit handoff requires a valid source image. The intermediate text-model response is suppressed and the original user turn is not duplicated.
- Source commits: policy `4e2c2900224b8d91f5310a5d73e58b6f1788be2c`, handoff parser `c8efa714de993af2de3db9673b3ef23ab88a439e` and parser correction `3fcfe448ff5d9f5853134d8b5928bca00d851ce0`; Desktop handoff `3479aad27370a2fdb464142178205e887797ee4f`; tests `6704bf05d62e71d3cfa3e9980c13f774681560fb` and `c615bba94b5d926a76881791dbb5bfb4118ea7df`.
- Fresh isolated-worktree validation: formatter check **PASS** (0 changed files); image-task policy tests **14/14 PASS**; related Chat model-router, Composer and Native Inference tests **98/98 PASS**; scoped analyzer **PASS** (`No issues found!`).
- Real local text-model marker compliance and end-to-end image generation/edit handoff remain pending. See `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md` Section 3.3.

## 2026-11-20 — Remove saved-image picker from Chat Composer

- Removed the saved generated-image library button from the Composer action row. The Composer retains ordinary attachment input and image generation controls; saved assets and explicit image export/persistence are not deleted or changed.
- Auto edit-source continuity in the Composer is based on an attached image or a prior user-authored image in the conversation; the saved-image picker is not exposed in the Composer.

## 2026-11-19 — Show Chat model-chip close action only on hover

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Selected-model rail placement

- The selected Chat model rail is rendered outside and immediately below the glass Composer frame. This is presentation-only; Provider identity, task-role assignment and dispatch are unchanged.

## 2026-11-18 — Concise selected-model chip labels

- Selected Chat Provider chips now use a friendly model name derived from the configured GGUF main-model filename when available, rather than exposing repository/package identifiers, quantization suffixes or `mmproj` filenames. The second line contains only the assigned specialty (for example, `Image understanding`).
- The accessibility label contains the same two meaningful values and omits generic selected/availability wording. Provider identity, role assignment and dispatch remain unchanged. Local validation pending.

## 2026-11-18 — Stable Provider specialty results-list identity

- The active Provider-backed specialty results `ListView` carries the stable UI key `chat-model-picker-list`, distinct from the specialty sidebar scrollable. Tests and UI automation can target the model-results viewport and reveal lazy/off-screen candidate rows without depending on generic `ListView` ordering.
- This is a presentation/testability identifier only; it does not change capability classification, role assignment, model selection or dispatch.

## 2026-11-18 — Image-generation model selection belongs to Add Model

- The Image generation & editing specialty is populated from the downloaded local image-generation inventory, not from the ordinary Text/Vision Provider list. It selects one exact local model revision for the active conversation.
- The Composer image-model dropdown and No image model empty-state hint are removed. Generate/Edit remains disabled until an exact downloaded model is selected through Add Model. Image understanding continues to use its independent vision Provider assignment.
- The Add Model dialog returns both Provider task-role assignments and the exact selected image-model ID. No Backend inference contract or runtime behavior changes.

## 2026-11-18 — Provider setup explains projector scope

- The Add Local AI Providers dialog now also explains that a GGUF Vision projector is paired only with its compatible main model and does not couple the Chat `text` and `vision` assignments. A Widget regression covers this guidance.

## 2026-11-18 — Explicit independent Text/Vision role guidance

- The Chat model picker now states that `text` and `vision` are independently assigned roles and may use different model families. The only family/architecture compatibility pairing in this flow is between a GGUF Vision main model and its own compatible `mmproj` sidecar.
- This is a UI clarification; it does not alter capability eligibility, exact-provider routing, projector validation, or fallback behavior. Regression coverage asserts the guidance is rendered.

# Chat Model Selection Contract

**Status:** Task-role selection and dispatch contract implemented in Desktop source; local validation pending.
**Decision:** ADR-085
**Scope:** Ordinary Chat model discovery, specialty grouping, per-conversation model selection and Composer presentation. This contract does not expand inference/runtime capability and does not change Computer Use.

## 1. Product behavior

1. Replace the single model dropdown in the Chat Composer with a `+ Add Model` action.
2. The action opens a searchable, scrollable specialty picker. Specialty sections remain visible when empty so users can understand the intended capability taxonomy.
3. Only enabled Provider definitions are candidates for Provider-backed specialties. A Provider appears only in sections justified by its canonical declared capability IDs; display names, model names, extensions and provider type are never used to infer a capability. The Image generation & editing specialty is separate: it lists only downloaded local image-generation inventory entries with an exact model ID, repository and revision; it does not create or select a Text/Vision Provider.
4. Selecting a Provider assigns it to the chosen executable task role (`text` or `vision`) in the active conversation's in-memory Chat selection. A Provider may be assigned to more than one role. It does not create, enable, load, download or execute a Provider.
5. Multiple models may be assigned in the same conversation, with at most one exact Provider per task role. The same Provider ID is stored once in the selected-model rail even if assigned to multiple roles. Removing its chip clears all role assignments for that Provider but does not disable or delete its Provider definition.
6. The Composer displays selected models as specialty-coloured outlined neon chips in a separate rail immediately below and outside the surrounding glass frame. The rail is not a descendant of the glass frame. Each chip shows only a concise, human-readable model name on the first line and its assigned task specialty on the second line. GGUF repository namespaces, artifact filenames, quantization suffixes, projector filenames and generic availability/status wording are excluded from the chip label and accessible name. Chips remain keyboard/screen-reader accessible and expose an explicit remove action.
7. All assigned task-role models remain available in the conversation. Plain text and text-file messages route to the Provider assigned to `text`; image attachments route to the Provider assigned to `vision`. Image generation/editing routes to the exact local image-generation model selected in Add Model → Image generation & editing. The Composer contains no separate image-model dropdown. Each operation dispatches once to its matching exact model; there is no implicit fan-out, ensemble, ranking, automatic substitution or fallback. If a role/model has no valid assignment, the operation is blocked with guidance.
8. Existing Computer Use remains a separate execution mode and must not inherit the selected-model collection or multimodal attachment payloads.

## 2. Canonical specialty taxonomy and presentation

| Specialty ID | Label | Canonical capability IDs | Accent |
|---|---|---|---|
| `text` | Text & conversation | `chat`, `text-generation` | Cyan `#35D6E8` |
| `coding` | Coding | `code-generation`, `code-execution` | Violet `#A78BFA` |
| `vision` | Image understanding | `vision`, `image-input` | Blue `#60A5FA` |
| `image` | Image generation & editing | `image-generation` | Pink `#F472B6` |
| `stt` | Speech to text | `voice-input` | Green `#4ADE80` |
| `tts` | Text to speech & audio output | `voice-output` | Orange `#FB923C` |
| `audio-analysis` | Audio analysis | `audio-analysis` | Amber `#FBBF24` |
| `video` | Video generation | `video-generation` | Red `#FB7185` |
| `video-understanding` | Video understanding | `video-understanding` | Rose `#E879F9` |
| `files` | File & document analysis | `file-input`, `file-analysis` | Teal `#2DD4BF` |
| `research` | Web & research | `web-browsing`, `deep-research` | Indigo `#818CF8` |
| `embeddings` | Embeddings & semantic search | `embeddings` | Lime `#A3E635` |

A Provider may advertise multiple Provider-backed specialties and may appear in each matching section. Only executable Provider roles can be assigned; the selected rail stores each Provider once and shows its assigned task role(s). Image generation is the exception: its rows come from the downloaded local image inventory and its exact selected model ID is held separately from the Provider rail. Canonical IDs not present in the existing taxonomy are reserved extensions; until a Provider contract and execution adapter implement them, those sections are informational and cannot claim executable support.

## 3. Capability and execution eligibility

Capability metadata has three separate meanings: declared, verified and executable-in-this-Chat-build. These must not be collapsed.

- Declared capability determines specialty grouping only.
- Verified runtime evidence is required wherever the underlying inference contract requires it (notably local multimodal tasks under ADR-083).
- The Chat UI may mark a specialty executable only when a matching end-to-end Chat dispatch path exists in the current build. A catalogue declaration or manually edited capability profile is not proof of execution support.
- Ordinary text generation remains dispatchable through the exact Provider assigned to `text`; image attachments use only the exact Provider assigned to `vision`. These assignments are independent, so a conversation may use different GGUF main-model weights for text and image understanding. A local GGUF vision Provider binds its own main `model_path` and exact package-scoped `mmproj_path`; the projector is not a standalone Provider. Settings → Providers lists managed projectors as pairing choices when the package inventory identifies one or more runnable main GGUFs. A single candidate is paired directly; multiple candidates require an explicit compatible-main-model choice. Multiple projectors remain individually selectable and create distinct Provider identities. Desktop sends the selected Provider's exact `mmproj_path` with image inference; Backend validates it inside that main model package and never substitutes another sidecar. Legacy Providers without an explicit path retain conservative unique-projector discovery. The existing attachment policy and verified Backend runtime remain authoritative.
- Image generation/editing is available from the ordinary Chat Composer only after the user selects an exact downloaded local image-generation model in Add Model → Image generation & editing. That specialty is populated from the dedicated downloaded image-model inventory, not Provider capability declarations. The Composer has no image-model dropdown; Generate/Edit is enabled only when the selected exact model ID remains present in the downloaded inventory. Execution uses the existing `NativeInferenceService` image activation/generate/edit path and `ChatImageAssetService` lifecycle, never the text Provider endpoint. Auto task policy generates when no source image is selected and edits when an attached image or prior user-authored image in the conversation is present. The Composer does not expose a saved-image library picker.
- Video Generation is populated from the dedicated local Video Provider inventory, not from ordinary Text/Vision Provider capability declarations. Only enabled Wan-compatible Video Providers are listed; selection is enabled only when the required VAE/UMT5 components are present and the compatible managed stable-diffusion.cpp Runtime is active. The exact selected Video Provider is returned by Add Model and appears as a selected-model chip. A selected video model routes the Chat prompt through the typed video-generation request; there is no separate Video toggle or model dropdown in the Composer. Image and video generation selections are mutually exclusive. Video understanding remains unavailable.
- The Coding section is informational/unavailable as an independent task role until a dedicated coding dispatch control exists. A Provider that also declares `chat` or `text-generation` can still be assigned to the `text` role. Code execution is not enabled merely because a Provider declares it; it remains outside ordinary Chat dispatch and must use its separately governed execution boundary.

## 4. Selection state and lifecycle

- Provider definitions are global configuration; selected Provider IDs are conversation UI state and are not persisted into Provider definitions.
- Initial task-role assignments are empty. Do not silently choose the first Provider or image model. The user explicitly assigns a Provider in each required task role and explicitly chooses an image-generation model before using that task.
- On Provider refresh, retain only task-role assignments whose Provider still exists and is enabled. If an assigned Provider disappears or becomes disabled, clear only the affected role and require explicit reselection. The selected-model rail is the unique set of assigned Provider IDs.
- On conversation switch/new conversation, text/vision role assignments, selected image-generation model, selected Video Provider and any unsaved image source are reset unless a future versioned conversation preference contract explicitly persists them. The selected image model is chosen only in Add Model and is not persisted into global Provider definitions. No cross-conversation leakage.
- While a request is running, Add/Remove/role-assignment controls are disabled. Each request snapshots the exact Provider assigned to its task role before dispatch; image generation separately snapshots its exact selected image-model revision. Later UI changes cannot mutate the in-flight target.
- The selected Provider is revalidated immediately before dispatch. Unsupported attachment/mode combinations fail closed using the existing `ChatAttachmentPolicy`.
- Vision image attachments are dispatched only through the Provider explicitly assigned to the `vision` role. GGUF requires its separate `mmproj_path`; missing projector state fails closed. Text messages use the separately assigned `text` role. Image generation/editing uses only the explicitly selected local image-generation model. No hidden Provider substitution or multi-provider dispatch is allowed.

## 5. UX and accessibility

- Picker: modal dialog with title, search field, specialty navigation/sections, model rows, capability/status labels, selected state and close action.
- Provider model row: display name, Provider type/local indicator, specialty/capability summary, and clear unavailable reason when not executable.
- Image-generation model row: repository/model identifier and exact revision from the downloaded local inventory; do not expose filesystem paths. The image specialty empty state points to Local AI Setup for downloading models.
- The Composer exposes no image-model dropdown; its Generate/Edit action is enabled only for the exact model selected in Add Model.
- Composer chips: 12 px corner radius and the same `MyAgentTokens.glassFrame` fill as the Composer glass frame. Remove specialty neon from chip fill, border and task-role text; use `MyAgentTokens.glassBorder` for the outline and `MyAgentTokens.textSecondary` for task-role text. Render no chip shadow. Keep the model name high-contrast, show the specialty label as text, do not render an icon inside the chip, and preserve the hover-only remove overlay with a neutral secondary-text close glyph.
- Empty states distinguish no enabled Providers from enabled Providers that do not declare a supported capability.
- Responsive layout must wrap chips and retain usable Composer controls at narrow desktop widths.
- Dialog and chip controls must expose stable ValueKeys for widget tests.

## 6. Security and boundaries

- Never expose Provider secrets, secret references, local filesystem paths or raw runtime metadata in the picker.
- The UI only reads enabled Provider definitions. It does not mutate Provider definitions.
- Provider/model output remains untrusted. Workspace mutation continues only through ActionProtocol → ActionValidator → ActionExecutor.
- No remote/cloud model execution, remote asset transfer, automatic fallback or implicit multi-provider execution is introduced by this UI contract.
- Computer Use remains isolated, text-only and on its existing approval/execution lifecycle.

## 7. Acceptance criteria

1. The old single-provider dropdown is absent from the Composer.
2. `+ Add Model` opens the specialty picker and search filters model rows without changing capability classification; a GGUF row with a separate sidecar displays its sidecar filename without exposing filesystem paths.
3. Enabled Provider definitions are grouped by exact capability IDs; one Provider with multiple capabilities is represented in each relevant specialty and stored once.
4. Disabled Providers and invalid/auxiliary GGUF projector artifacts are excluded as standalone models; an associated projector is shown separately on its main model row.
5. Assigning and removing models updates task roles deterministically; one Provider per role and no duplicate Provider chips. A single Provider may occupy both text and vision roles.
6. Initial load and Provider refresh never auto-select the first Provider.
7. Plain text dispatches to the explicit `text` role; image attachments dispatch to the explicit local `vision` role; generation/edit dispatches to the exact local image model selected in Add Model → Image generation & editing. The Composer contains no image-model dropdown and Generate/Edit is disabled until selection. Each operation dispatches once.
8. Existing text, attachment, cancellation, timeline and Computer Use behavior has regression coverage; the exact `vision` role is projector-gated and the exact image-generation model is selected from Add Model. The Composer dropdown is absent.
9. Unsupported specialty rows are visibly unavailable and cannot be selected for execution.
10. Focused widget/service tests, analyzer and formatter run locally on the developer machine; real macOS visual QA remains a separate acceptance step.

## 8. Implementation boundary

This Desktop batch changes task-role selection, deterministic text/vision routing, and exposes the already implemented local image-generation workflow in the Composer. It does not add Backend inference adapters or claim new runtime modalities. Speech/audio/video/embeddings and other unsupported adapters remain separate protocol/implementation batches.


## Developer-reported focused validation — 2026-11-18

The five selected Flutter test targets passed **105/105** on pulled main revision prefix `d74bf0bc3`. This is evidence for the selected test scope only; broader validation is tracked in the Validation Log.

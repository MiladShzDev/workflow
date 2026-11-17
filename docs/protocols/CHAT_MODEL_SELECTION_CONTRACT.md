# Chat Model Selection Contract

**Status:** Accepted for Desktop UI implementation; local validation pending.
**Decision:** ADR-085
**Scope:** Ordinary Chat model discovery, specialty grouping, per-conversation model selection and Composer presentation. This contract does not expand inference/runtime capability and does not change Computer Use.

## 1. Product behavior

1. Replace the single model dropdown in the Chat Composer with a `+ Add Model` action.
2. The action opens a searchable, scrollable specialty picker. Specialty sections remain visible when empty so users can understand the intended capability taxonomy.
3. Only enabled Provider definitions are candidates. A Provider appears only in sections justified by its canonical declared capability IDs; display names, model names, extensions and provider type are never used to infer a capability.
4. Adding a model adds its Provider ID to the active conversation's in-memory Chat selection. It does not create, enable, load, download or execute a Provider.
5. Multiple models may be added to the same conversation. A model is added once. Removing a model from the Composer selection does not disable or delete its Provider definition.
6. The Composer displays selected models as specialty-coloured outlined neon chips below (outside) the dark prompt input, but still inside the surrounding glass frame. Each chip shows the model display name and its specialty. Chips are keyboard/screen-reader accessible and expose an explicit remove action.
7. Exactly one selected model is the active target for the next ordinary text/vision message. Selecting a chip makes it active; other chips remain available. A message is dispatched once to that exact Provider. There is no implicit fan-out, ensemble, ranking, automatic substitution or fallback.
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

A Provider may advertise multiple specialties and may appear in each matching section, but it is stored once in the selected Provider ID set. Canonical IDs not present in the existing taxonomy are reserved extensions; until a Provider contract and execution adapter implement them, those sections are informational and cannot claim executable support.

## 3. Capability and execution eligibility

Capability metadata has three separate meanings: declared, verified and executable-in-this-Chat-build. These must not be collapsed.

- Declared capability determines specialty grouping only.
- Verified runtime evidence is required wherever the underlying inference contract requires it (notably local multimodal tasks under ADR-083).
- The Chat UI may mark a specialty executable only when a matching end-to-end Chat dispatch path exists in the current build. A catalogue declaration or manually edited capability profile is not proof of execution support.
- Ordinary text generation remains dispatchable through its existing Provider route. A local GGUF Provider exposes the Vision specialty only when Desktop finds exactly one regular adjacent `mmproj` sidecar; the main GGUF and `mmproj_path` remain separate configuration artifacts. Selecting that Provider makes ordinary image attachments available without a separate Local Image Mode toggle; the existing attachment policy and Backend runtime/projector validation remain authoritative.
- Image generation is not a Chat Composer mode in this UI. It remains a separately managed image-generation workflow and must not be routed through the text Provider endpoint.
- STT, TTS, audio analysis, video generation/understanding and embeddings remain visible as planned specialties but are marked unavailable until their typed request/response contract, adapter, lifecycle, cancellation and tests are implemented. Selecting an unavailable specialty cannot dispatch a request.
- Code generation is a text-generation specialization when the selected Provider supports the existing text Chat path. Code execution is not enabled merely because a Provider declares it; it remains outside ordinary Chat dispatch and must use its separately governed execution boundary.

## 4. Selection state and lifecycle

- Provider definitions are global configuration; selected Provider IDs are conversation UI state and are not persisted into Provider definitions.
- Initial selection is empty. Do not silently choose the first Provider. The user must explicitly add and activate a model before sending.
- On Provider refresh, retain only selected IDs that still refer to enabled Providers. If the active Provider disappears or becomes disabled, clear the active ID and require explicit reselection.
- On conversation switch/new conversation, selection is reset unless a future versioned conversation preference contract explicitly persists it. No cross-conversation leakage.
- While a request is running, Add/Remove/Activate controls are disabled. Each request snapshots exactly one active Provider ID before dispatch; later UI changes cannot mutate the in-flight target.
- The selected Provider is revalidated immediately before dispatch. Unsupported attachment/mode combinations fail closed using the existing `ChatAttachmentPolicy`.
- Vision image attachments are dispatched only through the exact active Provider and only when its GGUF sidecar metadata is present; missing/ambiguous runtime projector state fails closed. No hidden Provider substitution or multi-provider dispatch is allowed.

## 5. UX and accessibility

- Picker: modal dialog with title, search field, specialty navigation/sections, model rows, capability/status labels, selected state and close action.
- Model row: display name, Provider type/local indicator, specialty/capability summary, and clear unavailable reason when not executable.
- Composer chips: outlined border and restrained outer glow using the specialty accent; active chip uses stronger border/glow and selected semantics. Keep text contrast accessible and avoid colour as the only signal; show specialty label/icon.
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
5. Adding, activating and removing models updates the chips deterministically; no duplicates.
6. Initial load and Provider refresh never auto-select the first Provider.
7. Sending requires one explicitly active eligible Provider and dispatches exactly once to its snapshot.
8. Existing text, attachment, cancellation, timeline and Computer Use behavior has regression coverage; selecting a vision-capable GGUF automatically enables its image attachment path.
9. Unsupported specialty rows are visibly unavailable and cannot be selected for execution.
10. Focused widget/service tests, analyzer and formatter run locally on the developer machine; real macOS visual QA remains a separate acceptance step.

## 8. Implementation boundary

This first implementation batch changes only Desktop selection/presentation and its tests. It does not add backend inference adapters or claim new modality support. Provider capability taxonomy extensions and modality adapters must be delivered in separately bounded protocol/implementation batches.

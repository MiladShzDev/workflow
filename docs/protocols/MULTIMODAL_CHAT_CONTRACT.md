
### Image-generation loader visual treatment follow-up — 2026-11-30

The transparent chat loader uses a softly rounded 14 px `MyAgentTokens.primaryBright` border and matching neon halo. Dot-wave motion is approximately 30% faster, with increased glow blur/opacity. Its monotonic elapsed-time ticker remains continuous and is not reset at cycle boundaries. This presentation refinement does not affect runtime-derived progress, request scoping or success-only 100% semantics. Local validation remains pending.

### Image-generation loader visual treatment follow-up — 2026-11-30

The transparent chat loader uses a softly rounded 14 px `MyAgentTokens.primaryBright` border and matching neon halo. Dot-wave motion is approximately 30% faster, with increased glow blur/opacity. Its monotonic elapsed-time ticker remains continuous and is not reset at cycle boundaries. This presentation refinement does not affect runtime-derived progress, request scoping or success-only 100% semantics. Local validation remains pending.
undefined# Multimodal Chat Contract

**Status:** Batch 1 focused validation confirmed; Batch 2 focused Backend validation passed (developer-reported); Batches 3–4 real Apple Silicon runtime/visual acceptance pending; Batch 5 focused Backend (53/53) and Desktop (84/84) tests plus compileall/Ruff passed (developer-reported), analyzer/formatter/full-suite follow-up pending; Batch 6 integration regression and acceptance protocol committed, local/full-device evidence pending.
**Decision:** ADR-083
**Scope:** Ordinary Chat orchestration for text, image understanding, image generation and image editing. This contract does not change Computer Use.

## 1. Accepted execution policy

The accepted MYAGENT policy is fixed for this delivery:

| Dimension | Decision | Enforcement |
|---|---|---|
| Execution | Local inference only | A selected inference model/runtime must be local. No cloud/API inference, local-to-cloud asset upload or remote fallback. User-requested image outputs from selected built-in cloud WebView Providers may be ingested inward by the separate ADR-127 Desktop bridge exception; this does not change local inference routing. |
| Routing | Manual with bounded intent handoff | The user selects the exact local model for each capability. No automatic ranking, model substitution, fan-out, cloud fallback or retry. A validated image-task handoff may transfer one unchanged user request from the selected local text model to the exact image model already selected by the user. |
| Quality | Highest quality | Use the highest-quality supported execution profile for the exact selected model/runtime. Do not silently trade quality for speed. |

The quality target is not a benchmark ranking. MYAGENT does not yet have comparable, validated quality scores across local models and engines. The user remains responsible for choosing the model; an adapter may expose only documented, supported quality settings.

## 2. Capability vocabulary

The canonical task identifiers for this chat capability are:

- `text_generation`
- `image_understanding`
- `image_generation`
- `image_editing`

A capability belongs to an exact model/runtime identity. A model's family name, catalog metadata, file extension, UI label or another model's capability is not runtime evidence.

## 3. Request and routing boundary

The target flow is:

```text
Flutter Desktop — one ordinary Chat conversation
        |
        v
User-visible task mode (explicit or Auto capability) + exact manual local model selection
        |
        v
FastAPI Multimodal Request Orchestrator
        |
        v
Local Multimodal Capability Registry
        |
        | exact selected runtime_id + model_id + task
        v
One eligible local inference adapter
        |
        v
Typed result / generated local asset reference
        |
        v
Same Chat conversation
```

The registry is a deterministic admission boundary, not a model router. The user always selects the exact local model/runtime. The user may choose an explicit task or opt into Auto capability mode: no source asset resolves to image generation; an attached or prior user-authored conversation image resolves to image editing, using `edit` when the selected model supports it or `variation` otherwise. The Composer does not expose a saved-image library picker. This inference is deterministic and remains bounded to the selected model; an unsupported operation fails closed. No model ranking, model substitution, cloud fallback, provider fan-out or hidden retry is allowed. The narrowly defined text-to-image intent handoff in Section 3.3 is the only exception to single-stage modality dispatch; it never changes the user's selected models.

The current text and vision adapters remain independent: Local GGUF text uses its existing CLI path; GGUF image understanding uses the verified one-shot vision server and adjacent projector; Local Ollama image understanding requires the selected model's live `/api/show` vision capability. This Batch does not replace those routes.

### 3.2 Prompt-intent precedence in Auto image task mode

- Auto mode must classify the current prompt's explicit task intent before using conversation image history as a task-selection signal.
- A noun-qualified creation request (for example, `make a car picture`, `create an image of a car`, or `draw a car picture`) resolves to `image_generation`, even if an earlier user-authored image exists in the conversation. Prior image availability alone must never convert an explicit generation request into editing.
- Explicit edit operations (for example, `edit this photo`, `change the color of this image`) resolve to `image_editing`; contextual follow-up edit instructions may use the latest valid preceding user image when no current source is attached or selected.
- Explicit Generate/Edit task selection continues to take precedence over Auto classification. Explicit Edit still requires a valid source image and fails closed when none is available.

### 3.1 Follow-up image-edit source continuity

- For a follow-up user prompt that resolves to `image_editing`, an explicitly attached image takes precedence; absent a new attachment, the latest preceding user-authored Chat image may supply the source.
- If neither is supplied on the current turn, Desktop may resolve the source from the latest preceding **user-authored** Chat message that contains non-empty image bytes with an `image/*` media type. Assistant-authored images and malformed/non-image payloads are not source candidates.
- The resolved bytes must enter the existing authenticated ChatAssetManager/native image-edit path as a transient input asset. Conversation history is not a substitute for model selection, runtime capability verification, asset ownership checks or execution-time Provider/fingerprint guards.
- A color-change instruction naming an object (for example, `change color M to gold`) is an image-edit request when a valid source image is available; it must not be reported as a completed edit through a text-only response. If source bytes or an eligible local image model are unavailable, the request fails explicitly rather than claiming an image was generated.

### 3.3 Model-assisted image-task intent recovery

A first-pass Desktop intent classifier routes clear image-generation/editing prompts directly to the image path. If that deterministic classifier returns no image intent, the selected local text model may signal a modality handoff in its response, but only under all of these constraints:

- The Composer must already hold an exact user-selected local image-generation model from Add Model → Image generation & editing. The text model cannot select, rank, activate or substitute another image model.
- For eligible ordinary Chat requests, Desktop appends an internal handoff instruction to the local text-model prompt. Computer Use and text-file disclosure flows are excluded.
- The text model may return only the strict MYAGENT_IMAGE_TASK_BEGIN / JSON / MYAGENT_IMAGE_TASK_END envelope for generate or edit. Desktop validates the exact envelope, schema version, allowed task and byte-for-byte original_prompt equality with the current user turn. Missing, malformed, extra-text, altered-prompt or unsupported-task envelopes are ordinary model responses and never authorize dispatch.
- The original user prompt—not model-authored prose, a paraphrase, translation, expansion or inferred prompt—is sent unchanged to the selected image model. The internal envelope is never shown as the user-facing answer.
- edit handoff additionally requires a valid user-owned source image already attached, explicitly selected or available from the latest preceding user-authored image turn. The existing asset ownership, verified capability, source-lineage and execution-time Provider checks remain mandatory.
- On a valid handoff, Desktop suppresses the text model's intermediate answer, retains the single original user turn, and dispatches exactly once to the selected image model in the same conversation. The text interaction is not retried. A cancelled/failed image operation is not automatically retried.
- No handoff is permitted for image explanations, image descriptions, hypothetical scenarios, instructions about how to create images, Computer Use, or requests that merely mention an image.

This is a constrained task-modality handoff, not automatic model fallback or model substitution. If the exact local image model is not selected, no handoff instruction is issued; normal model selection guidance remains authoritative.

## 4. Capability evidence

Evidence states are distinct:

- **Declared:** catalog/provider metadata says the capability may exist.
- **Verified:** a bounded runtime probe or successful capability-specific validation proves it for the exact model/runtime.
- **Manual:** the user has explicitly selected a model or supplied a preference. Manual input does not create runtime evidence.

Only **Verified** evidence admits execution. Declared-only capabilities remain visible as unavailable/not verified. Evidence should be bound to the exact model identity and runtime identity/version; where available, include immutable model revision or artifact digest, runtime artifact digest, target architecture, probe/test identifier and observation time.

## 5. Model and runtime selection

A selection is an opaque pair:

- `runtime_id`
- `model_id`
- immutable lowercase SHA-256 `runtime_fingerprint` (64 hexadecimal characters)
- immutable lowercase SHA-256 `model_fingerprint` (64 hexadecimal characters)

All four values bind capability evidence to one exact runtime/model artifact pair. A changed runtime or model fingerprint is a different selection and must be re-probed/re-verified. These identifiers are not filesystem paths. The Backend resolves them through its existing managed model/runtime inventory and applies the existing path, digest, signature and runtime-verification rules. The Desktop must not send arbitrary executable paths or ask the model to choose another model.

Batch 1 added a pure Backend capability contract and registry. Batch 3 now adds the MLX-Gen image-generation adapter and API. Activation reports capability as `declared`; only a successful local generation registers the exact model/runtime pair as `VERIFIED`. Local tests and real Apple Silicon acceptance remain pending.

## 6. Request identity and payload boundary

A multimodal request must carry:

- opaque `request_id` and conversation identity;
- one resolved task identifier (explicitly selected or deterministically inferred by the user-visible Auto capability mode);
- exact user-selected `runtime_id` and `model_id`;
- bounded prompt/instruction;
- opaque managed asset identifiers for image input, where required;
- a versioned quality profile identifier supported by that adapter.

Do not place raw local filesystem paths in the Chat transcript, API response, provider context or telemetry. Batch 2 adds the Backend ChatAssetManager and authenticated local asset API: transient inputs/generated results use request-bound opaque IDs. Generated image outputs remain transient in the Chat asset store; Desktop's image Save As action opens the native file-save dialog and exports the image bytes to the user-selected destination without recording a local path in transcript/API/provider context/telemetry. This filesystem export is distinct from optional managed ChatAssetManager persistence, which remains a separate explicit operation. Batch 5 integrates the MLX-Gen image-generation/editing path with these opaque asset IDs and the ordinary Chat timeline. Existing GGUF/Ollama text and image-understanding paths remain unchanged and continue to use their established attachment contracts.

## 7. Failure and lifecycle semantics

Stable failure categories include:

- `MODEL_SELECTION_REQUIRED`
- `SELECTED_MODEL_NOT_FOUND`
- `CAPABILITY_UNSUPPORTED`
- `CAPABILITY_NOT_VERIFIED`
- `LOCAL_RUNTIME_UNAVAILABLE`
- `MODEL_RESOURCE_LIMIT_EXCEEDED`
- `MODEL_EXECUTION_FAILED`
- `REQUEST_CANCELLED`
- `REQUEST_TIMED_OUT`

No failure category permits cloud fallback, automatic model substitution, provider fan-out or automatic retry. The only permitted two-stage modality handoff is the exact-prompt, strict-envelope image-task handoff defined in Section 3.3; it is one intentional text-to-image dispatch, not a retry of a failed image execution. Request cancellation, timeout, process cleanup and resource release must be bound to the same request identity. A partial successful stage remains reportable if a later stage fails; completed stages must not be silently repeated.

## 8. Security and ownership

- Providers and inference adapters reason or generate content; they do not mutate Workspace or arbitrary filesystem paths.
- Model output remains untrusted. Workspace changes continue exclusively through ActionProtocol → ActionValidator → ActionExecutor.
- Ordinary Chat asset reads/writes are owned by Backend `ChatAssetManager`; model adapters receive bounded decoded bytes or opaque asset handles, never ambient filesystem authority. Only explicitly saved generated outputs are durable. Computer Use continues to use its separate VisualEvidenceStore.
- Computer Use remains text-only. No image, screenshot, generated image, binary or multimodal payload is sent to its model/runtime.
- Remote endpoints and cloud model IDs are not valid targets for this capability.

## 9. Current support versus target scope

| Capability | Current repository evidence | Batch 1 result |
|---|---|---|
| Text generation | Local GGUF and Local Ollama adapters exist | Existing behavior retained |
| Image understanding | GGUF vision and Ollama vision paths exist with capability checks | Existing behavior retained; registry contract added |
| Image generation | MLX-Gen 0.38.0 adapter, managed model-package reuse, exact activation, transient output API and Batch 5 Chat composer/timeline integration are committed; new Desktop/Backend local validation and real Apple Silicon generation are pending | Source implementation exists; capability remains unaccepted until successful real generation registers exact model/runtime evidence |
| Image editing | MLX-Gen 0.38.0 image-to-image/edit and latent-variation adapter, capability-gated API and source/output asset lineage are committed; focused Backend tests are reported passing; real Apple Silicon runtime/visual validation remains pending | Source implementation exists; capability remains unaccepted until the exact selected model completes a real local edit and registers verified evidence |
| Chat asset lifecycle | Backend ChatAssetManager, authenticated local API, transient ownership/TTL, explicit generated-output save and Desktop asset client are committed; the saved-image picker is not exposed in the Composer | Source integration exists; Batch 5 local validation and Batch 6 persistence/restart acceptance remain pending |

Do not mark image generation/editing as supported because a model catalog or Web provider declares it. The relevant local engine, model lifecycle, security review and real-model validation must exist first. Auto capability mode never auto-selects a model; a model must be selected explicitly before dispatch.

Batch 5 adds a user-visible ordinary Chat image mode. Its exact model selection is manual; Auto capability only infers generate versus source-edit from whether a source image is attached/reused and chooses a supported edit mode from that selected model. This is not automatic model routing and does not make unverified capabilities executable. Developer-reported focused tests pass (Backend 53/53, Desktop 84/84); full suites and real-device acceptance remain pending. Batch 6 adds an API/asset lifecycle integration regression and a detailed local acceptance protocol. See `docs/roadmap/MULTIMODAL_CHAT_BATCH_6_ACCEPTANCE.md`.

## 10. Delivery sequence

1. **Batch 1 — Capability contracts and manual local admission:** this document, ADR-083, typed Backend capability registry and focused tests.
2. **Batch 2 — Asset Management:** Backend ChatAssetManager, request/conversation-bound opaque IDs, bounded Pillow raster decoding, quotas/TTL, atomic explicit generated-output persistence, lineage and authenticated local APIs. Source and tests are committed; developer-local validation is pending. Existing inference routes are not migrated yet.
3. **Batch 3 — Local image generation runtime:** runtime/model compatibility, verified artifacts, quality profiles, cancellation/resource limits and real-model tests.
4. **Batch 4 — Local image editing runtime:** image-to-image/inpainting contracts, source/output asset lineage, safety and real-model tests.
5. **Batch 5 — Unified Chat orchestration/UI:** explicit image-mode entry, exact manual model selection, optional source-bounded Auto capability mode, staged progress, same-conversation image results, saved-image reuse, cancellation and partial-failure semantics.
6. **Batch 6 — End-to-end acceptance:** local-only/network isolation, cancellation, memory pressure, persistence/privacy, packaged Desktop and model-quality acceptance.

Native Inference / Phase 25.7 remains OPEN / NOT ACCEPTED until its existing release, lifecycle, provider-integration and packaged acceptance gates are satisfied. This multimodal contract does not waive them.

## 11. Typed Image Generation Provider lifecycle (ADR-090)

Image Generation is a first-class, independent Chat specialty backed only by the dedicated `mlxgen_mlx` runtime. Its Active Provider lifecycle is separate from the generic ProviderFactory and generic ProviderDefinition endpoints.

- `GET /api/v1/image-generation/providers` lists typed image Provider records.
- `POST /api/v1/image-generation/providers` adds one exact downloaded model/repository/pinned-revision identity after a matching live MLX-Gen activation exists. The record starts disabled.
- `PATCH /api/v1/image-generation/providers/{provider_id}` enables or disables only the Provider record. Enabling requires VERIFIED capability evidence for the exact runtime and model fingerprints.
- `DELETE /api/v1/image-generation/providers/{provider_id}` removes only Provider metadata. It never deletes model artifacts or Chat assets.
- Provider records store no arbitrary model path. Model files remain owned by managed inference storage.
- The Desktop Active Providers panel exposes the typed MLX-Gen lifecycle; generic HTTP/Ollama execution is not used.
- Chat Add Model displays the Image Generation specialty alongside Text and Vision. Its assignment remains independent of Text/Vision assignments. Removing its selected-model chip affects only the conversation assignment, not the Active Provider.
- A newly added Provider starts disabled. A declared candidate may be used for its explicit first local capability-verification generation; after successful generation, the exact fingerprint pair becomes VERIFIED and the Provider may be enabled. A disabled, already-verified Provider is not offered as an executable Chat selection.
- Generate/Edit continue through the existing MLX-Gen endpoints and ChatAssetManager. Generated results remain transient until explicit save; source/output asset lineage is retained.

Local Backend and Flutter validation for this lifecycle is pending. This section does not claim real Apple Silicon runtime acceptance.

**Execution-time enforcement:** Generate/Edit re-check the typed Provider registry. If a Provider record exists, execution must match its exact runtime/model fingerprints. A disabled Provider may pass only the declared first-generation verification probe; subsequent generation and all edits are rejected until the Provider is enabled. An enabled Provider with stale fingerprints is rejected rather than silently rebound. The model inventory marks a Provider executable only when its persisted enabled state, current activation fingerprints and VERIFIED capability evidence all match.


## Desktop image-generation loading presentation

- While an image-generation or image-edit request is active and no result asset has arrived, Desktop renders a transparent 1:1 loading area over the existing conversation glass surface. It contains a 28 × 26 neon cyan-blue dot matrix with a travelling wave/ripple field and a glass-styled percentage pill at the lower-right; there is no opaque black fill or decorative heading.
- The square 1:1 transparent area is capped at 380 logical pixels and aligns to the same conversation-wide side as user/assistant turns: right for RTL and left for LTR. It must not be centered independently. The dot color comes from `MyAgentTokens.primaryBright`, with a restrained neon glow; the percentage pill uses the existing glass token and matching accent. The completed image retains the same conversation-direction alignment and hover-only Save action.
- The selected FLUX model continues through the exact manually selected local MLX-Gen runtime; no model substitution or cloud fallback is introduced. Backend reads MLX-Gen 0.38.0 --json-events JSONL incrementally. It uses normalized runtime progress when present; when an event omits that field, it derives the same step-based fraction from the runtime's step / total_steps. Both values are runtime facts, not elapsed-time simulation. The integer percentage is monotonic and capped at 99 while generation/asset registration is active; 100 is emitted only after the transient result asset has been registered successfully.
- Desktop starts a request-scoped progress read immediately and continues polling the authenticated GET /api/v1/image-generation/progress/{request_id}?conversation_id=... endpoint at a bounded 350 ms interval. Backend returns progress only when both opaque request and conversation identities match. Polling is non-overlapping and cancelled on completion, failure, cancellation or widget disposal.
- The wave runs from a monotonic elapsed-time ticker; its phase is never normalized or reset by a repeating animation cycle, so it does not replay after a short finite sequence. The animation remains decorative and independent of runtime progress. Progress reporting does not change model selection, local-only execution, ChatAssetManager ownership, transient retention or explicit-save semantics. Regression coverage includes FLUX-shaped step-only events, monotonic progress, LTR/RTL alignment, transparent glass rendering and long-running wave animation. Developer-local validation and macOS visual acceptance remain pending.

## 11. Built-in cloud WebView image-output ingestion (ADR-127)

This section is a narrow exception for user-requested image output only. It does not change the local-only execution policy for multimodal inference.

- The eligible source must be the fresh assistant response from the exact selected built-in WebView Provider and active Request. Provider capability metadata alone is not proof of generated media.
- The Desktop WebView bridge must return typed media bytes correlated to the exact Request ID and capture generation. It must not pass a remote URL for Backend retrieval or scrape unrelated page images.
- The initial format and resource boundary is JPEG, PNG or WebP; maximum 4 MiB per image, 8192 pixels per axis, 4,194,304 decoded pixels, one frame, up to four images and 16 MiB aggregate bytes per response.
- The local Backend validates Request status, conversation ownership, Provider allowlist, signature, declared media type, dimensions and full raster decoding before creating a transient generated Chat asset.
- Only an opaque asset ID enters the Chat message/transcript. Bytes remain transient under ADR-084 retention/quota controls; durable persistence requires an explicit user save action.
- No local user image is uploaded to a cloud Provider by this path. No asset is sent to Computer Use, Provider Tool, Workspace or a remote store.
- Unsupported extraction, stale capture, incomplete transfer, cancellation, timeout, invalid media, quota exhaustion or ownership mismatch fails closed and produces no successful image message.

See `docs/architecture/ADR-127-cloud-webview-image-output-ingestion.md`. This is a contract target, not evidence that the implementation or live WebView E2E is complete.

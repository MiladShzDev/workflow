# Chat Attachment Contract

**Status:** SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING
**Decision:** ADR-082
**Scope:** Ordinary Chat attachment selection and local inference dispatch. Computer Use remains governed by its existing disclosure contract.

## 1. Composer behavior

- The Chat composer exposes one paperclip attachment control.
- The picker uses an unrestricted file type filter. A file may be selected and displayed even when its format is not currently processable.
- This implementation supports one attachment per message. Selecting another file replaces the pending selection; the user may remove the pending file before sending.
- While pending, every selected file type is displayed inside the black prompt-input surface, above the prompt TextField. The TextField remains present and editable below the attachment preview/chip; the attachment is not rendered in the surrounding glass frame.
- Filenames are bounded to 240 characters and reject path separators, NUL, traversal markers and leading/trailing whitespace. The picker enforces a 20 MiB per-file selection ceiling. Supported UTF-8 text files are limited to 64 KiB; supported images are limited to 4 MiB.
- File bytes remain transient. Persisted conversation history never stores attachment bytes or local filesystem paths; text attachments retain a bounded filename marker, while image messages persist only the user's prompt. The active in-memory chat may retain image bytes solely to render the current message.
- Image attachments render as a 104×104 rounded-square preview in the composer; the close icon appears on pointer hover. After sending, the current in-memory chat displays the 176×176 image directly in the timeline, outside the user text bubble and without a surrounding message card. If the user also entered a prompt, that prompt appears in its own message bubble below the image. An image cannot be sent with an empty prompt: Desktop asks the user to enter the intended question and never injects a default image-analysis instruction. Image bytes remain transient and are not restored from persisted conversation history; text/non-image attachments retain the compact filename chip. The one-turn image-availability marker is retained in the in-memory model context, not shown as chat text.

## 2. Ordinary Local Chat capability matrix

| File class | Formats | Eligible model/runtime | Dispatch |
|---|---|---|---|
| UTF-8 text/reference | TXT, Markdown, JSON, CSV, XML, YAML, HTML, CSS, common source files, TOML, INI, LOG, SQL, common build files and text dotfiles | Local GGUF and Local Ollama | Decode strict UTF-8, reject NUL, append JSON-escaped untrusted reference content to the current prompt |
| Image | JPEG, PNG, WebP | Local GGUF with separately registered package-scoped `mmproj` | Existing verified one-shot `llama-server` + vision-role main GGUF + exact valid package-scoped `mmproj` path (ADR-081); Desktop enables this only for the independently selected vision Provider |
| Image | JPEG, PNG, WebP | Local Ollama | Only when the selected model's live `/api/show` response includes `vision`; Backend checks active Request immediately before image-bearing `/api/generate` |
| Other / unimplemented | PDF, Office, archives, audio, video, GIF, unknown extensions and other binary formats | None currently | Selectable, but sending returns `Not supported` |

Remote/API Providers currently have no ordinary Chat attachment transport contract and therefore return `Not supported` for attachments. Do not silently drop an attachment and continue the prompt as if the file was received.

### GGUF model/projector registration and Composer capability

- The main GGUF and its auxiliary `mmproj` are distinct files. Desktop stores the main file in `configuration.model_path` and the associated sidecar in `configuration.mmproj_path`; the projector is never registered as a second runnable Provider or concatenated into the main model path.
- Text and Vision are independent conversation task roles. The selected Text Provider is not used to infer, constrain or replace the selected Vision Provider. A local GGUF Vision Provider binds its own main model and exact `mmproj_path`; the projector remains an auxiliary artifact, not a standalone Provider. Settings → Providers → Add Local AI Providers lists discovered projectors as pairing choices when the package inventory identifies one or more main GGUFs. A single candidate is paired directly; when multiple candidates exist, the user explicitly chooses the compatible main model. Multiple projectors remain individually selectable and each selected pair is retained as its own Provider configuration.
- When the vision-capable Provider is explicitly assigned to the `vision` task role, attaching a supported image uses the existing GGUF vision endpoint automatically. The independent `text` role continues to route plain text. There is no separate Local Image Mode switch. A GGUF without a valid selected sidecar rejects image attachments before dispatch.
- Backend remains authoritative: it revalidates the main model, the exact selected regular/readable package-scoped projector, packaged vision executable and image payload before starting inference. An invalid explicit projector fails closed; Backend does not substitute another sidecar. UI metadata does not replace runtime verification.

## 3. Local Ollama image request

Desktop sends these additional fields only for an ordinary, explicitly user-selected image attachment:

- `image_base64`: Base64-encoded image bytes.
- `image_media_type`: exactly `image/jpeg`, `image/png` or `image/webp`.
- `request_id`: required opaque local Request identity.

Backend validates the request shape, media type, Base64, byte ceiling, file signature and bounded image dimensions (maximum 8192 per axis and 4,194,304 pixels). An image attachment is rejected when Computer Use is enabled, a text disclosure is present, or Operation-bound visual evidence fields are present. A missing Request identity is rejected.

Ollama first checks the selected model's live `/api/show` capability response. If `vision` is absent, Backend returns `MODEL_NOT_VISION_CAPABLE`, which Desktop displays as `Not supported`. After capability discovery and immediately before the image-bearing `/api/generate` POST, Backend re-reads the exact Request and requires status `running`. This prevents dispatch after cancellation/terminalization.

## 4. GGUF image request

GGUF image dispatch remains the ADR-081 flow. Desktop sends the selected image to the local Backend vision endpoint. Backend requires the verified optional vision executable, main model and exact valid package-scoped `mmproj` selected by the Vision Provider; text-only inference remains on `llama-cli`. Missing, ambiguous legacy auto-discovery, unsafe or invalid projector/runtime conditions are displayed as `Not supported`. Image bytes are not persisted in conversation history.

## 5. Computer Use isolation

Computer Use does not use the ordinary image/binary path. In Computer Use mode, the paperclip accepts only TXT, Markdown, JSON and CSV and continues to use the authenticated text ingress, immutable digest, explicit review/approval and one-time Backend disclosure release. Images and other binary/multimodal attachments are rejected. No change to the Computer Use consent or execution boundary is implied by ordinary Chat attachments.

## 6. Failure behavior

- `BUNDLED_RUNTIME_NOT_VERIFIED` is a GGUF runtime-readiness failure returned by both the text `/gguf/generate` route and the image `/gguf/vision-generate` route. Desktop MUST NOT translate it into an image/Vision capability error.
- Desktop maps image-specific capability, projector and media-validation codes to the image-specific `Not supported` message only when the current Request includes an explicitly selected image attachment.
- Unsupported extension, Provider type, model kind or chat mode: Desktop displays `Not supported` and does not start inference.
- Runtime vision capability absent: Backend returns a typed capability error; Desktop displays `Not supported`.
- Malformed, oversized or media-type-mismatched image: reject before inference dispatch.
- Ollama Request no longer active: reject before the image-bearing POST.
- Runtime unavailable/network failure: report the actual inference failure; do not relabel an infrastructure outage as an unsupported format.

## 7. Validation gate

Required local commands and manual acceptance checks are tracked in `docs/history/VALIDATION_LOG.md`. Source and regression tests are committed, but local formatter, Flutter/Backend tests, analyzer, rebuilt macOS app and real GGUF/Ollama image smoke tests remain pending. No PASS is claimed.

## 8. Image generation/editing and unified multimodal contract

The current attachment contract covers input selection and the existing Local GGUF/Ollama image-understanding paths only. Batch 2 now provides a separate Backend ChatAssetManager with request-bound transient assets and explicit persistence for generated outputs, but the existing inference endpoints still use their legacy Base64 payloads until later Chat orchestration. It does **not** establish image generation or image editing support. Those capabilities remain unavailable until verified local engine/model adapters, integration and capability-specific validation are complete.

The target local-only/manual-selection/highest-quality policy, exact model/runtime capability evidence, no-fallback behavior and delivery gates are defined in `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md` (ADR-083). Do not interpret Web Provider catalog declarations or a model's advertised capability as proof that a local runtime can execute generation/editing.

This contract's Ordinary Chat attachment path does not carry attachments into Computer Use. Computer Use visual evidence is a separate Operation-bound flow governed by ADR-080 CU-G and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`: exact API allowlist plus explicit API consent, or Local Ollama live Vision probe plus dispatch-time authorization. WebView and Local GGUF remain text-only for Computer Use. ADR-083 does not widen the Ordinary Chat attachment boundary.

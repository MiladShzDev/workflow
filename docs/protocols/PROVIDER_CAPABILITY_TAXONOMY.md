# Provider Capability Taxonomy

## Purpose

The bundled Web provider catalog describes **service-level declared capabilities**. It is not an operational-readiness claim for the Desktop WebView adapter.

Runtime capability is established separately through the persisted capability-profile evidence model.

## Canonical capability IDs

| ID | Meaning |
|---|---|
| `chat` | Participate in an ordinary conversational request/response flow. |
| `text-generation` | Generate natural-language text responses. |
| `reasoning` | Multi-step reasoning or problem solving exposed by the service. |
| `vision` | Interpret visual inputs such as images, screenshots, or diagrams. |
| `image-input` | Accept image inputs in the service UI/API. |
| `file-input` | Accept user-uploaded files. |
| `file-analysis` | Analyze uploaded documents/data/files. |
| `web-browsing` | Search or retrieve current web content. |
| `deep-research` | Multi-step research workflow that searches/synthesizes multiple sources. |
| `image-generation` | Generate or edit images. |
| `video-generation` | Generate or edit video. |
| `code-generation` | Generate, explain, or transform source code. |
| `code-execution` | Execute code in a provider-managed runtime/sandbox. |
| `structured-output` | Produce schema-constrained or otherwise structured model output. |
| `voice-input` | Accept spoken/voice input. |
| `voice-output` | Produce spoken/audio responses. |
| `multimodal-input` | Accept more than one input modality in the same interaction. |
| `audio-analysis` | Analyze audio beyond transcription, such as classification or acoustic understanding. |
| `video-understanding` | Interpret video frames or temporal video content. |
| `embeddings` | Produce vector embeddings for semantic retrieval or similarity. |

## Evidence semantics

- **Declared** — represented by bundled/provider-definition metadata. This is a service capability declaration and may depend on plan, model, region, account, or feature flags.
- **Verified** — supported by runtime evidence such as a successful task outcome, probe, verification, or recorded history.
- **Declared + verified** — both signals exist for the same capability.
- **Manual** — explicitly supplied through the Capability Profile UI/API; manual values do not fabricate runtime evidence.

The backend may use metadata evidence as the initial profile signal, but production readiness and broad operational support must not be inferred from metadata alone.

## Catalog schema

Bundled Web catalog schema version **2** uses the same capability IDs at the top level and inside `capability_profile.capabilities`. The two lists must remain identical.

Provider-specific capability declarations are intentionally conservative. They should be expanded only when supported by current provider documentation or repository-backed runtime evidence.

## Current ChatGPT declaration

ChatGPT's bundled service declaration includes text generation, reasoning, vision/image input, file input/analysis, web browsing, deep research, image generation, code generation/execution, voice input/output, and multimodal input.

These are **service-level declarations**, not claims that the current generic Desktop WebView request bridge can exercise every one of those modes. Current runtime evidence remains tied to the capabilities actually exercised by the provider bridge.

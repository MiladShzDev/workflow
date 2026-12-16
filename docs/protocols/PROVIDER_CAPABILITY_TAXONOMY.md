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
| `coding` | Generate, review, explain or transform code as a service speciality. |
| `architecture` | Design software/system architecture and technical structure. |
| `ui-design` | Design user interfaces and visual layouts. |
| `writing` | Draft, revise and structure written content. |
| `artifacts` | Produce self-contained visual, document or interactive artifacts. |
| `search` | Search the web or other connected information sources. |
| `research` | Conduct multi-step research and synthesis. |
| `image-understanding` | Interpret images and visual inputs. |
| `image-editing` | Modify existing images. |
| `data-analysis` | Analyze structured data and produce insights/visualizations. |
| `document-creation` | Create documents or application/file deliverables. |
| `fact-checking` | Verify claims against evidence and sources. |
| `web-analysis` | Analyze web sources and synthesize findings. |
| `code-review` | Review source code for defects, quality and maintainability. |
| `debugging` | Diagnose and help repair software defects. |
| `repository-analysis` | Understand and analyze repository structure and source. |
| `multimodal` | Work across text and image modalities in one interaction. |
| `structured-output` | Produce schema-constrained or otherwise structured model output. |
| `voice-input` | Accept spoken/voice input. |
| `voice-output` | Produce spoken/audio responses. |
| `multimodal-input` | Accept more than one input modality in the same interaction. |
| `audio-analysis` | Analyze audio beyond transcription, such as classification or acoustic understanding. |
| `video-understanding` | Interpret video frames or temporal video content. |
| `embeddings` | Produce vector embeddings for semantic retrieval or similarity. |


## Bundled cloud WebView profiles

The five built-in cloud WebView providers have immutable service-specialty profiles in `backend/agent/providers/capabilities.py`. `CapabilityProfileService.profile_for()` returns these profiles directly; it does not ask a Provider to inspect, classify, or report its own capabilities. The shared `text-generation` baseline is added by the profile service.

| Provider ID | Fixed declared specialities |
|---|---|
| `chatgpt_web` | Coding, architecture, reasoning, web search, deep research, image understanding/generation/editing, file analysis, data analysis, writing, UI design, multimodal |
| `claude_web` | Coding, architecture, reasoning, image understanding, file analysis, data analysis, document creation, web search/research, writing, artifacts and interactive visuals |
| `gemini_web` | Coding, architecture, reasoning, web search/research, image understanding/generation/editing, file analysis, data analysis, writing, UI design, multimodal |
| `copilot_web` | Coding, web search, image understanding/generation, file analysis, data analysis, document creation and writing |
| `perplexity_web` | Search, research, fact-checking, web analysis, reasoning, file analysis, image generation and document/app creation |

These are curated service-level declarations, not a promise that every account, region, subscription, or current WebView adapter can exercise every feature. In particular, Claude does **not** generate photos or illustrations; its visual output is diagrams/charts/interactive visuals and its image capability is input/analysis. Copilot coding is based on Copilot Code, which is currently a preview and has separate account/region rollout conditions; it is not a guarantee that ordinary Copilot Chat exposes the coding workspace. Perplexity image generation and file/app creation are plan-limited. Gemini image generation/editing, ChatGPT image tools and Copilot image generation may also have account, plan, age, rollout or usage restrictions. A source-level typed image-output path now exists for the four profiles that declare image generation (ChatGPT, Gemini, Copilot and Perplexity); Claude is excluded by its fixed profile. Provider-specific DOM selector compatibility and live WebView-to-Chat rendering remain separate runtime acceptance gates.

### Official capability references

- OpenAI — [ChatGPT capabilities overview](https://help.openai.com/en/articles/9260256-chatgpt-capabilities-overview): search/deep research, image input and generation, file uploads, data analysis, reasoning and coding.
- Anthropic — [Claude vision](https://platform.claude.com/docs/en/build-with-claude/vision), [file uploads](https://support.claude.com/en/articles/8241126-upload-files-to-claude), [web search](https://support.claude.com/en/articles/10684626-enable-and-use-web-search), [research](https://support.claude.com/en/articles/11088861-use-research-on-claude), [file creation](https://support.claude.com/en/articles/12111783-create-and-edit-files-with-claude), and [image-generation limitation](https://support.claude.com/en/articles/9002504-can-claude-produce-images).
- Google — [Gemini image generation and editing](https://support.google.com/gemini/answer/14286560) and [file upload and analysis](https://support.google.com/gemini/answer/14903178).
- Microsoft — [Copilot image generation](https://support.microsoft.com/en-us/microsoft-copilot/using-image-generation-in-microsoft-copilot), [Create app image capabilities](https://support.microsoft.com/en-us/microsoft-365-copilot/frequently-asked-questions-about-create-in-the-microsoft-365-copilot-app), and [Copilot Code](https://support.microsoft.com/en-us/microsoft-365-copilot/copilot-code-build-and-refine-projects).
- Perplexity — [plan capability matrix](https://www.perplexity.ai/help-center/en/articles/11187416-which-perplexity-subscription-plan-is-right-for-you) and [Perplexity Pro feature details](https://www.perplexity.ai/help-center/en/articles/10352901-what-is-perplexity-pro).

The profile deliberately excludes voice, video generation, code execution, and any feature not confirmed as a stable Web-app capability in the cited product references. These profiles must be updated in code when official product capabilities materially change; no live capability probe is performed at request time.

### Capability ID normalization

The routing API accepts the hyphenated taxonomy forms and normalizes them to the code-owned specialization IDs. Current aliases include: code-generation → coding; image-generation → image_generation; image-editing → image_editing; vision/image-input → image_understanding; file-analysis → file_analysis; web-browsing → search; deep-research → research; data-analysis → data_analysis; and the matching code-review, repository-analysis, fact-checking, web-analysis, document-creation, ui-design and multimodal-input forms.

## Evidence semantics

- **Declared** — represented by bundled/provider-definition metadata. This is a service capability declaration and may depend on plan, model, region, account, or feature flags.
- **Verified** — supported by runtime evidence such as a successful task outcome, probe, verification, or recorded history.
- **Declared + verified** — both signals exist for the same capability.
- **Manual** — explicitly supplied through the Capability Profile UI/API; manual values do not fabricate runtime evidence.

The backend may use metadata evidence as the initial profile signal, but production readiness and broad operational support must not be inferred from metadata alone.

## Catalog schema

Bundled Web catalog schema version **2** uses the same capability IDs at the top level and inside `capability_profile.capabilities`. The two lists must remain identical.

Provider-specific capability declarations are intentionally conservative. They should be expanded only when supported by current provider documentation or repository-backed runtime evidence.

## Current ChatGPT fixed WebView profile

The current code-owned chatgpt_web profile includes text generation, coding, architecture, reasoning, search, research, UI design, multimodal input, image understanding/generation, file analysis, data analysis and writing.

The profile intentionally does not declare voice input/output, video generation or code execution. These are service-level declarations, not claims that the current generic Desktop WebView request bridge can exercise every listed mode. A separate source-level image-output path exists for the four image-generation profiles, but it is not runtime-accepted until provider-specific DOM capture and same-conversation Chat rendering pass live tests. Current runtime evidence remains tied to the capabilities actually exercised by the Provider bridge.

## Chat specialty versus Computer Use Tool transport

- The Add Model taxonomy groups Providers by declared capability IDs. CU-B profile resolution now requires the selected Session Provider to declare `chat` or `text-generation`, matching the **Text & conversation** specialty.
- Other specialties such as Coding, Research, Vision, image/audio/video generation or Embeddings do not by themselves qualify a Provider for the text Tool transport path.
- Chat specialty is not Tool Calling evidence. CU-B still requires an explicit reviewed `computer_use_tool_adapter` binding; Provider declarations remain untrusted and cannot expand the Backend-owned Tool Schema Registry or authorize execution.

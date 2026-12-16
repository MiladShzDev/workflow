## 2026-12-04 — Request-bound presentation HTML for ordinary Web Provider answers (SOURCE COMMITTED; VALIDATION PENDING)

The active cloud Web Provider response path is `ProviderBridge.respond`, which uses the normal `execution` transport with request-specific `MYAGENT_RESPONSE_BEGIN/END` framing; retired `chat`/`question` interaction modes are not used. For ChatGPT only, Desktop recognizes exactly one matching response-marker pair in that output-only prompt and captures a bounded, sanitized clone of the matching stable assistant turn when it contains loaded/visible HTTPS images. The original response text remains the source of truth for marker validation and output-contract validation. The optional `presentation_html` field travels separately through the Desktop bridge; Backend uses it only for text-format response display and only when it passes bounded passive-HTML checks. Structured output and image-generation asset paths are unchanged. The ConversationTimeline's existing RichResponseRenderer sanitizes and renders the HTML/image nodes in their original order. Desktop source: `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend source: `e28bd0b70f25f7cd963080c498538c402cd073d9`. Local validation and live Provider E2E are pending.

---

## 2026-12-01 — CPC-001 Batch 3 image-only artifact contract

For the four cloud WebView Provider profiles that declare `image_generation` (ChatGPT, Gemini, Copilot and Perplexity), an explicit image-generation request is image-only unless the user explicitly requests accompanying text. The Provider prompt receives an `IMAGE_ONLY_ARTIFACT` instruction in that case.

A verified image-only completion returns no Provider prose: the bridge result contains only opaque `[MYAGENT_IMAGE_ASSET:<asset_id>]` marker(s), together with typed metadata `artifact: {type: "image", asset_ids: [...]}`. Raw image bytes, Provider URLs and unverified references are never exposed in the conversation content. The existing Desktop timeline resolves opaque markers through the authenticated Chat Asset API.

Missing or unverifiable media fails closed with `provider_image_artifact_unavailable` and an empty result; a textual description is not accepted as a substitute for the requested image. Explicit text-companion requests retain text-plus-image behavior. Claude is excluded because its code-owned profile has no image-generation capability. The resolver uses static capability profiles; Provider self-description is not consulted. Local-model inference, routing, runtime, adapters and output paths are unchanged.

Source and regression coverage are committed. Developer-reported local validation for `pytest tests/test_provider_output_ingress.py tests/test_chat_asset_api.py` completed with **28 passed, 1 non-blocking AnyIO PytestRemovedIn10Warning**; targeted Ruff reported `All checks passed!`, and targeted compileall completed without diagnostics. This is focused Backend evidence only, not full Backend regression or live WebView acceptance. Live Provider validation remains deferred to CPC Batch 5.

---

## 2026-12-01 — CPC-001 Batch 2 strict artifact formats

The local `ProviderOutputContract` resolver recognizes explicit JSON-only and Python-source requests under the pre-existing shared contract. CPC-001 adds CSV-only and XML-only recognition exclusively for the five bundled cloud WebView Provider IDs (including their short aliases); other Provider paths retain their previous text/JSON/Python behavior. CSV requires strict parsing and rectangular rows; XML requires a single well-formed document and rejects DOCTYPE/ENTITY declarations. Matching outer format fences are normalized; mismatched fences, malformed artifacts and surrounding prose fail closed with `provider_output_contract_violation`.

For CPC cloud strict-format execution, the requested artifact is returned as content and parser-derived Action proposals are suppressed. This does not authorize or execute an Action, and Workspace mutation remains behind ActionProtocol → ActionValidator → ActionExecutor. Format selection is local; ambiguous requests continue to use the text fallback. No local-model inference, routing, runtime, adapter, or output path is changed.

Source and regression tests are committed. Developer-local tests and static validation are pending; no PASS is claimed.

---

## 2026-12-01 — Deterministic strict output formats

The shared ProviderBridge output-only prompt now adds a locally resolved typed output contract for explicit JSON-only and Python-source requests. The resolver is conservative and does not ask a Provider to classify the request. Python source requests take precedence when JSON is mentioned as data handled by the generated program.

For these two strict formats, Backend validates the final untrusted Provider response before returning it:
- JSON: the complete response (optionally enclosed in one outer JSON Markdown fence) must parse as exactly one JSON value; duplicate object keys, non-standard NaN/Infinity constants, surrounding prose, comments and malformed JSON are rejected.
- Python source: the complete response (optionally enclosed in one outer Python Markdown fence) must parse with Python's AST; surrounding prose and invalid syntax are rejected.
- A rejected strict-format response returns `provider_output_contract_violation` and no user-facing artifact.
- Other text/document/translation formats continue to use the shared output-only instruction and are not claimed to have deterministic syntax validation.
- Image generation remains on the separate ADR-127 typed media path; a text prompt or media claim is not proof of an image artifact.

The format resolver is local, immutable per request and intentionally limited to explicit wording. It does not infer a programming language from vague prompts. Provider output remains untrusted and any Workspace mutation still requires ActionProtocol → ActionValidator → ActionExecutor.

Regression source: `backend/tests/test_provider_output_contract.py`. Tests, Ruff, compileall, Dart validation and live WebView E2E were NOT RUN for this change by explicit user instruction; no PASS is claimed.

---

## 2026-11-30 — Fixed cloud profiles and one output-only request template

The five bundled cloud WebView Providers are fixed application integrations. Their service-level Capability Profiles are code-owned in backend/agent/providers/capabilities.py and returned by CapabilityProfileService.profile_for(); request-time Provider capability self-description is not used. The profile API exposes code_owned=true for these entries, rejects manual overrides/automatic metadata updates, and Desktop renders the profiles read-only. The reviewed profiles and their official product references are maintained in docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md. These profiles describe advertised service specialities only; they do not prove that a feature is enabled for a particular account, plan, region or WebView adapter.

Generic user requests do not enter Provider-backed semantic admission. The application does not send the Provider a classification task or ask it to return CHAT, QUESTION, TASK, PROJECT, confidence scores, or an operation graph. Generic request admission stays local. Explicit mission: / project: prefixes remain the existing local compatibility path.

ProviderBridge uses one shared output-only prompt builder for ordinary execution. Explicit Project planning remains a separate planning interaction with its dedicated planning contract; the retired CHAT/QUESTION response-only interaction modes are not active for the five CPC-001 cloud WebView Providers. The original user text is retained inside USER_REQUEST delimiters. The contract asks the Provider to return only the requested deliverable: code without explanatory prose, valid JSON when requested, only the translation when requested, the requested document/artifact, or only the media artifact when the user explicitly requests media. An explanation is returned when an explanation itself is requested. Unsolicited introductions, conclusions, process descriptions and follow-up offers are excluded. Request-correlated response markers are transport framing only and are removed before the user-facing result is returned.

ProviderBridge.respond has no chat/question/project classification parameter and invokes Provider.send(prompt, request_id) using the normal execution transport default. The lifecycle transport value is not interpolated into the prompt. Any internal lifecycle metadata remains an implementation detail of the WebView bridge, not a Provider request to classify the user's conversation.

Provider output remains untrusted. Workspace changes still require the existing ActionProtocol → ActionValidator → ActionExecutor boundary. For explicit image-generation requests, the image-generation-capable WebView Providers (ChatGPT, Gemini, Copilot and Perplexity; Claude is excluded by its fixed profile) now have a separate source-level typed media path: Desktop captures bounded image bytes from the fresh request-correlated assistant node and uploads them through the authenticated local Chat Asset API. Backend validates the active Request and capture generation, creates transient generated assets, and ProviderBridge adds only opaque asset markers to the user-facing result. This path does not alter local multimodal inference routing or enable local-to-cloud uploads. Focused local validation and live WebView-to-Chat E2E are still required before claiming that image artifacts are delivered through MYAGENT.

Regression coverage was updated for the absence of the Provider classifier API, local-only generic admission, response-only routing without conversation labels, the unified output-only prompt, and the five fixed cloud profiles. Backend tests, Ruff, formatting, compileall and live WebView/media E2E have NOT been run in this environment; no PASS is claimed.

---

## 2026-11-30 — ChatGPT outbound prompt body verification

For ChatGPT WebView turns, the Desktop bridge now verifies the actual outgoing `POST /backend-api/f/conversation` request body against the exact original prompt before accepting the corresponding response stream. Verification is correlated to the active request ID and capture generation. The body is read only from a clone (or the explicit Fetch init body), bounded to 2 MiB by UTF-8 byte length, parsed as JSON with bounded traversal, and compared by exact string equality. Only status and body length are retained and may be emitted in a request-correlated metadata-only diagnostic; raw prompt/body content is not logged or persisted. A mismatch or unreadable body fails closed; a pending verification keeps the response observer waiting. The original Fetch request is not delayed or consumed by verification. The expected prompt is held only in the in-memory page probe for the active turn and cleared in the Desktop request-finally path; request-clone reading is bounded and does not fall back to an unbounded body read.

This is a Fetch-path verification. XHR/non-JSON/unreadable payloads are not accepted as verified. It does not establish live ChatGPT WebView compatibility until local macOS E2E confirms the actual request path and body shape. Regression source includes exact-match, escaped Unicode/newline/quote, malformed JSON, empty prompt and substring-only rejection cases.

Implementation commits: `cdf680d50d408a4694b6b24b9a1b47284b3eb930`, bounded-read/prompt-memory cleanup `d3f83b6b7e2ecab0645864b93f45435b5e97c3f0`, UTF-8 byte-budget enforcement `3743b901bb31d3bb0849a3e19a8acabc663411fa`, final guard formatting `cb44225483e5abfd1391fc894b110eb395954336`, and safe verification-status diagnostics `1258c7b3dd8eecd8a8b7750d9b7382897bec9eae`; test commits: `ca62922fa14d7a87d0363b4be24a445a2cc8d541` and formatting `9484aa72e3637f9e26829b217dac6923121a2087`.
Local Flutter format/test/analyzer and live macOS WebView E2E: NOT RUN in this environment; no PASS is claimed.

---

## 2026-11-30 — Provider status polling timeout semantics

The Desktop Provider Panel submits a Provider prompt exactly once, then polls the idempotent `GET /api/v1/providers/request/{request_id}` endpoint. The 180-second polling deadline is the total lifecycle budget; the 10-second HTTP timeout is only a per-read bound.

A per-read `TimeoutException` is transient transport uncertainty, not evidence that the Provider request failed. Desktop retries only the status GET within the remaining total polling deadline. It MUST NOT resubmit the prompt as part of status recovery. A terminal Backend status is returned immediately. Invalid payloads, request-identity mismatches, non-200 responses and other protocol errors remain fail-fast; only per-read timeouts are retried. The final timeout is reported only when the overall polling deadline expires.

Regression coverage: `desktop/test/services/provider_service_test.dart`. Local Flutter validation is required before acceptance.

---

## 2026-10-21 — Semantic validator diagnostics follow-up

The rejection diagnostic now reports a bounded reason code and marker/frame metadata without logging provider response content. A correlated CHAT-envelope fixture covers a matching 20-hex token and mismatched END token. These are unvalidated source changes; the contract is unchanged and live E2E remains NOT ACCEPTED.

---

## 2026-10-21 — Live semantic-admission rejection evidence (not accepted)

The user's real macOS E2E reached a terminal ChatGPT SSE capture and extracted a semantic candidate, but the Desktop bridge rejected it before backend routing (`network_acceptable=false`, `semantic_candidate_invalid`). Therefore the required separate fresh-conversation CHAT/QUESTION response interaction did not occur in this run. Metadata-only validator rejection diagnostics and a correlated-envelope regression test were added, but the patch remains unvalidated. The two-stage contract remains required; do not treat the classifier JSON as the user-facing answer.

---

## 2026-10-21 — Separate and correlate Provider interaction stages

A non-empty natural-language request begins with a dedicated `semantic_admission` interaction that classifies only the request type. The classifier response uses the semantic BEGIN/END markers correlated to the outer request ID and must not answer the user or produce an operation graph.

After classification, the next interaction must use a fresh ChatGPT conversation when the Provider is ChatGPT. This reset applies to all routed stages (CHAT, QUESTION, TASK semantic resolution, and PROJECT planning), and the pending reset state is correlated to the provider/request pair so one request cannot consume another request's reset marker.

- CHAT/QUESTION: send the original user request in a response-only interaction. The provider answer must be wrapped in `MYAGENT_RESPONSE_BEGIN_<token>` and `MYAGENT_RESPONSE_END_<token>`; the backend validates the matching token and removes only those outer marker lines.
- PROJECT: send the original user request to the dedicated Project-planning template in a separate `planning` interaction. The planning JSON must be wrapped in `MYAGENT_PROJECT_BEGIN_<token>` and `MYAGENT_PROJECT_END_<token>`; plan normalization happens only after marker validation.
- TASK: request structured operation semantics in a separate interaction. The resulting operations remain proposals and still require the canonical ActionProtocol, ActionValidator, and ActionExecutor path.
- Missing or mismatched response markers fail closed. Provider-generated content between markers is untrusted data and must be preserved as content, not treated as executable instructions.

This is source-level implementation only. Backend tests, Flutter tests, and a real macOS end-to-end run remain required. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Fresh-conversation reset must be verified (VALIDATION PENDING)

For ChatGPT semantic_admission, clicking a New Chat control is not by itself a successful reset. Desktop must verify that the previous conversation ID is no longer active (and visible message turns are cleared) and that the composer remains available before submitting the internal classification prompt. If that state cannot be confirmed, the request fails closed rather than risking stale artifact/code context. The latest user E2E still has no semantic contract candidate, so this verification change is not claimed as a complete fix. Implementation: 2b6ef0f7ef3e7b4ee81b496a4d92d6a958cf1ae6; regression test: 8baeea3008ad96af9ccb99f65180832b067267d1. Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Semantic admission conversation isolation

ChatGPT `semantic_admission` starts in a fresh conversation to reduce contamination from prior transcript or artifact/code state. The user-facing `chat`/`question` stage remains a separate fresh conversation so internal classifier output cannot become the answer. Failure to establish a fresh conversation must fail closed; arbitrary assistant content is not semantic admission. Live macOS validation is pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## Response completion boundary — ChatGPT CHAT/QUESTION

A provider response is not complete merely because text or media is visible in the provider UI or because a DOM snapshot remains unchanged across samples. For ChatGPT `CHAT` and `QUESTION`, the Desktop bridge waits for the correlated SSE capture to be available and terminal before publishing either the network extraction or a DOM/body fallback. Provider terminal status is transport lifecycle evidence, not semantic validation: response-only validation still rejects internal prompts, transient state, and known orphaned image-prompt fragments. This rule is specific to the ChatGPT WebView integration and does not replace the completion contracts of other providers. See ADR-051.

---

## 2026-10-26 — Provider credential error-chain suppression (VALIDATION PENDING)

Credential resolution and provider-owned credential cleanup now raise generic `ProviderCredentialResolutionError` messages with `from None` so SecretStore backend exceptions and opaque references are not exposed through ordinary chained tracebacks. Regression assertions cover suppressed cause/context for both lookup and cleanup failures in `backend/tests/test_provider_credential_resolver.py`.

Local tests have not been executed in this environment. This is a narrow traceback-disclosure mitigation, not proof that all application logging is secret-safe. Run the focused resolver and secret-store tests locally before acceptance.

---

# Provider Contract

## Provider Responsibility
Reasoning، planning، coding، research، analysis و response generation.

## Provider Non-Responsibilities
Filesystem mutation، command execution و اجرای Action خارج از Local Agent.

## 2026-10-20 — Distinguish response-only CHAT/QUESTION from Action execution

The provider lifecycle has two semantic stages but three Stage-B interaction modes:
- `semantic_admission`: internal classification only; never shown as the answer.
- `chat` / `question`: response-only calls that return the provider's natural-language response directly and must not pass it through Action extraction or execution.
- `execution`: task/action-oriented calls whose provider output is parsed through the ActionProtocol validation path.

The original user prompt is preserved across semantic admission and Stage B. The canonical intent selects the route; the canonical goal is routing context and must not replace the original request. Prompt templates may add mode-specific instructions, but must retain the user’s actual request and must not turn a response request into a description of what the assistant could provide.

This contract is source-reviewed against `backend/api/providers.py`, `backend/agent/execution/execution_engine.py`, and `backend/agent/execution/provider_bridge.py`. The reported macOS E2E still returns a 123-byte meta-response, so runtime compliance is not accepted yet.

## Two-Stage Provider Lifecycle — Canonical Contract

A Provider-backed request that requires semantic admission has two ordered interactions under one outer request identity:

1. semantic_admission — non-executing NLU interpretation. Its output is internal semantic control-plane data, never the user-facing response, and never emits execution_completed.
2. execution — user-facing response generation or task execution output. It starts only after successful semantic admission and is the only interaction eligible to emit the single execution_completed event.

Stage A must be validated and canonicalized before Stage B starts. Its resolved_intent is routing context, not the final answer and not a replacement for the original user task.

For say hello: semantic_admission returns the NLU graph with intent_class CHAT and goal say hello; execution then produces the user-facing hello response.

request_id identifies the outer request. interaction_kind is the mandatory lifecycle discriminator; prompt-string inspection is not an authority. If needed, interaction_id may identify an individual interaction without creating a second request lifecycle.

A non-empty provider response that cannot be canonicalized as the required semantic graph is a semantic-admission failure and must fail closed with a semantic-resolution reason rather than waiting for the generic execution timeout.

Stage A and Stage B for one outer request must not run concurrently. Each stage has a bounded budget. A late response from one stage must not overwrite another stage's state or response.

## Two-Stage Lifecycle Rules

A semantic_admission interaction is internal NLU control-plane data only. It must be canonicalized before execution and can never be the user-facing result. An execution interaction may start only after successful semantic admission and is the only interaction eligible to emit execution_completed. The outer request_id may correlate both interactions; interaction_kind is mandatory and prompt text is never the lifecycle authority. Non-empty but invalid semantic output must fail closed as semantic_resolution_failed rather than waiting for the generic execution timeout.

## Interaction Lifecycle

Provider calls carry an explicit interaction kind across the ProviderSession → WebView bridge boundary. semantic_admission is non-executing NLU interpretation; execution is user-facing provider response generation. The same outer request_id may correlate both interactions, but interaction_kind is the lifecycle discriminator.

## Artifact Content Generation

- Coding-artifact decomposition must use an output contract appropriate to the requested file type. Markdown (`.md`) requests require the actual Markdown document, not a description of Markdown formatting; plain-text (`.txt`) requests require the requested text content.
- The backend must pass the requested artifact path and original task into extraction so the extractor can apply the relevant content-shape checks before creating a canonical `create_file` Action.
- For a request that specifies a Markdown heading and a bullet count, extraction must reject responses that omit the heading or do not match the requested number of list items. Rejected output must fail closed; it must never be written as an artifact.
- Provider output remains untrusted. A valid extracted artifact is still converted to an Action and must pass the existing ActionProtocol, ActionValidator, and ActionExecutor boundaries before Workspace mutation.

## Routing
Provider selection باید policy-driven باشد و fan-out ناخواسته ایجاد نکند.

## Desktop ProviderService Boundary
ProviderService queue and polling responses must be validated fail-closed, including exact boolean success and request identity. A rejected or mismatched response must never enter polling or terminal-state handling.


## Registered Artifact Production — Current Partial Implementation

For provider-backed Tasks with a `TaskOutputContract`, the production path may declare a `format_id` or infer a registered format from the destination extension. A known registered format must be validated before the canonical Action is executed. Provider output remains untrusted and must pass `ActionProtocol → ActionValidator → ActionExecutor`; a successful provider response alone is not artifact evidence.

For registered text formats, production execution verifies Workspace read-back after Action success: exact content equality, byte size, SHA-256, and format validity must match the produced candidate. Read-back uses the shared secure `FileSystemManager`; Action success alone is not reported as sufficient artifact proof.

**Implementation status: PARTIAL / NOT VALIDATED.** This post-mutation read-back check does not make publication transactional: if read-back fails, the Workspace mutation may already exist. `ArtifactManager.register` is now the shared format-validation authority: direct `ProjectLifecycleComposer.register_artifact` calls inherit registered text-format validation and fail closed for unsupported binary registration. The production provider-task path is still not automatically connected to ArtifactManager registration after its verified read-back. The generic-composition `TaskOutputContractExecutor` now requires the same `FileSystemManager` instance as the canonical `ActionExecutor` for registered text formats, validates candidate content before mutation, and verifies exact content/byte-size/SHA-256/format after Action success. This generic path still has no transaction-safe rollback or ArtifactManager registration after read-back. Binary artifact production is not supported by this text-only production path. Do not treat registered format validation as a claim that arbitrary formats can be produced.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## Provider-First Semantic Request Admission (2026-10-19)

The canonical contract is `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`. Natural-language requests must enter provider-backed `semantic_admission` before routing; local keyword/regex rules are not authoritative intent classifiers. The existing two-stage lifecycle remains: Stage A returns canonical internal intent; Stage B returns the user-facing answer or execution output. Stage A never answers the user or executes an Action.

CHAT/QUESTION execution may return ordinary text or supported rich content and must not be rejected solely because it is not JSON Action data. Response extraction and Action extraction are separate contracts. Any Workspace mutation remains subject to `ActionProtocol → ActionValidator → ActionExecutor`; raw HTML/DIL/provider text is never an implicit write request. PROJECT must persist its plan and stop until explicit Resume Build.

Implementation status: contract and focused regression tests added on `main`; local validation not run in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED.


## 2026-11-30 — Output-only Provider request contract (supersedes Provider-first admission)

The Provider is a response generator, not a request classifier. User requests must not be sent to a Provider for semantic admission, CHAT/QUESTION/TASK/PROJECT classification, confidence scoring, or intent-graph generation. Generic requests pass through the local request gate unchanged. Explicit local project prefixes may continue through the existing deterministic local project admission path.

Every Provider-facing text prompt uses an output-only contract:
- answer the original user request itself;
- do not classify or label the request;
- return only the requested content;
- do not add an introduction, preface, conclusion, follow-up offer, self-reference, process description, or unsolicited explanation;
- honor explicit output formats (source code only, valid JSON only, translation only, or the requested document/artifact);
- provide an explanation only when explanation is itself requested;
- never emit internal routing labels, semantic graphs, or project plans unless explicitly requested by the user.

The request text is preserved inside a delimited untrusted-content section. Internal request IDs, correlation markers and lifecycle metadata may remain in transport control fields, but interaction names such as chat, question, task, project, and semantic_admission must not be interpolated into Provider-visible prompt text.

The response-only marker envelope is transport framing, not user content; the bridge removes it before returning the answer. The ordinary execution path uses the same output-only instructions without response markers, so the existing response/action parsing boundary remains unchanged. Provider output remains untrusted and any Workspace mutation still requires ActionProtocol → ActionValidator → ActionExecutor.

Validation status for this change: source committed; local tests and live WebView E2E have not been run in the maintainer environment. No PASS is claimed.

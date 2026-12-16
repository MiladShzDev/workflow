# Cloud Provider Completion Contract — CPC-001

## Purpose and scope

This contract governs completion of the five bundled cloud WebView Provider integrations only:

- `chatgpt_web`
- `claude_web`
- `gemini_web`
- `copilot_web`
- `perplexity_web`

The corresponding short Desktop controller IDs (`chatgpt`, `claude`, `gemini`, `copilot`, `perplexity`) are treated as the same integrations.

No CPC-001 batch may change local-model inference, local model routing, Ollama, llama.cpp, Diffusers, local multimodal inference, model inventory, local runtime lifecycle, or local model adapters. Shared code may be changed only when the cloud behavior is explicitly scoped and regression evidence demonstrates no local-model behavior change. A cloud-only requirement is not grounds for a general local inference refactor.

## Current cloud WebView interaction contract

For the five target cloud Provider IDs, Desktop accepts only:

| `interaction_kind` | Status | Meaning |
|---|---|---|
| `execution` | Allowed | Ordinary user request / response generation |
| `planning` | Allowed | Explicit Project planning interaction |
| `semantic_admission` | Rejected | Retired Provider-first request classification |
| `chat` | Rejected | Retired response-only lifecycle mode |
| `question` | Rejected | Retired response-only lifecycle mode |
| Any unknown value | Rejected | Unsupported transport mode |

The Desktop HTTP bridge and `WebViewBridgeService.send` enforce this policy before controller lookup, request activation, or Provider UI interaction. The policy is Provider-scoped: non-target bridge consumers retain their existing interaction vocabulary and behavior.

Generic user requests are admitted/classified locally. The original request is sent directly to the selected cloud Provider using the shared output-only prompt contract and the normal `execution` lifecycle. Desktop must not issue a classifier prompt or a second response-only turn, and must not reset ChatGPT into a new conversation to isolate a classifier turn that no longer exists.

Explicit Project planning remains a distinct `planning` interaction. It is not generic conversation classification and must retain its request correlation and planning-response validation behavior.

## Legacy compatibility boundary

- Persisted historical task/result envelopes may still contain CHAT/QUESTION or semantic-admission metadata. Desktop task-history rendering may continue to recognize and suppress internal semantic payloads so they are never displayed as user-facing answers.
- Such historical rendering compatibility is not permission to issue those interaction kinds to the five target cloud Providers.
- Historical semantic extraction helpers may remain temporarily in the bridge source while they are unreachable from the target Provider send boundary. They must not be reconnected to the generic request path.
- Legacy helper removal must be a separate bounded change if it would otherwise disturb shared capture, planning, request lifecycle, cancellation, or provider compatibility.

## Required invariants

1. Capability profiles remain code-owned and fixed for the five cloud integrations.
2. Provider specialization/capability self-description is not used for routing.
3. Generic request classification remains local; no CHAT/QUESTION/TASK/PROJECT classifier turn is sent to a cloud Provider.
4. The original user request is preserved for the Provider response turn.
5. `planning` remains available for explicit Project planning only.
6. Request identity, capture generation, cancellation, timeout, terminal-state and per-Provider serialization guarantees remain intact.
7. Provider output remains untrusted. Workspace mutation still requires ActionProtocol → ActionValidator → ActionExecutor.
8. The local-model paths listed in the scope exclusion remain unchanged.

## Batch register

### Batch 1 — Desktop Legacy Isolation

Implemented source intent:
- remove the obsolete ChatGPT fresh-conversation reset state and classifier/answer reset sequence;
- enforce the target-cloud interaction allowlist (`execution`, `planning`);
- reject `semantic_admission`, `chat`, and `question` at the Desktop HTTP and service boundaries;
- preserve non-target WebView interaction compatibility;
- preserve explicit Project planning and historical task-result rendering compatibility;
- add regression coverage for cloud rejection, planning acceptance, and non-target compatibility.

Developer-local focused Flutter tests are reported PASS (143 tests). A subsequent `flutter analyze` run completed with 140 `info` diagnostics and no reported `error` or `warning`; the earlier analyzer compile errors in `conversation_timeline.dart` were absent from the subsequent run. Formatting is not an acceptance requirement. Per the CPC execution plan, live macOS WebView smoke/E2E is deferred until all five batches are implemented; Batch 1's final integrated acceptance is therefore deferred to Batch 5.

### Batch 2 — Strict Artifact Output Contract

Source and regression coverage implemented for the existing strict JSON/Python contracts and two additional deterministic formats:

- JSON: exactly one JSON value; duplicate object keys and non-standard NaN/Infinity constants are rejected.
- Python: the complete artifact must parse as Python source.
- CSV: strict CSV parsing, non-empty header/first row, and consistent column counts are required.
- XML: exactly one well-formed XML document is required; DOCTYPE and ENTITY declarations are rejected.
- A single matching outer Markdown fence is normalized for the selected format; mismatched language fences and surrounding prose fail validation.
- Format resolution remains local and conservative. CSV/XML are recognized only for the five cloud WebView Provider IDs and their short aliases; non-cloud Providers retain their prior text/JSON/Python behavior. Ambiguous requests retain the text fallback.
- For cloud strict-format execution, parser-derived Action proposals are suppressed so a requested artifact is not reinterpreted as an Action. Existing ActionProtocol/ActionValidator/ActionExecutor boundaries remain unchanged.
- Provider identity is carried through output-only prompt construction and response validation. No local-model inference, routing, runtime, adapter, or output path was changed.

Source/test authoring is committed on `main`. Developer-reported macOS focused validation: **23 pytest tests passed** with one AnyIO/PytestRemovedIn10Warning; targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. `git diff --check` was not reported. Batch 2 focused automated validation is PASS; integrated WebView acceptance remains deferred until Batch 5.

### Batch 3 — Image-only Artifact Enforcement

Source and regression coverage are implemented for the image-generation-capable subset of the cloud WebView integrations: ChatGPT, Gemini, Copilot and Perplexity. Claude remains excluded because its code-owned profile does not declare `image_generation`.

- An explicit image-generation request with no explicit text companion request receives an `IMAGE_ONLY_ARTIFACT` Provider instruction.
- Image-only eligibility is derived from the fixed code-owned capability profile, not Provider self-description. Non-cloud/local Providers and cloud Providers without image-generation capability do not enter this contract.
- Verified, request-bound generated asset IDs are returned as opaque image markers only; Provider captions, acknowledgements and other prose are not included in the image-only response.
- The successful bridge envelope carries typed metadata: `artifact: {type: "image", asset_ids: [...]}`. Raw media bytes, Provider URLs and unverified IDs remain outside the transcript.
- If the image artifact is missing or cannot be verified, the bridge fails closed with `provider_image_artifact_unavailable` and an empty result; it does not substitute a textual description for the image.
- If the user explicitly requests accompanying text, the existing text-plus-image behavior is retained.
- Both execution and response-only bridge paths use the same media transformation/enforcement helper. Desktop's existing opaque-marker renderer remains the presentation boundary; no local-model or Desktop source path was changed.

Source and regression tests are committed on `main`. Developer-local pytest, Ruff and compileall validation are pending; no PASS is claimed. Live WebView smoke/E2E remains deferred until all CPC batches are implemented.

### Batch 4 — Cloud Provider WebView E2E

Source-level capture/transfer preflight is now implemented for the four fixed image-capable WebView Providers (ChatGPT, Gemini, Copilot and Perplexity; Claude remains excluded):

- Desktop provider-to-host mapping is centralized and tested for short and canonical IDs. Host matching accepts only the exact Provider host or its true subdomains; lookalike suffixes and Claude are rejected.
- Before any target-cloud prompt is injected into a WebView composer, Desktop now verifies that the active page hostname belongs to the selected Provider (`chatgpt.com`, `claude.ai`, `gemini.google.com`, `copilot.microsoft.com`, or `perplexity.ai`). Cross-Provider origins and lookalike suffixes fail closed with `provider_host_mismatch`; this guard applies to ordinary execution and explicit planning, not only image capture.
- The capture metadata returned from the WebView includes the exact bridge `request_id`; Desktop rejects a completed capture whose request identity differs, whose generation is invalid, or whose image count is outside 1–4.
- Before image extraction, the WebView capture gate requires the request-correlated DOM completion probe to be stable, the Stop control to be hidden, the Send control to be enabled, the fresh assistant node to remain connected, and a positive completion timestamp. The final metadata repeats the probe Request ID/generation and completion facts; Desktop validates them against the capture envelope before reading image bytes.
- Capture is bound to the exact probe object and exact assistant DOM node selected at capture start. The WebView rechecks probe identity, Request ID, generation, node identity and node connectivity during image retrieval and before marking the capture complete. Desktop requires the corresponding three provenance assertions in final metadata. Probe/node replacement or detachment fails closed.
- The DOM completion observer requires the same assistant node identity throughout its two-second stability window; a different node with identical text/HTML restarts the stability interval instead of inheriting the previous node's completion proof.
- Desktop regressions reject stale probe identity/generation, unstable or still-generating states, disabled Send, detached/replaced response nodes and missing completion timestamps.
- Authenticated Desktop transfer tests cover all four image-capable short IDs and canonical `*_web` IDs, and reject Backend responses with mismatched Provider, Request ID or capture generation.
- Backend API regression source exercises the authenticated ingress for all four image-capable Providers across short and canonical IDs, verifying request ownership and capture-generation metadata.

Provider response extraction is now scoped to a code-owned selector profile for each cloud Provider rather than falling back to the entire page body:
- ChatGPT: assistant-role message nodes.
- Claude: `.font-claude-response` and assistant test-id fallbacks; markdown content is extracted separately.
- Gemini: `model-response` / structured model-response content nodes.
- Copilot: `[data-content="assistant"]` and response-message fallbacks.
- Perplexity: answer/assistant test-id and prose-content fallbacks.
The extractor removes nested duplicate matches, selects the last visible assistant root, strips hidden accessibility labels and controls from the content clone, and returns only that response text. The completion observer uses the same Provider-scoped selector profile and detects both newly appended messages and in-place updates to the latest assistant node, while retaining request ID, generation and stable-completion checks. For non-CPC WebView consumers, the pre-existing generic observer selector set remains in place; the Provider-specific selector policy is restricted to the five CPC integrations. These selectors are provisional source-level candidates derived from public selector inventories, not live-verified MYAGENT WebView fixtures; provider UI compatibility remains an explicit live acceptance item.

This is source-level regression coverage, not live WebView E2E acceptance. Real UI extraction, actual image-byte delivery into the same Chat conversation, all five Provider ordinary-response smoke paths, and full Desktop/Backend integration runs remain pending. Per the user's execution sequence, live WebView testing is deferred until all CPC batches are implemented; no live PASS is claimed.

Selector research references (third-party, subject to drift):
- https://github.com/owenkleinmaier/glassbox/blob/main/SELECTORS.md
- https://github.com/Eshaan-Nair/ArcRift/blob/main/PLATFORM_SELECTORS.md
- https://github.com/JoonJ14/ai-conversation-navigator/blob/main/DOM-REFERENCE.md

### Batch 5 — Contract Closure and Regression Acceptance

**Status: ACTIVE — evidence consolidation and regression acceptance in progress; not closed.**

Focused developer-reported evidence now available:
- Batch 1: 143 focused Flutter tests passed; subsequent `flutter analyze` reported 140 info diagnostics and no errors or warnings.
- Batch 2: 23 focused pytest tests passed; targeted Ruff and compileall passed.
- Batch 3: the focused Backend command `pytest tests/test_provider_output_ingress.py tests/test_chat_asset_api.py` passed **28 tests** with one non-blocking AnyIO deprecation warning; targeted Ruff and compileall passed.
- Batch 4: `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` passed **57 tests**.

The Batch 3 and Batch 4 results above are developer-reported local evidence, not runs performed in this authoring environment. They are focused suites and do not establish full-project regression or live Provider UI acceptance.

**Remaining Batch 5 acceptance gates:**
1. Full relevant Backend cloud-provider regression selection, including ProviderBridge, strict output contract, capability profiles and asset ingress.
2. Full Desktop Flutter suite and `flutter analyze`.
3. Selected local-model inference/routing/runtime non-regression suites, with no CPC-induced local-path changes. The executable local regression selection is defined below; it is a preservation gate, not authorization to refactor local inference.
4. Live macOS ordinary-response smoke coverage for all five cloud Providers.
5. Live image capture and actual rendering in the same Chat conversation for ChatGPT, Gemini, Copilot and Perplexity; Claude remains excluded by its fixed capability profile.
6. Integrated cancellation, stale-capture cleanup and exact Request/Provider/capture-generation correlation checks.

Do not mark Batch 5 or CPC-001 CLOSED until these gates have actual local/live evidence.

### Batch 5 — Local-model non-regression gate (developer-local execution required)

Run the following from `backend/` on the current `main` checkout. These suites cover the direct GGUF adapter/planning/parser/foundation and generation path, followed by the signed compatibility, adapter-dispatch and lifecycle matrix defined by UMRMP Batches 09–13:

```bash
.venv/bin/python -m unittest \
  tests.test_llama_cpp_adapter \
  tests.test_gguf_planning_pipeline \
  tests.test_gguf_metadata_parser \
  tests.test_native_inference_foundation \
  tests.test_gguf_inference -v

.venv/bin/python -m unittest \
  tests.test_native_inference_api \
  tests.test_model_runtime_compatibility \
  tests.test_runtime_consent_provider \
  tests.test_runtime_inference_adapters \
  tests.test_native_inference_batch09_13_acceptance \
  tests.test_runtime_consent_api \
  tests.test_runtime_install_operations \
  tests.test_runtime_activation_api \
  tests.test_runtime_activation_controller \
  tests.test_native_inference_real_model_e2e -v
```

The real-model E2E is opt-in and requires its documented immutable Hugging Face coordinates and an explicitly configured executable. Do not enable it or trigger model downloads as part of this preservation gate unless those prerequisites are intentionally configured. A skipped opt-in test is not evidence of real inference.

Run the following from `desktop/`:

```bash
flutter test \
  test/managed_runtime_inference_section_test.dart \
  test/native_inference_tuning_settings_test.dart \
  test/native_inference_service_test.dart \
  test/services/provider_definition_service_test.dart
```

Record the exact local output in `docs/history/VALIDATION_LOG.md`. These selections are sourced from `docs/roadmap/UMRMP_BATCH_09_13_ACCEPTANCE_MATRIX.md`, `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/protocols/LOCAL_GGUF_INFERENCE.md` and `docs/desktop/DESKTOP_TESTING.md`. They do not replace the live macOS Provider gates and do not imply that managed runtime acquisition, installation or real model inference is accepted.


## Batch 1 validation status

**AUTOMATED VALIDATION RECORDED; INTEGRATED WEBVIEW ACCEPTANCE DEFERRED.** The developer reported 143 focused Flutter tests passing and `flutter analyze` completing with 140 info diagnostics and no error/warning in the subsequent run. Live macOS WebView smoke/E2E is intentionally deferred until all five CPC batches are implemented. Do not claim live WebView PASS before that evidence is supplied.


Batch 4 source-level follow-up: `desktop/test/services/webview_bridge_service_test.dart` now includes a matrix over all five cloud WebView Providers and their short/canonical IDs. It asserts that ordinary `execution` and explicit `planning` are admitted, retired/unknown interaction kinds are rejected, and request-capture correlation accepts only the exact request ID. This is a pure contract regression test; it does not simulate a live Provider page or replace live WebView E2E. The developer-reported focused Flutter run subsequently passed 57 tests across the two focused WebView bridge and Chat image-asset test files. This remains unit/regression evidence, not a live Provider-page test or E2E acceptance.


The byte-transfer stage now repeats the same provenance gate for every Base64 chunk: exact Request ID and capture generation, complete capture status, same probe object, same assistant node, connected node, stable completion state, hidden Stop and enabled Send. A final provenance check runs after all chunks and before capture buffers are consumed. This closes the gap between one-time metadata validation and multi-call WebView chunk reads.


**Desktop selection correction (2026-12-01):** `test/discovery_runtime_section_test.dart` is not present on current `main` (GitHub contents lookup returned 404). The command above therefore uses the existing `test/managed_runtime_inference_section_test.dart` as the available managed-runtime UI regression. This replacement does **not** claim direct widget coverage for `DiscoveryRuntimeSection`; that coverage remains an explicit gap until a current test is identified or restored. Do not retry the deleted path.

## 2026-12-08 — GGUF Computer Use transport stream flag compatibility

The shared OpenAI-compatible Provider transport always emits `stream: false` for a non-streaming Tool Intent completion. The dedicated GGUF Computer Use API now explicitly accepts this protocol-owned field and rejects any value other than the boolean `false`. This resolves the prior mismatch where the endpoint allowlist rejected a valid non-streaming request before runtime verification. No streaming response path, engine-side constrained decoding, Tool Intent validation, admission or execution policy is enabled by this change. Local regression validation and a live Desktop retest are pending.

---

## 2026-12-06 — Provider HTTP failure diagnostics

The dynamic HTTP Provider transport now converts non-2xx responses into a typed failure carrying only the numeric HTTP status and an optional bounded stable error code. It extracts a code only from `detail.code` or `error.code` when the value matches the canonical uppercase identifier form. Response bodies, upstream messages, request payloads, headers, credentials and filesystem paths are never retained in the exception or exposed through the ProviderBridge result.

ProviderBridge returns this safe diagnostic in its existing failure envelope instead of collapsing a known HTTP response into the generic `Provider execution failed` reason. It also emits a warning containing only the HTTP status and validated code (or `unavailable`) so the Backend log can identify the rejected API contract without dumping request or response content. This makes local GGUF Computer Use API responses such as HTTP 422 actionable while preserving fail-closed behavior: no response body is parsed as a Tool Intent and no Tool admission or execution gate changes.

The latest observed Desktop 422 has not yet been reproduced with this diagnostic path. Its exact API error code therefore remains unknown until developer-local retest.
---

## 2026-12-06 — live Gemma positive path and deterministic unknown-Tool rejection

The developer-reported focused Backend suite now passes **38 tests and 17 subtests** (one non-failing AnyIO deprecation warning). The real Gemma live request also generated the expected positive `observe_application` intent, which passed the production response decoder and trusted Registry. The live test then failed because it expected a second unconstrained completion to emit an arbitrary unregistered sentinel Tool; Gemma instead repeated the valid Tool. This is not a security-boundary bypass: prompt obedience is not guaranteed by ordinary text completion.

The live harness has been corrected to make only one real model request, then derive a deterministic adversarial response by changing that returned envelope's Tool name to the unregistered sentinel. The unchanged production decoder must reject it. This separates real-model positive interoperability from deterministic local unknown-Tool rejection; it does not claim the model obeys a conflicting prompt or that the engine enforces a schema. The updated live test is committed; rerun it, Ruff and compileall locally.

---

## 2026-12-06 — bounded JSON Markdown fence normalization

The live Gemma 3 4B IT run successfully returned the expected Tool Intent content but wrapped it in one standalone ```json Markdown fence. The generic Provider response decoder correctly rejected that non-JSON wrapper. The GGUF-only text-completion boundary now performs narrowly-scoped transport normalization: it removes exactly one complete, standalone ```json fence and passes only the inner content to the unchanged strict decoder.

This is not JSON repair and does not relax the shared Provider decoder. Preambles, trailing prose, alternate fence labels, unclosed/malformed fences and embedded fences are not normalized and remain subject to strict rejection. No retry or model-output repair is introduced. Unit regression tests cover accepted and rejected wrapper shapes.

Source committed; local tests and the repeated live Gemma run are pending. The prior live evidence remains 34 passed / 1 failed across the focused batch, with Ruff and compileall passing; the failure was the fenced assistant content described above, not an inference-server error.

---

# Local GGUF Computer Use — text-completion contract (ADR-138)

**Current decision:** GGUF Computer Use uses ordinary chat completion on the existing, unmodified llama-server. MyAgent does not send `response_format`, JSON Schema, grammar or constrained-decoding options to the inference engine.

## Backend adapter flow

1. The trusted Provider Tool turn builds the exact negotiated Tool Intent contract from the Backend Tool Schema Registry.
2. `GGUFComputerUseInferenceService` validates that contract and `GGUFTextCompletionAdapter` projects its allowed Tool names, schema versions and closed argument schemas into bounded prompt text alongside the task.
3. The service sends a normal OpenAI-compatible `/v1/chat/completions` request over its private UDS, with per-process Bearer authentication. No engine-side structured-output field is sent.
4. The response is returned as untrusted assistant content. The GGUF inference service does not construct a `ProviderToolCall`, admit an intent or execute a Tool.
5. The existing `OpenAIStructuredOutputToolResponseAdapter` (used here as the OpenAI-compatible response-envelope decoder) parses the JSON content, rejects duplicate keys/extra fields/invalid envelope structure, resolves only negotiated Tools, checks schema version and validates arguments against the trusted Registry.
6. `ProviderToolResponseIngress` independently validates Session/Request correlation and provenance and performs the existing durable Request-bound admission. Only the existing `TrustedProviderToolConsumer`, Operation approval and Action execution path can continue the Tool lifecycle.

The phrase “structured output” in the shared Provider Tool route describes the canonical Tool Intent envelope. For GGUF it does **not** mean the inference engine constrains generation.

## Failure and security rules

- The prompt contract is bounded and generated only from trusted Backend registry data; model output is always untrusted.
- Malformed JSON, duplicate keys, trailing prose, oversized/deep output, unknown or unnegotiated Tool names, schema-version mismatch, invalid arguments and stale provenance fail closed.
- Invalid output never reaches admission or execution. No automatic unconstrained retry, hidden repair, or fallback is permitted.
- A model that cannot reliably follow the prompt may be unusable for Computer Use. This is a model compatibility limitation, not a reason to weaken validation.
- Private UDS, per-process API key, bounded response streaming, timeout/cancellation propagation and child-process termination/reaping remain mandatory.
- The inference engine source, pin, build lock, bundled manifest and verifier are not modified by ADR-138.

## Gemma 3 4B IT live acceptance

Run from `backend/` with the exact existing local model and the same already-installed llama-server executable selected for the current developer runtime. Do not build a fork or a modified engine.

```bash
MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER="/absolute/path/to/existing/llama-server" \
MYAGENT_GGUF_COMPUTER_USE_MODEL="/absolute/path/to/gemma-3-4b-it-q4_0.gguf" \
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```

The test performs one real text completion with the production Tool Intent contract and verifies that the positive result passes the production response decoder and trusted Registry. It then derives a deterministic adversarial envelope from that live response by replacing the Tool name with an unregistered sentinel, and verifies that the same decoder rejects it. The synthetic negative case tests MyAgent's fail-closed boundary; it is not a second model completion, a conflicting-prompt obedience test, or evidence of engine-side schema enforcement. Request-bound admission remains a separate ingress integration gate.

## Validation commands

```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_live.py \
  tests/test_provider_tool_structured_output.py \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_route_integration.py \
  -q -rs
ruff check agent/inference/gguf_computer_use_inference.py \
  api/native_inference.py \
  tests/test_gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_live.py
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  api/native_inference.py
```

**Current status:** source implementation committed. Developer-reported focused pytest passed 38 tests and 17 subtests on the prior live-test harness. The real Gemma positive completion passed the production decoder and Registry, but that run ended on the old conflicting-prompt sentinel assertion. The corrected live test is committed; its rerun, plus Ruff and compileall, remain pending. The previous strict-engine-schema candidate-build instructions below are historical evidence for the superseded decision and are not current acceptance requirements. Signed app-bundle verification remains a separate release gate; developer-candidate execution must not be reported as signed-app acceptance.

---

## 2026-12-06 — Upstream llama.cpp schema patch reviewed; pin update held pending Gemma proof

A source-level review of upstream [PR #31862](https://github.com/ggml-org/llama.cpp/pull/31862), merge commit `57577675aaefbc37119e7246f526843af2f44836`, narrows the next experiment but does **not** yet justify changing the project pin.

The PR stores JSON Schema separately and routes it through chat-template parsing. It also changes `common_chat_session::apply_sampling` so that an output-format grammar is cleared when the chat template returns no grammar text. This is intended to avoid applying a JSON grammar to template boilerplate. However, it also means that if the selected Gemma 3 4B IT chat template does not consume the `json_schema` template input, the output-format grammar may be removed rather than enforced. The selected GGUF's actual embedded template has not yet been inspected against this candidate behavior, and no live run on a candidate built from this commit has been supplied.

The merge commit is **1,184 commits ahead** of project pin `620d2225cc436ab0b001e3200e590e3b286ef9ab` (the old pin is the merge base). This is a broad runtime upgrade with source, recursive submodule, toolchain, dependency, build and signing implications; it is not safe to update only the revision string.

**Decision:** leave `desktop/macos/InferenceEngines/build-lock.json`, `desktop/assets/inference_engines/bundled_engines_manifest.json`, `backend/agent/inference/bundled_runtime.py` and verifier fixtures unchanged. Do not weaken `strict: true`, add an unconstrained retry, or treat parseable JSON as sufficient.

**Next experiment:** build the candidate revision in an isolated source/build directory without replacing the current candidate. Inspect the actual Gemma 3 embedded chat template and verify the candidate's template-parser path. Then run the existing opt-in real-GGUF test and add/execute a negative control proving a schema-invalid completion cannot be accepted if the template does not apply the schema. Only after positive constrained generation and the negative control pass should the build-lock/manifest/verifier pin be advanced. The candidate must subsequently be rebuilt and verified from the signed app bundle; a developer-local candidate binary is not packaged-runtime acceptance.

This supersedes the earlier provisional wording in this document that described PR #31862 as a confirmed fix for the selected Gemma model. The patch is a **candidate fix requiring model-specific proof**, not an accepted runtime correction.

---

## 2026-12-06 — CU-GGUF.2 live strict-schema rejection root cause (UPSTREAM RUNTIME FIX IDENTIFIED; ACCEPTANCE BLOCKED)

The developer-reported live Gemma 3 4B IT run passed executable/model preflight and private-UDS health readiness, then failed at chat completion with HTTP 400, `Failed to initialize samplers: std::exception`. The bounded stderr shows `common_sampler_init` attempting to prefill the JSON output-format grammar with the chat template's generation prompt. In this run, the generated grammar requires `<start_of_turn>model\\n`, while the generation prompt is `<start_of_turn>model `; the prompt prefix therefore does not belong to the grammar and sampler initialization aborts before token generation.

Inspection of the pinned upstream source `ggml-org/llama.cpp@620d2225cc436ab0b001e3200e590e3b286ef9ab` confirms that `common/sampling.cpp` feeds generation-prompt tokens into output-format grammars. Upstream merged [PR #31862](https://github.com/ggml-org/llama.cpp/pull/31862) at `57577675aaefbc37119e7246f526843af2f44836`; its server changes preserve the JSON Schema for the chat-template parser rather than constraining template boilerplate with the raw schema grammar.

**Engineering disposition:** this is an upstream llama.cpp compatibility defect exposed by the Gemma chat-template path. MYAGENT's strict closed-schema contract, single-intent envelope, UDS transport, API key and stable public error mapping remain unchanged. Do not remove `strict: true`, weaken the schema, silently retry without constraints, or substitute unconstrained JSON. The source pin is shared by the signed-bundle verifier and build manifests; changing it requires a controlled build-lock/manifest/verifier update and a rebuilt signed runtime. The developer's current candidate executable is not the final app-bundle artifact. Live acceptance remains blocked until the selected pinned runtime produces a schema-valid completion and is validated from the intended bundle.

### Live acceptance diagnostic update (2026-12-06)

The first real-model invocation using Gemma 3 4B IT Q4_0 reached llama-server readiness over the private UDS, then received HTTP 400 from `/v1/chat/completions`. This is evidence that process startup, UDS readiness and request delivery occurred; it is not evidence of successful constrained generation. The adapter now retains a bounded upstream status/message on its internal exception for local diagnostics while keeping the public API error code stable and withholding upstream text from API responses. The live test prints the bounded diagnostic on failure. Local revalidation of this correction is pending; preserve the exact next failure output before changing schema or model settings.

## 2026-12-06 — CU-GGUF.2 opt-in real-runtime interoperability harness (SOURCE COMMITTED; LOCAL ACCEPTANCE PENDING)

Added `backend/tests/test_gguf_computer_use_live.py`, an opt-in acceptance test that launches the exact supplied llama-server executable against a real local GGUF through the production inference service. It exercises the pinned server's UDS `--host` contract, HTTPX UDS transport, API-key authentication, health readiness, constrained JSON Schema completion, response decoding, and the service's process/socket cleanup. The test is skipped unless both executable and model paths are supplied; it does not download a model or use a fake server. This harness is not evidence that the packaged runtime or any model has passed.

Run from `backend/` on the target macOS machine:

```bash
export MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER="/Applications/MyAgent.app/Contents/Frameworks/InferenceEngines/llama-server"
export MYAGENT_GGUF_COMPUTER_USE_MODEL="/absolute/path/to/your-model.gguf"
# Optional: set values appropriate for the host/model.
export MYAGENT_GGUF_COMPUTER_USE_MODEL_ID="$(basename "$MYAGENT_GGUF_COMPUTER_USE_MODEL")"
export MYAGENT_GGUF_COMPUTER_USE_THREADS=4
export MYAGENT_GGUF_COMPUTER_USE_GPU_LAYERS=0
export MYAGENT_GGUF_COMPUTER_USE_CONTEXT_SIZE=2048
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```

The test must report **1 passed** (not skipped) for live interoperability evidence. A failure is a real compatibility result and must be retained verbatim for diagnosis. The default model ID is the GGUF filename; override it only when the server's reported model identity requires it. This focused smoke does not validate Desktop routing, provider provenance/admission, model quality beyond the single constrained response, full Backend, or overall Computer Use acceptance.

---

## 2026-12-06 — CU-GGUF.2 bounded completion-response streaming (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Computer Use llama-server completion request now uses HTTPX streaming rather than buffering the complete response through `response.json()`. The adapter enforces an 8 KiB decoded response-body ceiling while consuming chunks and rejects the response as soon as the ceiling is crossed, before JSON parsing. Invalid UTF-8/JSON is mapped to `invalid_llama_server_response`; the assistant content retains its own 8 KiB byte ceiling. The new regression checks that no later chunks are consumed after overflow and that process cleanup still runs. Source commit: cbcd12deb29e96b8f769cf40b14ae4bcb26f3a73. Local pytest/Ruff/compileall remain pending; live llama-server/model acceptance remains separate.

---

## 2026-12-06 — CU-GGUF.2 repeated-cancellation cleanup focused Backend validation PASS

Developer-reported macOS validation from backend/:
- Focused pytest for test_gguf_computer_use_api.py and test_gguf_computer_use_inference.py: **11 passed, 5 subtests passed**.
- Targeted Ruff over the inference adapter and both API/inference test modules: **All checks passed!**
- Targeted compileall over the same three files: completed without diagnostics.
- One non-failing AnyIO PytestRemovedIn10Warning reports use of the deprecated pytest CallSpec2 alias.

The regression specifically exercises a second cancellation arriving during child-process cleanup and verifies that the shielded cleanup still escalates termination and reaps the process before the original cancellation is propagated. This is focused Backend validation only; full Backend acceptance and live llama-server/real-model interoperability remain open.

---

## 2026-12-06 — CU-GGUF.2 Native API boundary regression coverage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/tests/test_gguf_computer_use_api.py` to exercise the API boundary for `POST /api/v1/native-inference/gguf/computer-use`: request allowlisting, verified-runtime and verified-server fail-closed behavior, exact forwarding of model identity/messages/strict response format/tuning/projector, and stable HTTP error mapping. Extended service tests to verify escalation from graceful termination to kill and reap when llama-server does not exit. Source commits: `8ec2daf21d11ce0dc24033291b8cd3b01f88e572`, `dba0440810c3da9b00f977f3ef12da1f68ea8410` and import-order correction `184cfd7834e10600477df09f152f4997e348347`.

The test source has not yet been executed in the developer-local Backend environment. Exact pytest/Ruff/compileall commands and their pending status are recorded in `docs/history/VALIDATION_LOG.md`. This is source-level regression coverage only; real packaged llama-server/model interoperability remains unverified.

---

## 2026-12-06 — CU-GGUF.2 focused Backend + Desktop regression validation

Developer-reported focused validation is now available on both sides of the local GGUF Computer Use route:
- Backend: 50 pytest cases and 7 subtests passed; targeted Ruff passed; targeted compileall completed without diagnostics.
- Desktop: 44 Flutter tests passed; targeted `flutter analyze` reported no issues; `git diff --check` completed without diagnostics.
- Desktop test scope covers model-selection policy, exact Operation/model binding, operation service and operation runner. Backend scope covers GGUF Computer Use inference, Provider Tool capability profile resolution/negotiation and Provider runtime factory.

This is a focused regression PASS, not full Backend/Desktop acceptance or a live packaged llama-server/real-model interoperability test. A Dart formatter run was not included in the supplied evidence. Exact commands and limitations: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — CU-GGUF.2 local Computer Use transport (SOURCE COMMITTED; VALIDATION PENDING)

GGUF Local Providers in the Text & conversation specialty now use CU-I's strict structured-output route over the verified bundled llama-server. Backend-owned JSON Schema constrains the response; the resulting proposal still passes through the existing CU-I provenance, admission and trusted consumer path. The per-interaction server binds to a unique private UDS socket (no TCP listener), remains API-key protected and single-lease, and is cleaned up after child termination/reaping on completion, failure or cancellation. Ordinary GGUF chat remains on llama-cli. Local validation and real-model acceptance are pending; no PASS is claimed. See ADR-136, LOCAL_GGUF_INFERENCE.md and COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-11-30 — Saved GGUF tuning applied to Local Computer Use (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- Both Desktop Local Chat and Computer Use now load the persisted Local AI Setup tuning before dispatching an explicitly selected GGUF Provider.
- `generateForLocalChat` forwards the effective `max_tokens`, `threads`, `gpu_layers` and `context_size` values to the existing GGUF endpoint. The settings retain their existing validation in `generateWithLocalGGUF` and Backend; Computer Use continues to use the text-only GGUF route.
- The separate Computer Use operation target-resolution inference path uses the same saved tuning. Ollama requests do not receive these GGUF-specific options, and direct service callers that omit tuning retain the established defaults (512 tokens, 4 threads, 0 GPU layers, 4096 context).
- The tuning store is the existing Local AI Setup per-user settings store; it is not model-specific. Its effective values, including the selected response profile's context/token policy, are forwarded unchanged.
- Regression coverage verifies exact GGUF option forwarding and that the Local Ollama chat route does not acquire GGUF tuning fields. Developer-local Flutter tests, formatting and analyzer validation remain pending; no runtime success is implied.

## 2026-11-18 — Focused GGUF Vision Backend contract regression validation

- Developer-reported Backend tests passed: `python -m pytest tests/test_gguf_vision_inference.py tests/test_native_inference_api.py::NativeInferenceGGUFVisionApiTests -q` — **15 passed, 1 AnyIO pytest deprecation warning**.
- This validates the focused Vision inference and API regression tests, not a real model/image smoke test or packaged `llama-server` runtime. Real local inference and macOS visual verification remain pending; evidence is recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-17 — Desktop Provider metadata for separate GGUF vision sidecars

- Desktop keeps the main model in `configuration.model_path` and the auxiliary projector in the separate `configuration.mmproj_path` field. It never combines the files or exposes the projector as a runnable model.
- A local GGUF Vision Provider binds one main model and one exact `mmproj_path` from the same package.
- When the managed inventory supplies a non-empty `package_model_ids` list for a projector, Desktop first requires exact model-ID membership and verified package containment. It then verifies filename-family compatibility. For generic sidecar names such as `mmproj-model-f16-4B.gguf`, which omit the model family, the compatibility check accepts only an exact parameter-size match (for example, a 4B main model); ambiguous or mismatched sizes fail closed. This does not expose the projector as a standalone Provider or weaken package/path validation. The Add Local AI Providers dialog lists each managed projector separately when the package inventory identifies one or more runnable main GGUF candidates. A single candidate is paired directly; when multiple candidates exist, the user explicitly selects the compatible main GGUF for that projector. Each selection creates a distinct Provider configuration. Explicit projector selection is validated for regular-file status, readability, non-empty size and package containment; it does not require the projector to be the only sidecar in the package. Legacy Provider definitions without an explicit projector retain the conservative unique-projector auto-discovery rule. Projectors are never standalone Providers.
- Ordinary Chat routes text to the exact `text`-role Provider and image attachments to the independently selected exact `vision`-role Provider. The selected vision Provider's `mmproj_path` is sent with the request; Backend validates that exact sidecar within its own main-model package and never falls back to another projector. If a legacy caller omits the path, Backend retains fail-closed unique-projector discovery. The verified `llama-server` and image payload are validated at request time.
- The text-only `gguf/generate` request contains no projector field. Only the image-bearing `gguf/vision-generate` request may include the `mmproj_path` supplied by its Vision Provider; this keeps the auxiliary projector out of the text inference contract.
- Local Flutter validation, packaged runtime verification and a real model/image smoke test remain pending; no inference success is implied by Provider metadata.

## 2026-11-18 — Fix llama-cli one-shot invocation for packaged build 11669

- Developer-provided macOS evidence showed that the bundled `llama-cli` build `0.7.0-dev (b11669-620d2225c)` rejects `--no-conversation` with `invalid argument`, causing every Backend text-generation request to exit with code 1 before model inference.
- The same GGUF and executable completed a real prompt successfully when invoked with `--single-turn`, `--no-display-prompt`, `--simple-io`, and stdin closed (`LLAMA_EXIT=0`). The Backend adapter now uses the supported `--single-turn` flag instead of `--no-conversation`; process execution remains shell-free with bounded timeout and cancellation cleanup.
- Regression coverage asserts the supported one-shot flag is present and the unsupported flag is absent. Existing response normalization continues to strip the echoed prompt, timing and shutdown framing.
- Developer's direct CLI smoke test is PASS; Backend regression tests after this source change have not yet been run locally. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — اصلاح شرط کامل‌بودن بستهٔ llama.cpp برای GGUF Vision

- دانلود Hugging Face برای یک revision در یک پوشهٔ package انجام می‌شود؛ فایل اصلی و projector در همان package باقی می‌مانند. Inventory عمداً فقط GGUF اصلی را به‌عنوان مدل قابل انتخاب نمایش می‌دهد و mmproj را به‌عنوان sidecar مخفی نگه می‌دارد. Backend هنگام درخواست تصویر projector مجاور را به `llama-server` متصل می‌کند؛ بنابراین نمایش یک مدل در فهرست، رفتار مورد انتظار است.
- علت مشخص کارنکردن Vision در برخی appهای موجود، شرط حفظ payload در Xcode بود: build phase وجود `llama-cli`، `llama-gguf`، `whisper-cli` و metadata را کافی می‌دانست و وجود `llama-server` را کنترل نمی‌کرد. در نتیجه یک payload قدیمیِ فاقد server می‌توانست به‌اشتباه کامل تشخیص داده شود و مرحلهٔ staging اجرا نشود.
- شرط Xcode اکنون وجود و executable بودن `llama-server` را نیز الزامی می‌کند. اگر app موجود payload ناقص داشته باشد، build عمداً fail می‌شود؛ برای جلوگیری از overwrite کردن فایل‌های موجود، یک build تمیز لازم است.
- Validation محلی تست Backend و ساخت/امضای macOS app هنوز باید توسط توسعه‌دهنده اجرا شود. تا آن زمان اجرای واقعی Gemma Vision تأییدشده محسوب نمی‌شود.

## 2026-11-16 — macOS canonical model/projector path test correction

The process adapter intentionally uses resolved absolute paths for the validated main model and projector. macOS temporary directories may be presented under either /var/folders or its canonical /private/var/folders target. The integration test therefore compares Path values against resolve() for both --model and --mmproj, rather than comparing the original input spelling as a raw string. This is a test-only correction; runtime behavior and the inference contract are unchanged. Test commit: eed97653f8330e46f5eb5b86590ca66e0e783589. Local focused/full Backend rerun remains required; no PASS is claimed.

## 2026-11-16 — Local GGUF image understanding path (SOURCE + TEST FIXES COMMITTED; RE-RUN PENDING)

The existing text path remains `llama-cli` and does not load the projector. Ordinary local GGUF chat image turns use a separate `llama-server` process only when the bundled server passes digest, size, code-signature and arm64 verification. The Backend requires exactly one readable regular `mmproj` GGUF sidecar within the main model package (including nested subdirectories) and rejects ambiguous/missing projectors. The server is bound to `127.0.0.1`, protected by a per-request random API key, and receives the image as an OpenAI-compatible data URL. The child process is terminated and reaped on success, failure or cancellation.

Accepted media types are JPEG, PNG and WebP, with a 4 MiB byte limit and a 4,194,304-pixel budget (maximum width/height 8,192). Image bytes are transient and are not written to conversation history. The vision executable is optional for text-runtime verification; if it is absent or untrusted, text generation remains available while image generation fails closed. This route does not enable Computer Use image input and does not generate images.

**Validation status:** The developer's first local Backend run executed 87 tests with 5 failures and 82 passing tests. Four failures were test-fixture/expectation defects (escaped PNG bytes, macOS canonical path comparison, missing vision-server inventory record); the fifth was a metadata test reading the developer's real Keychain token rather than using an isolated no-token fixture. Corrections are committed; rerun the exact Backend suite and compileall before any acceptance claim. A real Gemma image request and rebuilt/signed app are still required. Gemma 3 vision is experimental.


## 2026-11-16 — GGUF model inventory excludes projector sidecars (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Hugging Face packages may contain both a text-generation model and an auxiliary multimodal projector (for example, `mmproj-model-f16-4B.gguf`). A projector is a sidecar consumed together with a compatible main model by a multimodal runtime; it is not a standalone chat model. The managed-model inventory therefore excludes filenames containing a delimited `mmproj` or `projector` marker, while retaining the downloaded bytes and package manifest. Desktop also excludes these paths from Local Provider creation and the chat provider selector, including previously saved Provider definitions. Manual GGUF file selection rejects projector sidecars. Backend inference rejects a projector path with `AUXILIARY_GGUF_ARTIFACT_NOT_RUNNABLE` rather than passing it to llama.cpp as the primary model.

This is a text-chat inventory rule, not deletion of the sidecar or implementation of multimodal inference. The main GGUF remains independently selectable. Existing projector Provider definitions are preserved in configuration but hidden from the chat selector; users may remove obsolete definitions from Provider management. Local Backend/Flutter validation and a real Gemma generation check remain pending; no PASS is claimed.

## 2026-10-28 — Bundled runtime verification integrated (LOCAL VALIDATION REQUIRED)

The macOS Desktop passes its own `.app` path to Backend. Runtime bootstrap selects only the bundled llama.cpp entrypoint, and the generation API checks pinned source metadata, inventory digest/size, nested/outer code signatures, and arm64 before invoking GGUFInferenceService. `ready_for_generation` remains false until a real non-empty response is produced. These source changes have not yet been validated by local Python tests, an Xcode build, or real-model generation. Publisher Team ID trust pin/notarization and the complete four-engine release gate remain open.

---

## 2026-10-25 — Explicit Ollama model pull path added (VALIDATION PENDING)

The Native Inference screen now offers an explicit-consent action to request a model pull from the already-running loopback Ollama daemon through `POST /api/v1/native-inference/ollama/pull`. The backend validates the model identifier, restricts the target to the configured loopback Ollama endpoint, and waits for Ollama's successful pull response. Focused service tests were added but have not been executed locally. This downloads a model only when Ollama is already installed and running; it does not install the Ollama runtime, provide streaming progress/cancellation, or close the app-managed runtime acquisition gap. Runtime/llama.cpp acquisition remains blocked by the empty trusted runtime config and Phase 25.7 remains OPEN / NOT ACCEPTED.

---

# Local GGUF inference contract (development path)

**Required follow-up:** this is a transitional adapter, not the accepted user setup flow. MYAGENT must acquire/install its runtime and create managed storage from the Desktop UI; users must not be instructed to install llama.cpp separately or pre-create/configure model directories. Follow `docs/protocols/APP_MANAGED_DEPENDENCY_SETUP.md` and `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`.

## Status

Implementation source is committed on `main`; local validation is pending. This path is for explicit developer-selected local files and an already-installed `llama.cpp` CLI. It does not make runtime acquisition or installation available and does not change Phase 25.7 acceptance.

## Desktop flow

1. The user selects one `.gguf` file through the native file picker.
2. Desktop submits the exact selected absolute path and prompt to `POST /api/v1/native-inference/gguf/generate`.
3. Backend validates that the path is absolute, resolves to a readable regular non-symlink file, has a `.gguf` suffix, and is non-empty and no larger than 64 GiB.
4. When launched by the macOS Desktop app, Backend prefers `Contents/Frameworks/InferenceEngines/llama-cli` from `MYAGENT_APP_BUNDLE_PATH`; it never falls back to `MYAGENT_LLAMA_CPP_EXECUTABLE` or PATH. The app-managed Runtime root remains the only fallback when the bundle has no usable binary.
5. Before invocation, Backend validates the staged inventory and candidate metadata, the pinned llama.cpp source revision, exact executable path, SHA-256 and size, nested and outer `codesign` verification, and arm64 architecture. Any failed check returns HTTP 503 `BUNDLED_RUNTIME_NOT_VERIFIED` without launching inference.
6. After those gates pass, Backend invokes the executable with an argument list (no shell), bounded prompt/token counts and a 10-minute generation timeout. A timeout kills the child process. A non-empty response marks the in-process real-generation verification flag; it resets on backend restart.
6. Desktop displays the returned response or a stable error code.

The CLI loads the selected GGUF for the request. This first implementation does not keep a model resident between prompts; each prompt starts a CLI process and may reload the model.

## Download-to-inference connection

After the existing Hugging Face download endpoint verifies the pinned commit metadata and SHA-256, the Desktop selects the returned local artifact path in the GGUF runner. The macOS launcher configures `MYAGENT_MODEL_STORE_ROOT` under app-managed user storage. The llama.cpp executable must be staged and signed inside the app bundle; a shell-configured executable or managed external runtime cannot enable prompt generation from the Desktop app.

## API contract

`POST /api/v1/native-inference/gguf/generate`

Request keys: `model_path` (absolute local path), `prompt` (1–100,000 characters), optional `max_tokens` (1–2,048; default 512).

Successful responses include `status=completed`, `model_loaded=true`, `generation_enabled=true`, `model_path`, `response`, and `runtime_acquisition_enabled=false`.

Errors return a stable `detail.code`; the API does not return raw subprocess stderr or execute prompt text through a shell.

## Boundaries and known limitations

- Local file access is explicit user intent; the backend revalidates every submitted path.
- This adapter does not prove model compatibility before process launch; the actual CLI exit/response is the smoke signal.
- CLI stdout is normalized to the generated response after removing recognized prompt/role/timing framing; llama.cpp builds with different CLI behavior may require adapter adjustments.
- The model is not persistently resident, and no unload/cancel control is exposed in the UI yet.
- This path does not route model output into Agent Core actions or mutate Workspace.
- Runtime catalog acquisition, runtime installation/activation, production trust configuration, replay checkpoint provisioning, Provider Router integration and packaged E2E remain separate release gates.

## Validation

Added tests:
- `backend/tests/test_gguf_inference.py`
- GGUF generation API cases in `backend/tests/test_native_inference_api.py`

These tests have not yet been run locally. Do not claim generation works on a real model until local unit/API tests and a real local GGUF smoke test pass.


## In-screen local prompt runner (2026-10-25; VALIDATION PENDING)

The Native Inference setup screen now lists GGUF files in app-managed model storage, selects the just-downloaded artifact when it appears in that listing, and exposes a prompt/response panel that calls the existing `POST /api/v1/native-inference/gguf/generate` service. This avoids requiring the user to leave the setup screen just to test a downloaded model. The UI is still a one-prompt runner, not a persistent multi-turn conversation, and it uses only an already-configured runtime. If the runtime is unavailable, the action stays disabled; this UI change does not download/install dependencies or enable runtime acquisition.

Validation is pending. Run the focused Flutter service/screen tests, `flutter analyze`, full `flutter test`, and a real local GGUF smoke test. Do not infer real inference readiness from the source change alone.


## Opt-in real download-to-generation E2E (2026-10-25; VALIDATION PENDING)

Added `backend/tests/test_native_inference_real_model_e2e.py`. When explicitly enabled, it provisions app-managed storage, reviews one GGUF file at an immutable Hugging Face commit, downloads it through the real bounded downloader, asserts the returned SHA-256 matches the reviewed digest, then sends a real prompt through `POST /api/v1/native-inference/gguf/generate` using an already-configured executable. It does not install or acquire llama.cpp. The test is skipped unless `MYAGENT_RUN_REAL_MODEL_E2E=1` is set and requires `MYAGENT_E2E_HF_REPO_ID`, `MYAGENT_E2E_HF_REVISION`, `MYAGENT_E2E_HF_FILENAME`, and `MYAGENT_LLAMA_CPP_EXECUTABLE`. It can download a large model and requires sufficient disk/RAM and network access. Source commit: `154e662a85cfde1759767a5c6ef3531d3bc3181b`. The assistant has not run this test; real download/generation remains unverified, and Phase 25.7 remains OPEN / NOT ACCEPTED.

## Public model catalog and device recommendations (2026-10-25; VALIDATION PENDING)

Read-only catalog APIs:
- GET /api/v1/native-inference/hugging-face/catalog/search?q=... searches public GGUF model metadata.
- GET /api/v1/native-inference/hugging-face/catalog/detail?repo_id=... returns a pinned revision, metadata and GGUF file sizes/digests when upstream exposes them.
- GET /api/v1/native-inference/models/recommendations?q=... ranks candidates using reported GGUF size, measured RAM, conservative runtime headroom and upstream popularity.
- GET /api/v1/native-inference/ollama/catalog/search?q=... searches the public Ollama library page; it is distinct from /ollama/models, which lists locally installed models.

Catalog data is user-supplied metadata, not a trust decision. Search/detail/recommendation never download or load artifacts. Hugging Face artifacts still require immutable-revision review, explicit consent and SHA-256 verification through the existing downloader. Resource-fit estimates are advisory, not guarantees. Ollama catalog results currently provide public library metadata and do not pull models or install the Ollama runtime.

macOS profiling queries system_profiler -json SPDisplaysDataType with a timeout. GPU identity and explicitly reported dedicated VRAM totals are exposed separately from available device memory; Apple Silicon unified memory is not mislabeled as free VRAM. Backend/API and Flutter regression tests were added but have NOT been run by the assistant. GitHub Actions attempts failed before runner allocation (no steps executed), and local checkout is blocked by DNS in this environment. Actual macOS probing and real local model E2E remain unverified. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-11-16 — Saved Desktop hardware tuning applied to GGUF generation (SOURCE UPDATED; VALIDATION PENDING)

- The ProviderPanel GGUF path now loads the persisted Local AI Setup tuning before dispatch and supplies `max_tokens`, `threads`, `gpu_layers`, and `context_size` to the existing generation API.
- The API/backend already validates these numeric inputs and maps them to llama.cpp's `--threads`, `--n-gpu-layers`, and `--ctx-size` arguments. The new Desktop settings layer does not bypass those checks.
- First-run settings are CPU-only. Automatic GPU offload is resolved from the backend's Metal capability snapshot when the user saves the tuning. Ollama remains on its independent runtime path.
- Added focused settings-store tests. Local Flutter formatting, tests/analyzer and a real-model GGUF smoke test remain required; source wiring alone does not establish runtime acceptance.


## 2026-12-06 — CU-GGUF.2 cancellation-resilient process cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Computer Use llama-server child cleanup runs as a shielded task. Repeated request cancellation during graceful termination no longer interrupts escalation/reaping; the original cancellation is propagated after cleanup, and the single-server capacity lease is released in a final guard. A regression covers a second cancellation during the graceful wait followed by SIGKILL and reap. Local pytest/Ruff/compileall remain pending; live llama-server/model acceptance remains separate.


## 2026-12-06 — CU-GGUF.2 bounded completion response and focused validation

The Computer Use llama-server completion response is now read through HTTPX streaming with an 8 KiB maximum body size enforced before JSON parsing. Oversized responses stop being read immediately; invalid UTF-8/JSON fails closed. Developer-reported focused macOS validation: **12 pytest tests, 5 subtests passed**, targeted Ruff clean, targeted compileall clean; one non-failing AnyIO deprecation warning. Full Backend and real-model runtime acceptance remain separate.


## 2026-12-06 — CU-GGUF.2 Unix-domain socket transport

The Computer Use llama-server now binds to a unique .sock path in a private /tmp directory. HTTPX connects through AsyncHTTPTransport(uds=...), and the socket directory is retained until process termination/reaping. The prior ephemeral TCP port probe is removed, eliminating the port-allocation TOCTOU race. Regression verifies the exact UDS path, absence of --port, and directory cleanup. The pinned llama.cpp revision `620d2225cc436ab0b001e3200e590e3b286ef9ab` documents `--host` support for UNIX socket paths ending in `.sock` and its server implementation binds those paths with `AF_UNIX`; this resolves the source-contract question, but packaged macOS runtime/model interoperability still requires the opt-in live test.

## 2026-12-06 — CU-GGUF.2 opt-in server diagnostics

The live acceptance harness can opt into bounded llama-server diagnostics. In this mode, the child receives --log-verbosity 1; stderr is continuously drained to prevent pipe backpressure, while only the latest 8 KiB are retained in memory. The live test includes this bounded tail when a completion fails. Production calls do not enable the option and continue to discard server stderr. The public inference failure reason remains stable and does not expose diagnostic content. Local validation of this change remains pending.


## 2026-12-06 — CU-GGUF.2 API-key binding unit regression

The inference-service unit test now checks that the generated per-process API key meets the minimum length assertion and that the exact same value is sent as the HTTP Bearer Authorization credential. Developer-reported local pytest result: **9 passed** for `tests/test_gguf_computer_use_inference.py`; one non-failing AnyIO CallSpec2 deprecation warning. This is mocked unit coverage only. It does not establish live server authentication, UDS interoperability, strict-schema enforcement or model-backed completion. ADR-138 acceptance remains blocked on the exact candidate runtime's positive and conflicting-schema negative live tests.


## 2026-12-08 — Computer Use trusted-handler rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted Tool consumer now preserves a bounded allowlist of non-sensitive error codes emitted by the read-only `observe_application` handler. The handler uses a typed `TrustedToolHandlerError` base; arbitrary exception text, runtime details and unknown codes remain hidden behind the existing generic fail-closed rejection. Tool admission, authorization, session fencing, handler dispatch and execution permissions are unchanged. Regression coverage verifies allowlisted-code preservation and rejection of arbitrary text.

Source commits: `87c6bf111040956ea98eb0462130a65cecb2718c`, `b793a62c5da392b79d2bfa23c71392403e65852a`. Test commit: `e9cc2434c96f01e937e6855ec634df430855af31`. Local unittest, Ruff and compileall have not been run; no PASS is claimed. Live Debug Desktop retest remains pending.


## 2026-12-08 — Computer Use lint corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Resolved Ruff import-order/import-source findings in the trusted Computer Use handler and consumer. ISO-8601 UTC `Z` deadlines retain explicit suffix normalization without broad string replacement. The broad consumer exception boundary remains intentionally fail-closed for unexpected handler failures and is explicitly documented for Ruff; no exception text is exposed. Local pytest, Ruff and compileall have not yet been rerun after these corrections.

## 2026-12-08 — Localized application launch resolution (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The legacy Semantic Layer now resolves exact Backend-known localized application names through the shared application-intent alias map. Known targets are carried as canonical bundle identifiers; unknown application names remain unchanged and are not guessed. The macOS adapter launches known targets with `open -b <bundle-id>` and independently verifies the resulting process by bundle identifier, avoiding display-language dependence. Unknown targets retain the existing `open -a <name>` path. No inference-engine changes or security-gate relaxations were made.

Source commits: `86e07088694bc87a973a1b6f431fa041a7264cc7`, `61f15b68c9b76a67c9397d9202074b3269e40d8f`, `950f8846fd3461e6c757c69cebd07919711e54f8`. Regression commits: `3fc07269e9d8f29471b413382fe4cbfeec31d697`, `454e36517dc086679055e3cd4dbbc73a613a15af`, `1c894e9734076858b050c5fb45710416d00c1d29`. Local pytest, Ruff and compileall have not been run; live macOS Debug Desktop validation remains pending.


## 2026-12-08 — Installed application catalog lint follow-up (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Backend unittest run passed **123 tests** and compileall completed without diagnostics. The same run reported 25 Ruff findings across application intent, macOS adapter, local refresh API and focused tests. The findings were reviewed individually rather than applying unsafe autofixes: imports were normalized; the external-observer/background-refresh broad catches remain fail-closed and now carry scoped BLE001 suppressions; ISO timestamps retain explicit terminal-Z UTC handling through a dedicated parser; UTC timestamps use the Python 3.11+ datetime.UTC constant; invalid helper output now raises TypeError; deliberately explicit intent/action guards retain their structure; and nested test contexts were combined.

Correction commits: 50a31e76861aa6c1f15b9d285bf1d7e8a877ec96, c06afe727309fdd2f6ef4b833d04863f5f1f3112, 1aca8a6e870b008377f9d3c7a1319666c7e67b55, 987bc710d6384153170164372c9b1d8dba3df9df, 947cadbc23b46e1c2b8f5e983dc74af01e3fc929, 6fc641714011ca076a3b26f5a49bd9cf838bca76, 432fd1bb1389fc9d2999c0ae19f3ba4884be8cfa, b12708a153d98e093618271a194c7194c9258563.

The 123-test and compileall evidence predates these lint corrections. Post-correction Ruff, unittest and compileall reruns are required; no post-correction PASS is claimed.


## 2026-12-08 — Installed application catalog Ruff follow-up (LOCAL REVALIDATION PENDING)

The developer reran the focused Backend checks after the previous lint cleanup. The 123-test unittest suite passed and compileall completed without diagnostics. Ruff then reported three remaining findings: one import-order issue in application_intent.py and two stale datetime.now(timezone.utc) references in macos_adapter.py after the UTC import had been normalized. Both source findings were corrected in commits f05ce95db8e9f5e73301b1480a56983f91ab0804 and 16ca31f117e61b1593b0f3a60a67e3a85edd0894. The 123-test and compileall results predate these two final edits; rerun Ruff, the focused unittest suite and compileall before recording a final PASS. No post-edit validation is claimed.


## 2026-12-09 — Final application intent import-order correction

The developer reran the focused Backend checks after the previous source update: Ruff reported one remaining I001 import-order finding in application_intent.py; the focused unittest suite passed **123 tests**, and compileall completed without diagnostics. The import block was corrected in commit 4e08907443cfd12e16ab10d1fa3af704f9059449. The 123-test and compileall evidence predates this final import-only edit. A final Ruff rerun is still required; no post-edit lint PASS is claimed.

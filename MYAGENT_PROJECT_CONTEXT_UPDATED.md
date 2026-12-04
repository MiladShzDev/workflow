## 2026-12-04 — Desktop ChatGPT response image preservation (SOURCE COMMITTED; VALIDATION PENDING)

Desktop response-only ChatGPT interactions now retain loaded HTTPS images from the stable request-bound assistant DOM, preserving their inline order and surrounding response content. The bridge uses a bounded sanitized HTML snapshot only when valid image elements exist; otherwise it keeps the existing SSE/text path. No Request Lifecycle or execution semantics changed. See `docs/desktop/DESKTOP_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`. Source commit: `2f34739d2d7148701458c3cc247855a834b113c6`; test commit: `fef57ca3e561ab23ba8e3a3c4de3b61bc25d7f71`. Local validation and live ChatGPT smoke test are pending.

---

**Main-branch synchronization:** the contract and test files were re-added/verified on current `main` after an intervening main update removed the earlier file paths. Current source commit: `a6e31b7deadcce3bb1a613856cf68ccb2eed9177`; current test commit: `3bb0b92366c4dadca892e034754344bd01fadc55`. Both exact paths were fetched successfully from `main`. This synchronization does not change the validation status above.

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

CU-I.1 contract primitive added on `main`: `ProviderToolIntent` v1.0 wraps the existing ProviderToolCall v1 and requires route origin, Request/Session/revision, primary Provider/Model/fingerprint, active interaction, both task digests and exact Tool schema identity; mediator proposals additionally bind a distinct mediator identity/configuration revision. This is additive and validation-only. Native ingress has not yet been switched to the wrapper; structured-output and mediator routes remain disabled. Local test/lint/compile validation is pending; no PASS is claimed. See `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — ADR-080 CU-I.0 design contract frozen (DOCUMENTATION ONLY)

CU-I.0 threat model and contract are frozen in `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. It fixes native → strict structured output → explicit mediator → fail-closed routing; requires both primary Request prompt/task digest and bounded projection digest; separately binds mediator identity/configuration; sets one-call/one-intent, 8,192-byte input, 2,048-token output, min(15s, remaining Request deadline), zero automatic retries and cancellation/late-result rules. Existing CU-A through CU-H and trusted execution boundaries remain unchanged. No runtime code, Session schema, Provider eligibility or Tool/Action authority changed. CU-I.0 is design complete; CU-I.1 is pending.

## 2026-12-04 — Web Provider response images in Desktop Chat (SOURCE COMMITTED; VALIDATION PENDING)

Desktop Chat's existing RichResponseRenderer now recognizes URL-backed AsyncImage primitives in provider-owned responses, alongside Markdown and safe HTML images. Images remain in transcript order; there is no four-image cap, safe width/height attributes are retained, and aspect ratio is preserved. Image bytes are fetched by Flutter at display time. This is presentation-only: Provider WebView capture, response envelope, Backend ingress, Request Lifecycle, request identity and Chat persistence are unchanged. Focused regression source covers five images in one response. Local formatter/analyzer/tests and live Provider smoke validation are pending; no PASS is claimed. Details: docs/desktop/DESKTOP_ARCHITECTURE.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-04 — ADR-080 CU-I model-agnostic Tool Calling plan (PLANNED; NOT IMPLEMENTED)

Added the planning contract `docs/computer-use/CU-I_MODEL_AGNOSTIC_TOOL_CALLING_MEDIATOR.md`. The proposed route order is native Provider Tool Calling, strict schema-constrained structured output, explicitly enabled/separately identity-bound mediator, then fail closed. The plan reuses existing Provider Tool contracts/adapters, capability leases, ingress/admission, trusted consumer, Operation approval and RequestWorker/TaskRunner continuation; it prohibits parallel dispatch/execution infrastructure, free-text command extraction, silent fallback and mediator authority. No production code or capability was changed. CU-I is not implemented and CU-H/live runtime acceptance remain open.

## 2026-12-04 — Batch 3 Runtime output receiver validation update

Developer-reported local validation now passes for the Python Runtime-output receiver (compileall, targeted Ruff, 33 focused pytest cases and 13 XPC receiver unittests) and the macOS Runner workspace: the focused manifest/chunk XCTest and the full `RunnerTests` suite both reported `TEST SUCCEEDED`. The manifest-v2 producer now emits the required safe POSIX `mode` field for both files and directories. Exact commands, result bundles and limitations are recorded in `docs/history/VALIDATION_LOG.md`.

This closes only the output-receiver source/test validation slice. Backend still needs to copy the verified App Group Runtime into Installer-owned private staging and connect it to the existing `RuntimeManifestV2Installer` transaction. Effective sandbox/network denial, live signed-XPC package execution, real offline installation, Registry publication/activation, crash recovery and MPS inference remain unproven. Batch 3 remains PARTIAL/BLOCKED; keep `workerExecutionEnabled=false` and `execution_enabled=false`.

## 2026-12-04 — Provider Tool focused test corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Three test-only corrections are committed on `main`: canonical ProviderToolCall argument projection in Anthropic/Gemini response-adapter tests; Provider-specific Session fingerprint fixtures in capability-profile resolver tests; and supported HTTPX request-body decoding in the API Vision test. No production runtime code or Computer Use capability boundary changed. Exact commit SHAs and the developer-reported pre-fix 107-test result are recorded in `docs/history/VALIDATION_LOG.md`. The same focused 107-test pytest selection must be rerun locally against current `main`; no post-fix PASS is claimed.

## 2026-12-04 — Batch 3 focused local validation update

Developer-reported local validation passes for the focused Diffusers offline Installer/verifier/sandbox tests (33 pytest cases), the XPC wheel-staging adapter tests (9 unittest cases), and the macOS Runner workspace XCTest (`TEST SUCCEEDED`). The output-manifest/chunk, manifest decoder and symlink/hardlink inventory regressions passed. The pytest run emitted two non-fatal warnings. See `docs/history/VALIDATION_LOG.md` for exact commands, result bundle and scope limitations.

This does not close Batch 3: signed Helper-to-Backend Runtime output transfer, validation/copy into Installer-owned staging, existing Installer transaction integration, effective sandbox/network denial and real offline install remain outstanding. Keep Worker execution and Registry publication disabled.

**Local Ollama endpoint detail:** ordinary inference continues to use the Provider's /api/generate endpoint. Computer Use Tool transport uses the same-origin /api/chat endpoint, explicitly configured by Add Local AI Providers and validated by Backend before dispatch. The standard provider endpoint and normal chat behavior are not replaced.

## 2026-12-04 — Computer Use model/provider eligibility expansion (SOURCE COMMITTED; VALIDATION PENDING)

Current source changes are on main through the protocol adapter and vision-consent corrections (latest relevant source commits: 864c04e6fbee316e2980aaee84f405f6e62227db and 68f012eaa2afdd55948ab4e4c6be34890fb733f5; protocol/tool adapter implementation commits include af76d612, 90048f5a, 80f8721e, 3f3bbbd4, 53946eb5, 799ff48b and 77ac805c).

Computer Use no longer uses model-name allowlists or requires an exact model-keyed Tool capability declaration before eligibility. Backend adapter resolution is based on Provider type plus configured wire protocol. API Tool transports now include OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent; Local Ollama Chat remains supported. The exact model ID remains bound to Provider/Request/Session and Tool interaction identity. An explicit adapter override is optional but must match the protocol-derived adapter.

A Provider must declare chat or text-generation. Vision-specialty models qualify for Computer Use reasoning only when they also support text generation. API screenshot analysis additionally requires the exact Provider to declare vision or image-input and use one of the typed API Vision protocols. Local Ollama still performs its live capability probe before image-bearing dispatch.

If no exact model-keyed computer_use_tool_capabilities entry exists, discovery uses only the Backend-owned Task Tool Registry as the maximum protocol adapter ceiling. An exact model declaration may narrow the ceiling but cannot expand it; declarations for other model IDs are never reused. The production Registry remains application-only. CU-F Workspace Tools remain excluded, and approval, Action admission, independent verification, and the Launch/Focus Action catalogue are unchanged.

**Important remaining boundary:** Local GGUF and WebView still do not have a reviewed Backend Computer Use Tool transport adapter. Gemma GGUF with mmproj is not made Computer Use eligible by this change; its projector remains an auxiliary Vision sidecar, not a standalone runnable model or Tool adapter.

**Validation:** source and focused regression tests are committed. No Backend pytest, Flutter test/analyzer, live API/Ollama Tool call, live Vision inference, or macOS runtime acceptance has been run on this revision. Do not mark ADR-080/CU-H PASS. Developer-local validation is required after pulling main.

## 2026-12-04 — Gemma GGUF projector pairing correction (DEVELOPER VALIDATION PENDING)

Current source/test correction commits: `907b9bad7b4e7afb8782a28d55d39cbe4daf9b21`, `8d0200402036ba9e339c8b0e5fb3f3832e8da84c`, `e9b398c507a79d6f839fc99eb0b63c29e5a96b0a`, and `542f6cc182df9b21a22bc9326194f7a9a2a566bb`.

Fixed Local Provider discovery so package membership remains a required constraint and generic projector filenames can be matched safely by an exact parameter-size marker. For `mmproj-model-f16-4B.gguf`, only a 4B main model is compatible through this fallback; a different size or unknown size fails closed. Existing model-family matching remains preferred for named projectors. The sidecar remains non-runnable and is not exposed as a standalone chat Provider. Added focused regressions using `gemma-3-4b-it-q4_0.gguf` and `mmproj-model-f16-4B.gguf`, including a mismatched-size rejection.

**Validation:** source/test changes committed; no Flutter test, Dart formatter/analyzer or live Gemma Vision inference has been run for this revision. Developer-local focused validation is required. No runtime capability or Computer Use permission was widened.

---

---

## 2026-12-04 — Desktop local Ollama provider-ID compile correction (LOCAL VALIDATION PENDING)

Current `main` source commit: `5344022c798bd1c3723ff6de6e265e0a2a4d7ac2`.

Fixed the macOS Flutter compile blocker reported by the developer: `AgentShell` passed `_localOllamaProviderIds` to `AgentHome` without defining that getter. The getter is now derived from the already-loaded enabled provider definitions and includes only providers whose type is `local`, configuration `model_kind` is exactly `ollama`, and ID is a non-empty string. GGUF and API providers are excluded. This is a presentation/capability-classification fix only; no Provider authorization, Tool catalogue, Action catalogue, or Computer Use execution boundary was widened.

**Validation:** no local Flutter command has been run against this commit in the repository environment. The developer must rerun `cd desktop && flutter run -d macos` locally. Treat the compile fix as source-committed / validation pending; do not infer a successful build or app launch. ADR-080/CU-H and macOS runtime acceptance remain open.

---

## 2026-12-03 — COC-001 T4 active-request outbound probe correction (VALIDATION PENDING)

Current main source corrects the long-lived Fetch/XHR observer so each outbound request is verified against the active probe state, not the first request's captured prompt/Request ID/generation. The observer rechecks active-state identity after asynchronous body inspection; a null Fetch init body falls back to a cloned Request input. Added a multi-turn proof-correlation regression. Exact prompt verification and fail-closed isolation rules are unchanged. Local Flutter validation and authenticated ChatGPT retest have NOT been run on this revision; T4 acceptance remains OPEN. See docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md and docs/history/VALIDATION_LOG.md.

---
## 2026-12-03 — Final ADR-080 Computer Use Task runtime scope (VALIDATION PENDING)

Current `main` baseline: `07c2db4969f78c93d388d2422a414bb702f0f532`.

The canonical Desktop entry point now routes both eligible Local Ollama and API Computer Use through TaskService/TaskRunner. Desktop no longer uses the legacy inference-only Session/Operation creation path for either provider type. It polls `awaiting_computer_use` as a non-terminal state and keeps the exact Request active while the approval/action UI is available.

TaskRunner derives a TaskPostconditionManifest only for exact, supported, simple application directives when explicit postconditions are omitted: launch → `application_running`; focus/observation → `application_focused`. Compound tasks such as launch-and-type are rejected for inference of a weaker success condition. Unsupported or ambiguous targets remain unverifiable.

The production AgentContainer Tool Registry defaults to application-only and explicitly excludes Workspace inspect/read/propose/execute/test Tools. Desktop provider selection requires the exact reviewed adapter ID and exact-model capability declaration for both `observe_application` and `propose_operation`; model-name or generic Vision eligibility is not treated as Tool support. Its trusted consumer composes only `observe_application`; `propose_operation` remains the reserved OperationCoordinator path. CU-F is not enabled. The allowed application Action catalogue remains Launch/Focus only.



Observation Task manifests now explicitly declare `required_tool=observe_application`. Only those Tasks require a durable successful AX Tool event bound to the exact manifest target and non-empty evidence refs; Backend then independently re-captures and verifies focus. Focus-only Tasks do not authorize reading application content. This gate is implemented but not yet validated.
Focused regressions were added for application intent, target authorization, observation Tool schema/continuation, TaskRunner admission, CU-F exclusion and approval-waiting polling. **None of these new changes has been locally validated yet.** Earlier 1,164 pytest passes and compileall success predate this revision. Do not mark CU-H/ADR-080 PASS.

Next step: pull this exact `main` revision and run only the focused Backend regression modules plus `flutter test test/services/task_service_test.dart` and targeted Dart analysis. After those pass, execute the controlled macOS TextEdit AX observation and Launch/Focus approval scenarios. No broad suite, global Ruff auto-fix, screenshot, click, typing or Workspace mutation is needed for this next step.

---

## 2026-12-03 — Canonical Task Tool registry narrowed to CU-C/CU-D (VALIDATION PENDING)

Current `main` baseline: `b8556f22533cd80d06519fb75a8aabc3bf8008fc`.

Final scope correction in this batch: the production AgentContainer now builds the Task Provider Tool Registry with Workspace tools and Workspace tests excluded. Its trusted consumer composes only `observe_application`; `propose_operation` remains the reserved OperationCoordinator path. Workspace inspect/read/propose/execute/test Tools are not advertised or dispatched by the canonical Computer Use Task runtime. The separate CU-F implementation remains untouched and disabled.

Desktop Computer Use for both eligible Local Ollama and API providers now queues through TaskService/TaskRunner. The backend derives a verified TaskPostconditionManifest only for exact supported simple application directives when the caller supplies none: launch → running; focus/observation → focused. Compound tasks such as launch-and-type do not receive a weaker application-running manifest and remain unverifiable. Observation target authorization is rechecked against the exact Request prompt digest.

Source changes include the read-only AX Tool/handler, same-Provider continuation, TaskRunner app-intent manifest derivation, Desktop Task/Session routing, approval-waiting polling support and CU-F Tool exclusion. Focused regression tests were added, but **validation has not been run on this revision**. Prior 1,164 pytest passes and compileall success predate these changes. Do not mark ADR-080/CU-H PASS.

Next validation is intentionally narrow: the five focused Backend test modules covering application intent, observation result/authorization, Provider Tool schema/interaction and TaskRunner admission; then the single Desktop TaskService test file and Dart analysis for changed Desktop files. After that, run the controlled macOS AX and approved Launch/Focus scenarios. No broad suite, global Ruff auto-fix, screenshot, click, typing or Workspace mutation is required for this next step.

---

## 2026-12-03 — ADR-080 API Computer Use path aligned to Task/Session/Provider Tools (VALIDATION PENDING)

Current `main` baseline: `82a99360f038f90943df44cf3917680d9846d773`.

Additional source changes after the CU-C AX Tool slice:
- Desktop API Computer Use now queues through `TaskService.queueTask(computerUseEnabled: true)`; it no longer creates an inference-only Session or asks Desktop to manufacture the initial Operation. It polls the canonical Task Request and loads pending Operations while the Request is `awaiting_computer_use`.
- `TaskService` now accepts `awaiting_computer_use` as a known, non-terminal Request status, so polling does not discard the approval phase.
- TaskRunner derives a TaskPostconditionManifest only when no explicit postconditions were supplied and the exact user task matches a closed Backend application-intent rule. Launch maps to `application_running`; explicit focus/observation maps to `application_focused`; app names resolve through a closed Backend bundle-ID mapping. Unsupported/ambiguous app names remain unverifiable.
- Added focused regression source for app-intent mapping, Task manifest derivation and approval-waiting status polling. CU-H/architecture/Session contract docs updated.

**Validation NOT RUN on this new source revision.** Previously reported 1,164 pytest passes and compileall success predate the current code changes. Do not reuse them as evidence. Broad Ruff previously failed and is not the next priority. Run only the focused Python tests for application intent, observation target authorization/result, Provider Tool definitions/interaction lifecycle and TaskRunner Session admission; run the focused Desktop TaskService test and Dart analysis for the changed files. Do not run the broad suite or global auto-fix.

After focused checks pass, practical macOS acceptance should use an API Provider/model supported by the Backend Tool adapter (e.g. the currently UI-eligible OpenAI Chat Completions model). For observation, open TextEdit with harmless sample text and make it the frontmost app, then submit the exact supported directive `Observe the visible UI text in TextEdit.` This tests AX observation and same-Provider continuation without granting mutation. Separately test `Open TextEdit`, review and approve its Operation, then confirm independent Backend verification and Task completion. No live acceptance is claimed yet. CU-F Workspace mutation, CLICK, TYPE_TEXT and screenshot capture remain disabled/not enabled by this batch.

See `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-12-03 — T4 source-integrity repair (LOCAL VALIDATION PENDING)

Current main adapter source was found malformed (truncated ChatGPT route regex and duplicate adapter/profile/method declarations), despite an earlier source-integrity note. Rebuilt it from the last known compiling source revision, preserved exact outbound request-body and exact visible-user-turn proof, and reapplied a bounded ChatGPT-only /c/{id} route transition after same-origin POST + exact prompt verification. The route is bound to the active Request ID/generation and only one root-to-conversation transition is accepted. Regression coverage includes the 128-character ID limit. Static source inspection only; focused macOS Flutter tests/format/analyzer and live Provider acceptance remain PENDING. The previous 63-test PASS does not apply to this revision.

---

## 2026-12-03 — ADR-080 CU-C AX observation Tool and same-Provider continuation source update (VALIDATION PENDING)

Implemented on `main`:
- Added `ObservationTargetAuthorizationResolver`. It validates the exact active Request and revalidates the Backend TaskPostconditionManifest against the stored Task prompt digest. Provider arguments cannot create or widen the application allowlist.
- Registered `observe_application` as a closed read-only Tool with exactly one `application_id` argument.
- Added `ObservationToolHandler` and composed it into AgentContainer's trusted Provider Tool consumer. It captures a fresh bounded macOS AX snapshot under the Request ProcessManager identity and returns only the existing assembler's bounded `untrusted_observation` projection; no screenshot or media bytes are sent.
- RequestWorker now handles successful read-only observation results by closing the exact interaction, opening a new bounded Session iteration and returning the observation projection to the same bound Provider. It does not rerun Task intake, switch Provider, grant Action authority or bypass `propose_operation` approval.
- Added focused regression source for target authorization, schema restrictions and RequestWorker observation continuation. Updated CU-H, architecture and Session contract docs. CU-F Workspace mutation configuration was not changed.

Key source commits: `db1741fab454cbbe16633395d2f82fee4bc1d9cd`, `e7847db763eefc2b904e740716050101a1e8c270`, `b9d6b437afea70014e74d5c9e59ae7b44c7afee7`, `24fa9b58b8991c66d10cab14064a01919ec7bb59`, `446c95d2aa809e95b904753dc7daf959e82788d5`, `2d9b3b49c80e0f137df177386b26216f3c7728ed`.

**Validation NOT RUN on this new source revision.** The earlier developer-reported 1,164 pytest passes and compileall success predate these commits and do not validate this change. The earlier broad Ruff failure also remains separate. Do not mark CU-C, CU-H or ADR-080 PASS. Next run only the focused observation/Provider-interaction regressions, then test a real macOS AX observation and the approved Launch/Focus flow. Missing or unverifiable TaskPostconditionManifest intentionally denies observation. No screenshot, click, typing or Workspace mutation capability was enabled.

See `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-12-03 — T4 ChatGPT post-send route binding update (VALIDATION PENDING)

The live ChatGPT request reached the final fresh-thread generation check and failed with `provider_fresh_thread_generation_mismatch`. The current source was over-constraining ChatGPT's URL to remain at `/` after submission, although the Provider can transition to `/c/{conversation-id}` for the newly-created conversation. The bridge now allows only that bounded ChatGPT route after exact outbound verification and binds the transition to the active Request ID/generation; later route changes remain rejected. Regression source is committed with this change. Local Flutter validation and live retest are pending; T4 acceptance remains OPEN. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md`.

---

## 2026-12-03 — COC-001 T4 outbound verification source update (VALIDATION PENDING)

T4 outbound prompt verification now accepts either the existing exact same-origin request-body proof or a narrowly bounded exact visible user-turn proof combined with an observed same-origin POST. Both paths remain bound to the active Request ID and fresh-thread generation. Prompt comparison occurs inside the WebView only; no prompt text or raw payload is logged. Regression source covers the accepted proof-source allowlist. Developer-local Flutter validation and authenticated ChatGPT retest are pending; T4 live acceptance remains OPEN. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — ADR-080 CU-H H0 current-main refresh (BLOCKED)

Refreshed H0 source/readiness review against `main` HEAD `4a479a78084a41afc5f033199bc19f58a70842d3`. CU-C observation Tool registration still awaits trusted Backend target authorization; CU-E latest-main local validation is not established; CU-F Workspace mutation remains disabled; CU-G live API Vision/Ollama/WebView acceptance remains open. The T4 diagnostic source-integrity correction is present, but post-correction Flutter validation remains pending. Current Offline Runtime/XPC and RunnerTests changes require fresh local XCTest. No local tests or macOS/Provider runtime checks were run. **H0 IN PROGRESS/BLOCKED; H1/H2 NOT STARTED; H3/H4 LOCKED; no CU-H/ADR-080 PASS.** See the CU-H runbook and Validation Log.

---

## 2026-12-03 — T4 live rejection diagnostics committed; retest pending

The first authenticated ChatGPT acceptance attempt was blocked by the fresh-thread proof gate (`provider_fresh_thread_contaminated`). Added sanitized, bounded diagnostics to distinguish visible assistant/user matches from composer availability/emptiness without logging prompt or composer text, response data, cookies, tokens or credentials. The public failure reason and fail-closed behavior are unchanged. New redaction/missing-field regression tests are committed; local Flutter retest and live acceptance remain pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-03 — ADR-080 CU-H acceptance contract registered on main (H0 BLOCKED)

Added `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md` on `main` (scope commit `b388b6741b3eb7d4666b8ccd9e017e8c32aa0ec4`). The contract defines sequential H0–H4 gates, local Backend/Flutter/XCTest validation, macOS TCC/AX/ScreenCaptureKit and Provider runtime checks, Full Task E2E, and failure/security/recovery acceptance.

H0 source inspection is recorded against baseline `88f2eb775fbb7de4e90a53a92845469615e00ae9`. The review found that CU-C's `observe_application` Tool is not in the current Provider Tool schema registry; CU-E latest local validation is not established; CU-F's Workspace execution handler remains disabled by its default-false configuration; and CU-G live API/Ollama/WebView acceptance remains open. Developer-local working-tree/toolchain state and macOS/Provider runtime evidence are unavailable in this repository-only execution. **H0 remains IN PROGRESS/BLOCKED; H1/H2 not started; H3/H4 locked. No CU-H or ADR-080 PASS is claimed.** See the CU-H runbook and Validation Log.

---

## 2026-12-03 — Batch 3 private Worker workspace staging source update

The XPC `verifyStage` operation now copies the exact verified App Group wheel inventory into a new private XPC Service TMPDIR workspace. The copy uses descriptor-relative no-follow file operations, bounded 64 KiB reads, source and destination SHA-256 verification, strict regular-file ownership/link-count/mode/size checks, fsync, and a 0600 owner marker containing the exact install request. The workspace contains private `wheels/`, `tmp/`, and `home/` directories. `discardStage` removes only the workspace with the matching owner marker before discarding the App Group stage. Aggregate wheelhouse size is capped at 2 GiB.

RunnerTests source covers exact copy/modes/marker/cleanup, symlink-root rejection, owner-marker mismatch retention and aggregate-size overflow. The prior 63/63 Runner XCTest PASS predates this slice; post-change macOS build/XCTest is pending. No Worker package command is dispatched. Command-sequence enforcement, Runtime output transfer, effective sandbox/network-confinement acceptance and managed Installer integration remain open. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — COC-001 T4 focused Flutter validation update

T4's focused developer-local Flutter regression suite now passes: **63 tests** across the fresh-thread adapter, WebView bridge and AI WebView manager tests. The two compile errors from the initial test attempt were corrected. `flutter analyze` reported 141 info-level diagnostics; the supplied output contained no warning/error severity diagnostics, but its process exit code was not supplied, so analyzer is not recorded as a clean PASS. Authenticated live WebView acceptance across the five cloud Providers and overall COC-001 acceptance remain OPEN. Details: `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — COC-001 progress update

T3 Context Projection is source-implemented and its focused developer-local validation is PASS (12 Backend unittest modules, 150 tests; targeted Ruff clean; compileall and `git diff --check` clean). T4 WebView Provider Isolation is now implemented in source on `main`: each of the five supported cloud WebView Providers is navigated to a canonical new-thread route for each Backend Request; an empty-surface proof and exact same-origin outbound prompt-body check are required; response/SSE/DOM/media capture is fenced by Request ID and fresh-thread generation. Unsupported or unprovable states fail closed. T4 Flutter validation, `flutter analyze`, authenticated macOS live WebView acceptance and overall COC-001 acceptance remain pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-03 — Batch 3 Worker fixed-command execution core source committed

Implemented the Worker-side bounded command engine for the three fixed commands in the Diffusers Offline Install plan. The Worker accepts a bounded stdin request, validates its signed XPC Service parent and sandbox entitlements, derives all executable/workspace paths internally, re-verifies staged wheel metadata and SHA-256, and launches only pinned CPython/venv commands without a shell. The command plans create the venv, install only declared local wheels with pip index/dependency resolution disabled, and run pip/import validation. Process execution has a request-wide deadline, cancellation, process-group termination and 256 KiB per-stream output limits. RunnerTests regression source covers command-plan construction and rejection of symlinks, mismatched stage IDs and writable workspaces.

**Integration boundary:** the XPC Service still invokes only `--protocol-version`; no XPC execution method, App Group-to-private-workspace copy, command-sequence state, Runtime output transfer or managed Installer integration is implemented yet. The capability response remains `execution_enabled=false`. No package execution, Registry publication or Runtime activation is enabled.

**Validation:** macOS Xcode build, Runner XCTest, signed Worker execution, cancellation/timeout integration and effective sandbox/network-confinement checks are pending. This is a source implementation record, not a validation PASS. Batch 3 remains PARTIAL/BLOCKED. Details: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`, and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused Python validation PASS; platform gates remain blocked

Developer-reported macOS validation now confirms the focused three-module unittest suite passes **36/36**, targeted compileall passes, and targeted Ruff reports **All checks passed!** after the latest import-only style commits. The unittest/compileall evidence was collected immediately before those style-only commits; Ruff was rerun afterward on the updated revision. This closes focused Python validation for the affected installer, sandbox and XPC-stage files only. It does not prove effective macOS sandbox/network confinement, native XPC/Worker package execution, successful offline installation, Registry publication/activation, publisher trust review or MPS inference. Batch 3 remains **PARTIAL/BLOCKED**; `execution_enabled=false`, Worker package execution and Registry publication remain disabled. Full commands and evidence: `docs/history/VALIDATION_LOG.md`; remaining acceptance gates: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — Batch 3 staging-path alias regression follow-up (SOURCE + REGRESSION COMMITTED; LOCAL REVALIDATION PENDING)

The developer's latest macOS run reported 33/34 focused tests passing. The remaining test failed before sandbox launch because the lexical staged executable path used `/var/folders` while the validated stage root used its canonical `/private/var/folders` spelling. The validator now enforces containment using the strictly resolved executable while separately rejecting a symlink at the executable's final component. Regression coverage covers a parent-path alias resolving inside staging and final-component symlink rejection. The supplied Seatbelt log contains other optional denials, but they are not established as the cause of this run because validation stopped before process launch.

Post-fix local unittest, Ruff, compileall and effective macOS confinement checks remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T3 Context Projection source implementation

Implemented the Backend context projection boundary on main. MemoryContextProjection now selects context by persisted MemoryOwnerScope: only response-only CHAT/QUESTION turns in Conversation scope receive the bounded transcript from the exact ConversationStore ID; TASK/PROJECT intents do not inherit Chat history; Project scope resolves only the exact ProjectContext; Conversation/Ephemeral execution metadata is transient. RequestWorker forwards the persisted typed owner to ExecutionEngine, which rejects owner/project/persistence mismatches. The projected provider prompt remains transient and separate from the original Request prompt, routing/capability selection, event metadata and response envelope. Response-only single/multi-Provider paths share the same owner scope; Project telemetry cannot fall back to a global default Project.

Source and regression details: docs/history/COC-001_T3_CONTEXT_PROJECTION.md. Developer-local unittest, Ruff, compileall and diff-check are PENDING; no T3 validation PASS is claimed. T2 remains locally validated. Next gate: run the exact T3 commands in docs/history/COC-001_T3_CONTEXT_PROJECTION.md. T4 WebView fresh-thread isolation remains separate.

---

## 2026-12-03 — Batch 3 Seatbelt Homebrew executable-path follow-up (EXACT-PATH FIX COMMITTED; LOCAL REVALIDATION PENDING)

The developer's latest macOS run passed 33/34 focused unittest cases; the sole failure remains the Seatbelt host/staging Python venv bootstrap. The supplied Seatbelt log identifies metadata denial on Homebrew's intermediate formula-level `bin/python` symlink. A narrowly scoped source/test correction now allows that exact path only after it resolves to the already verified base executable, and the interpreter-only smoke test uses `-S --without-pip` to avoid unrelated ensurepip/global-site initialization. The pre-fix Ruff I001 import-order issue was corrected on main; compileall passed. Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`. Post-fix local unittest, Ruff and compileall are pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-03 — ADR-080 CU-G live acceptance package and vision-boundary documentation sync

Added `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` with bounded positive/negative runtime checks for exact API Vision disclosure, Local Ollama live probe and dispatch authorization, and WebView's text-only/no-hidden-Tool boundary. Synchronized the normative Computer Use Session Contract, Computer Use architecture overview, ADR-080 status, and System Architecture / Ordinary Chat attachment boundary wording. Focused local validation remains PASS (31 tests, Ruff clean, compileall clean); live API/Ollama/WebView acceptance remains OPEN and must be performed on the configured macOS runtime. No Provider capability, consent, Tool, Action or Workspace authority was expanded.

---

## 2026-12-03 — COC-001 T2 focused validation completed

COC-001 T2 Owner Scope Admission source implementation and its scoped local validation are complete. Developer-reported macOS evidence: six focused Backend unittest modules passed (89/89); targeted Ruff passed; `python -m compileall -q agent api tests` completed without errors. This closes T2's scoped validation gate only; it is not full Backend, Flutter/Desktop, live WebView or overall COC-001 acceptance. T3 — Context Projection Enforcement — is next. Detailed evidence: docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-03 — Batch 3 Homebrew executable resolution follow-up (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Homebrew resolver now derives its Cellar formula from the resolved base executable, validates the resolved base prefix against the exact formula version, and admits only the exact opt/bin alias resolving to that executable. The regression fixture now includes the formula-level bin symlink used by Homebrew. Commits: source `e1cd5d84a6945291336e5037b7bea0f43f54d2fc`; test `e90d6af5f004bd5847f1f2868ae70cd2c3d74b2a`. Local macOS unittest, Ruff and compileall have not been run; the Seatbelt host/staging Python integration test remains pending. Batch 3 remains PARTIAL/BLOCKED; no execution or Registry publication gate is opened.

## 2026-12-03 — ADR-080 CU-G focused validation PASS after Ollama pre-authorization regression correction

Developer-reported local macOS validation from the Backend virtual environment: the four-module CU-G pytest selection completed with **31 passed, 1 warning, 22 subtests passed** in 0.26s; targeted Ruff over all eight CU-G source/test files reported **All checks passed!**; targeted compileall over the same eight files completed without errors. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias.

The regression correction in commit `36d5429085d513b9422f68ad05092e1cbce21120` now asserts that no HTTP client is constructed when the required pre-image-send authorization callback is absent. This matches the existing production fail-fast behavior; no production authorization boundary was changed. Focused CU-G pytest/Ruff/compile validation is PASS. Live API/Ollama/WebView runtime acceptance remains open; this is not a full Backend or E2E validation.

## 2026-12-03 — COC-001 T2 feedback recovery and Ruff corrections (HISTORICAL; VALIDATION LATER PASSED)

Extended the corrective batch after reviewing the developer's exact 89-test/Ruff output. Feedback-ledger validation now rejects custom event/payload mappings as malformed ledger data while allowing feedback dictionary subclasses to reach the intended validation/projection fail-closed boundaries. Recovery inspects dictionary-subclass Request snapshots inside its guarded per-candidate path; regression fixtures now include the required approval digest and Session revision, and isolate terminalization-adapter failure from feedback-schema validation. The capability-failure test now mocks the decomposer method correctly. Ruff findings addressed in the reported scope: three justified broad-exception suppressions at fail-closed boundaries, `RuntimeError` → `TypeError` for a non-callable admission capability, import ordering, and two combined context-manager statements. Commits: `6ef6a6596986ca8531426483bb4a148dde59ace4`, `085e8e2b365556ebc00f0cedf82c3c88a4e5ab66`, `7f85cb8027dc494b63415263b087654f1358d670`, `c43511fe109f172aa47f5fbbe72a37077bfe38a9`, `a2a62f792c74876350a315c72fd39ac749548b6e`, `c345278f52549aed073a1377233b216c8b620232`. No owner-scope contract or Action execution boundary changed. At the time of this corrective batch, the final local rerun was still pending. The subsequent developer-reported 89-test/Ruff/compileall PASS supersedes that status; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.

## 2026-12-03 — ADR-080 CU-G Local Ollama bounded response streaming (SOURCE + REGRESSION COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Hardened `backend/agent/inference/ollama_inference.py`: both `/api/show` capability-probe responses and `/api/generate` inference responses are consumed through HTTPX streaming and rejected above 8 MiB before full-body buffering. Added regression coverage for oversized inference output and oversized capability-probe output; the latter asserts the pre-image-send authorization callback is not reached. Provider capability policy, endpoint restrictions, authorization ordering and execution authority are unchanged. Commits: source `f748863c799e9277f6351770800f53d1ec2537da`; tests `2e1c085850858445aab085dfe6ae278bf9585ded`, `7ea2e3d04dfa7b6ab7a4457d11e665abd5ba0cc0`, `670cb314d89d11601c1140f3e6dbda2ffdfd8c36`. Developer-reported focused validation passed: four-module pytest 31 passed / 1 warning / 22 subtests, targeted Ruff over eight CU-G files clean, and targeted compileall over the same files clean. The warning is the non-failing AnyIO/PytestRemovedIn10Warning. CU-G live API/Ollama/WebView acceptance remains open.

## 2026-12-03 — COC-001 T2 feedback recovery corrective source fixes (HISTORICAL; VALIDATION LATER PASSED)

Corrected two confirmed issues on `main`: the live feedback-resume path now classifies a non-canonical event-ledger container as `COMPUTER_USE_FEEDBACK_EVENT_LEDGER_INVALID` (rather than an entry-read failure), and the capability-failure regression now installs an explicit `Mock` for the decomposer method before configuring its exception. Commits: `0fe471118c9f2ebb2ddf3a1f232fd5cd16aca954`, `43de29d6a00d28461497d650332a2efd6d247668`. No COC-001 owner-scope semantics or Action execution boundaries changed. At the time of this corrective-source entry, local validation had not yet been rerun. The subsequent developer-reported focused validation PASS supersedes that status; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md.

## 2026-12-03 — ADR-080 CU-G API Vision SIM117 fix and focused validation PASS

On `main`, commit `4b75ad4c88d446e54ec8382286d2a689a1154bf1` combines the API Vision HTTP client and stream context managers, resolving Ruff SIM117 without an intended protocol or execution-authority change. Developer-reported local validation: targeted Ruff passed; the four-module CU-G pytest selection passed (30 tests, 22 subtests, one AnyIO/Pytest deprecation warning); targeted compileall passed. Focused CU-G validation is PASS; live API/Ollama/WebView runtime acceptance remains open. Full evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-12-03 — Batch 3 macOS sandbox regression follow-up (SOURCE FIX COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused validation: 33 unittest cases ran; 32 passed and the macOS Seatbelt venv bootstrap test failed with "Operation not permitted" for Homebrew's /opt/homebrew/opt/python@3.14/bin/python3.14 alias. Ruff reported five findings in the XPC stage adapter; compileall completed successfully. Corrective source/test commit: fce11e9bee21640cf2738e417b7dce6ce3bb4bcd. It corrects Homebrew Cellar-to-opt alias resolution, closes the captured stderr pipe after draining, and fixes the reported Ruff findings with a regression for the alias layout. Post-fix local unittest, Ruff and compileall have NOT yet been run. Batch 3 remains PARTIAL/BLOCKED; no sandbox acceptance or execution enablement is claimed.

## 2026-12-03 — ADR-080 CU-G API Vision response bound (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Hardened `backend/agent/inference/api_vision.py` to stream Provider responses and reject decoded bodies above 8 MiB. Added an oversized-response regression. Provider/model allowlists, endpoint policy and execution authority are unchanged. Local validation is pending; no PASS is claimed. CU-G live API/Ollama/WebView evidence remains open.

## 2026-12-03 — COC-001 T2 Owner Scope Admission implemented in source (HISTORICAL; LOCAL VALIDATION LATER PASSED)

Canonical `MemoryOwnerScope` now models Conversation, Project and Ephemeral as mutually exclusive Request owners and is persisted in Request state. Task API validates Conversation/Project identity and resolves unscoped Tasks to Ephemeral; Provider Panel cloud sends are explicitly Ephemeral and no longer use the default Project ID. TaskRunner carries the exact owner through deferred execution and Project Resume Build; RequestWorker uses durable ProjectContext only for the exact Project owner and otherwise passes no Project ID with persistence disabled. Focused regression source was added/updated.

Evidence and exact local validation commands: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`. Source is committed on `main`; local Backend tests, Ruff and compileall are pending and no PASS is claimed. Existing Conversation/Project data is preserved. Next: run T2 local validation, then T3 context projection.

## 2026-12-03 — Batch 3 Managed Offline Runtime Installer scope locked

The remaining Batch 3 implementation boundary and exclusions are recorded in `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`. Next implementation slice: fixed Worker command dispatch and execution lifecycle, followed by bounded Runtime output transfer and integration into the existing managed Installer. Implementation/review/tests/docs are owned on `main`; target-Mac Xcode/XCTest, effective sandbox/network-confinement and real-install evidence remain developer-local acceptance gates. Worker execution and Registry publication remain fail-closed until those gates pass. This is scope registration only, not a Batch 3 completion or validation claim.

## 2026-12-03 — COC-001 T1 Scope Audit COMPLETE; T2 next

T1 source audit is complete on main. Confirmed findings: Provider Panel cloud sends omit owner identity and Backend submits them with project_id="default"; RequestState lacks canonical Project/Ephemeral owner scope; Task API accepts Conversation ID but not Project ID; dedicated MyAgentWorkspace Resume Build is Project-ID scoped; WebView generic sends reuse the registered Provider page/thread and request capture generation does not isolate remote thread context. Full evidence and source call graphs: `docs/history/COC-001_SCOPE_AUDIT.md`.

This was a read-only source audit and documentation update. No application source code changed, no local tests or live WebView acceptance were run, and no validation PASS is claimed. Existing Conversation/Project data remains untouched. Next package: COC-001/T2.


## 2026-12-03 — ADR-080 CU-G Provider Capability Matrix (SOURCE + FOCUSED VALIDATION COMPLETE; LIVE RUNTIME EVIDENCE OPEN)

The canonical Computer Use Provider capability matrix is implemented at `backend/agent/provider_capability_matrix.py`. Tool capability is constrained by Provider class and exact reviewed adapter pair: API supports the reviewed OpenAI Chat Completions and explicitly configured Ollama Chat pairs; Local supports only Ollama Chat; WebView and Custom expose no Tool adapter. API Vision uses the exact protocol/model allowlist; Local Ollama Vision is live-probe-only with pre-image-send authorization; Local GGUF and WebView remain text-only. The API Vision service and trusted Tool profile resolver consume the matrix. Provider self-claims cannot expand support; no fallback, Action authorization or Workspace execution authority is added.

Developer-reported local macOS validation: four focused test modules **29 passed, 1 warning, 22 subtests passed**; targeted `ruff check` over eight files clean; `python -m compileall -q agent tests` clean. Formatting was explicitly waived and is not an acceptance gate. Real API/Ollama/WebView runtime evidence remains open. CU-H/E2E is separate. The authoritative CU-G completion boundary and gates are in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`; evidence is in `docs/history/VALIDATION_LOG.md`.

## 2026-12-03 — Managed CPython launch readiness preflight (SOURCE + REGRESSION; MACOS VALIDATION PENDING)

Worker readiness now launches only the fixed app-bundled `python3.14 --version` process and requires normal exit plus exact bounded CPython 3.14.10 output. Arguments, environment and working directory are fixed; the process has a one-second deadline and SIGTERM/SIGKILL escalation. No wheel or package code is executed. Regression source covers version drift, trailing output and oversized output. Commits: `481c169307f54330b07e3bb2bb67156a77f46e2f`, `facea52f062dbdfb580eb21d09a42296175864f5`, `eb7152c5c51f9850ee1cdf1f2764c540f8542db4`, `d0754c2739ef389dcc0b5d08284048d2aca49f69`, `1b857c93ccbdf639acdd3fc70b652070842ef440`, `13ede4c2aeec893157e8a16a5a41af4b359a52e4`. Source-equivalent Swift 6.2.1 Linux launch/version/timeout smoke passed. Actual Worker/Runner target type-check, XCTest and macOS sandbox validation remain pending. Worker remains probe-only; `execution_enabled=false`; package execution, output transfer and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — Managed CPython ARM64 preflight hardening (SOURCE + REGRESSION; MACOS VALIDATION PENDING)

Worker readiness now requires the bundled CPython executable and `libpython3.14.dylib` to have 64-bit little-endian ARM64 Mach-O headers, checked with bounded no-follow reads and without executing the binaries. Added regressions for wrong CPU type in either file. Source/test commits: `d9a1ca622be1056bb6d660cddf033675202fea34`, `a01d26591932c42160ccb4335fe44f64876feb7a`. A standalone Swift 6.2.1 Linux source-equivalent helper smoke passed valid ARM64, wrong CPU and symlink cases. Actual Worker target type-check, Runner XCTest and macOS/Xcode validation remain pending. Worker remains probe-only; `execution_enabled=false`; package execution, output transfer and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03 — Worker readiness requires pinned managed CPython (SOURCE + REGRESSION; FULL VALIDATION PENDING)

The Worker probe now validates the fixed app-bundled CPython 3.14.10 runtime layout and exact bounded provenance via no-follow file access. Missing or drifted provenance and symlinked runtime paths fail readiness. Commits: `0eb47585511d12ae369bca809700f49bba19133d`, `edbb010ed84e077388a1d18137fde2fc5ee57475`, `516c7f63859ac473c2ad844111527d5241f21249`, `c7d0539d6f12718e6c3a94407276247a80d07bb9`, `a920ca4fb9645804b169a277de620a6f2740daf4`, `0753b13c5882fd34e24d887394bd07a26daff8b2`. Standalone Swift helper smoke passed; full macOS/XCTest/XPC validation pending. Worker remains probe-only, `execution_enabled=false`, and Registry publication remains gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — CU-F per-syscall guard regression correction (SOURCE COMMITTED; POST-FIX LOCAL VALIDATION PENDING)

Corrected the initial Request mutation admission call to pass the ProcessManager instance required by the static guard helper. This was the root cause of callback admission failing with TypeError, which also prevented the partial Action-batch regression from creating its first directory. Bound loop-local descriptor/component and write-chunk values in filesystem syscall callbacks to satisfy Ruff B023 without changing syscall ordering. Invalid mutation-context manager types now raise TypeError; cancellation race tests catch the expected RuntimeError rather than a blind Exception.

Source commits: 8b000fc71ded0705d4b1afbd0f8098e387813442, 939172fcaec56b3ce589ad122c1ceab8e3f8349b, c962d69cce750a22a1104b70948b1259b12a7cfc, 3e1b09d68af38a49e6f38d80733a838f9316da98. Test cleanup commit: 3593630145df2a94df8af78733fce4d72964a7a2.

Developer's pre-fix local run: 73 tests with 3 failures and 2 errors; Ruff reported 7 findings (3 B023, 2 TRY004, 2 BLE001); compileall passed. Post-fix local unittest/Ruff/compileall have not yet been run. No PASS is claimed. Production Workspace mutation remains disabled; in-flight OS syscalls are not forcibly interrupted.
## 2026-12-03 — ADR-080 CU-F per-syscall cancellation/deadline fence (SOURCE + REGRESSION; VALIDATION PENDING)

The Workspace mutation callback no longer holds the global ProcessManager cancellation lock for its full duration. ProcessManager.run_current_mutation_step now performs Request tombstone/deadline admission and invokes one filesystem mutation/durability syscall under the cancellation lock. This permits cancellation between syscalls and rejects later side effects while preserving atomic admission of each individual syscall. Regressions cover cancellation between steps, cancellation racing an admitted syscall, and deadline expiry after Action admission. Local unittest, Ruff and compileall validation are pending. In-flight syscalls are not forcibly interrupted; production Workspace mutation remains disabled.

## 2026-12-03 — Strict Worker wheel descriptor schema (SOURCE + REGRESSION; FULL VALIDATION PENDING)

The Worker v1 request decoder now rejects unknown/missing nested wheel descriptor keys and non-object entries. Commits: `ca92226fd5d89cd0250df4390faf8370715f55ec`, `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. Standalone Swift schema smoke passed; full Runner XCTest/macOS validation pending. Worker remains probe-only, `execution_enabled=false`, and Registry publication remains gated. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — XPC wheel-transfer deadline and basename hardening (FULL VALIDATION PENDING)

Corrected literal `.whl` basename matching and aligned the helper subprocess deadline with the request timeout. Added regressions for cancellation after a partial multi-chunk copy and request-specific timeout. Commits: `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`, `73d473e0dda277e6e8fb0069269948d61d1a2e32`. Standalone regex smoke check passed; compile/unittest/Ruff remain pending. Adapter still is not connected to the managed Installer transaction. Worker package execution, output transfer, confinement and Registry publication remain gated; `execution_enabled=false`. Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — Diffusers offline XPC transfer cancellation source (LOCAL VALIDATION PENDING)

The Backend wheel-transfer adapter now checks cancellation during wheel hashing/copying and helper execution. The signed helper runs in a dedicated process group with SIGTERM/SIGKILL termination; cancellation attempts remote owned-stage discard and local transfer-stage cleanup. Added regressions for copy-time and helper-time cancellation. Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; regression commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`.

No local compile, unittest or Ruff validation was executed in this environment. The staging adapter remains unconnected to the managed installer transaction. XPC package execution, output transfer, confinement validation and Registry publication remain gated; `execution_enabled=false`. Batch 3 remains PARTIAL/BLOCKED.

Next: run local Python compile/unittest/Ruff validation, then continue with the bounded Worker execution and validated Runtime output-transfer slice on the macOS host.

## 2026-12-03 — macOS Runner XCTest suite PASS (63/63; EXECUTION STILL DISABLED)

Developer-reported local Debug XCTest validation for the `Runner` scheme completed with `** TEST SUCCEEDED **`. The `RunnerTests` suite executed 63 tests with 0 failures and 0 unexpected failures. This closes the focused Runner XCTest gate only.

No stage transaction, chunk transfer, stage verification/discard, bounded output transfer, sandbox confinement/network denial, cancellation/timeout or package execution is validated by this result. The previously confirmed signed Worker and live capability probe remain read-only. No sandbox, signing, Team-ID, peer-authentication or execution policy was weakened. `execution_enabled=false` remains mandatory; package execution and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED.

Next: validate the actual bounded XPC stage/transfer lifecycle and output path on the developer's macOS host, followed by confinement and cancellation/timeout negative tests.

## 2026-12-03 — Embedded Worker signature and live XPC capability verification PASS (EXECUTION STILL DISABLED)

Developer-reported local macOS evidence after `git pull origin main`, `flutter clean`, and `flutter build macos --debug`: the embedded Worker at `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/MacOS/OfflineRuntimeWorker` reports signing Identifier `dev.miladshz.myagent.OfflineRuntimeWorker`, Team ID `J2NACNR7GZ`, and passes `codesign --verify --strict --verbose=4` (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The XPC Service reports Identifier `dev.miladshz.myagent.OfflineRuntimeService`, the same Team ID, and its strict signature verification also passes.

The Runner-hosted `--offline-runtime-capabilities` probe completed with exit 0 and returned `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_verified_execution_disabled","worker_ready":true}`. This confirms the live Runner-to-Service capability request and exact Worker signature verification. It does NOT validate stage preparation, chunk transfer, stage verification/discard, output transfer, confinement, cancellation/timeout, or package execution. `staging_available=true` is capability metadata, not evidence that a staging transaction has passed.

No sandbox, Team-ID, peer-signing, or execution policy was weakened. `execution_enabled=false` remains mandatory; package execution and Registry publication remain gated. Batch 3 remains PARTIAL/BLOCKED. Next: inspect the available Xcode test scheme and run the relevant macOS XCTest suite on the developer Mac, then proceed to separately bounded stage/transfer integration validation.

## 2026-12-03 — Worker code-sign identifier override validated; persistent Xcode setting committed (LOCAL TARGET BUILD PASS; EMBEDDED APP VALIDATION PENDING)

Developer ran a direct Debug build of the `OfflineRuntimeWorker` target with `OTHER_CODE_SIGN_FLAGS="--identifier dev.miladshz.myagent.OfflineRuntimeWorker"`. Xcode's verbose log showed the actual `codesign` invocation included the explicit `--identifier dev.miladshz.myagent.OfflineRuntimeWorker` argument. The target build succeeded; `codesign -dv --verbose=4` reported the exact fully-qualified identifier and Team ID `J2NACNR7GZ`; `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`. This isolates the defect: `CODE_SIGNING_IDENTIFIER` alone was not forwarded to `codesign`, while `OTHER_CODE_SIGN_FLAGS` is.

Persisted the proven flag in both Debug and Release configurations of the Worker target as `OTHER_CODE_SIGN_FLAGS = "--identifier $(PRODUCT_BUNDLE_IDENTIFIER)"`, without changing the verifier, Team-bound checks, entitlements, App Sandbox, or execution policy. Source commit: `79b7b195d25f7b1e0f002d59d4579c225c3ac865`.

The direct target build is validated on the developer's Mac. The persistent project setting has NOT yet been validated by a fresh build without command-line overrides, nor by inspecting the Worker after embedding in the Runner/XPC bundle. Next: pull this commit, perform a clean Debug Runner build, inspect the embedded Worker identifier and strict signature, then rerun the read-only capability probe. XCTest, stage/transfer, output transfer, confinement, cancellation/timeout and package execution remain unvalidated. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication gates remain closed.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.


## 2026-12-03 — CU-F implementation follow-up (LOCAL VALIDATION PENDING)

Fixed the Workspace approval card's Action-name field to match the canonical Backend envelope and added a regression fixture using that contract. Added a fail-closed packaged-runtime fence: a frozen PyInstaller Backend does not advertise/register `run_workspace_tests` unless a trusted absolute Python interpreter is injected; `sys.executable` is not treated as Python in a frozen app. Local Ruff, focused Backend tests and Desktop Flutter checks are pending. CU-F remains in progress; production Workspace mutation execution remains gated.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — CU-F Workspace Operation recovery isolation: focused local validation PASS

Developer-reported local evidence on the latest recovery-isolation source: targeted Ruff check for `agent/computer_use/workspace_operation_store.py` and `tests/test_computer_use_workspace_operation_store.py` returned `All checks passed!`; `python -m unittest tests.test_computer_use_workspace_operation_store` completed 29 tests with `OK`. This validates only the named lint and focused unittest scope. Full backend validation, Desktop/E2E validation and production Workspace mutation/test execution are not implied; CU-F remains in progress and production execution gates remain closed.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — Add safe XPC capability failure classification (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

After the Worker path correction was pulled, the Runner-hosted capability probe still returned the fixed generic failure and exit 68. The diagnostic previously discarded the typed client error. It now emits only a stable allowlisted classification (for example `connection_interrupted`, `connection_invalidated`, `connection_timed_out`, `invalid_response`, `signing_identity_unavailable`, or `remote_object_failure`); arbitrary NSError text, paths, and other potentially sensitive details are not logged. The XPC remote-object error handler is distinguished from ordinary connection invalidation. Added XCTest coverage for every stable code and unknown-error fallback.

Commits: `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed` (typed error classification), `fb54a267fc350400cbef98b8cd559f327b23ce17` (Runner diagnostic output), `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678` (regression test). The user's latest run after the Worker-path correction still reported generic exit 68; no successful handshake is established. Local validation of this diagnostic improvement is pending. Batch 3 remains PARTIAL/BLOCKED; execution remains disabled.

---

## 2026-12-03 — Align XPC Worker lookup with embedded bundle layout (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Developer inspection of the Debug app bundle showed the XPC Service launches and the Worker is embedded at `Contents/MacOS/OfflineRuntimeWorker`, while the Service verifier incorrectly searched `Contents/Executables/OfflineRuntimeWorker`. The canonical fixed path is now defined in the shared Worker protocol and consumed by the Service verifier/runtime probe; the verifier checks the real `Contents/MacOS` directory and still performs strict file-type, executable-bit, code-signature, Team ID and entitlement validation. Added an XCTest asserting the canonical bundle path components.

Source commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40` (shared path), `e94c08442a4d769ddb74cc49a3960ff439e4104a` (Service verifier), `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e` (regression test). Developer-reported read-only inspection also confirmed Runner/Service expected and actual Team IDs both equal `J2NACNR7GZ`, and the Service process appeared in unified logs. No post-change build, XCTest or successful capability handshake is claimed. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

---

## 2026-12-03 — XPC diagnostic bypasses Flutter/backend startup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner's exact `--offline-runtime-capabilities` invocation now branches before `FlutterAppDelegate.applicationDidFinishLaunching`. Normal launches still call the superclass unchanged; the diagnostic launch stays in the sandboxed Runner process and calls only the bounded read-only XPC `getCapabilities()` path. This prevents unrelated Flutter/Debug backend authentication startup from blocking the XPC probe. Source commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. No local build, XCTest rerun, or live XPC handshake is claimed. Debug local-client authentication remains required for normal Debug Desktop/backend operation. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; no stage, wheel transfer, package execution or Registry publication.

---

## 2026-12-03 — CU-F recovery persistence-failure isolation regression (TEST SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `test_recovery_continues_after_one_candidate_persistence_failure` to prove that a per-record persistence exception does not abort recovery of other expired claims. The failed candidate remains recoverable on a later sweep; independently persisted claims become `outcome_unknown`; no replay is permitted. Test commit: `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`. Local unittest/Ruff/format/compile validation is pending. Production Workspace mutation and test execution gates remain closed.

---

## 2026-12-03 — CU-F Workspace Operation recovery sweep isolation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Workspace Operation startup recovery now isolates failures to individual persisted records. A malformed, unreadable or unpersistable candidate remains untouched and is not assigned an inferred terminal outcome; independent expired leases continue to transition to non-replayable `outcome_unknown`. Recovery diagnostics contain only a canonical Operation ID when the filename validates and the exception type. Process-control `BaseException` values propagate.

Source commit: `596ef9c45c449e28248ae8b8032fc885a7dc622b`. Regression commit: `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local unittest/Ruff/compile/format validation has not run. CU-F remains in progress and production Workspace mutation/test execution gates remain unchanged.

---

## 2026-12-02 — Read-only XPC capability diagnostic entry point (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the fixed `--capabilities` command to the separately signed `Contents/MacOS/OfflineRuntimeClient` helper. It makes only the existing bounded `getCapabilities()` XPC call, emits a bounded five-field JSON diagnostic, and performs no stage creation, wheel transfer, package execution or Registry mutation. Unknown two-argument commands remain rejected; existing transfer/discard commands are unchanged. Added a Runner XCTest for the diagnostic schema and the invariant `execution_enabled=false`.

Source commits: XPC diagnostic serializer `894fc2586143124cc8816408863d7d580f93e4f5`; helper command `fcc06209ebbbd13dbab5af41db2881f79082b3af`; regression test `7e0d034a1046107afa11eada472d97713323135c`.

Next local acceptance: pull main and perform one Debug build/test, then run `Contents/MacOS/OfflineRuntimeClient --capabilities` from the signed app bundle. This is the first live XPC handshake attempt. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry activation gates remain closed.

---

## 2026-12-02 — Worker signing no longer injects Debug base entitlements (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Worker Debug and Release target configurations now set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO`. The developer's signed Worker contained `com.apple.security.get-task-allow = true`, while the source entitlement file declares only App Sandbox and inheritance and the existing signing-metadata policy permits `get-task-allow` only when absent or false. Xcode's effective Worker build setting showed `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = YES`; this targeted change prevents Xcode from adding that base entitlement without weakening the sandbox or changing Team signing. Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.

Next local validation: rebuild once, inspect Worker effective build settings and signed entitlements, verify strict nested signatures, then run the read-only capability handshake only if the Worker metadata passes. The previous user-reported bundle had valid nested signatures and correct XPC embedding, but its Worker entitlement was rejected by the source policy. No post-change validation is claimed. `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — XPC embed destination path made explicit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner `Embed XPC Services` PBXCopyFilesBuildPhase previously selected destination subfolder 16 (XPC Services) but left `dstPath` empty. It now explicitly sets `$(CONTENTS_FOLDER_PATH)/XPCServices`, matching a known macOS XPC embedding project configuration. The earlier product file-type correction (`wrapper.xpc-service`) remains in place. Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.

Developer-reported Debug build still omitted the XPC service; the supplied grep over its build log found no XPC copy-phase command. The new destination correction has NOT been built or validated locally. Next: pull main, perform one Debug build, verify the service and Worker at their final bundle paths, then inspect nested signatures/effective entitlements and perform the read-only capability handshake. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry activation gates remain closed.

---

## 2026-12-02 — CU-F filesystem syscall boundedness increment (SOURCE COMMITTED; VALIDATION PENDING)

The Workspace filesystem boundary now enforces a 1 MiB UTF-8 publication ceiling and limits each os.write call to 65,536 bytes, with Request deadline checkpoints between writes and before file/directory fsync. move_file now requires atomic no-replace rename semantics through Linux renameat2(RENAME_NOREPLACE) or macOS renameatx_np(RENAME_EXCL); no check-then-rename fallback remains. Unsupported platforms, missing native symbols and filesystems rejecting the exclusive primitive fail closed.

Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed. Regression commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.

Local unittest/Ruff and native macOS/Linux validation have NOT RUN; no PASS is claimed. In-flight syscalls including fsync are not forcibly interrupted. Production execute_workspace_action remains disabled. Detailed contract and limitations are recorded in ADR-080 and docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-12-02 — XPC service product file type aligned (LOCAL VALIDATION PENDING)

Changed the Runner project's `OfflineRuntimeService.xpc` product reference from the generic `wrapper.xpc` file type to the Xcode XPC-service product type `wrapper.xpc-service`. The local Xcode project inspection supplied by the developer showed Xcode's normalized product reference uses `wrapper.xpc-service`, while `main` still declared `wrapper.xpc`. The Runner target dependency and `Embed XPC Services` copy phase were already present; this correction aligns the embedded product reference with the actual `com.apple.product-type.xpc-service` target. Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.

Local Xcode rebuild, confirmation that `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc` exists, nested signature/entitlement verification and live XPC handshake are pending. This is a targeted source correction, not proof that the embedding issue is resolved. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry activation gates remain closed.

## 2026-12-02 — CU-F Partial Effect regression validated (USER-RUN)

The developer pulled `origin/main` through `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` and ran the six focused unittest modules: **72 tests, OK**. This includes the new two-Action Partial Effect / durable UNKNOWN / no-replay regression. Targeted Ruff over four files, including the modified Workspace handler test, returned **All checks passed!**. Runtime Extension and Managed Runtime messages were logs; unittest had no failures/errors. This closes the pending local-validation item for this regression only. Evidence does not establish full-backend lint, Desktop/Flutter, E2E, or production acceptance. Next CU-F work: platform syscall boundedness/semantics and Desktop approval-surface validation. Production Workspace mutation remains closed.

## 2026-12-02 — CU-F partial Action-batch effect regression added (VALIDATION PENDING)

Added a handler-level regression for an approved two-Action Workspace batch: the first Action creates a directory; the second Action fails. The test asserts the partial filesystem effect remains, the second file is absent, the durable Workspace Operation is still `outcome_unknown` after reopening the store, and the same Tool call cannot replay the batch. Commit: `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.

The prior developer-local six-module unittest PASS (71 tests) and targeted three-file Ruff PASS were run before this regression was added. Re-run the six-module suite and expand targeted Ruff to include the modified Workspace handler test. No PASS is claimed for the new regression yet. Production Workspace mutation dispatch remains closed. Next CU-F work: platform-specific filesystem syscall boundedness/semantics audit and Desktop approval-surface validation.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS on latest main

Developer-local validation was rerun after pulling the latest `main` (including formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`). The six-module unittest command covering Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions, and both lifespan modules completed **71 tests: OK**. The targeted Ruff command over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, and `tests/test_computer_use_provider_tool_definitions.py` returned **All checks passed!**. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

This closes the pending post-formatting local regression and targeted-lint recheck. Evidence is developer-reported local output, not independently executed by the agent. Scope is limited to the named six unittest modules and three Ruff files; it is not full-backend lint, Desktop/Flutter, E2E, or production acceptance. Production Workspace Action execution remains gated. Next CU-F work remains the documented partial-effect/UNKNOWN persistence audit and tests, filesystem syscall boundedness/semantics review, and remaining Desktop approval-surface validation.

## 2026-12-02 — CU-F six-module regression PASS; final Ruff import spacing fix committed (REVALIDATION PENDING)

Developer-local six-module unittest run: **71 tests, OK**. The subsequent targeted Ruff command reported one remaining I001 in `backend/tests/test_computer_use_workspace_operation_store.py`. Inspection identified an excess blank line at the import/module boundary; corrected as a formatting-only change in commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`. The 71-test result predates this whitespace-only commit. Ruff and the six-module suite must be rerun against the latest main; no post-fix Ruff PASS is claimed. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression failure and correction (REVALIDATION PENDING)

Developer-local six-module unittest run: 71 tests, 2 failures (69 passed). Fixed the Store's permissive `*_test.py` acceptance so it matches the trusted handler's canonical `test_*.py` rule, and refreshed the Provider Tool Registry test's expected names to include the registered fixed-profile `run_workspace_tests`. Commits: `7253767754927c4dd145f23c165d4a8eb6ff4664`, `9459e363c9c796a08bffb03e3d05b8f05a33a22e`. Post-fix local validation pending. Evidence: `docs/history/VALIDATION_LOG.md`; current phase: `docs/roadmap/CURRENT_PHASE.md`. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F targeted Ruff validation PASS (USER-RUN)

The developer pulled `origin/main` through `ffea0a2779494604b3db2a1bece28281c5733bdf` and reran targeted Ruff over the seven CU-F source/test files from `backend/`; result: `All checks passed!`. This is a focused Ruff PASS only. The previously reported 37/37 focused unittest result predates the final import-order-only edits and was not rerun by this command. Full backend lint, Flutter/Desktop validation and E2E are not claimed. Production Workspace mutation dispatch remains gated pending remaining CU-F acceptance work. Evidence: `docs/history/VALIDATION_LOG.md`; current status: `docs/roadmap/CURRENT_PHASE.md`.

Import-order follow-up: final inspection of Ruff's suggested grouping showed the test's `agent.filesystem` import belongs after `agent.core.request_state`; this ordering was corrected in `ff04da3fa057a6a48a49e3fc22e8835710bbaaee`. Ruff has not yet been rerun on the final tree.

## 2026-12-02 — CU-F focused unittest PASS; final import-order lint cleanup pending recheck

Developer-local evidence on the UTC-corrected `main` revision: `test_computer_use_workspace_tool_handlers.py` passed 16/16 and `test_process_manager.py` passed 21/21 (37/37 total). The targeted Ruff command over the seven CU-F files then reported exactly three fixable `I001` import-order findings: WorkspaceToolHandlers, ProcessManager and its Workspace handler test module. No runtime or behavioral test failures were reported in this run.

Applied import-order-only corrections directly on `main` (no behavior changes): `f6b4f9b00a54bf822b36d7ba3969a5661065bb7f` (Workspace handler), `76ae66067ad204599c95ba5281fd5d4715175df1` (ProcessManager), and `88c3ea68f335f8bbb689a024a396d1d52283a487` (Workspace handler tests). The 37/37 test result is developer-reported evidence on the immediately preceding UTC-corrected revision; tests have not been rerun after these import-only edits. Targeted Ruff recheck is pending, so lint is not yet marked PASS. CU-F remains in progress and production Workspace mutation execution remains gated.

## 2026-12-02 — CU-F UTC alias regression correction (USER-REPORTED FAIL; SOURCE FIX COMMITTED; REVALIDATION PENDING)

The developer reran the two focused unittest modules after the Ruff cleanup. The Workspace handler module ran 16 tests and failed 4 with NameError: `timezone` remained at three runtime call sites after its import was replaced by `UTC`, and the test module referenced `UTC` without importing it. The ProcessManager module ran 21 tests and failed 3 because terminal evidence timestamping still referenced `timezone.utc` after the import cleanup. These failures are import-alias regressions; no behavior-level assertion failure was reported.

Corrected all remaining UTC references to use the imported `datetime.UTC` alias consistently, including the Workspace test fixture. Source commits on `main`: `2c8ca9bdeae397e30459b9c92f868cf566447c4d` (Workspace handler), `b3fb8b3375c7cf2eb7f43b519bb775b416e9d603` (ProcessManager), and `a2ee15e48f1448870d88b9cf1e4258b54acc9920` (Workspace tests).

The supplied local evidence is FAIL (16 tests: 4 errors; 21 tests: 3 errors). Post-fix unittest and targeted Ruff validation have NOT RUN; no PASS is claimed. Next step is to pull `main` and rerun both focused unittest modules and targeted Ruff. Production Workspace mutation execution remains gated.

## 2026-12-02 — CU-F targeted test evidence and Ruff remediation (SOURCE COMMITTED; RUFF REVALIDATION PENDING)

The developer supplied local backend validation output from the current CU-F workspace. The focused unittest suite `test_computer_use_workspace_tool_handlers.py` passed all 16 tests, and `test_process_manager.py` passed all 21 tests (37 tests total). The same run reported 29 Ruff findings across the seven targeted files. The findings were reviewed and remediated in source: import ordering and safe modernization, explicit type errors for invalid input types, and simplification of equivalent nested conditions. Broad exception handling that deliberately preserves fail-closed validation, partial-effect handling and durable UNKNOWN recovery remains explicit and documented with targeted Ruff suppressions; UTC-Z parsing retains compatibility rather than applying Ruff's unsafe FURB162 suggestion. No unsafe autofix was applied.

The remediation was committed directly to `main` in these focused commits:
- `f5a29f6776af7abbd2c1e0e4cb416e8fa106f81a` — ActionExecutor exception-boundary annotations and import spacing.
- `643e0331c86d6cf2f483baf7b1b92778454cf368` — ActionMutationContext typing/import cleanup.
- `b2b0ef9d82aa7f873ba9574e786998dc391c1945` — Workspace handler safe lint remediation and documented exception/recovery boundaries.
- `1fdf71d37bfe76327ce829705526c0550bb06fef` — filesystem validation and import/API cleanup.
- `4e2d6b916da0acd046cfc5665176733c250a2100` — ProcessManager UTC alias cleanup.
- `f2d6eb52e77fbf20490f7612dcd302c0c310469c` — Workspace test import and UTC cleanup.
- `00c41087a84a2ed617da508f0cf69a4495afdcd1` — final Workspace handler import ordering.

The 37 passing unittest results are developer-reported local evidence and predate the Ruff-only source cleanup. Ruff has not yet been rerun against the remediation, and the unittest suites have not yet been rerun after these latest edits. Therefore no post-remediation validation PASS is claimed. Next local acceptance step: rerun the two focused unittest commands and the same targeted Ruff command; retain the production Workspace Action gate closed until all required validation and ADR-080 acceptance criteria are satisfied.

## 2026-12-02 — Local macOS Debug build and managed CPython smoke test (USER-REPORTED PASS; XPC integration pending)

The developer reported `xcodebuild` completed with `** BUILD SUCCEEDED **` for the Debug Runner workspace on Apple Silicon. In the resulting `desktop.app`, both the managed CPython 3.14.10 executable and `managed-cpython/PROVENANCE.json` existed. Direct invocation of the bundled interpreter with isolated mode and imports of `sys`, `encodings` and `pathlib` succeeded, printing CPython 3.14.10 and the expected in-bundle executable path. This confirms local Debug build, runtime presence/provenance-file presence, and a basic interpreter/stdlib smoke test. The supplied output does not show provenance JSON content/schema validation, nested code-signature/entitlement inspection, live XPC handshake/staging/transfer, Worker process confinement, output transfer, cancellation/timeout behavior or package execution. Those remain pending; `execution_enabled=false` and Registry publication gates remain closed. This is developer-reported evidence, not an independently executed validation by the agent.

## 2026-12-02 — CPython install-only archive directory-entry compatibility fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's Xcode build completed PyInstaller packaging and produced the pinned CPython 3.14.10 ARM64 archive. Direct inspection with `tar -tzf` showed the interpreter, shared library and standard-library payload files (including `LICENSE.txt` and `__future__.py`), but no explicit `python/lib/python3.14/` directory member. The packaging validator incorrectly required that directory metadata entry. It now validates the required regular-file payload and retains the post-extraction directory/license checks. This does not relax path, symlink, member-type, size or digest validation.

Source commit: `86d351c05d04c5d88d9962f8d4fdb5e0c31c292e`.
Local archive extraction, Xcode rebuild, signed-bundle inspection and XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

## 2026-12-02 — ADR-080 CU-F Request-scoped Workspace mutation checkpoints (SOURCE + REGRESSION; VALIDATION NOT RUN)

The five approved filesystem Actions now receive a trusted Request mutation context with the earlier Session/execution-lease deadline. ActionExecutor dispatches them through ProcessManager's cancellation-serialized guard, and FileSystemManager checks deadline before each mutation syscall boundary. Cancellation that wins admission prevents Action entry; cancellation cannot be latched through ProcessManager while the guarded callback runs. Deadline expiry blocks subsequent side effects. An in-flight OS syscall cannot be forcibly interrupted; ambiguous outcomes remain UNKNOWN. Production execute_workspace_action remains disabled. Local tests, Ruff and compileall were not run; no PASS is claimed. See ADR-080, COMPUTER_USE_SESSION_CONTRACT.md, CURRENT_PHASE.md and VALIDATION_LOG.md.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group for Personal Team signing (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The macOS XPC staging group now uses `<DEVELOPMENT_TEAM>.dev.miladshz.myagent.offline-runtime`, derived from the effective Team ID. Runner, service and helper validate the same ten-character Team identity before resolving the container. macOS does not require registration/provisioning for this team-prefixed App Group form. Team-bound XPC checks and App Sandbox remain enabled; ad-hoc signing remains excluded from this profile. Local Xcode signing, entitlement expansion, container resolution and live XPC validation are pending. `execution_enabled=false` remains invariant. See ADR-132 and `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-02 — ADR-080 CU-F cancellation-serialized mutation guard foundation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Added ProcessManager.run_with_request_mutation_guard to serialize one bounded mutation callback with cancellation latching and reject expired deadlines before callback entry. Added regression source for cancelled/expired admission and cancellation races.

This is only the admission primitive: it is not yet wired into ActionExecutor/FileSystemManager, does not interrupt an in-flight syscall, and does not complete CU-F. Production Workspace mutation dispatch remains closed. Local tests, Ruff, compileall and static/runtime validation were not run; no PASS is claimed. See ADR-080 amendment, Workspace Session contract and Validation Log.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate (SOURCE + REGRESSION; VALIDATION NOT RUN)

Production AgentContainer no longer injects ActionExecutor/ActionValidator into WorkspaceToolHandlers. The handler defaults to a closed mutation execution gate and only exposes `execute_workspace_action` when explicitly enabled by an isolated regression harness. Direct handler invocation also checks the gate. This prevents a digest-approved Workspace mutation from becoming a production Tool while synchronous filesystem operations still lack hard deadline enforcement. The fixed-profile `run_workspace_tests` path remains separate and retains ProcessManager deadline enforcement.

Regression: `backend/tests/test_computer_use_workspace_tool_handlers.py`. Implementation commits: `88c812bd06fd1fe1d27fc9f3e62eba9ce974c77a`, `c754865daf6644fbbf960a0baf124af16198a372`, `16e9731bd448ac44f2fa269aae1b16de4f2fa124`, `d375f44aed54bb3d859095d8a7bd0ed19f1345b8`. Local tests, Ruff, compileall and static/runtime validation were not run; no PASS is claimed. CU-F remains in progress and production Workspace mutation dispatch remains unavailable.

---

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding (SOURCE; VALIDATION NOT RUN)

The approved Workspace ActionExecutor batch now runs with the owning Request ID installed in ProcessManager's request-local context and always restores the prior context. Request cancellation can therefore terminate child process groups dispatched by an Action and the ProcessManager cancellation tombstone prevents a spawn when cancellation wins before process registration. A regression test covers the cancellation-before-spawn race and confirms the already-consumed Operation becomes `outcome_unknown`.

This is a cancellation-propagation correction, not proof that an in-flight synchronous filesystem syscall can be forcibly interrupted. Unknown outcomes remain non-replayable. Local validation was not run; see `docs/history/VALIDATION_LOG.md`. CU-F remains in progress.
## 2026-12-02 — Managed CPython resolver test fixture syntax correction (SOURCE FIX; VALIDATION PENDING)

Corrected a malformed test fixture in `backend/tests/test_diffusers_offline_runtime_installer.py`: literal escaped newline sequences inside the `asset` string expression were replaced with actual Python line breaks. Commit: `c9865b97723436e91213297ca84171035712e2de`.

This is a regression-source correction only. Local compile/unittest/Ruff and target macOS Xcode/XPC validation were not run; Batch 3 remains PARTIAL/BLOCKED, Worker execution remains disabled, and Registry activation remains closed.

---

## 2026-12-02 — macOS conditional signing-key correction reapplied (LOCAL VALIDATION PENDING)

The current `main` project file was re-inspected after the developer's Debug build failed during Xcode project loading. Three `CODE_SIGN_IDENTITY[sdk=macosx*]` keys were still unquoted and have now been quoted in OpenStep syntax. No app bundle was produced; rerun Xcode scheme discovery before the Debug build. See `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS project parser and scheme discovery validation PASS

Developer ran `plutil -lint` successfully and `xcodebuild -list` for both `macos/Runner.xcodeproj` and `macos/Runner.xcworkspace`; both commands resolved packages and discovered the `Runner` scheme. The project lists Runner, RunnerTests, Flutter Assemble and OfflineRuntimeService/Worker/Client targets. This is a parser/scheme-discovery PASS only. Debug build, signing, provisioning, effective entitlements and live XPC remain pending.

Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS Xcode project parser correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Runner project was not parseable because three macOS-SDK-qualified `CODE_SIGN_IDENTITY[sdk=macosx*]` keys used unquoted bracket syntax. All occurrences are now quoted as OpenStep property-list keys. The XPC build guide records the parser constraint and verification commands. The developer's pre-fix parser output located the first failure at line 680 and confirmed the local project file exactly matched the GitHub blob. Run local `plutil -lint` and `xcodebuild -list` after pulling; no post-fix PASS is claimed.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Documentation: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — ADR-080 CU-F Desktop Workspace approval UI source slice (VALIDATION NOT RUN)

The Desktop now has an independent authenticated Workspace Operation list/decision client and a dedicated ConversationTimeline approval card. It is deliberately separate from Computer Use application Operation approval. It renders the Workspace intent, bounded Actions or fixed Python/pytest target, deadline and status, and sends only explicit exact-digest approve/reject decisions. The UI does not itself dispatch Workspace Actions or tests.

Implementation: desktop/lib/services/workspace_operation_service.dart, desktop/lib/main.dart, desktop/lib/widgets/conversation_timeline.dart.
Regression source: desktop/test/workspace_operation_service_test.dart, desktop/test/widgets/workspace_operation_approval_test.dart.
Validation NOT RUN; no PASS claimed. CU-F remains in progress.

---

## 2026-12-02 — Frozen Backend resolves pinned managed CPython (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers managed installer now resolves the bundled CPython 3.14.10 executable from the enclosing app `Contents/Resources/managed-cpython` directory using a bounded ancestor walk from PyInstaller `_MEIPASS` when running frozen. It validates the exact pinned `PROVENANCE.json`, rejects symlinked/non-regular/non-executable interpreter files and prevents the resolved interpreter from escaping the managed runtime root. Source-checkout execution continues to use the current Python interpreter. Venv creation now uses the resolved base CPython rather than the PyInstaller bootloader.

Regression source adds non-skipped resolver tests for source mode, the exact frozen bundle layout, provenance drift and symlink rejection. Local unittest/Ruff and packaged macOS validation have not been run; no validation PASS is claimed. This change does not enable package execution, alter the isolation boundary, or open Registry activation.

Implementation: `backend/agent/inference/runtime_manifest_v2_installer.py`.
Regression: `backend/tests/test_diffusers_offline_runtime_installer.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS signing identity/provisioning follow-up (SOURCE; LOCAL VALIDATION PENDING)

The developer's Flutter build resolved dependencies but failed during Xcode signing: Worker and Client requested a legacy `Mac Development` identity while the keychain contains an Apple Development identity for the configured Team; Runner and XPC service provisioning profiles were not available to the Flutter build invocation. Project-level macOS-SDK-qualified signing identity now explicitly selects the configured Apple Development identity. The Xcode CLI build procedure documents `-allowProvisioningUpdates` so automatic signing can create/download profiles. Team-bound XPC checks and App Group entitlements remain unchanged. Local macOS build and signed-bundle validation are pending.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Contract/build procedure: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Persistence regression assertion alignment (SOURCE; LOCAL REVALIDATION PENDING)

Developer run confirms recovery tests 8/8 passed and Ruff passed. Four persistence test errors/failures were due to stale expectations: two tests invoked a deepcopy getter on intentionally uncopyable state; an exact-dict validation rejects a dict subclass before reading overridden fields; and one assertion expected an obsolete diagnostic event name. Regression assertions were aligned with current defensive-copy and strict snapshot behavior. Revalidation remains pending.

Regression: `backend/tests/test_request_state_persistence.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — RequestState persistence test isolation (SOURCE; LOCAL REVALIDATION PENDING)

Developer validation confirmed recovery tests 8/8 passing, but persistence tests were contaminated by files in the shared default `data/requests` store and three test methods lacked the `patch` import. Persistence tests now use a per-test temporary RequestStore fixture whenever they previously used the default store; `patch` is imported and the unused `Path` import removed. No post-change test or Ruff PASS is claimed.

Implementation: `backend/tests/test_request_state_persistence.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Computer Use Request deadline guard regression source (LOCAL VALIDATION PENDING)

Two RequestStateManager regressions now cover the Session transition deadline guard: active deadlines permit a correctly bound transition, and expired deadlines are rejected. This protects the restored UTC comparison against future accidental comment/formatting changes. Developer-local test and Ruff validation remain pending.

Regression: `backend/tests/test_request_state_persistence.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Request recovery follow-up corrections (SOURCE; LOCAL REVALIDATION PENDING)

The terminal-reconciliation regression now uses a temporary RequestStore to avoid collisions with persistent developer-local state. The Computer Use deadline guard's UTC comparison was restored as executable code; a Ruff inline comment had accidentally commented out the comparison and caused all deadlines to be treated as elapsed. Python 3.10-compatible `timezone.utc` remains with targeted UP017 suppressions. Local unittest and Ruff revalidation are pending.

Implementation: `backend/agent/core/request_state.py`.
Regression: `backend/tests/test_request_state_recovery.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — RequestStateManager Ruff remediation (SOURCE; LOCAL REVALIDATION PENDING)

RequestStateManager lint findings were addressed by standard-library import cleanup, ClassVar annotation, equivalent conditional simplification, and explicit Python 3.10-compatible UTC handling and explicit BLE001 rationale at fail-closed persistence/injected-callback boundaries. The trailing-Z parser normalization remains explicit to preserve Python 3.10 compatibility. Developer ran the focused recovery suite before this cleanup (8/8 passed), while Ruff reported 28 findings. No post-cleanup validation has been run; local Ruff and unittest revalidation is pending.

Implementation: `backend/agent/core/request_state.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — macOS XPC signing inheritance and reconciliation diagnostics (SOURCE; LOCAL VALIDATION PENDING)

The Xcode project now resolves one Apple Development identity and developer-selected Team ID at project scope so Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient inherit the same signing team. Per-developer Team ID is supplied through ignored `desktop/macos/Runner/Configs/LocalSigning.xcconfig`; no personal Team ID is stored in the repository. The developer reports the dedicated App Groups capability is enabled in Xcode. Actual provisioning, signed embedded products and live XPC still require local macOS validation. Request terminal reconciliation now ignores ordinary Requests and valid nonterminal Computer Use Requests without noisy mismatch diagnostics, with regression source added. Validation remains pending; execution_enabled=false and installation/Registry activation remain blocked.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`, `desktop/macos/Runner/Configs/`, `backend/agent/core/request_state.py`.
Regression: `backend/tests/test_request_state_recovery.py`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Batch 3 chunked wheel transfer implemented (EXECUTION GATE CLOSED)

Added the exact wheel descriptor inventory (filename, size_bytes, sha256), 256 KiB sequential XPC chunk writes, final SHA-256 verification, exact directory inventory checks and Runner XPC client APIs. macOS uses CryptoKit SHA-256; the pure-Swift fallback passed the Linux harness. StageStore and XPC source now support prepare, chunk transfer, verification and discard. Seventeen Linux XCTest harness cases passed across StageStore and protocol descriptor suites; the repository RunnerTests source contains 55 uniquely named tests. CPython/pip command dispatch, validated Runtime output transfer, Backend adapter, App Group provisioning and macOS signing/XPC tests remain pending. execution_enabled=false and Registry activation remain blocked.

Implementation: desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeSHA256.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 App Group stage ownership/cleanup source (LINUX HARNESS PASS; INSTALL EXECUTION DISABLED)

Added bounded XPC prepareStage/discardStage operations and a descriptor-relative stage store. Stage requests bind request ID, stage ID and 64-hex bundle fingerprint; stage creation writes the exact bounded request as a private owner marker. App Group paths are opened with O_NOFOLLOW, stage directories are private, active stages are capped at eight, and recursive discard is bounded and never follows symlinks. The XPC Runner client validates stage prepare/discard responses. Nine source-equivalent XCTest cases passed in the Linux Swift harness, including owner-marker retention on cleanup failure and symlink/permission validation of the App Group root. macOS Xcode/XCTest, App Group provisioning and live XPC remain pending. Wheel transfer, CPython execution, Backend adapter and Registry activation remain blocked.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift, desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/Runner/OfflineRuntimeXPCClient.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 Worker probe hardening source (LINUX SOURCE CHECKS PASS; EXECUTION DISABLED)

Hardened the fixed Worker path check against symlinked Contents/Executables directories and capped probe stdout at 513 bytes. Added capability regression coverage for worker_ready=true while execution_enabled=false. RunnerTests contains 41 uniquely named test methods. Linux parser/type-check and direct protocol/signing/probe harnesses passed on source-equivalent copies; macOS Security.framework, Xcode, XCTest, live XPC, effective sandbox enforcement and network/filesystem confinement remain pending. Package execution and Registry activation remain disabled.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 Worker runtime entitlement probe source (LINUX SOURCE CHECKS PASS; EXECUTION DISABLED)

Added a bounded runtime probe that launches only the fixed embedded Worker executable with --protocol-version after strict static signature validation. The Worker reports its App Sandbox, inheritance and network-client entitlement values; the service accepts only an exact bounded response and may report worker_ready after the probe passes. execution_enabled remains false. Linux parser/type-check and direct probe harness passed on source-equivalent copies. macOS Security.framework, Xcode, XCTest, actual inherited sandbox enforcement, network denial and filesystem confinement remain unvalidated. No install command, stage transfer, Backend bridge or Registry activation is enabled.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorker.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease ownership and startup recovery (SOURCE; VALIDATION NOT RUN)

Workspace Operation execution claims now carry a non-renewable opaque Lease bounded by the approved Operation deadline (maximum 300 seconds). Only the holder may record terminal results before expiry; public get/list responses do not expose the token. Backend startup recovers expired and legacy lease-less executing records to `outcome_unknown` without replay. Regression source covers lease ownership, expiry, public projection privacy and startup ordering.

Implementation: `backend/agent/computer_use/workspace_operation_store.py`, `backend/main.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`, `backend/tests/test_main_lifespan_recovery.py`, `backend/tests/test_main_lifespan.py`.
No tests, lint, compile or runtime validation were run. Workspace Action and ProcessManager execution remain disabled.

---

## 2026-12-02 — Batch 3 Worker static signature preflight source (LINUX SOURCE CHECKS PASS; RUNTIME GATE CLOSED)

Added fixed-path embedded Worker file checks and strict Security.framework signature validation against the expected Worker identifier and Team ID. Shared signing-metadata policy requires App Sandbox and sandbox inheritance and rejects network/extra entitlements (including debug attach). The helper is compiled into the service target and RunnerTests. Linux parser/type-check and direct policy harness passed on source-equivalent copies; macOS Security.framework, XCTest and signed-bundle validation remain pending. This is not effective sandbox verification. The service continues to advertise worker_ready=false and execution_enabled=false; Worker launch, stage ownership/transfer, Backend bridge and installation remain blocked.

Implementation: desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift, desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift.
Regression: desktop/macos/RunnerTests/RunnerTests.swift.
Validation: docs/history/VALIDATION_LOG.md.

---

## 2026-12-02 — Batch 3 bounded Worker protocol v1 source (LINUX STATIC/HARNESS PASS; EXECUTION DISABLED)

At that initial protocol milestone, added typed bounded Worker request/response models with a six-field schema. The current v1 request has since been expanded to seven exact fields by adding a 64-hex bundle_fingerprint for stage ownership; validation retains the closed command enum, fixed opaque identifiers, timeout bounds, and sorted unique basename-only wheel inventory. Added RunnerTests regression source. Linux Swift syntax/type-check and direct protocol harness passed; XCTest and macOS/Xcode integration remain unrun. The executable remains identity-probe-only; XPC dispatch, worker signature/effective-entitlement verification, App Group stage ownership/transfer and Backend integration remain pending. Execution and Registry activation remain blocked.

Implementation: `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`.
Regression: `desktop/macos/RunnerTests/RunnerTests.swift`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction (SOURCE + REGRESSION; LOCAL VALIDATION NOT RUN)

Corrected `WorkspaceOperationStore._exclusive_lock`: the context manager now acquires the existing per-instance reentrant thread lock before opening and taking the persistent OS lock, instead of recursively invoking itself. Added regression source asserting that a transaction creates a regular, non-symlink lock file. No tests, lint, compile, static checks or runtime validation were executed; no PASS is claimed. Workspace mutation and process/test execution remain disabled. Worker-lease-aware recovery and ActionExecutor/ProcessManager dispatch remain pending.

Source commit: `588aea42ea11261abaf0dedf62c5fd450d54439c`. Regression commit: `a4382319e0e5902bda4919e162fd480a3bf3ff76`.

## 2026-12-02 — ADR-080 CU-F closed Workspace proposal parameter contract (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The nested `actions[].parameters` schema is bounded and closed. The trusted Store enforces exact per-Action required/allowed fields for create, write, delete, move and directory creation, including bounded string content and lowercase SHA-256 validation. Regression source covers supported shapes and malformed/missing/extra parameters. Workspace mutation execution remains disabled. Local validation is pending developer-run tests; no PASS is claimed.

Implementation: `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_operation_store.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`.

## 2026-12-02 — Batch 3 inherited worker executable scaffold (SOURCE + REGRESSION SOURCE; EXECUTION DISABLED)

A dedicated `OfflineRuntimeWorker` command-line target is now a dependency of `OfflineRuntimeService` and is embedded in the XPC service Executables directory with code-sign-on-copy. Its entitlements declare App Sandbox plus `com.apple.security.inherit` only. A shared bounded protocol helper accepts exactly `--protocol-version`, returns protocol-v1 identity with `execution_enabled:false`, and rejects all other arguments; RunnerTests regression source covers these cases. XCTest/local build/signing/effective-entitlement/XPC validation was not run. The service does not launch or verify the worker, so `worker_ready=false` and `execution_enabled=false` remain invariant. Diffusers installation remains BLOCKED.

Native contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Project status: `docs/00_PROJECT_CONTEXT.md`.
Implementation plan: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-02 — Batch 3 native XPC service foundation (SOURCE COMMITTED; EXECUTION DISABLED)

A dedicated no-network App Sandbox XPC service target is embedded in the macOS Runner bundle. Runner and service enforce reciprocal code-signing requirements bound to exact bundle identifiers and the build Team ID. Runner Debug/Profile/Release and the service now carry the dedicated `group.dev.miladshz.myagent.offline-runtime` App Group entitlement; the service reports whether its container root is a real non-symlink directory. The only method remains a read-only capability handshake; worker and execution remain disabled. App Group provisioning, stage ownership/transfer, inherited worker, bounded execution protocol, Backend bridge and macOS integration validation remain pending. Diffusers installation remains BLOCKED.

Native contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Project status: `docs/00_PROJECT_CONTEXT.md`.
Implementation plan: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

---

## 2026-12-02 — ADR-130 CPython install-only runtime candidate validated locally (PACKAGING PENDING)

Developer-supplied macOS evidence reports matching publisher/local SHA-256 for immutable PBS release 20261124 CPython 3.14.10 ARM64 install-only asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz` (asset ID 788331023; 27,090,882 bytes; SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`). Archive-link scan, arm64/macOS 11.0 Mach-O review, core imports, venv/pip and relocation were reported successful. This supersedes the full archive as acquisition choice. Because install-only omits PYTHON.json, record pinned release/asset provenance and preserve applicable license notices. Compliance/dependency review, local packaging/build validation, signing and XPC integration remain pending. The pinned install-only runtime acquisition/staging source is committed in `backend/scripts/package_macos_backend.sh`; it has not been validated in a local Xcode build. Diffusers installation remains BLOCKED. This is user-supplied local evidence, not assistant-run validation.

Architecture: ADR-130 in `docs/03_ARCHITECTURE_DECISIONS.md`.
Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Conversation-owned execution metadata routing (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Requests carrying a `conversation_id` now use a request-local transient execution context and do not read/write ProjectContext. The normal Provider execution and validated Action lifecycle remains unchanged. Requests without a Conversation ID retain ProjectContext persistence.

Implementation: `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`.
Regression: `backend/tests/test_request_worker_context_scope.py`, `backend/tests/test_execution_engine_context.py`.
Source commits: ExecutionEngine `bd9520edc55f92ba93860575042517cbad82092a`, naming follow-up `46fa7d25bb812caad842d161bf8ced5b7659ef9a`; RequestWorker `29bf0f3a1042ceedb8c79444fd8daaac52fdc768`.
Test commits: RequestWorker `902419ae0655c399e0a8ad8a7c65fa4c95e3d104`; Engine context regression `63b5298be428c1d2bc1bc187d5fb08384c0868f5`, import cleanup `1466da49a0d7286d931acb9e934717497111d9e4`, execution-path assertion `691ca990a0ed4431e69c9e0a4a2fcad58e526bcf`.
Ruff follow-ups: RequestWorker cleanup `a866af9f5193a12bdf3d6c3f9fc6db317b6bcd72`; test ClassVar fix `f7b1005034dbb5c90005ab37e3492a6d9a2d3876`.
Local validation pending; no PASS claimed.

---

## 2026-12-02 — ADR-080 CU-E code implementation complete

The single, fixed CU-E implementation scope is complete on main. All eight normative CU-E feedback-routing/continuation items and the applicable fixed-scope lifecycle/recovery amendments have committed source implementations. The completion review found no remaining code item within the locked CU-E scope.

Tests and validation were NOT RUN. No PASS or correctness claim is made. CU-E is not reopened or split into another batch; any new requirement needs a separate explicit project-owner decision. This status is limited to CU-E code implementation and is not full ADR-080 end-to-end acceptance.

---

## 2026-12-02 — ADR-080 CU-E feedback event domain validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The shared live/startup feedback-ledger selector now accepts only terminal Operation outcomes `succeeded`/`failed` and ApprovalDecided decisions `approved`/`rejected`. Invalid older candidates fail closed instead of being hidden by a later valid event.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`; regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
Validation NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-130 bundled CPython prerequisite for XPC worker (IMPLEMENTATION BLOCKED)

Repository inspection found that the packaged Backend is a PyInstaller `--onedir` frozen executable; `sys.executable` is its bootloader, not a Python CLI. The selected runtime candidate is Python Build Standalone immutable release `20261124`, GIL-enabled CPython 3.14.10 ARM64 `install_only` asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27090882` bytes, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. The install-only archive omits `PYTHON.json`; provenance is pinned by immutable release/asset identity and digest. The packaging script contains source logic to acquire, verify and stage the exact runtime while validating archive members and preserving notices. Local packaging/Xcode/signing validation, license/SBOM and dependency review, App Group, inherited XPC worker and Backend bridge remain pending. Seatbelt stays fail-closed and Diffusers installation remains BLOCKED.

Architecture: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-130).
Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — ADR-129 macOS offline installer isolation redesign (DESIGN ACCEPTED; IMPLEMENTATION PENDING)

The developer's macOS 27.2.1 probes confirm narrow Seatbelt read rules abort; root-wide read policies work diagnostically but are not production-safe. The current runner remains fail-closed. The next implementation direction is a dedicated no-network App Sandbox XPC service, a dedicated offline-staging App Group and a separately signed inherited worker. Native helper, signing, Backend integration and local macOS validation remain pending. Diffusers offline installation remains BLOCKED; no install, Registry activation or MPS inference is claimed.

Architecture: `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-129).
Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
Roadmap: `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-02 — Project/Conversation context deletion lifecycle fix (SOURCE + REGRESSION; VALIDATION PENDING)

Project deletion now invalidates the ExecutionEngine's cached ProjectContext under the context-resolution lock before deleting the durable Project record. Stale in-flight references cannot recreate the deleted context. Conversation deletion continues to remove only the exact Conversation transcript/context record. Workspace files are preserved. Regression sources cover stale ProjectContext writes and post-deletion Conversation context access.

Implementation: `backend/agent/context/project_context.py`, `backend/agent/execution/execution_engine.py`, `backend/api/project.py`.
Regression: `backend/tests/test_execution_engine_context.py`, `backend/tests/test_conversation_store.py`.
Source commits: ProjectContext `b993916239332fbf27018abfcd728cdcbc365fb5`; ExecutionEngine `f6507791373516cd8639142e9f30aae29391c026`; Project API `a0f32a4f1ddeeaa7010baa7864d599d56ea3f2e5`.
Regression commits: execution-context tests `6745ca56bb360ab3eb8ba80ef6ba0f019e50d9dd`; conversation-store tests `3b118f34a6522d49ba463c576e8b550b2577a63c`.
Local validation pending. Existing legacy `default` Project history has not been purged; no user data was reset. The generic-chat-to-project-history classification issue remains separately unverified and is not claimed fixed by this deletion-lifecycle change.

---

## 2026-12-02 — ADR-080 CU-E isolated Session startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

SessionStore startup recovery now isolates ordinary per-Session load, validation and transition failures, increments `rejected`, logs only Session ID and exception type, and continues independent candidates. BaseExceptions propagate; no unknown Operation is replayed or force-terminalized.

Implementation: `backend/agent/computer_use/session_store.py`.
Regression: `backend/tests/test_computer_use_session_store.py`.
Source: `2596c6d0f18427cf462d42f1bf0135d664791ffb`; regression: `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`; import-order follow-up: `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.
Validation NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — CPC-001 ChatGPT outbound prompt mismatch code-unit diagnostics (SOURCE + REGRESSION; VALIDATION PENDING)

The ChatGPT WebView bridge now records a bounded numeric UTF-16 code-unit window (maximum 12 values) for the expected and captured prompt beginning at the first differing index. Prompt text and request-body content are not logged. The outbound acceptance gate still requires exact full-string equality; no relaxation or provider success is claimed.

Implementation: `desktop/lib/services/webview_bridge_service.dart` — `eed05fc7a9927c7b1122dd6b2b82d751364b5fa1`.
Regression: `desktop/test/services/webview_bridge_service_test.dart` — `c7ea13fcdb87ac3ab73e2b2ea640e9ec58aae8a9`.
Local validation pending. CPC-001 Batch 5 remains ACTIVE.

---

## 2026-12-02 — ADR-080 CU-E Request/Session admission cancellation race fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Task-level Session persistence is now serialized against Request cancellation/terminalization under the Request admission lock. Only an exact Request in its initial `created` state can create the Session. Terminalization-first rejects Session creation; Session-first ensures the later terminal callback can reconcile the durable Session.

Implementation: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
Regression: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commits: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`.
Regression commit: `483d4cf54df371f806ed8fe0e333e91458a308b7`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-E Task-level Session admission Request proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner Session admission now rejects custom Request mappings and non-built-in embedded Request identities before comparison. Immutable Conversation/Provider/Model bindings, Provider fingerprint, timezone-aware timestamps and supplied Task postcondition manifests are type-fenced before Session-store creation.

Implementation: `backend/agent/task_runner.py`.
Regression source: `backend/tests/test_task_runner_computer_use_session_admission.py`.
Source commit: `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression commit: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — Diffusers Seatbelt symlink regression test correction (SOURCE + TEST; INTEGRATION BLOCKED)

Latest developer-local validation after pulling `8bc785873`: 2 failed, 11 passed, 1 warning. The macOS venv bootstrap still reports EPERM for `/opt/homebrew/opt/python@3.14/bin/python3.14`. A separate unit test incorrectly omitted the macOS `/var` symlink from expected path components; corrected to include it when present. This correction only fixes the test expectation and does not resolve the Seatbelt denial. Ruff passed; compileall and git diff check emitted no diagnostics. Revalidation pending. Diffusers Batch 3 remains PARTIAL/BLOCKED; no install, Registry activation or MPS inference is claimed.

Test correction: `backend/tests/test_diffusers_offline_sandbox.py`.
Commit: `df24e649a717a08f0e84ecaeb1b1722b9d039502`.

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences (SOURCE + REGRESSION; VALIDATION NOT RUN)

Terminal cleanup retry now rejects Request mapping subclasses and non-built-in lifecycle status values before field-driven comparisons or terminal membership checks. Startup terminal reconciliation requires exact built-in live Request dictionaries and exact built-in snapshot/live status strings before comparison. Malformed candidates cannot trigger custom mapping accessors/equality or terminal callbacks; pending candidates remain pending and independent valid Requests continue.

Implementation: `backend/agent/core/request_state.py`.
Regression source: `backend/tests/test_request_state_response_contract.py`.
Source commit: `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`. Regression commit: `ba95b107662247b52916aa81c36e52ca0c64f88d`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-02 — Diffusers Seatbelt Homebrew symlink metadata follow-up (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The macOS offline sandbox now identifies exact symlink vnode components along verified host Python executable paths and grants metadata-only access to those exact components. This addresses the observed BINDIR traversal through Homebrew's `opt/python@3.14` and `bin/python3.14` symlinks without granting a Homebrew subtree. Regression coverage was added. The preceding local run on the prior revision failed 1/12 integration tests (11 passed); Ruff passed and compileall/diff-check emitted no diagnostics. This follow-up has not yet been locally validated. Diffusers Batch 3 remains PARTIAL/BLOCKED; no install, Registry activation or MPS inference is claimed.

Implementation: `backend/agent/inference/diffusers_offline_sandbox.py`.
Regression: `backend/tests/test_diffusers_offline_sandbox.py`.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

The live Task Request Operation-scope handoff now requires more than a matching Operation ID and a dictionary-shaped feedback field. Every terminal Operation release path passes the authoritative terminal Operation snapshot into the guard. For a live `awaiting_computer_use` Request, release authorization requires the complete Session event ledger to prove the same Operation ID and succeeded/failed outcome, and the persisted feedback must validate against the Session and exactly equal the canonical digest-bound projection rebuilt from the authoritative terminal Operation. Missing Operation proof, empty/forged feedback, mismatched outcome, malformed ledger or unreadable evidence fails closed and preserves the Request Operation scope for the atomic TaskRunner feedback claim.

Implementation: `backend/agent/computer_use/operation_terminal_verification.py`.
Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`.
Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression commit: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence

Session reconciliation now validates the canonical digest-bound terminal feedback proof and complete verified Action outcome ledger before replay return, Session lifecycle transition or Operation-fence release. Empty/forged terminal attestations fail closed without Session mutation. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0. Regression: bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding

Session reconciliation replay now requires the durable OperationVerified/Reconciled event to match both the exact Operation ID and the authoritative terminal Operation status. Malformed or mismatched outcome proof fails closed. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6.
Regression: 23d87dd429ab55129930ed8a7334b77b5e02a27c.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof and feedback handoff release fences

Terminal Operation verification now validates exact request/Operation/Request/Session identities and type-fences Action Ledger, evidence metadata and the post-claim verifier envelope. The live feedback handoff no longer releases Request Operation scope without exact matching durable Session event-ledger proof. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0.
Regression commit: 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — ADR-080 CU-E Request snapshot and claim reread proof fences

Startup Request snapshot filtering now rejects mapping subclasses and validates lifecycle status type before comparison. Feedback claim rereads after a rejected atomic transition now validate exact Request and claim identity fields before duplicate-dispatch classification. Malformed proof cannot trigger custom equality, Worker submission or claim cleanup. Regression source is committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4.
Regression commits: 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 focused validation recorded; installation remains BLOCKED

Focused developer-local regression suite: **181 passed, 2 warnings, 19 subtests passed**. Targeted Ruff passed; compileall and `git diff --check` completed without diagnostics. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`. This is a focused source/test PASS only. Batch 3 remains PARTIAL/BLOCKED by target-host Seatbelt SIGABRT (-6) and outstanding human wheel security/publisher review; no real install, Registry activation or MPS inference is claimed.

Source/test commits: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`, `bb67c5b88a6bef6a672e354abcb137d1b6714530`. Documentation commits: Validation Log `cd116c879ba2352a661d8d5c47e38fae7db75257`, Changelog `6789f65b7095d3ad55bf1524b61a3b70ee474b69`, Roadmap `349f376e26e3bc597cf648b05c2b9e74c3c43a2e`, Project Context `1b1b7ec00a0d8a54a09df0a92fbc106477fabae1`.

---


## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof fence

Central feedback resume and startup recovery now require exact built-in ledger lists, event dictionaries, event-type strings and payload dictionaries. Candidate Operation IDs/status/decision/digest values are type-checked before comparison; feedback projections and outcomes are type-fenced before consent-branch selection. Malformed proof fails closed and startup recovery continues independent candidates. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Implementation: `backend/agent/task_runner.py`; regression: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

---
## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence

Startup Request recovery now rejects custom mappings and validates exact built-in Request-store key, embedded Request ID, lifecycle status and feedback-claim metadata before comparison/classification. Malformed claims cannot receive the specialized feedback interruption reason; valid claims are preserved and never replayed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression: `2cce58020086d7ad67fdb40ac7f46ff50f607b60`.

---

## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence

The atomic scope-release/feedback-claim and final Worker admission boundaries now reject custom Request mappings, type-check lifecycle/claim strings before equality, and require execution admission absent/`None` or explicitly false. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `154c26b3ddd56420c9525673c7e7d835bfae9447`, compatibility follow-up: `791fdbd2da8da992079fec2f839bfbda43855498`; regression: `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`.

---

## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence

The retained compatibility feedback-claim preparation helper now requires exact built-in Request ID, Operation ID and feedback digest strings and validates stored Request/status/Operation/claim identity fields before equality. Invalid values fail closed without mutation or persistence. Production feedback admission continues through the atomic scope-release/claim transition. Regression source is committed; validation was NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression: `1b09016f6eed4abeb97445d98ed611fd9a235139`.

---

## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence

The final known pre-registration Worker-refusal cleanup boundary now requires exact built-in Request ID, Operation ID and feedback digest strings, and validates stored Request/claim field types before equality. Invalid values fail closed without mutation or persistence. Regression source is committed; validation was NOT RUN by explicit user instruction. CU-E remains PARTIAL.

Source: `5ec77784da0786d142c0315a00d29193f07c3845`; regression: `3cc72a7bde561e1535a906f1f9e823a070f63e12`.

---

## 2026-12-01 — Diffusers Batch 3 offline Consent integration (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING; INSTALLATION BLOCKED)

The existing Managed Offline Runtime Installer is now connected to the candidate-bound Runtime Consent lifecycle through a source-specific offline bundle identity. A selected archive is copied into private app-state storage at a digest-addressed path, then verified against the caller-supplied detached SHA-256 and the strict archive/manifest/lock/wheel contract. Consent binds the exact bundle fingerprint, archive SHA-256, archive size, CPython 3.14 identity, target and deterministic candidate fingerprint; it does not reuse PyPI candidate semantics.

A dedicated local review API accepts the selected archive path and detached digest. Decision-time resolution re-verifies the stored archive and reconstructs the review; the approved-install path repeats verification and installed-version baseline checks immediately before consuming the one-time approval. The existing managed offline installer remains the only installation path, and the API verifies the resulting inactive Registry record against the same bundle provenance fields. Review metadata reports integrity-only trust, false publisher-identity/signature claims, installable=false and approval_ready=false. Approval is rejected until wheel security review is approved and the execution-isolation gate is available.

**Validation:** New Consent/store/API regressions have NOT been run locally. The developer-reported 78-test focused suite from the previous turn predates these changes and is not evidence for this integration. The target-host Seatbelt preflight remains blocked with SIGABRT; no package execution, real installation, Registry publication, Runtime activation or inference is claimed. Desktop bundle-selection UI remains Batch 4 work.

Source anchors: store 72cf2d7567e63ad624bae4aec0ed013238e99f41; Consent workflow b59008118e56ecf6d7e7e613e2a37b4cab834ac1; provider 12cb3f51cc1ee56531bce01ae62440118b5ff9b6; API 8f61a552d90ef5a8361f12b777596442b67f9977. Regression anchors: store 1bdd38941ced058a9e5e1a8e340952030ab59c0d; workflow f3bd29b44893462d0ab34bb5e43b4d7fcd968c8e; provider 861cb18c6e033a1a3f7a0b03f6e19453578e08ae; API f899c12e39b40238d2aa1bb05e9b6a29ddac34ca.

Architecture decision: docs/architecture/ADR-128-diffusers-offline-bundle-consent.md (indexed in docs/03_ARCHITECTURE_DECISIONS.md). See also the Diffusers offline implementation plan, offline bundle contract, Runtime package installation contract, Runtime install Consent API contract and Validation Log.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume API now rejects string-subclass Request/Operation identifiers and type-checks the initial stored Request ID, lifecycle status and optional Operation-scope ID before equality. Malformed identities fail closed before Session/ledger reads or claim/Worker/Provider work. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `e682f228a37ff629c7e212368669f6be5974c487`; regression: `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — CPC-001 Batch 5 evidence consolidation (ACTIVE; NOT CLOSED)

Focused developer-reported validation: Desktop WebView bridge and Chat image-asset tests **57 passed**; Backend Provider output ingress and Chat asset API tests **28 passed, 1 non-blocking AnyIO warning**; targeted Ruff and compileall passed. These are focused local suites only. Full Backend/Desktop regression, selected local-model non-regression, all-five-Provider live smoke, and actual image rendering in the same Chat conversation remain pending. Batch 5 is ACTIVE; CPC-001 is not closed. Canonical status and acceptance gates: `docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md`; evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity and Worker admission fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The atomic feedback-claim transition and Worker dispatch-admission fence now require exact built-in string Request ID, Operation ID and feedback digest values. Stored Request/claim identifiers are type-checked before equality, and pre-queued Worker submission rejects string subclasses before task lookup/registration. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`; regressions: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity comparison hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup terminal reconciliation and in-process cleanup retry now require exact built-in string Request identities before comparing live state with Request-store keys. Invalid pending cleanup keys are skipped; non-string embedded identities fail closed without invoking custom comparison, while independent terminal candidates continue. Regression source added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — CPC-001 Batch 4 Provider-scoped assistant response extraction (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The four non-ChatGPT cloud WebView response paths now use Provider-specific assistant selectors and content boundaries instead of whole-page body text. The extractor selects the last visible assistant root, removes nested duplicate matches and hidden UI/accessibility content, and returns bounded response text. The DOM completion observer uses the same selector profiles and supports appended turns and in-place updates. ChatGPT keeps its correlated network/SSE response path; non-target providers are unchanged. Source: `d4289a605eee98461366c603e85a64b4134acc59` (initial selector-scoped snapshot); deduplication: `af6c69b7696c485509a96fa830f8752bfadd237b` (assistant-root deduplication); non-target compatibility: `7f748421b10536a18bc564e5a272b0fb65515106`; Copilot whole-turn extraction: `0adec4349e06504004f335c1f2de6c17d6515ec3`; primary-selector priority: `4a6a1d7a6ae4f287dba7a45a1e76f83d53ec820f`; tests: `17ab225f6460c314ca7fd2547917d79070e0974f`; Copilot whole-turn regression: `2b1e9b328301c475b8a511dff823a38af1c76bfc`; protocol: `b70b5daf580c98ecf50df4842c074a4c0fc6915c`, `1cc1c418148acd71b0e65b75137252ccac347563`. Local validation is pending; live Provider UI verification remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 all-provider WebView origin isolation (SOURCE + REGRESSION; FOCUSED DESKTOP VALIDATION PASS)

Desktop now validates the active WebView hostname against the selected cloud Provider before composer mutation or prompt injection. All five Providers and short/canonical IDs are mapped; cross-Provider origins, lookalike suffixes and non-target IDs fail closed with `provider_host_mismatch`. Source: `4085cecae5e85e3d3b9f45655c4ffc9330b820d4`; regression: `33bef7113b8de6234632f3c2ef3adc76d343a209`. Protocol: `7ff172e252787088d6c115854db98554e1b61c81`. Developer-reported focused Flutter command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` passed **56 tests** (`00:01 +56: All tests passed!`). Live WebView validation remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 stable DOM completion provenance gate (SOURCE + REGRESSION; LOCAL RETEST PENDING)

Desktop generated-image capture now requires a stable request-correlated DOM completion probe, hidden Stop control, enabled Send control, connected fresh assistant node and positive completion timestamp. Final capture metadata is bound to the probe Request ID and generation and is rejected if any completion fact is stale or incomplete. Source: `126bc9cd90dff72598240031e67e5ae01c8a595e`, `cda291fef6abb073bc651c6c1239d94556512cd8`, `b36903e07e3dd13c2bf880b675fa26f5b67ac871`; regression: `61bda8a6e7bb5011857ce422255d066d2562dc9a`, `7feb7dbe264fccdf351abe86b0311afd5c049394`, `4341ca22455e89f40598949298d905aa231bb909`. Local focused retest is pending; live Provider UI validation remains deferred. Batch 4 remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable durable feedback event entries (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now normalizes ordinary exceptions raised while reading event/payload fields during feedback-event selection. An unreadable event proof returns `feedback_event_ledger_unavailable` and cannot reach feedback validation, claim mutation, terminalization, Worker registration or Provider continuation. Added regression coverage.

Source: `5d68f0986cff58dac32054bb053419c150b7fe82`; regression: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request/Session proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now catches ordinary exceptions raised while validating the immutable Request/Session binding, deadlines and idle Session lifecycle. It returns `feedback_binding_or_lifecycle_unavailable` before event-ledger access or downstream work; established invalid-value and mismatch classifications remain intact. Added regression coverage for an unreadable Session lifecycle field.

Source: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`; regression: `b98b5f9ef54705a2771b41a857f7b993520c323f`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed on unreadable Request feedback-proof fields (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed if the returned Request snapshot raises during identity, lifecycle or Computer Use eligibility field access. It returns `request_state_unavailable` and stops before Session reads, claim mutation, Worker registration or Provider continuation. Added focused regression coverage.

Source: `92c554fe441f3fb39852f76286739256f5f22f3e`; regression: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E isolate startup feedback candidate extraction failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now isolates failures while reading Request ID or Computer Use eligibility from one startup snapshot. A malformed candidate is rejected with metadata-only diagnostics while independent Requests continue through the central feedback proof path. Added regression coverage for candidate field-access failure and independent continuation.

Source: `11ca47a5df6bd88a5e25372cad92592f787e23b0`; regression: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now handles an ordinary exception from the initial Request snapshot enumeration as one aggregate rejected recovery result and exits before Session/Worker/Provider side effects. Added regression coverage for result counters, redacted diagnostics and no downstream calls.

Source: `11a60204ee48542f00a6707710e41e9578b0d920`; regression: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Isolated per-candidate live Request snapshot failures in both generic interrupted recovery and durable Computer Use completion recovery. Unreadable Requests remain unchanged and independent candidates continue. Added two focused regression cases.

Source: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`; regression: `01d827292599ef16cbc377544418055fe9b094eb`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.reconcile_terminal_requests` to revalidate exact live Request identity and isolate each live snapshot copy. An unreadable terminal candidate remains in the in-process cleanup retry set while independent candidates continue; callbacks remain outside the admission lock. Added a focused regression for copy failure, identity drift and independent continuation.

Source: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`; regression: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight (LOCAL VALIDATION PENDING)

Centralized image-capable Provider host mapping and host validation, added exact Request ID correlation to capture metadata, and added bounded generation/image-count checks. Desktop regression source now covers the four image-capable Providers across short/canonical IDs and mismatched Backend correlation. This is source-level preflight only; live provider DOM selectors, all-five-provider smoke paths and actual same-conversation image rendering remain pending. Local validation is not run; live testing remains deferred until all CPC batches are implemented.

---

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Implemented image-only output enforcement for the four cloud WebView profiles whose fixed capability metadata declares image generation: ChatGPT, Gemini, Copilot and Perplexity. Claude is excluded. Explicit image-only requests receive a dedicated Provider prompt instruction; verified outputs return opaque image markers only plus typed image artifact metadata. Missing/unverified media fails closed with an empty result. Explicit text-companion requests retain text-plus-image behavior. Execution and response-only paths share the enforcement helper. Existing authenticated asset ingress and Desktop marker rendering are reused. No local-model inference, routing, runtime, adapter or output path was changed.

Regression tests cover provider capability scope, explicit text companion intent, prompt enforcement, typed media-only response and fail-closed missing media. Developer-local pytest, Ruff, compileall and diff-check are pending; no PASS is claimed. Live WebView smoke/E2E remains deferred until all CPC batches are implemented. See CPC-001, Provider Contract and Validation Log.

## 2026-12-01 — ADR-080 CU-E terminal cleanup retry isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.retry_terminal_cleanup` so one malformed, identity-mismatched or uncopyable terminal Request cannot abort cleanup retries for independent Requests. Candidate validation and isolated snapshots remain under the Request admission lock; callbacks remain outside it. Unreadable candidates stay pending. No Provider/Tool/Action replay is introduced.

Source: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`; regression: `eb035fda66871af04815205bc29b7cd4820e9a62`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E preserve Request after uncertain Session completion recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the durable Session completion callback raises an ordinary exception, its commit outcome is treated as indeterminate rather than as a confirmed refusal. RequestStateManager now leaves that Request unchanged and continues recovering independent candidates. This prevents a possibly completed Session from being paired with an interrupted Request failure. Diagnostics remain limited to Request ID and exception type.

Source: `backend/agent/core/request_state.py` — commit `3aeaa26036e3cb6b3d71226e0b4b24148b2751be`.
Regression: `backend/tests/test_request_state_persistence.py` — commit `b045ae6b343133fd9a76d4860a114b170cb17d0c`.
Validation: NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — CPC-001 Batch 2 Strict Artifact Output Contract (FOCUSED LOCAL VALIDATION PASS)

Implemented deterministic CSV/XML artifact resolution and validation for the five bundled cloud WebView Providers only. CSV parsing is strict and requires rectangular rows; XML must be well formed and cannot contain DOCTYPE/ENTITY declarations. Matching outer format fences are normalized; malformed content, mismatched fences and surrounding prose fail closed. Provider identity is threaded through execution and response-only prompt/validation paths. Cloud strict artifacts suppress parser-derived Action proposals. The existing JSON/Python contract remains, and non-cloud providers retain their previous text/JSON/Python behavior. No local-model inference, routing, runtime, adapter or output path was changed.

Regression coverage includes cloud-only format resolution, local-provider text fallback, CSV/XML acceptance/rejection and ProviderBridge response behavior. Developer-reported macOS focused validation: **23 pytest tests passed** with one AnyIO/PytestRemovedIn10Warning; targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. `git diff --check` was not reported. Batch 2 focused automated validation is PASS. Live WebView smoke/E2E is deferred until all CPC batches are implemented. See docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md, docs/protocols/PROVIDER_CONTRACT.md and docs/history/VALIDATION_LOG.md.

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused local validation PASS

Developer-reported local macOS validation: focused pytest **31 passed, 1 AnyIO/PytestRemovedIn10Warning, 4 subtests passed**; targeted Ruff initially identified four import/unused-import issues, `ruff check --fix` corrected all four, and the follow-up Ruff check reported **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics. The four Ruff cleanups are synchronized in source. Batch 2 focused source validation is PASS. The actual target-host bundle build is still pending, so no real release archive, installability, provenance approval, publisher identity, signature, security approval, Runtime activation or MPS/inference success is claimed. See the release-bundle protocol, implementation roadmap and Validation Log.

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 source + tests committed

Added a dedicated archive builder that reuses the existing macOS CPython 3.14 resolver, PyPI report, hash-pinned lock and downloaded wheelhouse. It creates the v1 self-contained release ZIP with exact manifest/lock/wheels members, a detached archive SHA-256 sidecar, and a release-bundle audit section. The completed archive is reopened and exact member set, manifest contract/fingerprint, lock bytes and wheel size/digests are verified. The legacy wheelhouse archive/audit output remains available for current provenance and structural-review tooling. The builder no longer installs/imports downloaded package code; the previous optional offline install smoke flag was removed because it did not establish the required macOS isolation boundary. Source and tests are committed; developer-local validation and a real target-host build are pending.

Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`. Build success does not imply installability, publisher identity, signature, security approval or Runtime activation. See `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md`, `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-12-01 — CPC-001 Batch 1: Desktop Cloud Provider Legacy Isolation (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The Desktop WebView bridge now enforces a Provider-scoped allowlist for the five bundled cloud integrations: `execution` and explicit `planning` remain supported; `semantic_admission`, `chat`, and `question` are rejected before controller lookup. The obsolete ChatGPT fresh-conversation reset state/sequence has been removed. Non-target WebView interaction modes and historical task-result rendering compatibility remain intact. No local-model source, routing, runtime, or adapter files were changed. Developer-reported focused Flutter tests passed (143); a subsequent `flutter analyze` completed with 140 info diagnostics and no reported errors or warnings. Dart formatting and live macOS WebView validation remain pending. Contract: [CPC-001](docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 focused validation PASS

Developer-reported local validation for the v1 manifest contract: focused pytest **13 passed, 1 AnyIO/Pytest deprecation warning, 4 subtests passed**; targeted Ruff reported all checks passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. Batch 1 contract and focused local validation are PASS. This evidence does not cover bundle build/verification, wheel installation, sandbox, managed Runtime activation, MPS/inference, publisher identity or security approval. Those states remain unverified/false; the macOS sandbox blocker remains unchanged. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request snapshots during startup recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.snapshot_requests now copies each candidate independently under the admission lock. A non-dictionary or uncopyable Request is skipped with metadata-only diagnostics without aborting enumeration of other Requests or mutating the skipped state. Valid snapshots still require central Request/Session/event-ledger/digest/lifecycle proof before Worker admission. One regression case was added. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity).
Regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed when the Request proof read after a Session-guard Worker rejection fails, confirms terminalization only for the exact Request ID, and checks the exact Operation ID + feedback digest cleanup result after a known pre-registration refusal. False/exceptional cleanup results have distinct stable statuses; no feedback replay is authorized. Three regression cases were added. Validation was NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`.
Regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Three regression cases cover pre-replace save failure, post-replace confirmation, and uncertain completion persistence without failure downgrade. Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use feedback dispatch and execution regression follow-up (RETEST PENDING)

The developer-reported cross-domain regression run found 15 failures, 169 passes, 25 passing subtests and one AnyIO/Pytest deprecation warning. The failures exposed one production status-classification mismatch in TaskRunner's durable feedback-claim retry path; the remaining failures were stale/incomplete test doubles or assertions that did not reflect the current contracts (AsyncMock spying, compact JSON, terminal-on-guard-rejection semantics, explicit provider-execution routing and immutable Request/Session identity fields). The production mismatch and affected regression fixtures were corrected on `main`. Ruff findings in the affected RequestWorker and TaskRunner tests were also corrected. The original run remains recorded as FAIL; the corrected batch has not yet been rerun and no PASS is claimed.

Implementation/test commits: `a82fb05b20c7535fda999b864503f3e1a84810df`, `28543577d8709765091da937143b5b6aa7e8ded8`, `62f7d55e961bea8652fd067c309c0fe7695e89ef`, `4bf17a711831f0a6da990f2cc70c843c828bc7f4`, `502bab5e9faed8459be2e65aced06198703ef432`, `0269957a74c7a202652eb61eb9b097324288e0cb`, `d5a3d1c117ce3f51e325d730ec52c8999a254288`, `136f185b2431062c82bdaf221581a4c67c06d91c`.

See `docs/history/VALIDATION_LOG.md` for the developer-reported command/result and pending retest. The related RequestState response-contract test's Ruff findings were subsequently corrected in commit `a1c67c51b4d539fe7cd673893120d64199281a63`. Unrelated Ruff findings in other test modules remain outside this bounded batch.

---

## 2026-12-01 — Diffusers validator test import-order follow-up (SOURCE + TEST COMMITTED; RETEST PENDING)

Developer-local run on the SIGABRT-isolation revision: 11 focused tests passed; Ruff reported one I001 ordering issue in the test module; compileall and diff-check emitted no diagnostics. Reordered the imported private helper within the existing import block only. Test commit: `389df75c8186246b9bce3546d62a6fce10df8842`. Ruff and complete focused checks, followed by the real wheelhouse retry, remain pending. No offline-install PASS is claimed.

---

## 2026-12-01 — Diffusers validator test import-order follow-up (SOURCE + TEST COMMITTED; RETEST PENDING)

Developer-local run on the SIGABRT-isolation revision: 11 focused tests passed; Ruff reported one I001 ordering issue in the test module; compileall and diff-check emitted no diagnostics. Reordered the imported private helper within the existing import block only. Test commit: `389df75c8186246b9bce3546d62a6fce10df8842`. Ruff and complete focused checks, followed by the real wheelhouse retry, remain pending. No offline-install PASS is claimed.

---

## 2026-12-01 — Diffusers sandbox SIGABRT isolation (SOURCE + REGRESSION COMMITTED; LOCAL RETEST PENDING)

The macOS disposable offline-install attempt returned subprocess status -6 with no output. The validator now performs a sandboxed interpreter/pip startup preflight and installs each wheel in its own pip subprocess, labeling every stage with the exact wheel filename. Subprocess diagnostics identify the stage, executable, exit status and signal (for example SIGABRT), with bounded output. Python faulthandler/unbuffered diagnostics are enabled. This isolates sandbox startup failure from a wheel-specific install failure. New unit tests cover SIGABRT identification and bounded diagnostics. Local pytest, Ruff, compileall, diff-check and real wheelhouse retry remain pending; no installation/MPS/CogVideoX/video-export PASS or Runtime activation is claimed. Source: `f6eb9407808e1dd3b4137baa8da02e1a861e2f82`; tests: `c4d2116dbd139f2d52d0f5cecb196f5ed7ffc6a2`.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator Ruff boundary correction (RETEST PENDING)

Developer-local focused tests passed (9 passed, one AnyIO/Pytest deprecation warning), but Ruff flagged BLE001 on the CLI's broad exception boundary. The broad catch is intentional at this command-line boundary so unexpected validator failures can be converted into bounded, redacted diagnostics rather than leaking a traceback or local paths. Added an explicit BLE001 suppression with rationale on that single boundary. Ruff, compileall, diff-check and the actual wheelhouse retry remain pending.

---

## 2026-12-01 — Diffusers offline validator diagnostic follow-up (SOURCE + REGRESSION COMMITTED; RETEST PENDING)

The developer's second real wheelhouse attempt still emitted only the generic offline_install_command_failed token. The validator now reports a nonzero sandbox subprocess exit status even when its output log is empty, and the CLI preserves bounded diagnostics for both validator errors and unexpected ordinary exceptions while redacting local paths and URLs. Added regression coverage for unexpected-exception sanitization. Focused tests, Ruff, compileall, diff-check and the actual wheelhouse retry remain pending; no installation PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Backend test collection correction (RETEST PENDING)

The developer's full Backend pytest attempt stopped at collection due to two over-indented fixture assignments in `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Both were corrected on `main`; this is test-only and does not change runtime behavior. Full Backend retest remains pending. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Source commit: `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers offline validator remediation (REVALIDATION PENDING)

The initial macOS run exposed two test failures, three Ruff findings and a generic install subprocess failure with no captured diagnostic. Main now fixes duplicate project detection, the canonical macOS sandbox path test, CLI import ordering and test context style, and captures a bounded sanitized subprocess output tail for diagnosis. Corrected local pytest/Ruff/compileall/diff-check and actual wheelhouse validation remain pending. See docs/history/VALIDATION_LOG.md and docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md.

## 2026-12-01 — Diffusers disposable offline-install validation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

A separate CLI now validates the exact Diffusers macOS ARM64 CPython 3.14 wheelhouse by installing it into a disposable venv with pip index access disabled and macOS sandbox-exec network denial. It checks pip consistency, exact versions, imports, CogVideoXPipeline, MPS availability and synthetic MP4 export; then deletes the temporary venv without touching the managed Runtime Registry or activating Runtime. The CLI requires explicit acknowledgement before executing unreviewed wheel code. This is not a security approval. Local validation and the actual wheelhouse install smoke are pending. See docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md, docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — Provider strict-format execution regression follow-up

The ProviderBridge failure reported by the developer was traced to the test MockProvider returning its generic file-operation fixture for a request explicitly requiring Python source. Strict validation correctly rejected that fixture response. The fixture now returns valid Python for the Python-source prompt, and a negative execution-path regression covers malformed Python rejection. Ruff-reported import formatting is synchronized. Follow-up local retest is pending; see `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Commits: `c0aaf981b5bcb7c486f1ce8534ffce8d25ad6e40`, `ae88fab166cd96d509b16d2f5d8677311e7f8307`, `1e88b65a78088b985eff41af39cadd7baf93db63`.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup (SOURCE + REGRESSION; VALIDATION NOT RUN)

A refused pre-queued Worker submission may release only the exact durable feedback claim whose Operation ID and feedback digest were submitted. A stale refusal carrying the same Operation ID but a different digest can no longer clear a newer claim. RequestStateManager validates the supplied SHA-256 digest and compares it under the admission lock; TaskRunner passes the digest from the validated feedback projection. Regression source verifies that a mismatched digest preserves the queued claim and the exact digest clears it after a known refusal.

Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`. Regression: `backend/tests/test_request_state_persistence.py`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E sanitize pre-registration Worker failure details (SOURCE + REGRESSION; VALIDATION NOT RUN)

When local RequestWorker task creation fails before feedback continuation registration, the CU-E path now persists a stable generic failure reason instead of interpolating exception text into the durable Request response. It logs only Request ID and exception type. Ordinary non-CU Request submission failure behavior is unchanged; uncertain outcomes after task registration continue to preserve the durable at-most-once claim.

Source: 1c6a8e5655726a5b57441767bb5d4212c67b8f77; regression: 4b74ef459a9811b920e212da5570f4c131bd9581. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E running feedback-claim restart classification (SOURCE + REGRESSION; VALIDATION NOT RUN)

A feedback claim remains durable while its accepted RequestWorker continuation moves the parent Request from queued to running. Restart recovery now gives both queued and running Requests the explicit computer_use_feedback_dispatch_interrupted failure reason when the exact feedback claim metadata is structurally valid. The Operation ID and digest remain preserved; no feedback replay is attempted. Malformed claims retain generic restart classification.

Source: 23444bd01a21b7de76373562c7c50cefbc9a2eb8; regression: 6a872bdf89ec7ba4b97293014e2dc580698797b8. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers 49-wheel structural security review (LOCAL PASS; HUMAN REVIEW OPEN)

The actual macOS ARM64 CPython 3.14 wheelhouse passed the non-executing structural review for all 49 wheels. Review queue: P0=5, P1=11, P2=33; all 49 remain pending human review. Focused tests (7), Ruff, compileall, diff-check and the real archive scan passed locally. This is not source-code review or malware analysis; no wheel was installed/imported/executed, and security approval, installability and Runtime activation remain false. Details and exact evidence: docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md, docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — Provider strict output-format enforcement (SOURCE COMMITTED; VALIDATION NOT RUN)

The shared cloud WebView Provider prompt now carries a locally resolved strict contract for explicit JSON-only and Python-source requests. ProviderBridge validates the final response and fails closed on malformed JSON, invalid Python syntax or surrounding prose. Ambiguous requests retain the text contract; image artifacts remain on ADR-127's typed media path. Other output formats remain prompt-enforced only.

Read next:
- `docs/00_PROJECT_CONTEXT.md` — current implementation and validation state
- `docs/protocols/PROVIDER_CONTRACT.md` — strict output-format rules and limitations
- `docs/03_ARCHITECTURE_DECISIONS.md` — ADR-126 amendment
- `docs/history/VALIDATION_LOG.md` — explicit NOT RUN evidence

Tests and static validation were NOT RUN by explicit user instruction; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E startup recovery owner-binding fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup feedback recovery now checks the immutable Request/Session binding before reading the recovered Session event ledger. A mismatched or unreadable binding rejects only that Request with metadata-only diagnostics and skips both ledger inspection and central resume; subsequent Requests remain eligible for scanning. The central resume method still independently validates ownership, feedback digest and lifecycle.

Commits: source `910706617bc034dfda80f7dd18721656af7e24f9`; regression `8afb4709b322a8f3d750b06e1ad91d7307ae4e43`. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard adapter-failure hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner's Request-locked feedback terminalization guard now catches every ordinary exception raised while re-reading and validating the exact Session snapshot. It emits only Request ID and exception type and returns a false guard result; Request terminalization and Operation-scope release do not occur when the durable Session cannot be revalidated. Regression source covers an unexpected adapter RuntimeError and confirms exception-detail suppression and no Worker submission.

Commits: source `5d44d97c8666d9a607d3fd87616fca349d642c49`; regression `74ee41887b7ed11108509b3ff47bd1e03afd819d`. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E initial Session snapshot lookup fail-closed (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now catches every ordinary exception from the initial SessionStore.find_by_request read, emits only Request ID and exception type, and returns feedback_session_unavailable. It performs no event-ledger read, scope release, Request terminalization, feedback claim or Worker/Provider dispatch after lookup failure. Regression source verifies metadata-only diagnostics and no downstream side effects.

Commits: source fe07f309dd440fcd217d890d66891439f436e08a; regression 6dc07681876aeab771a83f9620a43f51e38eb9c1. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E approval-rejection retry ledger hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

The already-rejected Operation retry path now verifies the exact Request/Session immutable binding and validates the complete durable Session event ledger before accepting an ApprovalDecided(rejected) event as CU-E retry evidence. Malformed ledger containers/entries fail closed; the same validated result is reused without a second read; lookup diagnostics expose only Request ID, Operation ID and exception type. TaskRunner remains the independent digest-bound feedback validator and atomic claim owner.

Commits: source a52163860dea016c42711c5ba4add2e0c1ebbf74; regression 6f82cf931d7a3612929d8ec3493cd16ce644de1c. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E metadata-only feedback API diagnostics (SOURCE; VALIDATION NOT RUN)

The approval-rejection and terminal Operation feedback API wrappers now log only Request ID, Operation ID and exception type; they no longer emit the caught exception text or traceback after TaskRunner's ambiguous submission boundary. Source commit: 03886aa44a11a64d02a4d6d98eec3bfe89d69cff. Tests/static validation NOT RUN by explicit request.
---

## 2026-12-01 — ADR-080 CU-E defer upstream Operation-scope release until feedback claim (SOURCE; VALIDATION NOT RUN)

Removed the ApprovalDecided(rejected) route's separate Request-scope release and taught OperationTerminalVerificationUseCase to retain the Request scope when the exact durable OperationVerified/Reconciled feedback event is present for a live, idle feedback Session. TaskRunner now owns the atomic scope-release + digest-bound feedback-claim save for both terminal Operation feedback and approval rejection. Terminal/non-resumable cleanup remains unchanged.

Source commits: 1cda45413de5bc94aaa3425db45d3eca1d8f13f3, d22bdbea5c802553b14145124d30bc4b4025395b. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic Operation-scope release + feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

The validated CU-E feedback admission transition now clears the matching Request Operation scope and persists the exact digest-bound queued feedback claim in one Request-store save. This replaces two independently persisted mutations that could leave scope released without a durable claim if the second save failed. Regression source covers the single-save success case and confirms a reported save failure leaves the in-memory Request unchanged; the durable file is an atomic old-or-new snapshot, never a partial scope/claim combination. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

Implementation:
- RequestStateManager: `3f2b2a5997cca24a0460dc2142f0333f0e5e3b61`
- TaskRunner: `75c77d736a6fd5c48b5a33f0506e8b2348f89139`
- RequestState regression: `bf87a2636106f8c22fad1cc7a38f7f8a514e5ccb`
- TaskRunner regression: `75e50026885febfa1d3ca47c73db5c0c4f1004c2`
---

## 2026-12-01 — ADR-127 Provider WebView image-output transfer (SOURCE IMPLEMENTED; VALIDATION PENDING)

Implemented the first connected source path for cloud WebView image output on `main` for the four providers whose fixed profiles declare image generation (ChatGPT, Gemini, Copilot and Perplexity; Claude is excluded): fresh assistant-node capture with request/capture-generation correlation; bounded JPEG/PNG/WebP extraction; authenticated Desktop upload to `POST /api/v1/chat-assets/provider-output`; Backend Request/conversation/Provider verification and full raster validation; transient generated asset metadata bound to capture generation; generation-scoped cleanup tombstones prevent late failed uploads from recreating orphan assets; ProviderBridge opaque asset-ID verification; and transcript marker extraction for the existing Chat image renderer. The Desktop bridge response contains only opaque asset IDs, never image Base64. Backend rejects stale/terminal/Computer Use requests, unsupported Providers, malformed media and mismatched asset references.

This remains PARTIAL. Provider-specific DOM selector compatibility, focused Backend tests/Ruff/compileall, Dart format/analyzer/Flutter tests, and live macOS proof that the actual image renders in the same Chat conversation are pending. Do not claim PASS or completion until those gates pass. See ADR-127 and the updated Chat Asset / Desktop WebView contracts.
---

## 2026-12-01 — ADR-080 CU-E unexpected feedback-ledger read failure hardening (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path normalizes all ordinary Session event-ledger read exceptions to feedback_event_ledger_unavailable. It logs only Request ID and exception type and performs no Operation-scope release, Request terminalization, feedback claim preparation or Worker submission. Regression source added; tests/static validation NOT RUN by explicit request. CU-E remains PARTIAL. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — Diffusers per-wheel Trust Decision gate (IMPLEMENTED; VALIDATION PENDING)

Implemented a review-only per-wheel evidence evaluator. PEP 740 reports bind the exact archive, builder audit, each wheel identity and the manually reviewed publisher-allowlist hash. Positive PEP results are accepted only when their expected repository matches that allowlist. The P0 external-attestation report binds the exact external policy. The evaluator rejects legacy unbound reports and never promotes global publisher identity, signing, installability or Runtime activation. Regenerate both evidence reports before running it. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Final feedback Worker Session-guard rejection now terminalizes the parent Request under the same Request admission/cancellation lock that validates the exact queued feedback claim. The durable feedback claim is preserved, stale claims are not terminalized by this path, and TaskRunner no longer performs a racy post-admission `set_response()`. Regression source covers atomic terminalization, claim preservation and stale-claim rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers P0 test fixture correction (SOURCE COMMITTED; VALIDATION PENDING)

Fixed the synthetic P0 policy fixture by adding the mandatory per-package `policy_evidence` URLs and resolved the reported Ruff import-order/context-manager findings. Commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`. Focused pytest, Ruff and compileall have not yet been rerun on this revision. No PASS is claimed; the real wheelhouse P0 audit remains pending. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — Diffusers P0 external-attestation verifier diagnostic fixes (SOURCE + REGRESSION; VALIDATION PENDING)

Corrected the Safetensors GitHub CLI selector conflict and classify only GitHub attestation-by-digest HTTP 404 responses as `external_attestation_not_found`. Regression source covers both cases. Developer's prior P0 run found no attestation for the queried Torch/Accelerate wheel digests and exposed the Safetensors CLI argument conflict. Corrected verifier has not yet been rerun on the actual wheelhouse; tests/Ruff/compileall/diff-check remain pending. No publisher identity, signing or installability PASS is claimed. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 cloud WebView image-output ingestion boundary (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted a narrow exception to ADR-083 for user-requested image outputs from the five built-in cloud WebView Providers. The intended direction is WebView → authenticated Desktop bridge → local Backend ChatAssetManager → same Chat conversation. The policy explicitly forbids local-to-cloud image upload, Backend fetching Provider URLs, remote persistence/sync, Computer Use media, and implicit asset persistence. Request/capture-generation correlation, active Request/conversation verification, bounded JPEG/PNG/WebP bytes, full Backend raster validation and explicit-save-only persistence are mandatory. Existing ChatAssetManager, authenticated API and assistant image asset card are reusable, but current Provider WebView response remains text-only. No extraction, transport, Backend ingress, Chat wiring, tests or E2E are implemented or validated by this architecture commit. See ADR-127 and the updated multimodal, Chat Asset and Desktop WebView contracts.

## 2026-12-01 — Diffusers P0 external GitHub attestation verifier (SOURCE + REGRESSION; LOCAL P0 RUN / VALIDATION NOT RUN)

Added a standalone P0 verifier, regression tests and policy for `torch==2.15.0`, `accelerate==1.16.0`, and `safetensors==0.8.0`. It revalidates exact local wheel bytes and PyPI release metadata, then uses GitHub CLI 2.106.0 for SLSA v1 verification. Safetensors is constrained to canonical repository `safetensors/safetensors`, workflow `python-release.yml`, and tag `v0.8.0`; Torch and Accelerate remain discovery-only pending exact workflow identity review. No wheel is installed/imported/executed; publisher identity, signing and installability flags remain false. Public Safetensors attestations provide a promising upstream signal, but exact local wheel verification has not yet run because the developer wheelhouse ZIP was unavailable. Tests, Ruff, compileall and diff-check are NOT RUN. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E terminal cleanup metadata-only diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager terminal Session cleanup now logs only Request ID, terminal Request status and exception type. Cleanup failures still enter the pending retry set and do not roll back the already-durable Request terminal state. Regression source verifies exception text/traceback suppression and successful retry bookkeeping. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — Desktop Provider/WebView analyzer cleanup (SOURCE COMMITTED; VALIDATION PENDING)

A bounded cleanup addresses seven Flutter analyzer info findings in `desktop/lib/screens/provider_panel.dart` and `desktop/lib/services/webview_bridge_service.dart`: three interpolation findings in Provider UI and four unnecessary-escape findings in embedded WebView JavaScript. JavaScript string/regex behavior is preserved by correcting Dart-source escaping. The developer's pre-change full analyzer output had 144 info findings, zero errors and zero warnings; the remaining 137 info findings are outside this batch. Local formatting, targeted analysis and focused tests have NOT RUN after these commits. See `docs/desktop/DESKTOP_TESTING.md`, `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

Source commits: `996e5ea245918f72c8195415f4d36c45af877faa`, `448e70a69e114e091c23acf00494a3e835f7be01`, `d4b5046a9fb424bf853e6d7e10177f04205d109a`.

---

## 2026-12-01 — ADR-080 CU-E ambiguous Worker submission diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner preserves the durable at-most-once feedback claim and re-raises an ambiguous RequestWorker submission exception, but now logs only Request ID, Operation ID and exception type. Raw exception messages and tracebacks are excluded because submission exceptions may contain sensitive feedback/provider payloads. Regression source asserts metadata-only logging while preserving exception propagation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — Diffusers External Attestation Audit (DESIGN ONLY)

A separate external-attestation audit is designed for the 20 wheelhouse distributions with no PyPI PEP 740 provenance. P0: torch 2.15.0, accelerate 1.16.0, safetensors 0.8.0. The design binds upstream GitHub Artifact Attestations/Sigstore evidence to exact local wheel SHA-256 and a separately reviewed repository/workflow identity; PyPI and external evidence remain separate channels. No implementation, live verification, install, signing, publisher identity promotion or installability claim has been made. Read `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`, `docs/00_PROJECT_CONTEXT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now requires a read-only exact Session guard for pre-queued Computer Use feedback submissions. The guard executes under the Request admission/cancellation lock before Task registration and checks Session revision/lifecycle, Request binding and deadlines. Missing, false or exceptional guards create no Task; TaskRunner preserves the durable claim and fails the Request closed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now runs a read-only exact Session guard under the same Request admission lock used to register the feedback continuation Task. The guard checks Session ID/revision/status, cancellation and active-operation state, Request/Session binding and deadlines. Rejection prevents task creation, preserves the durable claim and fails the parent Request closed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now re-reads the owning Session under the Request admission lock immediately before Operation-scope release and feedback-claim persistence. Session ID/revision/status, cancellation state and active-operation fields must still match the snapshot whose durable feedback was validated. Stale Session state fails closed before claim or Provider submission. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation (SOURCE + REGRESSION; VALIDATION NOT RUN)

The central feedback-resume path now validates the complete durable Session event ledger before selecting a matching feedback event. A valid matching tail event cannot hide malformed earlier history; the whole ledger fails closed before Request/Operation mutation or Provider submission. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-12-01 — ADR-080 CU-E feedback admission outcome after Task registration (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestWorker now distinguishes pre-registration failure from an exception after the local feedback Task is registered. The latter is treated as accepted; the Task-owned coroutine and durable at-most-once feedback claim are preserved, and no false Request terminalization is performed. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup feedback recovery rejects malformed event-ledger containers and event entries before candidate selection. Recovery diagnostics expose only Request ID and exception type; raw exception messages and tracebacks are not logged. Regression source covers malformed event entries and sensitive exception-message suppression. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now fails closed with feedback_event_ledger_unavailable if the durable Session feedback ledger cannot be read or has an invalid top-level shape. No Request Operation-scope release, Request terminalization, feedback claim or Provider Worker task is created without readable durable proof. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, ADR-080, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence (SOURCE + REGRESSION CODE; VALIDATION NOT RUN)

A durable Session in `expired` state can no longer dispatch a Provider feedback continuation merely because its deadline timestamp remains in the future. Exact durable feedback and Request/Session binding are checked before the parent Request is terminalized; no feedback claim or Worker task is created. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now distinguishes durable user approval rejection from execution failure and prohibits repeating, paraphrasing, splitting, or automatically re-proposing the rejected Operation or an equivalent effect. Any later UI mutation still requires a new bounded Operation and separate explicit approval. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: 8425da6e6146f4d5b0f3011b61f6accce6a6b147; regression: d1e4e178934627daef999bed77123d21565115f2.

---

## 2026-12-01 — Cloud WebView Provider output-only flow (SOURCE COMMITTED; VALIDATION NOT RUN)

ADR-126 defines immutable, code-owned Capability Profiles for the five built-in cloud WebView Providers. The profile API marks them code_owned, rejects manual overrides and Desktop renders them read-only. Generic user requests go directly through the local request gate and one shared output-only Provider prompt; non-executable requests use ProviderBridge.respond without chat/question/project labels. Explicit mission:/project: prefixes remain local compatibility commands.

Read next:
- docs/03_ARCHITECTURE_DECISIONS.md — ADR-126
- docs/protocols/PROVIDER_CONTRACT.md — active output-only prompt contract and media limitation
- docs/protocols/PROVIDER_CAPABILITY_TAXONOMY.md — fixed cloud provider specialities and official sources
- docs/protocols/REQUEST_LIFECYCLE.md — current local admission/response lifecycle
- docs/history/VALIDATION_LOG.md — source scope and validation evidence

Important: the generic WebView bridge remains text-oriented; image-only prompt instructions do not yet implement binary image/media capture or display. Backend tests, Ruff, formatting, compileall and live WebView/media E2E are NOT RUN. No PASS is claimed. Main source commit: 6ea29b881b61604fd934675207a38b1807117e7e.

---

## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Terminal cleanup retry now consumes isolated Request snapshots captured under the admission/cancellation lock. Startup reconciliation enumerates a consistent snapshot and revalidates live Request identity/status/Computer Use eligibility before invoking Session cleanup outside the lock. Regression source covers stale candidate rejection and callback mutation isolation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: 75093e4197a372fa24bee7d715ce4bcad2f9e504; regression: b7b4abb3507b9b1485143bfaddc25bd468c9870d.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Interrupted Request recovery now captures a deep-copied candidate snapshot under the admission/cancellation lock, then re-reads and compares the live Request status under that lock before persisting failure. A concurrent transition is not overwritten; terminal cleanup remains outside the critical section. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: eabbb5347d9827da02cc170b9f74d0b6eb1b42ec; regression: 9e3566ef105a174ceb02f72fff0917d39746ac96.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Request restart recovery now gives a well-formed queued CU-E feedback claim the explicit failure reason computer_use_feedback_dispatch_interrupted, preserves the claim metadata and never replays the Provider continuation. Other/malformed interrupted Requests retain generic recovery behavior. Regression source added. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

Source: 0465444f1287a3b18a88dbde4cf9571cdf087bd8; regression: 080a749f9d18c774ebd2b199bfd5ee97092cb587.

---

**Commit evidence — implementation:** RequestStateManager `64b828ba88be31accaa123f7a26e60e0ae977c37`; RequestWorker `51da3414b83be720fbebbcef3cdc4141023d0f7a`. **Regression source:** Request-state concurrency/digest cases `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`; RequestWorker cancellation case `d406beb6aeee94030f9382b2f473133a62e4e441`. Validation NOT RUN; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The pre-queued feedback continuation now validates its exact durable claim and registers its local RequestWorker task under the same Request admission/cancellation lock. Cancellation either wins before task creation or observes the registered task. Regression source covers lock exclusion, digest mismatch and immediate cancellation. Tests/static validation NOT RUN; CU-E remains PARTIAL. See docs/00_PROJECT_CONTEXT.md, docs/03_ARCHITECTURE_DECISIONS.md, docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner startup feedback recovery now enumerates `awaiting_computer_use` Requests through a lock-consistent, deep-copied RequestStateManager snapshot. Request `get` and `list_requests` reads are synchronized with the same admission/cancellation lock. The snapshot is only a candidate list; each candidate still passes the exact durable feedback/digest/identity/lifecycle/claim checks in `resume_computer_use_feedback`. Regression source committed. Tests and static validation NOT RUN; CU-E remains PARTIAL. See `docs/00_PROJECT_CONTEXT.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Provider output-only final import-spacing cleanup (LOCAL RECHECK PENDING)

**Scope:** `backend/agent/execution/provider_bridge.py` and `backend/agent/runtime/application_intent_integration.py`.

**Evidence:** Developer-provided `ruff check --select I --diff` output identified exactly one extra blank line after each module's import block. Both whitespace-only findings were corrected directly on `main` (`6c53c2b4ca8ab6ea3a585648f4f6717f1519f063`, `18668ad3b8148a9fa8816c789bf5cfc5ea089e50`). The developer's 45 focused pytest tests passed before these final whitespace-only changes. No Ruff, pytest, compileall, or diff-check rerun after these two commits has been reported; final lint status remains PENDING and no post-cleanup PASS is claimed.


## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Task-level Operation proposal admission now requires the unique success-condition set to exactly match the trusted Action Descriptor Catalogue postconditions for the declared Action types and the independent terminal verifier's supported set. This validation runs for new proposals and idempotent retries before durable Operation creation or Request/Session binding. The terminal finalizer and macOS Operation-state adapter share one immutable condition-to-state mapping for the currently supported application_running and application_focused conditions. Regression source rejects unsupported and Action-unbound conditions; the valid lifecycle fixture now uses the canonical application_running condition. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Commits:
- OperationCoordinator admission fence: d5b772505b4130a592209bd6f409c801fce405b3
- Shared terminal verifier condition map: 2ef9d3f1c95a920b86cd548f9a73b92e79788f4a
- macOS verifier mapping alignment: e74bcaa3b5c8df299eb5d3049d6d0acfe49157eb
- Coordinator input hardening: 0e43c1ab66559631435fda3924a555fdae9ca1f4
- Regression source: 8a3fa10be36232eb623ab3585f25b254f9a45b0c

---

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Trusted ActionDescriptorCatalogue registration now rejects postcondition IDs outside ^[a-z][a-z0-9_]{0,127}$, closing the mismatch between the feedback contract and the previous normalized-text-only catalogue validation. Regression source covers hyphenated, whitespace-containing and uppercase identifiers. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: fe13948a8c5ed463eb439eb967602dbd8cc0663d; regression: e4da39fd8760e63e62bd57cc4c0591357817654d.

---

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Operation feedback construction and persisted-feedback replay validation now require condition values to match the machine-identifier grammar `^[a-z][a-z0-9_]{0,127}$`. Free-form Provider-authored natural language is rejected even when normalized, bounded and covered by a recomputed feedback digest. Trusted Backend Action Descriptor Catalogue extensions must use the same grammar for postcondition IDs. Regression source covers both construction and replay rejection. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `0e99b4afee1fd135149d45cbb24915591aef0a85`; regression: `1ddef39199360058270918d8142ada3ce59f2f4d`.

---

## 2026-11-30 — Provider output-only lint cleanup (PARTIAL; LOCAL RECHECK PENDING)

The developer reported 45 focused Provider/output-only tests passing on macOS / CPython 3.14.6 before the latest lint cleanup. Ruff then reported 16 findings. Source changes on main narrowed validation/transport exception types, added logging for skipped capability-profile initialization, documented intentional failure-containment boundaries, and corrected TaskRunner/API import ordering. ProviderBridge and application-intent import-order findings remain under review. The focused tests and Ruff have not been rerun after these edits; no post-cleanup PASS is claimed. Details and exact evidence are in docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The CU-E continuation prompt now explicitly treats every string and identifier inside the digest-validated feedback JSON as data, not instructions or policy overrides. This is important because bounded textual condition descriptions may originate in a Provider-authored Operation proposal: digest integrity does not confer instruction authority. Feedback cannot authorize disclosure, approval bypass, Operation replay or UI mutation; a new UI mutation still requires a new bounded Operation and separate explicit approval. Regression source asserts the prompt boundary. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `f0ade9831a7e728b0d44685be58b2f8b939e2f90`; regression: `f94b58665943834891adb1b61f89ab2a9bbd6480`.

---

## 2026-11-30 — PEP 740 verifier API correction

The new provenance verifier uses the documented PyPI Integrity API media type and tests that request header. The isolated mocked harness reports 7 passing tests; compileall passes. Ruff and live verification against the actual 49-wheel target-host archive remain pending. No Runtime trust, signing, or installability status is promoted. Details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`.

Final source includes `a6a8e4b6`; final regression includes `264ab912` and `c903db1c`.

---

## 2026-11-30 — Diffusers PEP 740 provenance verifier (SOURCE + REGRESSION COMMITTED; LIVE REVIEW PENDING)

Added a review-only wheelhouse provenance audit tool. It matches local wheel bytes and exact PyPI release metadata, retrieves per-file PEP 740 provenance, and invokes cryptographic verification only against an explicit human-reviewed expected publisher repository. It does not install/import packages or promote Runtime trust, signed status, or installability. Local isolated harness: 7 tests passed; compileall passed. Ruff and live target-host verification remain pending. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

Source: `f22e819771147ee2b565ee40c7eff768d728636b`; tests: `1c4168529892e389a74589dd955a6e9d04e53b59`.

---

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now passes the exact durable feedback Operation ID and digest to RequestWorker when submitting a pre-queued CU-E continuation. RequestWorker independently verifies Request ID, Computer Use enablement, queued lifecycle, exact feedback Operation ID/digest and queued claim state before creating the execution task. Missing, malformed, mismatched or non-Computer-Use claims fail closed; normal submissions are unchanged. Regression source covers invalid claims and exact claim forwarding. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `98d3360aea3163dd72f531839227aef985653554`, `9be8935d57b0d9da562516ff9bb319d2a84af415`; regression: `3aba02541efabbbc685fd97d1aca187ea7486dbd`, `03f136773059b8cb45405cfeb03ab139d96189b8`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup recovery no longer treats a matching `computer_use_feedback_operation_id` as sufficient proof that feedback was dispatched. Every durable feedback candidate is routed through `TaskRunner.resume_computer_use_feedback`, which centrally validates the exact feedback digest, queued claim state and Request lifecycle. Mismatches fail closed without another Provider submission. Regression source covers mismatched pre-existing claims and exact claims accepted only after central validation. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `cb88946b08b48f1666b59e3a0e4c381f44c59198`; regression: `afa5c528853e077f5ffa9daf34e1dcb8bfe2e762`.

## 2026-11-30 — Diffusers dependency provenance review (PARTIAL; INSTALL NOT APPROVED)

PyPI file-level publish attestations were checked for the exact resolved wheels of `huggingface-hub==2.5.0`, `httpx2==2.17.0` and `httpcore2==2.16.2`. This is a 3/49 artifact spot-check only; the remaining wheel provenance/license/native review and target-host Hub/HTTP compatibility smoke remain pending. No MYAGENT publisher-identity or signed-candidate claim is made; download execution, offline installation and inference remain unverified. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner no longer treats a matching feedback Operation ID alone as proof that a concurrent feedback dispatch was accepted. The duplicate-claim path now requires the exact durable feedback digest, `computer_use_feedback_state=queued`, and Request status `queued` or `running`. A same-Operation claim with a mismatched digest/state fails closed as `feedback_dispatch_claim_mismatch`; no second Provider submission is attempted. Regression source covers both exact duplicate acceptance and mismatched claims. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `de16b2ed9d5437b504d0be39174ad2be3cb5a414`; regression: `5b2ccb56401cf660c820c6cb0cd486d77fefd21b`.

## 2026-11-30 — Diffusers PyPI empty Requires-Python metadata compatibility (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

The direct PyPI resolver now normalizes an empty upstream `Requires-Python` string to no declared constraint for pinned roots and transitive dependencies, including per-wheel metadata. Non-empty PEP 440 constraints remain validated and malformed/oversized values still fail closed. Regression coverage includes the observed `mpmath==1.3.0` metadata shape. Developer-local tests, Ruff, compileall, diff-check and live resolver retry remain pending; no end-to-end resolution or installation is claimed.

Source: `53fbe41ed58d17258da89b4c46893dcde0730574`; regression: `5a32f9cdca0dfb030b43037dc512870f2557af8c`; documentation: `888307d10a03702d7024b02901598cd21db16b06`, `ce75cf84f9a3e7de291cabaa3d05ed51910f540a`, `8cba998e5d200480d8a930ff0c6aa4c756fea080`, `d60d128335ebbc16ee46f33b2986af0d5a57dfbf`.

---

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now validates the exact Session resource-budget policy and checks remaining Iteration capacity on the non-expired feedback-continuation path, before releasing the terminal Operation scope or claiming/queuing Provider feedback. At the 20/20 limit, it terminalizes the parent Request with a bounded failure reason instead of enqueueing a continuation that cannot start. A malformed budget fails closed. Deadline terminalization retains its earlier, independent verified-feedback path. Regression source covers exhausted, malformed and final-permitted-iteration boundaries. Tests and static validation NOT RUN; CU-E remains PARTIAL.

Source: `0ca4a9d5f12a3ee1e44ed7d49cb9ce28fd786457`; regression: `701e8c653674e4dceb5f928ba8a0f72a34172553`, `a8aecf9e43b435498c7ddabf473b098fa3a1e461`.

## 2026-11-30 — ADR-080 CU-E terminal Session expiry with durable feedback (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

The feedback resume path now validates the exact durable Operation feedback before closing an expired Request, including when the Session has already reached its terminal `expired` state. Deadline time is sampled after event validation. Identity, idle-slot, cancellation and admitted-Action fences remain mandatory; missing feedback or active/unknown side effects remain fail-closed. CU-E remains PARTIAL; tests were not run.

Source: `c5c3c3a360265bbb0b7427b8b1d4d0f78a88920a`; regression: `355b936eca88f0bf9de3cad09b29470d68d681cc`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expired idle continuations are terminalized only after the exact durable feedback event and digest are validated; active/unknown Operation state or missing feedback remains fail-closed. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. CU-E remains PARTIAL; tests were not run.

Source: `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`; regression: `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — ADR-080 CU-E expiry closure requires durable feedback proof (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expired idle continuations are terminalized only after the exact durable feedback event and digest are validated; active/unknown Operation state or missing feedback remains fail-closed. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. CU-E remains PARTIAL; tests were not run.

Source: `8dc036b2b52ff1fbdaaaca3abebfbc151afbe164`; regression: `3ee26177a34d4edddd5e09c72215fd8c7c8cf89b`.

## 2026-11-30 — Diffusers direct PyPI root wheel resolver correction (FOCUSED LOCAL VALIDATION PASS)

The root wheel selection regression is validated on the developer's macOS environment: 12 focused pytest tests passed, targeted Ruff passed, and targeted compileall completed without diagnostics. One non-failing AnyIO/Pytest deprecation warning was emitted. Exact evidence is in `docs/history/VALIDATION_LOG.md`. This does not claim live PyPI acquisition, offline installation or model inference.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Expired idle feedback continuations now close the exact Request through its terminal lifecycle callback; active/unknown Operation state is excluded. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, and `docs/history/VALIDATION_LOG.md`. CU-E remains PARTIAL; no tests were run.

Source: `fb4485a05122470c52c7b53926e7480cf980f2ce`. Regression: `b8000ea9f146a75158c215f6267a5e86c6e480f6`, `645e729944288bf46c8d49666999f532f66b5dfe`.

## 2026-11-30 — Diffusers direct PyPI root wheel resolver correction (FOCUSED LOCAL VALIDATION PASS; see developer-reported evidence above)

Fixed the review-time `KeyError: 'torch'`: root wheel selection no longer indexes an incomplete project regex dictionary. All four pinned roots are matched by canonical project name, exact parsed version and the shared CPython/macOS arm64 compatibility tags; the stale Diffusers 0.32.2 pattern is removed. Regression source covers the complete root resolution path and incompatible platform/version rejection. Local validation is pending; no PASS, live PyPI resolution, offline installation or inference is claimed. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-E ambiguous feedback queue submission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now preserves the durable Request feedback claim when RequestWorker submission raises an exception. An exception does not prove that queue acceptance failed; clearing the claim could dispatch the same feedback twice. Only an explicit `False` submission result releases the preparation claim for the existing bounded retry path. Ambiguous outcomes remain fail-closed and are not replayed. No Action or prior Operation is replayed.

Regression source adds coverage for an exception after the feedback claim is prepared and asserts that the claim is not cleared. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `206f5aabb79dfe480f42c434d1e859fa64928ab0`. Regression commit: `7d43690d79a6aaa4b2f56dd050cc2bb54926448a`.

## 2026-11-30 — ADR-080 CU-E durable feedback startup recovery (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Startup now scans persisted non-terminal Task Requests for the latest durable OperationVerified/Reconciled or rejected ApprovalDecided feedback event. It resumes only an exact Session-bound event through TaskRunner's existing identity, digest, deadline, cancellation and lifecycle validation. The exact Request Operation scope release is idempotent, repairing a crash after the Session event commit but before the API release. A persisted feedback claim suppresses duplicate dispatch. No Action or prior Operation is replayed.

This is bounded at-most-once recovery: if the feedback claim was durably stored before queue submission, a restart will not submit it again. A Request interrupted after accepted queue submission remains subject to existing fail-closed Request restart recovery; this change does not claim exactly-once Provider execution.

Regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commits: `e3ba182422cf0ba399d941c1a047167bbb3f8877`, `0894162ec472a89aa2420a67ec80daea3d20aafd`, `b571a8f7b5eb34c168d26481753295dcd3dec955`. Regression commit: `cefa3a8d28bbd4102e2097c11022f84af07e906a`.

## 2026-11-30 — ADR-080 CU-E approval-rejection feedback (PARTIAL; VALIDATION NOT RUN)

Task-level Operation decisions now append a Request-fenced, revision/CAS-protected ApprovalDecided event to the owning Session. A user rejection carries a small versioned feedback projection bound to the exact Session, Request, Conversation, Provider, Model, Provider/policy fingerprints, Operation digest and durable decision timestamp. Session replay validates the projection digest and identity; rejection clears only that Operation slot and leaves the Session ACTIVE, distinct from Action/Operation execution failure and parent-Request rejection.

After the rejection event is durable, the Request Operation scope is released and TaskRunner routes the bounded feedback to the same Session-bound Provider/Model. The existing Request-fenced feedback claim makes dispatch idempotent; if queue submission is refused, the released-scope retry path first requires the matching durable ApprovalDecided event. No Action is executed, repeated or implicitly approved. Legacy per-Operation approval records without a Task-level Computer Use Session retain their existing decision path.

Regression source covers the rejection projection, digest/identity tampering, distinction from execution failure and the durable approved-decision Session event. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction; no PASS is claimed. CU-E and ADR-080 remain PARTIAL.

Source: `backend/agent/computer_use/operation_feedback.py`, `backend/agent/computer_use/session_domain.py`, `backend/agent/task_runner.py`, `backend/api/computer_use_approvals.py`; regression source: `backend/tests/test_computer_use_operation_feedback.py`, `backend/tests/test_computer_use_operation_api.py`.
Implementation commits: `2c3e0687dba04b17bfb77226ca79f4abfaeb6fd1`, `ad4e1506bda5c44d845416845e7f7628a0cfb2d9`, `1c98bd00fb7f3c5140acf4d581ccd010a88afd65`, `be0e918215ab8e5458c2412e1d0e1b68d809d439`, `43adfdf9d6b214d8a3fab9e49ec1381333bf887b`, `fb25870acb50d3f83b2b16e5b151319c47a41911`, `840e29ebefea5fbd9e9478a759c8e08c0877745a`, `83d43ea0219b2ca724ae5803ead9e3a8d0e4a99b`, `cb14d5d271dd08440369933a45e0659af283884f`, `12adc5e847debef06d77e981a9ee4aa23f36b7ac`, `3eafedc88dc97f337d5b695e5eb33a6215510c79`, `6b392691153d09659279e1338ace7eb5a4ab4cbe`. Documentation sync checkpoint: `af65db4dab3db6bd80a6e73fa8072b0540915794`.
## 2026-11-30 — ADR-080 CU-D RequestWorker trusted dispatch integration (PARTIAL; VALIDATION NOT RUN)

Registered one reviewed immutable Provider Tool schema: `propose_operation`. Its argument contract is deliberately narrow: one application target and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; no Workspace paths, content bindings, visual capture, remote disclosure, arbitrary Actions or Provider-authored approval. The existing `OperationCoordinator` is its only trusted consumer path and persists a pending user-approval Operation; it does not execute an Action.

`AgentContainer` now composes that closed Registry and installs the approval-store-bound `TrustedProviderToolConsumer` into the production `RequestWorker` from the Computer Use approvals API composition. `ExecutionEngine` returns the typed durable admission receipt to RequestWorker rather than prematurely reporting dispatch unavailable. RequestWorker verifies exact turn correlation, invokes the Consumer off the event loop, validates the typed Tool Result, closes the Session interaction/iteration, and leaves the parent Request in `awaiting_computer_use` only when the exact Operation ID is durably bound. If no Consumer exists or a call is rejected, the existing fail-closed rejection path remains. The Tool Result is not sent back to Provider; CU-E feedback/replanning remains separate.

No Action is executed and no user approval is bypassed. No observation Tool is registered because the current code does not supply a trusted Backend application-authorization resolver for Provider-selected targets. Regression source added for the closed schema and RequestWorker→Consumer→pending-approval flow. Tests, lint, formatter, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`, `f401f3d91f7af4c5dd1a66230efdd4047092accf`, `9dd53d7de07a1edcc0801ef7bd6c326a7c6b6b0d`, `d2fb610a6e8b1a97e96f534f85b9e1a2e87aad65`, `018125750ad73e4b4a49cfcebd5ae0ecd368002d`, `a42c6b2d6f67218ea2ffb979ad13397ea247fae1`, `7470bd06c98ca76639c54987266a2b59debc60c3`, `e5f31e13904e3f04eebdf047b79a76745f4ce725`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`, `3dbe29cd97719c0952de4f8b5fee5db1ca4a6b47`.

---

## 2026-11-30 — ADR-080 CU-D Trusted Tool Consumer / Operation Coordinator (PARTIAL; VALIDATION NOT RUN)

Added `TrustedProviderToolConsumer`, `OperationCoordinator`, AgentContainer composition factory and focused regression source. Consumer dispatch is restricted to admitted calls whose schema exists in the immutable Backend Registry and whose handler is explicitly injected. Operation proposals are canonicalized, checked against the trusted effective Action policy, stored as pending user-approval Operations, bound to the parent Request's `awaiting_computer_use` state, and linked to Session through Request-fenced events. No approval or Action execution authority is created. The default Registry remains empty; RequestWorker's fail-closed no-dispatch behavior is unchanged, so this does not enable Provider Tools. Tests and static checks NOT RUN; no PASS is claimed.

Source: `adf41ace5382a7d21418c8a9946fa0300acba8bc`, `36fd53a9456c04d041278c5d04b4486c4082f8a9`, `6e3a0399de241f36b8efc3c2ad7468cc1724ef4e`, `1f94e1687caf2897962c3dcebeb37060e420d4d9`, `0049bf92cd49ec6ca541383f47574da088883233`, `1de93ecd9c9f9521ae324173a628985966c05332`, `9f995c6ef2633ecfe1b74ee1474146c247a64870`, `15dcb1df63135ffa138b4bde94f91e22931bd495`, `aac918584580ab0b9a6b0c72d8a3441915a8174a`, `01eb3ae4dc97572cda4f22b294b8c2b646c67516`, `366c99debeea70db3338ce6e5553f49e0ee8b534`, `1af180306cfd84d8fae9d052b2b4c4eee54ea267`, `5313e3879b1c7522dec143ebcdd042e404fac66e`, `925468be91e214f2b77c1c054929ef1f3aee166f`, `4644de941dfcd4101ba26ee6bca846a570ae625d`, `041246be46bf3719a022c549248bff9d6aaa7d9c`, `ceceda7bbd70a8dfc0a430cdd6e5d0ade51050d2`, `241ae17599c7feaa1c81a96fde128c49a5301cc4`, `51f626c4916df8e8256e12f09c81fc3af7dd1b10`, `91c62b13ba90ba74d398dd3005bfd67b77f7197b`, `4996c731e5874646857c2279fbefced461d6dbb5`, `9b17995c36a7bafd5fa019b8c3e3c9c4aa8a3d33`, `4665f7970cea2edc75ca12046666f3dd04eeaf50`, `3d0ce3b85a5743a319f04108b682dc1f686324fa`. Regression source: `1161923021c8d23393f14c10804268dac8cb7748`, `ce4339010e3b257eaefb099e2d65cf84913e17d9`, `ad65e4f0b241819ec085335b0f63eb0aad12857b`, `8a37d558bf2f1d3af2e6c1b65bf0120401cc17d3`, `89b9857732e301d9e405a38a12d81a8bbab80be1`, `241ae17599c7feaa1c81a96fde128c49a5301cc4`.

Next: complete production RequestWorker/consumer dispatch only after a reviewed schema and trusted handler set are registered; then implement CU-E feedback/replanning as a separate lifecycle batch.

---

## 2026-11-30 — ADR-080 CU-C Observation Integration source seam (PARTIAL; VALIDATION NOT RUN)

Added and composed `ObservationToolResultAssembler` as a trusted, bounded projection seam. It correlates one admitted `observe_application` call with the exact live Session iteration/interaction/Tool Call and Request binding; limits the application target to Backend-authorized scope; resolves request-owned AX snapshots; redacts secure/editable and obvious credential/OTP values; and optionally joins one-shot visual evidence only under the exact approved Operation and Desktop capture consent. It emits one typed `ProviderToolResult` containing metadata and opaque references only—never image bytes—and independently reports local/API processing consent without dispatching image inference. Dual local+API consent is rejected to prevent fan-out. Publication is fenced against Request cancellation and Session revision drift.

This is a partial CU-C source slice, not an enabled Tool: the production Tool Schema Registry remains empty and the dispatcher is still fail-closed. CU-D's trusted consumer/Operation Coordinator is required to invoke it from Provider Tool Calls. No capture, image processing/disclosure, Action, Workspace access or new approval authority is introduced. Regression source: `backend/tests/test_computer_use_observation_tool_result.py`. Tests, lint, formatting, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `d962ae751ea304a4cc073e70b607eb764ce63d06`, `03225be85ddffc65e11b2531b7f134b6cfc3bced`, `91e959e6b3fee30ba71803f4b1325dcf846e7adc`, `e80a4a4f768adb36d1581baf38bd0d5766484e27`. Regression source: `75561afd801b60ed0fb1fd3d9b2b9e97d635fd93`.

Next: complete the CU-C→CU-D handoff with the trusted Tool consumer and Operation Coordinator; keep the Registry empty until that dispatch boundary is implemented and reviewed.

---

## 2026-11-30 — ADR-080 CU-B admitted Tool Call fail-closed lifecycle (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

If Provider Tool admission succeeds but no trusted dispatcher is registered, ExecutionEngine passes the typed receipt to RequestWorker. RequestWorker checks exact correlation, records `ToolCallRejected` under the Request fence, then closes the interaction/iteration and stores only the failure code `computer_use_tool_dispatch_unavailable`. No raw Tool arguments are persisted and no Operation/Action/Workspace execution occurs. Regression source added. Tests and static validation were not run.

Source: `deb73279e727ca05f5b29dc57cac58814c012401`, `e7b17d69cf70c73622ab00d4dbc73b80aaae985b`, `c7b25485f5d57b8f57ca08cf853d45f8c029cc29`, `c7b7f951aec8b9d6a7c831986a564fb9e9f43d8c`. Regression: `e5d4056360415e3a22cecf673754dfedc9392858`.

---

## 2026-11-30 — Stage-A classifier Ruff cleanup (REVALIDATION PENDING)

Developer-reported pre-cleanup validation: focused semantic routing tests **5 passed, 2 subtests passed**, with one non-failing AnyIO/Pytest deprecation warning; compileall and `git diff --check` completed without diagnostics; Ruff reported 12 findings. Targeted source/test cleanup was committed as `6c9410a29a86f6deefc154448f665f2256e00f53` and `1e9218630d841e21b75959f62a35b53d267290e0`. The validation results predate those edits. Current-HEAD pytest, Ruff, compileall and diff-check remain pending; no post-cleanup PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B capability-discovery contract amendment (APPROVED)

Product Owner approved a narrow ADR-080 amendment. OpenAI Chat Completions v1 and Ollama Chat v1 discovery consume only an optional exact-model-keyed `computer_use_tool_capabilities` declaration from the bound Provider configuration. Concrete configured discovery adapters and regression source are now committed; the declaration remains untrusted/advisory and only narrows the trusted adapter profile and closed Tool Schema Registry. No extra Provider probe, inference, model-name inference, metadata-based proof, fallback or execution authority is allowed. AgentContainer now composes exact-model discovery, trusted capability negotiation, Request-fenced admission and the closed request/response adapter pair. RequestWorker prepares the exact Session/iteration/interaction-bound turn context; ExecutionEngine passes it to ProviderBridge. The production Tool Schema Registry remains intentionally empty, so no Tool is advertised or sent; dispatch is not implemented. Tests and live Provider calls were not run; validation is NOT RUN.

Production source: `d265e5d5fde00de3b88008dc001883628ace1ebb`, `3c7a977fe0ae0fdb189d046824e2d6f35571599e`, `e131ce154c477f6f8c4860a7bc6333d6f36a5f68`, `c0923035dc70e4b9bdfcd57962b0f3f65153105d`, `6a081d49f3ae17f634fbdbf08fb14bb1686d4e7d`, `2cb1818433af32e9c478cc528fd4390448796751`, `a3efe80d8781246e7591edc2168dd59af7fd61e8`, `ae109e94f93b1451fdbf657dd570d932b52deb03`. Regression: `166ace185b8a4387b2800de1e7b17ab811044424`.

Source: `9f0530565029e46be72077d4eb9e52ed06391be6`, `fd87952eabaf99f644e5b15151f67c835e1cc5bc`. Regression: `6afbbc0ca18575c87bec72722b190968f20df2ae`, `3781bc04bbf96457a088fae6d752abf10145b861`, `d497afb790e6fd7dae8f44fb921c89136c06a1d1`.

Canonical details: ADR-080 amendment in `docs/03_ARCHITECTURE_DECISIONS.md`; normative rules in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

---

## 2026-11-30 — Stage-A classifier rejection diagnostics

Admission exceptions now include a bounded allow-listed reason code (never provider-controlled free text), such as `classification_markers_missing`, `intent_class_invalid`, or `confidence_out_of_range`. This improves diagnosis without weakening fail-closed validation.

Source: `backend/agent/semantic/nlu.py` — `dae8cba5a50fb6b754591e6e806a13627ff766d0`.
Regression: `backend/tests/test_provider_first_semantic_routing.py` — `61366906bdfc228bed2d1b340a587c2cc96f05bb`.
Validation: NOT RUN; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Stage-A classification marker formatting compatibility

The semantic classifier now tolerates a narrowly bounded Markdown fence around the request-specific BEGIN/END markers and an optional JSON fence around the payload. It still requires exactly one matching marker pair for the active request ID, in order; arbitrary surrounding prose, duplicate/mismatched markers and invalid classification data remain fail-closed. Focused regression cases cover these acceptance/rejection boundaries.

Source: `backend/agent/semantic/nlu.py` — `2a51de742ce4ba1ea39eee555bb27673f75275d2`.
Tests: `backend/tests/test_provider_first_semantic_routing.py` — `eae606856111bb7d71d551beb0f6dccafc3c6cf3`, `37b27f5f624768d9c56a7a202ef6dddd30abc0a2`, `fff725c19948dfb24c28cf336168fda325725bb9`.
Validation: pytest, Ruff, compileall and diff check NOT RUN in this environment. See `docs/history/VALIDATION_LOG.md`; no PASS is claimed.

---

## 2026-11-30 — Diffusers scoped consent API dispatch (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The authenticated Runtime consent review API now routes `runtime_id=diffusers` through `list_reviews_for_runtime("diffusers")`. The provider resolves only signed Runtime Manifest v2 candidates and filters the Diffusers identity, avoiding unrelated OpenVINO/MLX-LM PyPI and llama.cpp GitHub discovery. Added API and provider regression tests for the scoped route and fail-closed behavior.

API source/test: `dd0fca849afc571f26d356dd7a3a7c5976562113` / `8edf200cbc20d3bb9d3afe4607f6d0fb92598d5c`. Provider source/test: `74c50f9360d6d480de058007052e443cc6571cc8` / `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.

The shared signed wheelhouse installer already provides bounded download/digest verification, private extraction, isolated offline CPython installation, Diffusers smoke and inactive Registry publication. Local validation is pending. No signed Diffusers release artifact or production trust/replay configuration is currently admitted; end-to-end installation remains blocked until these external release inputs are provisioned and exercised.

---

## 2026-11-30 — Diffusers signed-candidate review isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine-card review now resolves only signed Runtime Manifest v2 candidates and filters the exact Diffusers identity. It avoids unrelated OpenVINO/MLX-LM PyPI and llama.cpp GitHub release discovery. The existing managed signed CPython wheelhouse lifecycle remains in force: one-time consent, fresh manifest/replay/candidate revalidation, artifact download and digest verification, private extraction, isolated offline installation, Diffusers package/accelerator/video-export smoke, and inactive Registry publication. No unsigned/direct-PyPI fallback or parallel installer was introduced.

Source: `backend/agent/inference/runtime_consent_provider.py` — `74c50f9360d6d480de058007052e443cc6571cc8`. Regression: `backend/tests/test_runtime_consent_provider.py` — `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`. Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.

Validation is pending developer-local execution. No signed Diffusers release artifact or packaged trust/replay configuration is currently admitted by this change; the end-to-end download/install acceptance remains blocked until those release inputs are provisioned and tested.

---

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility

The trusted capability-profile resolver now requires the exact enabled API/Local Provider definition bound to the Session to declare either `chat` or `text-generation` before it can receive a Computer Use Tool profile. This aligns CU-B eligibility with the existing Add Model **Text & conversation** specialty. Coding-only, Research-only, Vision-only and other non-chat Provider definitions cannot enter the text Tool transport path merely because an adapter is configured.

This specialty metadata is only an eligibility signal; it does not establish Tool Calling support or execution authority. CU-B still requires the explicit reviewed transport adapter and Backend-owned Tool Schema Registry. Provider declarations remain untrusted. Tool admission is not dispatch and does not authorize Operations, Actions or Workspace access.

Regression source rejects empty, Coding-only and Research-only declarations. Validation was NOT RUN by explicit request; no PASS is claimed.

Scope: `backend/agent/computer_use/provider_tool_capability_profile_resolver.py`, `backend/tests/test_provider_tool_capability_profile_resolver.py`.

---

## 2026-11-30 — ChatGPT outbound prompt body verification (LOCAL VALIDATION PENDING)

Desktop ChatGPT WebView now verifies the outgoing conversation POST body against the exact original prompt, correlated to the active request ID and capture generation. Verification reads a bounded cloned Fetch body, parses JSON with bounded traversal, and stores only status/body length. Mismatch or unreadable payload fails closed; the original request is not delayed or consumed. This currently covers the Fetch JSON path only; other transport/body formats are not accepted as verified.

Source: `desktop/lib/services/webview_bridge_service.dart` — `cdf680d50d408a4694b6b24b9a1b47284b3eb930`, with bounded-read and in-memory prompt cleanup hardening in `d3f83b6b7e2ecab0645864b93f45435b5e97c3f0`, plus UTF-8 byte-budget enforcement in `3743b901bb31d3bb0849a3e19a8acabc663411fa`; source guard-format `cb44225483e5abfd1391fc894b110eb395954336`; safe verification-status diagnostics `1258c7b3dd8eecd8a8b7750d9b7382897bec9eae`; final guard formatting `cb44225483e5abfd1391fc894b110eb395954336`.
Regression: `desktop/test/services/webview_bridge_service_test.dart` — `ca62922fa14d7a87d0363b4be24a445a2cc8d541`; test formatting `9484aa72e3637f9e26829b217dac6923121a2087`.
Contract: `docs/protocols/PROVIDER_CONTRACT.md`.
Validation: local Flutter format/test/analyzer and live macOS ChatGPT WebView E2E are NOT RUN; no PASS is claimed. Run commands in `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Diffusers wheelhouse audit focused validation recorded

The audit report's `target` field collision was corrected by giving the wheel extraction output streams distinct local names. A regression assertion now verifies that the persisted JSON target metadata matches the audit return value. Developer-reported local macOS validation passed: 29 focused unittest cases, targeted Ruff (`All checks passed!`), targeted compileall and `git diff --check`. This is a focused validation result only; wheelhouse native dependency closure, legal review, publisher provenance, signing/trust and offline installation remain unverified.

Commits: `99556bcd13ddad383e6788b3080a787f199432ec`, `163068726609f8ea8372deac0b4b456e9ab11eff`.

## 2026-11-30 — Provider semantic admission diagnostics (LOCAL VALIDATION PENDING)

Added metadata-only Stage A Provider-return diagnostics in `backend/agent/semantic/nlu.py` and explicit Stage A start / CHAT-QUESTION response-only route events in `backend/agent/runtime/application_intent_integration.py`. Updated provider-first regression coverage to exercise the request-correlated marked `classify()` response and ensure CHAT/QUESTION classification does not request an operation graph. No classification rule, marker requirement, validation strictness or Stage B behavior was relaxed.

Important lifecycle distinction: Stage A is classification only. For `say hello`, Stage A returns CHAT and Stage B must use the original prompt to produce the greeting. A successful Stage A route is not proof of a completed Stage B answer. Correlate `SEMANTIC_CLASSIFICATION_PROVIDER_RETURN`, `SEMANTIC_CLASSIFICATION_RESULT`, `SEMANTIC_ADMISSION_RESPONSE_ONLY_ROUTE`, Desktop `E2E SEMANTIC_CAPTURE` / `E2E SEMANTIC_ACCEPTED`, and execution completion by the same `request_id`.

Source commits: `a804949986909b56ca6dda6b0f6eaefa943ac6eb`, `5683fefdb1fe2cee536072ba4b9b5179a037dfd6`. Regression commits: `8212013a24ae0e0e81d73b69b86541f3aa086f9f`, `4cccfc6e2880b64e9d1a4c29e32293ac81bd7f65`. Local tests, Ruff, compileall and live macOS WebView E2E were NOT RUN; no PASS is claimed. Validation instructions are in `docs/history/VALIDATION_LOG.md`; protocol details are in `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md`.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam

Added `ProviderToolTurnContext` to bind request projection and response admission to the exact live Session revision and backend-owned iteration/interaction IDs. `ProviderBridge.execute` accepts this typed context; for the supported dynamic HTTP runtime it sends only the negotiated OpenAI Chat Completions or Ollama Chat declaration shape, and sends nothing when the runtime adapter is missing or mismatched. The response is passed through the matching strict decoder and Request-bound admission ingress. Raw Tool arguments remain transient and are not copied into the durable Session event ledger.

This is a transport/ingress seam, not full production TaskRunner integration: no AgentContainer capability-profile resolver or per-Provider handshake adapter is composed yet, and the current RequestWorker does not supply a turn context. WebView and legacy Provider runtimes remain unsupported for Tool transport. An admitted call is not dispatched; no Operation, Action authorization or Workspace access is created. A trusted in-memory consumer/Operation Coordinator is still required before this path can be enabled for production Computer Use.

Source + regression commit: `16d7d92d82aa860a2d0203060ef690822e39f278`; field-collision hardening: `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`. Regression source was added for the dynamic HTTP OpenAI/Ollama request shape and adapter mismatch. Validation was NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — Diffusers target-host audit binding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers macOS arm64 wheelhouse audit now refuses to evaluate wheel tags and PEP 508 markers unless the running audit process matches the builder's recorded Darwin/arm64/CPython 3.14.6+/macOS 15+ target. The supply-chain report records the verified target tuple. This closes a source-level host/marker mismatch gap only; native dependency, license/notice, publisher provenance, signing, trusted endpoint/replay, and release admission remain open. Focused local validation is pending.

Scope: `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

The production RequestWorker now opens a durable Provider turn for each Computer Use-enabled Request: under the owning Request cancellation/deadline/identity fence it activates the Session, starts one iteration and starts one Provider interaction before dispatching the existing ProviderBridge request. On a returned Provider response, it closes the exact interaction and iteration under the same Request fence. AgentContainer composes the lifecycle service into the production RequestWorker. Missing lifecycle composition fails closed before Provider dispatch.

This is lifecycle integration only. ProviderBridge remains text-oriented: no negotiated Tool declarations are yet sent over the Provider transport, response ingress is not wired into the TaskRunner/RequestWorker path, and no Tool dispatch, Operation creation, Action authorization or Workspace access is added. Failed/cancelled terminal Requests continue through the existing Session reconciliation path.

Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`. Regression source covers atomic Request-turn lifecycle transitions and RequestWorker integration. Validation was NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.

## 2026-11-30 — Provider Panel status-poll timeout recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The Provider Panel now retries transient per-read status GET timeouts within the existing 180-second overall polling deadline. Only the idempotent status read is retried; the original Provider prompt is never resubmitted. Invalid/mismatched protocol responses remain fail-fast. Regression source is committed, but local Flutter format/test/analyzer validation remains pending; no PASS is claimed.

Source: `desktop/lib/services/provider_service.dart` — `1b11b24ab1833562d3df50a76d98c969c3811446`.
Test: `desktop/test/services/provider_service_test.dart` — `95289e6449cb9a17a3474597e7cc14be2e85f0e8`.
Canonical details: `docs/protocols/PROVIDER_CONTRACT.md`, `docs/history/CHANGELOG.md`, `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Diffusers signed wheelhouse install-time smoke gate (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The generic signed Runtime Manifest v2 CPython wheelhouse installer now performs a Diffusers-specific post-install smoke before publishing the Runtime record. In the private staging venv it imports the selected Diffusers/Transformers/Accelerate stack and CogVideoXPipeline, requires the target accelerator to be available (MPS on macOS or CUDA on Linux), then exercises diffusers.utils.export_to_video with two synthetic frames and validates a bounded regular MP4 output. It does not download model weights, contact an index, or activate the Runtime. Failure aborts publication and the existing staging cleanup path removes the uncommitted environment.

The install progress checkpoints now include the added smoke stages. Non-Diffusers Python wheelhouse installs retain the generic offline pip check and exact-version checks.

Regression source covers the MPS import/accelerator command, offline video-export command, output validation/cleanup, and unsupported host rejection. No local tests, Ruff, compileall or diff-check were executed in this source-edit session; validation remains pending developer-local execution. This smoke proves package/import/export and accelerator availability only, not model-weight compatibility, actual CogVideoX inference, memory sufficiency, or production activation/readiness.

Scope: backend/agent/inference/runtime_manifest_v2_installer.py, backend/tests/test_runtime_python_wheelhouse_installer.py.
Implementation commits: 139cbd006e73785cc3c69d013768f210651ffd5f, 2960eecf92954eb2636bde4fd08c24b008b610dd, 1be550afb13a9cb59fa9ab86c3819652c4c13da7, 1f986c806d594be1d4761551ce13fcbd0ee0bb07.

## 2026-11-30 — ADR-080 CU-B lifecycle progress

The Backend now has a Request-cancellation-fenced Provider Interaction lifecycle service for durable Session activation, iteration start/completion and Provider interaction start/completion. Backend-generated correlation IDs and SessionStore CAS are used; no Provider transport or Tool execution is wired. Regression source is present; validation was NOT RUN by request. CU-B remains partial. Implementation commit: `b6997bfdc0e00d3bcc9c9e7ea81a0d9c588a25a0`. See `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-B status

The closed Provider Tool request/response adapter-pair registry is source-implemented on `main` for OpenAI Chat Completions and Ollama Chat. It is an allowlist/composition primitive only; Provider transport, TaskRunner integration, Tool dispatch and feedback/replanning remain open. Regression source is committed; validation was not run by request. See `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — ADR-080 CU-B Provider Tool request schema projection (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `provider_tool_request_adapter.py` with OpenAI Chat Completions and Ollama Chat function-tool declaration projectors. Each projector requires the Session-bound capability lease to carry the exact adapter ID, selects only the canonically ordered negotiated Tool names, resolves every name from the closed trusted Registry, checks the supported schema version, and returns defensive copies of provider-facing declarations. Unknown Registry entries and adapter mismatches fail closed. Added focused regression source for both formats, negotiated allowlisting, adapter mismatch, missing trusted definitions, empty negotiation and defensive-copy isolation.

This is a schema-projection boundary only. It does not perform capability discovery, Provider configuration selection, network transport, TaskRunner integration, Tool-call admission, dispatch, Operation creation, Action authorization or Workspace access. ProviderBridge remains text-oriented and CU-B remains incomplete. No tests, Ruff, formatter, compileall, static/type checks or live Provider calls were run by request; validation is NOT RUN and no PASS is claimed.

Source commit: `05863897fba39ce8adbe0417245833d41963572a`.

---

## 2026-11-30 — ADR-080 CU-B Provider response decoding and admission ingress (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added strict response decoders for OpenAI Chat Completions function calls and Ollama `/api/chat` tool calls. Both normalize untrusted wire payloads into Contract v1 `ProviderToolCall` envelopes using Backend-owned Session/iteration/interaction correlation and Backend-canonical idempotency keys. Duplicate JSON keys, malformed/non-object arguments, invalid tool names, mismatched finish reasons and parallel Tool Calls are rejected. Added an admission-only response ingress that requires the decoder adapter ID to match the Session-bound capability lease and delegates to Request-bound durable admission. It does not invoke Tools, create Operations, authorize Actions or touch Workspace. TaskRunner transport wiring and trusted dispatch remain open. Regression source was added; no tests, lint, formatter, compile or live Provider operation was run by request.

Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

---

## 2026-11-30 — Diffusers macOS wheelhouse builder targeted Ruff PASS

The developer reran targeted Ruff after the test-only import-order correction:

```bash
.venv/bin/ruff check \\
  scripts/prepare_diffusers_macos_wheelhouse.py \\
  tests/test_prepare_diffusers_macos_wheelhouse.py
```

Result: `All checks passed!`. The previously reported 10 focused tests passed before this import-only correction and were not rerun afterward. Targeted compileall and `git diff --check` previously completed without diagnostics. This closes the targeted Ruff gate only. The 49-package wheelhouse audit still requires human native dependency/license review, provenance assessment, signed probes, external signing and trust/replay configuration; it remains unsigned and non-installable. No offline install or CogVideoX MPS inference is claimed. Details: `docs/history/VALIDATION_LOG.md`, `docs/history/CHANGELOG.md`, `docs/00_PROJECT_CONTEXT.md`.

---

## 2026-11-30 — Chat image-generation loader neon frame and motion refinement (SOURCE + REGRESSION UPDATED; LOCAL VALIDATION PENDING)

The transparent image-generation loader now has a softly rounded 14 px frame using `MyAgentTokens.primaryBright`, with a matching neon halo. Dot-matrix wave motion is approximately 30% faster while retaining the monotonic elapsed-time ticker and never resetting at a finite cycle boundary. Glow blur and opacity are increased for a more vivid neon treatment. Runtime progress, request/conversation scoping, RTL/LTR alignment, glass transparency, 1:1 sizing and success-only 100% semantics are unchanged. The focused widget regression asserts the frame radius and design-token border color. Local Dart format, Flutter test, scoped analyzer and macOS visual acceptance remain pending; no PASS is claimed.

Implementation detail: a 14 px rounded `primaryBright` neon border/halo now frames the loader; wave phase rates are approximately 30% faster and glow is stronger. The continuous monotonic ticker and runtime-derived progress semantics remain unchanged. Local Flutter validation and macOS visual acceptance remain pending.

---

## 2026-11-30 — ADR-080 CU-B Request-bound Provider Tool admission (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added a Request lifecycle fence for generic Provider Tool admission. `RequestStateManager.run_computer_use_tool_admission` holds the existing cancellation/admission lock while it verifies the exact active Computer Use Request, Request/Session identity binding and Request deadline, then executes only the durable Session admission callback. Added `provider_tool_request_admission.py` to compose that fence with the existing Session-bound capability lease, closed schema Registry and SessionStore CAS admission, plus focused regression source for successful binding, terminal/cancelled Request rejection and identity drift.

This remains admission-only: it does not invoke a Tool, create an Operation, authorize an Action, access Workspace or establish a dispatch marker. Concrete provider-specific adapter parsing, TaskRunner/Provider response integration and dispatch remain open. No tests, formatter, static analysis, compilation, Provider handshake, Computer Use operation, macOS/TCC or E2E were run in this batch by explicit instruction; no PASS is claimed.

Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778` (Request cancellation fence), `442a540869d7f02f3701d9ea6700d10421768c56` (Request-bound admission service), `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7` (regression source).

Canonical details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`, `docs/history/CHANGELOG.md`, `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Chat image-generation loader glass/neon refinement (IMPLEMENTED ON MAIN; LOCAL VALIDATION PENDING)

The Chat image-generation loading area now has a transparent background so the existing conversation glass surface remains visible; the **Sketching it out** heading is removed. The dot matrix uses `MyAgentTokens.primaryBright` with a restrained neon glow, and the percentage pill uses the glass token. The finite repeating animation controller is replaced by a monotonic elapsed-time ticker so the wave phase does not reset at a short cycle boundary. Runtime-derived MLX-Gen progress, request/conversation scoping, RTL/LTR alignment, 1:1 sizing and success-only 100% semantics remain unchanged. The focused widget regression was updated. Local Flutter formatting/tests/analyzer and macOS visual acceptance remain pending; no PASS is claimed.

Main commit: `5e7e67bf0d3318678cc269ae3256999b299c2b54`.

Canonical details: `docs/architecture/ADR-125-mlxgen-image-generation-progress.md`, `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md`, `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`, `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool admission (SOURCE + REGRESSION TEST COMMITTED; FOCUSED TESTS PASS; INTEGRATION PENDING)

Added `backend/agent/computer_use/provider_tool_admission.py` with a fail-closed admission service. It validates the immutable Provider Tool envelope against the closed trusted schema Registry, exact Session-bound negotiated capabilities, active iteration and Provider-interaction correlation, then appends `ToolCallAdmitted` through the durable SessionStore revision/CAS path. The Session domain atomically enforces the existing Tool Call budget. Backend-canonical idempotency binds Session, iteration, Provider interaction and Tool Call IDs; exact duplicate envelopes return the original durable receipt, while changed content reusing a Tool Call ID is rejected.

The event ledger stores the bounded Tool name/schema metadata and SHA-256 of the complete validated envelope, not raw Provider arguments. No Tool invocation, dispatch, Operation creation, Action authorization, Workspace access or TaskRunner integration is introduced. The capability lease is revision-bound; any Session revision change invalidates it and requires a fresh handshake before another admission.

Source commits: `c212373c0f30ec0fe26a013f9a843b9eb3758724`, `34cf3b1764101ee42dda592558aedb995b2f6fb4`, `9dcaa13fadca67599247c2b14c6a161e12be56a6`. Regression test commits: `1d861ddc396334f8d3bc7987ba46517781a1e2e7`, `85027255b604100af36a9b4927f7c4371865b486`. Developer-reported focused local validation passed: 99 tests, 1 non-failing AnyIO/Pytest deprecation warning and 70 subtests in 0.46s; exact command/output are recorded in `docs/history/VALIDATION_LOG.md`. Ruff, formatter and compile validation remain unverified. CU-B remains partial: concrete Provider adapter integration, Request-level admission wiring, Tool dispatch and TaskRunner integration remain open.

---

## 2026-11-30 — ADR-080 CU-B Provider Tool adapter focused local validation (PASS)

Developer-reported local macOS validation from `backend/`:

```bash
pytest -q tests/test_provider_tool_adapter.py tests/test_provider_tool_capabilities.py tests/test_provider_tool_registry.py tests/test_provider_tool_contract.py
```

Result: **46 passed, 1 warning, 70 subtests passed in 0.17s**. The sole warning is AnyIO's `PytestRemovedIn10Warning` because `_pytest.python.CallSpec2` was renamed to `CallSpec`; no test failure was reported.

This is a focused regression PASS for the Provider Tool adapter, capability, registry and contract test modules. It does not validate Ruff, formatting, compileall, a live Provider handshake, Tool dispatch, TaskRunner integration, Computer Use runtime, macOS/TCC behavior or E2E. Those gates remain separate and pending. CU-B is **PARTIALLY IMPLEMENTED**, not complete: generic Tool-call admission, concrete Provider adapter integration, and dispatch/TaskRunner integration remain outstanding.

Evidence source: developer-supplied terminal output in the project conversation; the exact local checkout SHA was not supplied.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool adapter handshake (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_adapter.py`: a capability-discovery-only Provider Tool adapter Protocol and a fail-closed handshake coordinator. The coordinator binds the trusted adapter/profile to the exact Session Provider, Model and provider fingerprint; rejects terminal/cancelled/expired Sessions; parses the Provider declaration as untrusted input; intersects it with the trusted profile and closed schema Registry; and returns a result bound to the Session ID and revision. Reuse requires a current matching Session revision. The interface deliberately has no Tool invocation method and creates no admission, dispatch, Operation, Action or Workspace authority.

Source commits: `f779ed1713a4cb963f24b92109fc7a2359730e25`, `072dc6f3bbeb27f23148063e29c279815e2f83be`, `685bafd47720c13e314a090da0055e628bd47e7e`. Regression test commits: `c349fff45389e05297f0a59e2ce8e35fe2618f28`, `5ce82799a8ecb35bd7df743afa1c884db6973609`, `cee64e78d9eb6d713cdd8a486e31102dd93e74ed`. Local focused tests, Ruff/format and compile validation have not been run; no PASS is claimed. No real Provider handshake, Computer Use operation or E2E was executed.

## 2026-11-30 — CU-A implementation-status clarification (SOURCE IMPLEMENTATION COMPLETE; ACCEPTANCE PENDING)

For implementation tracking, CU-A's defined code scope is Session domain/model, state machine, durable store, immutable identity and event ledger. These source components and their focused regression-test code are present on `main`; the final identity hardening also rejects control characters in non-null `workspace_id` (source: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; regression: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f`). Accordingly, **CU-A source implementation is complete**. This does not mean validation or operational acceptance is complete: the latest change has not been locally validated, and live macOS/TCC responsible-process attribution remains unproven. Keep those as separate pending gates. CU-B through CU-H remain separate implementation batches; no ADR-080 E2E or real Computer Use operation is authorized by this status clarification.

---

## 2026-11-30 — CU-A workspace identity validation hardening (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

`create_session_snapshot` now rejects control characters in a non-null `workspace_id`, in addition to enforcing its existing type, non-empty and length constraints. This keeps the durable Workspace identity field aligned with the control-character rejection already applied to Request, Conversation, Provider and Model identifiers. Added a focused regression test. Source commit: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; test commit: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f (corrected regression input)`. No tests, formatter, analyzer, macOS/TCC checks or Computer Use runtime operations were executed for this batch; developer-local validation remains pending. CU-A remains PARTIAL and CU-B remains BLOCKED; this is a narrow identity-validation improvement, not full CU-A acceptance.

---

## 2026-11-30 — Tokenizers upstream license evidence

Follow-up upstream license evidence: PyPI's tokenizers 0.23.3 release page declares Apache Software License and reports full provenance for all 24 release files; the upstream huggingface/tokenizers repository identifies Apache-2.0. The supplied wheel SPDX dump shows no bundled license file and no License / License-Expression value, but it did not print the recorded license_classifiers field. Therefore this is a missing wheel-local license-text / SBOM-metadata reconciliation item, not evidence that the project has no license. Verify the wheel's license_classifiers and retain the exact upstream v0.23.3 LICENSE text in the release notice inventory. References: https://pypi.org/project/tokenizers/0.23.3/ and https://github.com/huggingface/tokenizers/blob/main/LICENSE. PyPI's metadata does not by itself prove the wheel archive contains the license text.

---

## 2026-11-30 — Diffusers Mach-O dependency audit correction (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Developer-provided audit output showed 49 packages and 66 inspected arm64 Mach-O payloads, but the original dependency classifier treated every non-system otool -L entry as unresolved. That incorrectly conflated dylib self-identifiers (including Delocate /DLC/ IDs) with dependencies and did not resolve @loader_path or @rpath. The audit now records otool -D install IDs, omits only the leading matching self-ID from dependencies, extracts LC_RPATH, and resolves wheel-local @loader_path / @rpath references against extracted wheel payloads. Truly unresolved absolute paths remain blockers. Added focused regression tests for install-ID filtering, LC_RPATH, bundled loader/rpath resolution and unresolved absolute paths. Source/test commits: afc8ba22149b87f3df963e79a139eb6198b90b17, 99485adb4028df96c90d414d3e7b126598b59a65, ce0b81b0e4129274d1a25d15f5e288cdbab0cde0, 61cdc49abc099f6f9c3fcc30fe43beff4fd2f395, a7df5dbcaf5693a82e0f2051486e007c5a9ae701. Local revalidation and regenerated audit remain pending. No installable/signed candidate or MPS inference is claimed.

Canonical details: docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md; evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-11-30 — Local GGUF Computer Use tuning forwarding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The selected Local GGUF route in Desktop Local Chat and Computer Use now receives the effective settings from the existing Local AI Setup tuning store (`max_tokens`, `threads`, `gpu_layers`, `context_size`). The separate Computer Use operation target-resolution inference path is covered as well. Ollama remains isolated; direct callers without explicit tuning retain the established GGUF defaults. This is a bounded inference-configuration correction, not proof that `EMPTY_MODEL_RESPONSE` is resolved. Developer-local Flutter test/format/analyzer validation is pending.

Canonical details: `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/history/CHANGELOG.md`. No validation PASS is claimed.

## 2026-11-30 — Diffusers audit PyTorch license inventory bound (SOURCE + TEST COMMITTED; LOCAL REVALIDATION PENDING)

Developer-local audit output identified `torch-2.15.0.dist-info` with 61 license/notice files, exceeding the previous per-wheel cap of 32. Raised that count ceiling to 128 while retaining the 2 MiB license-byte bound and all other archive/wheel/member limits. Added regression coverage for acceptance of 61 files and rejection of 129; the new test also fixes its nested-context Ruff pattern. Source commit: `c211efc24a795f00612d318da7d1dc6c6d8097f7`; test commit: `930be3769f3b8e1f2d28cb462ef7ec0c5976787a`. Local validation and the audit CLI rerun remain pending. A larger inventory ceiling is not license approval; inspect the emitted license paths and hashes. No signed or installable runtime and no MPS inference are claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## 2026-11-30 — Diffusers audit license-file limit diagnostic (SOURCE + TEST COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported audit CLI rejected the current wheelhouse with `wheel_license_file_count_limit` after 12 focused tests and targeted Ruff passed. The per-wheel bound remains 32. Added bounded diagnostic context identifying the wheel dist-info directory and observed/allowed count, plus a regression test for 33 license/notice files. Source commit: `b80d612b7c9b26143c5eed5ccc31dff171ace19a`; test commit: `b0e81b2d67318adcdf186deae834c7013bbf4096`. Rerun local validation and the audit CLI before deciding whether the observed wheel contents are legitimate and whether any policy change is justified. No supply-chain audit output, installable candidate, signed release or MPS inference is claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## Current project note — FLUX Chat image loader correction (2026-11-30)

The Chat image loader is corrected to align with the conversation direction (RTL right / LTR left), with stronger visible wave motion. Progress uses the selected FLUX model's MLX-Gen runtime events: normalized progress or step / total_steps when progress is omitted. Desktop immediately reads request-scoped progress and then polls every 350 ms. Progress remains monotonic and reaches 100 only after successful transient asset registration.

Implementation: `75f4d565c7e61458967d90f0f135961439319faa`, `f5169839f97f18c70008b897dce4352bc815093b`, `f866bbbad89bd4e751dd19827c97bf4bf85753da`. Regression source: `6ccc51a90ba0c31eb76791e5b090b808a130a3c1`, `650e224f2a7d4c04aa3c9a7d18b7eb7acd24c890`, `a2c40055778d7530bdb9ecd71889e827ccca7d0e`.

Canonical details:
- [Project Context](docs/00_PROJECT_CONTEXT.md)
- [ADR-125 — FLUX/MLX-Gen Image Progress](docs/architecture/ADR-125-mlxgen-image-generation-progress.md)
- [Multimodal Chat Contract](docs/protocols/MULTIMODAL_CHAT_CONTRACT.md)
- [Conversation Visual Acceptance](docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md)
- [Validation Log](docs/history/VALIDATION_LOG.md)
- [Changelog](docs/history/CHANGELOG.md)

Developer-local validation and macOS visual acceptance remain pending; no PASS is claimed.

---

## 2026-11-30 — Diffusers audit test lint correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported focused test suite passed 12 tests, but targeted Ruff found two style findings in the new audit test: import ordering (`I001`) and nested context managers (`SIM117`). Corrected the import order and combined the context managers in test-only commit `9920de5be990af0b6d49da04b8d3601f42146110`. The corrective version still requires developer-local rerun of tests, Ruff, compileall and diff-check. The audit CLI has not been rerun. No supply-chain audit output, signed candidate, installable runtime or MPS inference is claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse supply-chain audit tooling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a dedicated non-installing audit tool and regression tests for the generated macOS arm64 / CPython 3.14 Diffusers wheelhouse. The tool cross-checks the archive against the builder audit and pip resolver report, validates each wheel's digest/size/tag/METADATA, emits a package-level SPDX 2.3 SBOM and license-file hash inventory, and inventories Mach-O dependencies/architectures with macOS inspection tools where available. It deliberately does not execute package code and always reports the result unsigned, publisher-unverified and non-installable. Human license and native dependency review remain mandatory.

The developer-reported target-host builder has produced a 49-wheel archive (194,603,389 bytes; SHA-256 `49ba2594841599476f8fb45dd40c7ec985d06a7e1ae40444d0d29add8780aec3`). The first developer-local audit validation failed: one test exposed uninitialized aggregate counters and Ruff reported import/shebang/condition issues. These were corrected in source commit `ac4a20acdd27194ab7844f373cc6c8804aeca57f`, with an aggregate-entry-limit regression in `ce5bf7d5826691775fad32047b95e640794efaaa`. Corrective local validation is pending; only after it passes should the SBOM/native audit be generated and upstream provenance reviewed. Do not run offline installation smoke until this review is complete. No signed Manifest v2, installable candidate, Runtime activation, MPS inference or CogVideoX macOS execution is claimed.

Canonical details: `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`; evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.

---

## 2026-11-30 — Diffusers wheel root METADATA selection (SOURCE + REGRESSION TEST COMMITTED; TARGET BUILD PENDING)

Developer-local validation on the preceding diagnostic build: 7 focused wheelhouse tests passed; targeted Ruff reported all checks passed; targeted compileall completed without diagnostics. The next real build rejected `setuptools-84.2.1-py3-none-any.whl` because the verifier counted 13 `*.dist-info/METADATA` paths. Inspection of the ZIP structure diagnostic shows the verifier incorrectly counted nested vendored-package metadata as if each were the wheel's own metadata. The wheel format's canonical distribution metadata is the single top-level `{distribution}-{version}.dist-info/METADATA`; nested vendored dist-info trees must not count toward that cardinality. The verifier now selects only a two-component archive path with a top-level `.dist-info` directory and `METADATA` filename. Tests cover both acceptance of nested vendored metadata and rejection of multiple top-level metadata files. No size/count security limits were relaxed, and no wheel code was executed. Re-run focused validation and the target-host build; no completed wheelhouse is claimed yet.

---


## 2026-11-30 — Diffusers wheel metadata rejection diagnostics (SOURCE + REGRESSION TEST COMMITTED; TARGET BUILD PENDING)

A developer-run target-host build reached downloaded-wheel verification and was rejected as `diffusers_wheel_metadata_invalid`. The previous error omitted the wheel filename and the measured ZIP/METADATA values, so it did not identify which structural bound failed. The verifier now includes bounded diagnostic fields: wheel filename, ZIP entry count, number of METADATA members, up to five METADATA sizes, and the applicable limits. It does not relax any validation bound or execute wheel contents. Added a regression proving that multiple METADATA members are rejected with an actionable count. A successful target wheelhouse build is not yet established; rerun the builder after pulling the fix and report the exact diagnostic if another rejection occurs.

## 2026-11-30 — Computer Use Local GGUF model eligibility (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Desktop Computer Use selection now admits explicitly selected Local GGUF models as well as Local Ollama for text-only proposal generation. This uses the existing exact GGUF inference route and its request/provider/model correlation envelope. GGUF remains text-only and is not eligible for screenshot/visual inference. API Provider eligibility remains restricted to exact typed-adapter allowlisted protocol/model pairs. Unknown local adapters and unselected Providers remain rejected; no fallback or substitution is performed.

Focused policy regression coverage was added. Developer-local Flutter test, Dart formatting and scoped analyzer validation remain pending; no PASS or Computer Use/TCC E2E acceptance is claimed. Implementation and documentation history: `docs/history/CHANGELOG.md`; focused UI contract: `docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md`.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse builder validation checkpoint

The developer-reported initial focused test run passed 6/6 tests; compileall and `git diff --check` completed without diagnostics. Ruff identified two style findings, both corrected in source commit `d0efd9a2f5c92ab2f712a0940911f46348797292`; post-fix local revalidation remains pending. The target-host build was interrupted during `pip download`, so no completed wheelhouse is claimed. Native-library closure, SBOM/licenses, publisher provenance review, offline installation, signed Manifest v2 and production trust configuration remain open.

Canonical details: [Project Context](docs/00_PROJECT_CONTEXT.md), [Diffusers Dependency Audit](docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md), [Validation Log](docs/history/VALIDATION_LOG.md).

---

## Current project note — Chat image-generation loading experience (2026-11-30)

The Chat image-generation loader now follows the supplied black-screen blue dot-matrix reference and displays actual MLX-Gen runtime progress. Backend progress is request/conversation scoped; Desktop polling is cancelled on terminal paths. 100% is shown only after successful transient asset registration. The implementation and regression tests are committed on `main`; developer-local validation and macOS visual acceptance remain pending.

Canonical details:
- [Project Context](docs/00_PROJECT_CONTEXT.md)
- [ADR-125 — Image Generation Progress](docs/architecture/ADR-125-mlxgen-image-generation-progress.md)
- [Multimodal Chat Contract](docs/protocols/MULTIMODAL_CHAT_CONTRACT.md)
- [Conversation Visual Acceptance](docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md)
- [Validation Log](docs/history/VALIDATION_LOG.md)
- [Changelog](docs/history/CHANGELOG.md)

Latest implementation/test commit: `2e7512a0edee2cb5054cc9ee20a5bcb4442c24cd`.

---

## 2026-11-30 — ADR-080 CU-A Session enumeration hardening locally validated

The Session Store no longer uses path-based globbing or existence checks for Session discovery and maintenance. Capacity counting, request lookup, generated-ID collision checks, expiry and interrupted-session recovery now enumerate via verified directory descriptors; entry metadata checks do not follow symlinks and reject non-regular files. Added regression tests for snapshot/event directory symlink replacement and symlinked Session-file entries.

Developer-reported local macOS validation: **56 passed in 0.40s**, targeted Ruff **All checks passed!**, targeted compileall and `git diff --check` completed without diagnostics. One non-blocking AnyIO `PytestRemovedIn10Warning` remains. The exact tested checkout SHA was not supplied. Source commits: `c56d91c5d829a9ffc5af334e79b460699a3da959`, `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`; test commit: `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.

This is focused validation only. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete. Full commands and evidence boundaries: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — Diffusers macOS arm64 / CPython 3.14 dependency audit (ROOT CANDIDATES ONLY)

Official PyPI/upstream release evidence now identifies the proposed root candidates `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`, and conditional `torchvision==0.29.2`. The dedicated audit is `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`. This is not a complete dependency lock: no transitive closure, native-library audit, wheelhouse, SBOM, offline install or signed release has been produced. PyPI reports no provenance for the selected torch, torchvision and accelerate files; PyTorch 2.15 requires macOS 15+ for MPS.

The existing signed Manifest v2 offline installer and target-specific host-tag validation remain the only approved package path. The checked-in macOS runtime acquisition config remains empty; no placeholder signing/trust values were introduced. The CogVideoX MYAGENT adapter remains Linux x86_64 CUDA-only. macOS MPS video generation, runtime activation/readiness and Chat delivery are not enabled. See the roadmap, ADR-124 and Video Generation / Runtime Package Installation contracts for the exact release gates.

---

## 2026-11-30 — Diffusers Desktop macOS target review gate LOCAL VALIDATION PASS

Developer-reported local validation after `git pull --ff-only origin main` (pull completed as a fast-forward):

- `flutter test test/services/runtime_install_target_policy_test.dart` — **PASS: 4 tests**.
- `flutter analyze lib/screens/native_inference_screen.dart lib/services/runtime_install_target_policy.dart test/services/runtime_install_target_policy_test.dart` — **PASS: No issues found**.
- `git diff --check` — **PASS: no diagnostics**.
- Dart format was intentionally not run; it was not needed for this validation checkpoint.

This validates the Desktop Diffusers target policy, including Linux x86_64 CUDA and macOS arm64 Metal host/manifest tuple acceptance, with Intel macOS, CPU fallback, Linux CPU, Windows and malformed targets rejected. Combined with the separately recorded 70 passing Backend tests, targeted Ruff and compileall, the Backend + Desktop source-validation slice is PASS.

This does not validate the actual signed Diffusers wheelhouse, offline package installation, runtime activation/readiness, MPS inference, CogVideoX generation or Chat delivery. Those remain release/runtime gates.

---

## 2026-11-30 — ADR-080 CU-A Session storage directory anchoring (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

Session Store now binds lock, event-ledger and snapshot operations to verified directory descriptors. The store captures device/inode identity for the storage root and its sessions/events directories, reopens each directory with no-follow directory-only flags, verifies identity, and performs file access, snapshot publication/cleanup and fsync relative to the verified descriptor. Directory permissions are applied through descriptor-based `fchmod`. Replacing a storage subdirectory with a symlink or a different directory now fails closed.

Regression coverage includes event/snapshot directory symlink replacement, attempts to read/write through replaced paths, and replacement with a different real directory. Source commits: `dc76def38cd680134469b003a758af8b4c1cd000`, `95204e5eadf113177873140b502a8047b2d05f18`, `3d5912e64a43a9a10b206292b8145e9933690ca9`; test commits: `dcaf84586906d7a5b4bbf1225a99c8e4783752ef`, `4c74d77db45c98e7643ee7ffab68fa631bac6124`, `c501c8ba17462a6a8afc3abe3d3018b6c77fbd08`.

Developer-local validation is pending. CU-A remains PARTIAL; live macOS/TCC responsible-process attribution remains unproven; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

---

## 2026-11-30 — Diffusers Desktop macOS review gate (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop standalone Diffusers review affordance and post-review candidate filter were still Linux/CUDA-only after Backend admitted Apple Silicon Metal. Fixed both to accept `linux/x86_64/cuda/generic` and `darwin/arm64/metal/macos-arm64`, while rejecting Intel macOS, CPU fallback, Linux CPU and Windows. Added pure policy tests. Commits: `dc75f64d`, `08f87fd0`, `e8a848b4`, `28ff7023`, `e54bbf9a`, `d6219dec`. Local Flutter test/format/analyzer validation remains pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-30 — VG-01.2 Diffusers macOS arm64 target locally validated

Developer-reported local macOS 27.2.1 / arm64 / CPython 3.14.6 validation passed: 70 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`. The corrected Ruff/compileall commands use `runtime_manifest_v2_installer.py`, which is the actual wheelhouse installer implementation. The exact tested Git SHA was not supplied.

This closes focused source validation for the Diffusers `darwin/arm64/metal/macos-arm64` package-review target while retaining Linux x86_64 CUDA. It does not establish a real signed wheelhouse, offline installation, activation/readiness, MPS inference, CogVideoX execution or Chat delivery. Next: exact dependency closure and immutable macOS wheelhouse audit. Evidence: `docs/history/VALIDATION_LOG.md`; roadmap: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---

## 2026-11-30 — ADR-080 CU-A LF-only Session event-ledger separator locally validated

Developer-reported local Backend validation for the Session Store, Task Session lifecycle and Provider interaction correlation suites: **50 passed, 1 AnyIO PytestRemovedIn10Warning, 0 failures (0.37s)**. Exact terminal output was supplied by the developer. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`.

This validates the strict LF-only event-ledger record separator change and CRLF rejection regression. It remains focused regression evidence only. CU-A remains PARTIAL; live macOS/TCC responsible-process attribution remains unproven; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-30 — Diffusers Apple Silicon offline package target (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The signed Diffusers CPython wheelhouse candidate gate now accepts `darwin/arm64/metal/macos-arm64` for Apple Silicon with positive Metal detection, while retaining the existing `linux/x86_64/cuda/generic` target. The change reuses the existing signed Manifest v2 candidate, exact-host wheel-tag checks, one-time consent, offline managed installer and inactive Registry lifecycle. Intel macOS, macOS CPU/generic and Windows remain unsupported by this Diffusers package rule.

This is package review/offline-install eligibility only. The CogVideoX adapter remains Linux x86_64 CUDA-only; no macOS MPS inference, activation/readiness, production release admission or real installation is claimed. Exact macOS PyTorch/Diffusers dependency pins, complete immutable wheelhouse, provenance, license/SBOM, signed probes and release trust/replay configuration remain open. Developer-local macOS validation is pending; see the VG-01.2 section in the roadmap and the ADR-124 contract update.

---

## 2026-11-30 — ADR-080 CU-A strict Session event-ledger record separators (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

Review found that `bytes.splitlines()` treats CRLF and other ASCII line-boundary bytes as record separators, although the durable Session ledger is emitted as LF-delimited canonical records. This could accept a ledger using non-contract record delimiters during replay. The reader now splits only on LF and rejects raw carriage returns in records; JSON-escaped control characters remain valid. Added a regression that converts the ledger terminator to CRLF and requires fail-closed rejection.

Source commit: `7eefef8ca854ef9d1af3abe1eca504e063715592`; test commit: `50c6c6b945b98df95e815e853d7c1855235b9e2d`. Focused local validation is pending. CU-A remains PARTIAL; live macOS/TCC responsible-process attribution remains unproven; CU-B remains BLOCKED; ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-30 — ADR-080 CU-A Session snapshot nesting recovery locally validated

Developer-reported local Backend validation for the three focused suites (Session Store, Task Session lifecycle and Provider interaction correlation): **49 passed, 1 AnyIO PytestRemovedIn10Warning, 0 failures (0.36s)**. Exact terminal output was supplied by the developer. Validation Log entry: `docs/history/VALIDATION_LOG.md`, commit `10923dbef8e41c231563714f8a9b1cdb68b2e816`.

This confirms the added 1,100-level nested Snapshot regression: the bounded-depth parser rejects the malformed Snapshot and restores the canonical Snapshot from the validated append-only event ledger. It is focused local regression evidence only. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-30 — ADR-080 CU-A Session JSON nesting validation and snapshot recovery

Developer-reported local Backend validation for `tests/test_computer_use_session_store.py`, `tests/test_computer_use_task_session_lifecycle.py` and `tests/test_session_provider_interaction_correlation.py`: **48 passed, 1 AnyIO PytestRemovedIn10Warning, 0 failures (0.37s)**. Exact output was supplied in conversation. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md` (commit `e429c9657ec2ada2c1eef05e7d7cde4798c57a61`).

Follow-up CU-A hardening: the Session snapshot recovery parser now applies the same maximum JSON container nesting depth (64) as the append-only event ledger before decoding. A deeply nested or otherwise malformed snapshot is treated as invalid and reconstructed from the authoritative validated event ledger. Added regression coverage for a 1,100-level nested snapshot. Source commit: `2db66b6b0a863df222c35daaabc2b5d1049c9444`; test commit: `2cbe41e44bfb202ecbefd27dd7f8c68d20638453`. **Local validation of this follow-up is pending**; do not claim PASS yet.

The focused 48-test result is not full CU-A acceptance. Live macOS/TCC responsible-process attribution remains unproven; CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete.

## 2026-11-29 — Diffusers managed package path (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine card now exposes a standalone signed-package review without requiring a selected model. Backend admits only a signed CPython wheelhouse candidate for `linux/x86_64/cuda/generic`, with exact host Python minor, complete provenance and signed probes. Approval reuses the existing consent/install-operation/managed-installer/Registry lifecycle; the Runtime remains inactive after installation.

The Runtime Manifest draft builder now derives wheel project/version/filename, target tags, sizes and SHA-256 from an actual wheelhouse archive and declares the venv executable as a generated platform launcher. The installer rechecks wheel tags on the host and remains offline-only. The manifest contract also binds aggregate wheel bytes to the archive and archive-plus-venv size to the 16 GiB total limit. Signed Python environment ceilings are 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed size; Direct Upstream OpenVINO/MLX-LM bounds are unchanged.

No exact Diffusers/PyTorch CUDA dependency lock, complete wheelhouse, license/SBOM, signed release artifact, trust/replay configuration or release-owned probes are admitted yet. The packaged runtime acquisition configuration is still empty, so no production installable Diffusers candidate or live installation is claimed. CogVideoX execution remains Linux x86_64 CUDA only; macOS/MPS/CPU and video Chat delivery are not enabled.

Source commits: `aefe01e3`, `71492b74`, `eb43ce8c`, `346f4079`, `9d90d12b`, `fc504929`, `c5ae2445`, `6a035e6a`, `8350df98`, `382f855d`, `e4be7348`, `febe7f80`, `841b0041`, `9a3c3651`, `55e112a2`, `11d5b791`, `dde05634`, `795f5282`; subsequent Linux NVIDIA probe, CUDA-target, API/UI gating, regression and documentation commits are recorded in Git history.

Normative details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/architecture/ADR-124-video-generation-runtime-chat.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---

## 2026-11-29 — VG-01.1 ComfyUI immutable source audit (PARTIAL; NO RUNTIME ADMISSION)

Pinned the first ComfyUI source candidate to official release `v0.46.4`, immutable upstream commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`. Reviewed its release requirements, Python metadata, Apple Silicon install guidance, GPL-3.0 license and the published `comfy-aimdo==0.6.0` / `comfy-kitchen==0.2.41` wheel inventories. The current MYAGENT ComfyUI adapter remains Linux x86_64 CUDA + safetensors + T2I only.

The source audit found that the ComfyUI release leaves torch/torchvision and multiple dependencies unpinned, directs Apple Silicon users to a recent PyTorch nightly, and that the two ComfyUI native-acceleration packages publish no macOS arm64 native wheels for the selected versions. A pure-Python wheel exists for each, but fallback execution has not been proven. Exact CPython 3.14 macOS arm64 dependency closure, PyTorch artifact identity/digests, total wheelhouse/installed size, native dylib closure, complete dependency licenses/SBOM and MPS/core-node smoke remain open. Therefore this is source selection only, not Runtime installability or video support.

Next: freeze and verify the complete immutable wheelhouse under the existing signed Manifest v2 lifecycle, then run an isolated CPython/MPS/core-node feasibility smoke without modifying the active project `.venv`. Diffusers and stable-diffusion.cpp audits also remain open. No validation-log PASS, Runtime installation, activation, readiness, video generation or Chat delivery is claimed.

Details: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md` and `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`.

---

## 2026-11-29 — VG-01 generic signed Python wheelhouse provisioning locally validated

The generic signed CPython wheelhouse provisioning slice passed developer-local validation: 108 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`. Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`; roadmap status is updated in `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`. This does not establish an actual ComfyUI/Diffusers/PyTorch wheelhouse installation, Runtime activation/readiness, macOS video generation or Chat delivery. The focused installer tests mock subprocess execution. Next: source-specific release audit and a complete immutable signed wheelhouse, without online pip resolution.

---

## 2026-11-29 — VG-01 initial hardware-family-neutral host target implementation

The Runtime target contract is explicitly an OS/CPU/backend/ABI family, not a device-model selector. Regression tests now cover M1/M2/M3/M4 Apple Silicon resolving to one shared target under a positive Metal probe and Intel macOS resolving separately. Source commit: `b8a67167`; test commits: `e923d9f8`, `6fda1ad0`, `30c22246`. Local validation is pending. This foundation does not install Diffusers/PyTorch or establish macOS video execution; generic signed Python dependency-closure provisioning remains the next implementation slice.

---

## 2026-11-29 — VG-01 hardware-family-agnostic Runtime installation principle

ADR-124 is clarified: engine installers must be reusable across all host generations/architectures actually supported by the exact upstream engine and dependency versions, not hard-coded to the developer's current device (for example M4-only). A versioned host compatibility matrix and generic resolver select the exact build/dependency closure at install time using OS/version, CPU architecture, ABI and accelerator/backend. On macOS this includes supported Apple Silicon generations such as M1/M2/M3/M4 where the same upstream target is valid, and Intel only where upstream still supports it. This is not universal compatibility; unsupported or unverified tuples fail closed. Hardware discovery informs compatibility only and does not replace trust, consent or installation gates. Normative details are in the Video Generation Runtime and Chat Contract section 3.2 and the VG-01 roadmap.

---

## 2026-11-29 — Root-level managed GGUF inspection: local validation follow-up

Developer-local focused Backend pytest passed: `93 passed, 1 warning, 20 subtests passed`. The scoped Ruff command initially reported one remaining I001 import-order finding in `_register_local_computer_use_request`; the import block has been corrected in source commit `d27252e6`. Post-fix Ruff and pytest reruns are pending. `git diff --check` was clean. Existing local modifications under `backend/data/requests/` and untracked `data/` were reported and must remain untouched. No Wan Runtime installation or inference support is claimed.

---

## 2026-11-29 — Root-level managed GGUF architecture inspection (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The repeated Wan-to-llama.cpp misroute was caused upstream of Desktop's resolver. Root-level `.gguf` files in `GET /models` were listed by extension only and never passed through the bounded GGUF metadata parser; only nested package GGUF artifacts received `metadata.architecture`. Root-level inventory now parses GGUF metadata and exposes the exact `general.architecture` value in both `architecture` and `metadata.architecture`. Invalid/uninspectable files remain visible without inferred architecture or runnable status. A Backend API regression fixture uses `WanTransformer3DModel` and asserts the inventory returns that architecture.

Source commit: `97e9dc49`; Backend regression test: `6bee5133`. Developer-local focused pytest/Ruff/compileall and root diff-check are pending. No local PASS, Wan engine installation, or Wan inference support is claimed.

---

## 2026-11-29 — Prevent Wan GGUF misrouting when task metadata conflicts (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

A developer-reported runtime regression showed Wan 2.2 being presented with the legacy `llama.cpp-cli` engine despite the prior architecture-aware resolver. Source tracing identified the precedence defect: a generic/stale `text_generation` task returned before the resolver examined a recognized video architecture. The resolver now checks recognized GGUF video architectures first; Wan-family architecture can resolve only to the catalogued `video_generation` Runtime mapping, while other recognized video families remain unresolved. This video-architecture veto applies even when task metadata says `text_generation`. Ordinary GGUF text models retain the legacy llama.cpp route, and format-only GGUF remains ambiguous.

Source commit: `377d9661`; conflicting-task regression tests: `7e03dc9e`. Developer-local Flutter tests, formatter, analyzer and root diff-check are pending. No local PASS or executable Wan Runtime support is claimed.

---

## 2026-11-29 — Restore Downloaded Models GGUF engine routing and focus handoff (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

The Downloaded Models resolver preserves the legacy `GGUF` → `llama.cpp-cli` handoff when task metadata is absent, while explicit task metadata continues to take precedence except where a recognized GGUF video architecture vetoes the generic text route. Recognized Wan-family GGUF architecture metadata resolves to the catalogued `stable-diffusion.cpp` video mapping; other recognized video architectures remain unresolved until an exact engine mapping is admitted. The base format-only resolver remains ambiguous for GGUF. Desktop reads architecture from both GGUF parser metadata and Hugging Face model metadata. The previous focus/scroll/orange-card path is restored whenever a unique Runtime ID is resolved; unresolved models continue through the existing Runtime Discovery path.

Source commits: `d4a681d4`, `57c7dd4c`; resolver regression tests: `c89bf652`; focus/scroll regression test and catalog-count correction: `1ac05eb0`. The original local focused Flutter tests (21/21) and scoped analyzer passed before this follow-up. The new conflict regression still requires local validation. No new local PASS is claimed.

---

## 2026-11-29 — VG-01 model-agnostic video Runtime and Chat contract registered

Registered ADR-124 and the normative Video Generation Runtime and Chat Contract. The batch covers official installability/host audit for Diffusers, ComfyUI and stable-diffusion.cpp; source-specific typed video adapters; existing managed Runtime provisioning/consent/activation boundaries; complete model component packages; exact model-to-Runtime resolution; typed Backend video dispatch and cancellation; a video-specific Chat asset lifecycle; and Desktop Add Model/Composer/transcript integration. This is model-agnostic, not Wan 2.2-only. Current implementation gaps remain: CogVideoX T2V is limited to pre-provisioned Linux x86_64 CUDA and is not Chat-asset integrated; ComfyUI currently has a T2I adapter only; stable-diffusion.cpp has a GGUF/video catalog mapping but no accepted managed video Runtime path. Implementation has not started and no tests were run for this documentation registration. See `docs/architecture/ADR-124-video-generation-runtime-chat.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---
## 2026-11-29 — Installed Runtime inventory restart recovery (BACKEND TESTS PASS; RUFF FOLLOW-UP PENDING)

Developer-reported Backend pytest: 42 passed and 15 subtests passed; compileall completed without diagnostics. Ruff identified two I001 import-order findings, now corrected in commits `3d86f0d0` and `349df369`; post-fix Ruff rerun is pending. Desktop Flutter tests, formatter/analyzer, diff-check and live restart verification remain pending.

## 2026-11-29 — Installed Runtime inventory restart recovery (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

A restart-state defect was traced to Desktop using the optional fail-closed Runtime Activation status endpoint as the source of Installed labels. The durable ManagedRuntimeRegistry is independent of activation trust/probe composition. A read-only authenticated inventory endpoint now exposes runtime IDs/versions directly from that registry, and Desktop reloads it on screen startup. Activation remains separate and fail-closed. Backend/Flutter regression tests are committed. Inventory failures now render as unavailable rather than not-installed and suppress Install until a successful read. Local validation and a live restart check are pending. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — llama.cpp official archive symlink compatibility (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

The developer verified the exact `b12846` macOS arm64 archive against the GitHub-published SHA-256. Its 18 symlink entries are relative dylib version aliases, not hard links or special files. The TAR extractor now permits only safe in-root relative symlink chains that resolve to an archive-contained regular file and materializes each alias as an independent regular file in private staging. Escaping/missing/cyclic targets, hard links, special files and ZIP symlinks remain rejected; expanded-size accounting includes materialized copies. Regression tests were added. Source commit: `a048dae5`; test commits: `f13fe2d2`, `8f24ff84`, `0ce7db4a`; contract update: `57ee1c91`. Local focused pytest/Ruff/compileall/diff-check and a fresh managed installation remain pending; no Runtime installation, activation or inference success is claimed.

## 2026-11-29 — llama.cpp upstream download failure diagnostics (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

A fresh `b12846` install operation failed with `RUNTIME_UPSTREAM_DOWNLOAD_FAILED`. The previous downloader collapsed HTTP transport and local filesystem exceptions into one public reason, preventing diagnosis from the durable operation record. The downloader now maps those failures to bounded safe categories without exposing exception text, URLs, paths or response bodies; partial-file cleanup remains in place. A connection-failure regression test checks category propagation and cleanup. Source commit: `d69f9bba`; test commit: `6d38c0f2`. Developer-local pytest/Ruff validation is pending. No live download or installation success is established.

## 2026-11-29 — llama.cpp archive rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The fresh b12845 operation returned `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`. Repository inspection found that the native installer wrapped all `LlamaCppArchiveError` reasons in this generic code, preventing the provider's existing safe reason-code propagation from exposing the actual validator failure. The installer now preserves only bounded ASCII `llama_cpp_archive_*` codes and continues suppressing arbitrary exception details. A regression test covers the propagation boundary and confirms no Runtime is registered/published on rejection. Local focused tests/Ruff and a fresh live install remain pending. No extraction security check was relaxed; the exact b12845 rejection remains to be identified from the next operation.

## 2026-11-29 — llama.cpp diagnostic test isolation correction

The first local validation of safe install-error propagation found one failing regression test because it reused a single approval fixture for a success invocation and then a second failure invocation. The second invocation correctly stopped at candidate revalidation (`RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL`) before reaching the mocked installer failure. The test was split into independent success and failure fixtures, and the reported Ruff import-order/nested-context findings were addressed. Test commits: `747fea93`, `1e6b1a8a`. Rerun focused pytest and Ruff locally; validation is still pending.

## 2026-11-29 — llama.cpp installation diagnostic propagation

A new failed operation returned `0/1` with generic `RUNTIME_INSTALL_FAILED`. Source inspection shows `total=1` is emitted at the beginning of either archive extraction or publication, but the terminal operation record overwrites the stage, so the exact checkpoint cannot be determined from that old record. The provider previously hid nested installer reason codes after consent; it now preserves allowlisted safe codes and the operation manager validates/persists them without exposing exception text or paths. Regression tests were added. Source commits: `e09949d6`, `f7065e01`; test commits: `311bcd81`, `f37e4a4c`. Local validation and a new live install are pending. A fresh review/approval is required because the prior approval was consumed.

## 2026-11-29 — Stale llama.cpp failure no longer restored as current card activity

Desktop startup recovery now restores only non-terminal runtime install operations. A durable `failed`/`cancelled` result from a previous session is no longer displayed as current installation activity before a new Install action; completed results refresh installed-runtime state without stale progress UI. Current-session failures remain visible, and backend operation history is retained. Source commit: `b7896055`. Focused Flutter tests/format/analyzer are pending; no PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp post-download install failure

The reported operation completed the full 16,960,956-byte download but failed before extraction. Root cause in source: the archive installer emits `extracting` and `publishing` progress stages that were missing from the durable operation manager allowlist. The first `extracting` checkpoint raised `invalid_runtime_progress_event`, which was normalized to `RUNTIME_INSTALL_FAILED`. Both stages are now allowed and a regression test covers extraction/publication progress. Commits: `a772ba26`, `54ba7874`. Await local test results and a new install attempt; installation is not yet confirmed.

## 2026-11-29 — llama.cpp release metadata size limit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The GitHub release-list JSON response ceiling was raised from 2,000,000 bytes to 16 MiB after the 30-release lookup exceeded the former limit. The response remains streamed and strictly bounded; archive download and extraction protections are unchanged. Regression tests cover a 3 MiB valid response and rejection above 16 MiB. Local validation and live release review remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp upstream review diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The generic `LLAMA_CPP_DIRECT_UPSTREAM_REVIEW_UNAVAILABLE` response was traced to an exception wrapper inside the llama.cpp provider that hid the upstream resolver's safe reason code. The provider now preserves safe upstream error categories, and the GitHub release resolver distinguishes rate limiting, access denial, missing endpoints, HTTP status failures, timeouts, network errors and invalid release payloads. Regression tests were added. Local validation of this batch and a live release review remain pending; no installation success is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp card review failure visibility

The runtime-scoped review now preserves safe prerequisite failure codes instead of silently returning no direct candidate when managed storage or the measured macOS arm64/Metal target is unavailable. The consent API carries those sanitized codes to Desktop, and the standalone card displays errors even when no model runtime is focused. The developer's 57 focused pytest passes were recorded before this diagnostic patch; post-patch validation and a live release review remain pending. No download/install success is claimed. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp Direct Upstream native installation source committed (LOCAL VALIDATION PENDING)

A native archive installation path is now implemented on `main` for the official `ggml-org/llama.cpp` macOS arm64 Metal release. It follows the MLX-LM provisioning architecture at the lifecycle level—server-owned candidate review, exact one-time consent, revalidation, bounded upstream acquisition, source-specific installation, inactive Registry publication—while using llama.cpp's own GitHub release archive rather than Python wheels. TAR.GZ/ZIP extraction rejects traversal, duplicate paths, links/special files and resource-limit violations and requires exactly one executable `llama-cli`. Its Mach-O header must include arm64 and the Registry stores the exact upstream asset URL/size.

Provenance is `direct_upstream_release`; Manifest v2 fields are not synthesized. GitHub publisher SHA-256 is checked when supplied; without it, the local digest is not publisher authentication. Desktop trust messaging is updated. The standalone llama.cpp engine-card review now prefers the direct official release candidate and falls back to the signed candidate when no direct release candidate is available. Source commits: `df0d8550`, `27b1602d`, `f3deb3a1`, `824fe5d2`, `ab0d14f2`, `1f42067a`, `1aec15fe`. Regression tests are committed; local pytest/Ruff/compileall/diff-check are pending. The Runtime remains inactive; activation/readiness/inference are separate gates. See `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — compileall and diff-check PASS

From the repository root, the developer ran `test -d backend/scripts && test -d backend/tests && python -m compileall -q backend/scripts backend/tests && git diff --check && echo "VALIDATION_OK"`. The command reached `VALIDATION_OK` without diagnostics. Record compileall and diff-check as PASS. Native macOS build, Mach-O audit, CLI smoke, signed release trust, managed installation, activation/readiness, and inference remain separately unverified.

## 2026-11-29 — compileall/diff-check working-directory correction (PENDING)

The latest attempt ran from repository root with incorrect `scripts`/`tests` paths and used `git -C .. diff --check`, which executed outside the repository. Neither validation passed. Correct command from repository root: `test -d backend/scripts && test -d backend/tests && python -m compileall -q backend/scripts backend/tests && git diff --check && echo "VALIDATION_OK"`. Focused tests (21/21) and Ruff remain PASS.

## 2026-11-29 — compileall command path follow-up (PENDING)

The developer's second compileall invocation ran from `backend/` but used `backend/scripts` and `backend/tests`, which do not exist relative to that working directory. The printed `VALIDATION_OK` is not accepted as compilation evidence. Correct rerun from the current `backend/` directory: `python -m compileall -q scripts tests && git -C .. diff --check && echo "VALIDATION_OK"`. Focused tests (21/21) and Ruff remain PASS; compileall remains pending.

## 2026-11-29 — llama.cpp audit test local validation update (TESTS + RUFF PASS; COMPILEALL PENDING)

After pulling `a360e9d714335a08a3b6e4086892759aa18e7376`, the developer reported 21/21 focused pytest tests passing and targeted Ruff passing. The run emitted one third-party AnyIO deprecation warning. The compileall invocation from repository root referenced `scripts` instead of `backend/scripts` and reported `Can't list 'scripts'`; rerun with repository-relative paths is pending. `git diff --check` emitted no diagnostics, but its exit status was not captured separately. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp audit test Ruff correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The recursive-submodule rejection test now uses a single parenthesized `with` statement, resolving the reported Ruff SIM117 pattern. Source commit: `dc4c5e7591b4b24ac4e6bc305a7e12a52b8a3040`. The developer's 21 focused tests passed before this lint-only change; post-fix tests, Ruff, compileall and root diff-check remain pending. No validation PASS is claimed for this correction. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

## 2026-11-29 — llama.cpp independent release audit evidence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The independent archive audit now records the exact recursive Git submodule status in schema v2 and rejects uninitialized/mismatched/conflicted submodule states. Tests cover both evidence capture and fail-closed rejection. The native macOS release runbook's malformed escaped code fences and line continuations were repaired and its target instructions consolidated.

Implementation commits: `860631d5`, `611fd69c`, `9b5f0563`; runbook correction: `c1edf3a9`. Local focused tests, Ruff, compileall and diff-check remain pending. The audit does not prove source-to-binary linkage, provenance, signature or Runtime trust. The native build, signed Manifest/trust/replay configuration, managed installation, activation/readiness and GGUF inference remain unverified. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp builder local validation PASS

Developer-local validation after pulling `68505255` passed: 19 focused Backend tests, Ruff (`All checks passed!`), `compileall -q`, and root `git diff --check`. The corrected builder and tests are covered. Next engineering gate is the actual native macOS build, standalone report review, archive/Mach-O audit and CLI smoke test. This does not establish signed release trust, managed in-app installation, activation/readiness or inference.

## 2026-11-29 — llama.cpp builder Ruff correction (LOCAL REVALIDATION PENDING)

Developer-local focused Backend tests passed 19/19 on `3257ebf0`. Ruff then reported 9 findings in the builder and its tests. Fixes were committed to `main` in `d6677b58`, `03abcd43` and `c9d0d75c`. The suite and Ruff have not yet been rerun after these changes. compileall and `git diff --check` produced no reported diagnostics in the earlier command sequence, but no post-fix result is available. Native macOS build, portability audit, signed release trust and managed installation remain unverified.

## 2026-11-29 — llama.cpp structured native build evidence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The release Builder now verifies the effective CMakeCache against the requested Release/Ninja/backend/build-feature configuration before continuing. Its versioned report captures the SHA-256 of the complete cache, CMake version, selected effective configuration/compiler identity and exact recursive submodule status. The optional `--report-output` writes a separate JSON file atomically with restrictive POSIX permissions and refuses to overwrite an existing path. The native macOS runbook now saves this report and requires `--macos-portability-audit` for the archive audit.

Implementation and regression tests are committed directly on `main`. Local Backend tests, Ruff, compileall and diff-check are pending; no PASS is claimed. This is unsigned local evidence only: it does not prove source-to-binary linkage, reproducibility, upstream provenance or Runtime trust. No signed release candidate, trust/replay input, managed installation, activation/readiness or GGUF inference is established. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`, `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — Downloaded Models engine handoff and llama.cpp review (MERGED TO MAIN; FOCUSED TESTS PASS; ANALYZER RERUN PENDING)

Desktop now resolves a unique model-format-to-engine mapping, shows the exact installed engine name, and routes **Install engine** to the matching Bundled inference engine card with scroll and orange border/shadow focus. The llama.cpp card enters the existing runtime-scoped signed Manifest v2 review path without requiring model task metadata. This does not bypass signed artifact verification, trust roots or replay protection. The release acquisition configuration and signed llama.cpp release candidate are not provisioned; managed download/install remains blocked until those release-owned inputs and the independent archive audit are complete. Merged through PR #348 at `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`. Developer-reported focused Flutter widget/catalog tests passed 17/17. The one reported analyzer info diagnostic was corrected directly on `main` in `848fd006e7ec349592b6bc47660fe46b4d73734e`; analyzer rerun, formatter and diff-check remain pending. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — Engine-card candidate action layout correction (SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

Developer-reported macOS widget validation reached 137 passing tests and 1 failure: the OpenVINO candidate-action Column overflowed vertically by 4 px inside its bounded engine card. The existing non-MLX Decline/Defer/Install verified candidate controls were compacted without changing their callbacks or approval flow. MLX-LM's first Install click remains its single explicit consent; its second approval button remains absent. Fix commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`. Targeted analyzer reported 86 info-level diagnostics and no warning/error diagnostics; it is not clean. Local rerun of focused tests, formatter and diff-check is pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-29 — MLX-LM card workflow test-fixture compile correction (SOURCE FIX COMMITTED; LOCAL RERUN PENDING)

Developer-reported macOS validation on the preceding UI batch found a Dart compile-time error in the MLX-LM compact-candidate widget-test fixture: a const list contained the non-constant expression 'a' * 64. The fixture list is now runtime-evaluated; production code and installation/consent behavior are unchanged. Fix commit: 577ad75abe5231d44f758a78a515dc4fd216687d. The rerun of both focused Flutter test files and analyzer is pending; the prior run is recorded as FAIL, not PASS. See docs/history/VALIDATION_LOG.md.

---

## 2026-11-28 — MLX-LM wheelhouse timeout diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE ACQUISITION PENDING)

Developer-reported macOS validation on source HEAD `de73d91c16e9bac45cd28e89d82eb7c0b79a591b5` passed all 10 focused acquisition/API tests, including timeout progress reporting and staging cleanup; targeted Ruff; targeted compileall; and repository-root `git diff --check`. The duplicate regression-test definition was removed in commit `cbc2531ee37916365cf983016e19071da5b27f83`. The 300-second global deadline remains unchanged. This establishes mocked/source-level timeout diagnostics only; live PyPI acquisition and its actual progress payload, managed installation, activation/readiness and inference remain unverified. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-28 — MLX-LM Simple Index response bound validated (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

The dedicated 16 MiB PEP 691 Simple Index response ceiling is now locally validated on synchronized `main` at `064bad418`: 30 focused Backend resolver/API tests passed, targeted Ruff passed, targeted compileall completed without diagnostics, and repository-root `git diff --check` plus `git show --check --oneline HEAD` completed without diagnostics. Root-release and dependency version-release metadata remain capped at 8 MiB. This closes focused source validation only; live PyPI review/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness and model-backed inference remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM Simple Index response bound correction (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

The reported `pydantic-core` PEP 691 Simple Index response (8,447,184 bytes) exceeded the former 8 MiB shared metadata cap by 58,576 bytes. The MLX-LM resolver now has a separately bounded 16 MiB Simple Index response limit; pinned root-release and dependency version-release metadata retain the 8 MiB limit. Existing 16,384-file, 2,048-version, 32-candidate, request, package, wheel and 120-second resolution bounds remain in force. A regression fixture exercises a valid Simple Index response above 8 MiB. Local unittest, Ruff, compileall and diff validation are pending; no PASS is claimed. Live PyPI review, wheelhouse acquisition, managed installation, Runtime activation/readiness and inference remain unverified.

---

## 2026-11-28 — MLX-LM Simple Index oversize context diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

The latest Desktop rerun surfaced `MLX_LM_PYPI_SIMPLE_INDEX_METADATA_SIZE_LIMIT`. Simple Index oversize failures now carry the canonical dependency project name, observed/declared response bytes and configured limit through the API and Desktop error message. No response body or URL is exposed. The shared root/version metadata ceiling remains 8 MiB; the Simple Index now has its own 16 MiB ceiling. Developer-reported macOS validation at `1423e12d0cf236f78ac31a663be6c7075737439c`: 28 Backend resolver/API tests passed, targeted Ruff and compileall passed, 124 focused Flutter service tests passed, and repository-root `git diff --check` completed without diagnostics. Another live PyPI review is required to identify the exact oversized dependency. Successful acquisition, managed installation, Runtime activation/readiness and inference remain unverified. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI metadata size diagnostics validated (FOCUSED SOURCE VALIDATION PASS)

The stage-specific metadata-size diagnostics are implemented on `main` for pinned root-release metadata, dependency PEP 691 Simple Index metadata and dependency version-release metadata. Root/version metadata remains capped at 8 MiB; the PEP 691 Simple Index has a separately bounded 16 MiB cap. Existing streaming and resource bounds remain enforced.

Developer-reported macOS validation after fast-forward pull to source HEAD `650d9b973fe1aefe0b3e122eceb08cb078c66ea`: 8/8 focused Backend contract tests passed; targeted Ruff passed; targeted compileall and `git diff --check` (run from `backend/`) completed without diagnostics. This closes the focused source-validation gate only. The next live PyPI review must identify the exact oversized response stage. Successful resolution/acquisition, wheelhouse creation, managed installation, Runtime activation/readiness and model-backed inference remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI invalid release-key handling (SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING)

The MLX-LM recursive PyPI resolver now parses dependency constraints separately from release candidates. A release mapping key that is not a valid PEP 440 version is skipped as an unusable candidate; malformed dependency constraints still fail closed with `mlx_lm_pypi_dependency_constraint_invalid`. The resolver regression fixture now includes a legacy invalid release key alongside a valid compatible release. Candidate ordering, prerelease exclusion, dependency constraints, metadata/request/package bounds, wheel selection and the existing installer/trust boundaries are unchanged.

Implementation commit: `bcfc0189e83990677452e11585c483e5b3ab7a54`.
Regression test commit: `b379884dcf67787bdfb12d4ecfc7019b4b3d6f4e`.

Local macOS validation has not been run in this environment. The focused unittest, Ruff, compileall and diff-check commands remain pending; this correction is not marked validation-PASS. Live PyPI resolution/acquisition, managed installation, Runtime activation/readiness and model-backed inference remain separate acceptance gates.

---

## 2026-11-28 — MLX-LM Runtime-1 provisioning source validation PASS (operational smoke pending)

The MLX-LM provisioning slice is implemented on `main` for the exact `darwin/arm64/metal` target with CPython 3.14 support. It adds bounded recursive PyPI dependency resolution, an immutable wheelhouse contract, streamed wheel acquisition with per-wheel size/SHA-256 verification against PyPI release metadata, a candidate bound to the exact wheelhouse, the existing one-time consent/review workflow, and a source-specific strategy inside the existing `RuntimeManifestV2Installer`. Installation uses a managed virtual environment and exact wheel paths offline (`--no-index --no-deps --only-binary=:all:`), then publishes the MLX-LM package inventory as an inactive Runtime record through the existing registry transaction/recovery path. No parallel installer or fabricated Manifest v2 identity is introduced.

Trust remains accurately scoped: `source_kind=direct_upstream_pypi`, PyPI release metadata is the digest reference, `publisher_identity_verified=false`, and `signed_candidate_bound=false`. The implementation does not claim publisher authentication or a MYAGENT signature. It does not activate the Runtime, run Adapter readiness, load a model or perform inference.

Developer-reported local Backend validation on synchronized `main` at `3204ff1d8ab43659ed7b82484f85dc309a815aa0`:
- Focused Runtime/consent/installer suite: **116 tests passed, 0 failures, 0 errors**.
- Targeted Ruff over the 15 MLX-LM, consent, installer, API and test files: **All checks passed!**.
- `python -m compileall -q agent api tests`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

The earlier Desktop-focused run on the implementation revision passed **134 Flutter tests**; targeted `flutter analyze` reported 86 info-level diagnostics and no warning/error diagnostics. The final backend-only fixture corrections did not change Desktop files. This is focused source validation, not live provisioning acceptance. Actual PyPI wheelhouse acquisition, managed installation on the target Mac, Registry inspection, activation/readiness and model-backed inference remain separate gates. See [ADR-123](architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md), [Runtime Package Installation Contract](protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md), [Runtime Install Consent Contract](protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), [Runtime Roadmap](roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow validated

Batch UI-1 is implemented on `main`: the standalone OpenVINO review action is removed and Candidate review plus the existing durable installation operation presentation are scoped to the corresponding Bundled inference engine card. Progress, package progress, errors and cancellation are shown with that Runtime card. The Backend single-active-install-operation constraint remains unchanged. Developer-reported local macOS validation passed: 9 focused Flutter tests, targeted Flutter analyze with no issues, and root `git diff --check`. This does not make the other planned Runtime engines installable and does not include activation, readiness or inference. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline validation

The complete wheelhouse acquisition deadline is now 300 seconds; the existing 30-second per-request HTTP timeout and all origin, redirect, byte-integrity, resource-bound and atomic-publication checks remain unchanged. Developer-reported local validation passed: 36 focused tests, targeted Ruff, compileall and `git diff --check`. The live retry is still pending after the previous attempt timed out under the former 120-second global deadline. Batch 4B remains open for operational acceptance; no successful new acquisition, installation, activation, readiness or inference is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-28 — OpenVINO recursive PyPI metadata bound validated

The OpenVINO recursive PyPI resolver's per-response metadata ceiling is 8 MiB (previously 2 MiB). This accommodates the observed NumPy project index response of 3,785,289 bytes while retaining declared-length and cumulative streamed-byte enforcement. The change is limited to `OpenVinoPyPiReleaseResolver`; other PyPI consumers and wheel/acquisition bounds are unchanged.

Developer-reported macOS validation after pulling `main` at source HEAD `849947e58d6bb4f54eae0f1e32237f074be88209`: 42/42 focused Backend tests passed across the OpenVINO resolver, wheelhouse contract and Runtime Discovery API; targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics. Regression coverage accepts metadata above 2 MiB and rejects metadata above 8 MiB. See `docs/history/VALIDATION_LOG.md`.

This closes only the focused source-validation gate for the metadata bound. A live PyPI review/acquisition and real installation smoke remain unverified. Batch 4B remains OPEN; installation, Adapter health/readiness, activation and model-backed inference acceptance are not implied.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B5: OpenVINO Direct Upstream installer integration (FOCUSED LOCAL VALIDATION PASS; BATCH 4B REMAINS OPEN)

The existing `RuntimeManifestV2Installer` now contains a source-specific OpenVINO wheelhouse strategy; no parallel installer or synthetic signed-manifest identity was added. After a fresh PyPI resolution and exact approval revalidation, the installer revalidates the wheelhouse fingerprint and every wheel's size/SHA-256, creates a managed CPython virtual environment in private staging, installs only the explicit wheel paths offline (`--no-index --no-deps --only-binary=:all:`), runs `pip check` and a package import/version probe, then atomically publishes one inactive OpenVINO Runtime Record through the existing Registry transaction/recovery path.

The record carries all three root/transitive distribution versions and Direct Upstream provenance (`source_kind=direct_upstream_pypi`, `upstream_source=https://pypi.org`, wheelhouse fingerprint and Python version). Manifest sequence/digest and package archive digest remain absent; publisher identity and signed-candidate binding remain false. The existing durable install operation owns progress and cancellation. The installer does not activate the Runtime, run the Adapter health/readiness probe, or execute model inference. The import/version probe is installation verification, not Runtime readiness.

Developer-reported local validation on synchronized `main` at source HEAD `4ae295713ed7db2616f207d05777fa68a8cf7ece`:
- Backend focused suite: **153 tests passed, 0 failures, 0 errors**.
- Focused Ruff over the 9 changed Python files: **All checks passed**.
- `python -m compileall -q agent api tests`: completed without diagnostics.
- Root `git diff --check` and `git show --check --oneline HEAD`: completed without diagnostics.
- Desktop `flutter test test/native_inference_service_test.dart`: **121 tests passed**.
- Targeted `flutter analyze` for the Native Inference service, screen and test: **86 info-level diagnostics; no warning/error diagnostics**. Dart formatting was explicitly waived.
- Test-generated files under `backend/data` were restored/removed; developer then confirmed `git status --short` was empty.

This closes focused source-level validation for Batch 4B5. It does **not** claim a real PyPI-to-managed-venv installation smoke, Adapter health/readiness, activation, or model inference. The broader Batch 4B remains open. See `docs/history/VALIDATION_LOG.md`.

Relevant source HEAD: `4ae295713ed7db2616f207d05777fa68a8cf7ece`.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B4: Direct Upstream consent identity and review (FOCUSED LOCAL VALIDATION PASS; BATCH 4B4 CLOSED)

Added a distinct `direct_upstream_pypi` consent identity bound to the official PyPI source, Python version and exact wheelhouse fingerprint. It does not fabricate a signed-manifest sequence or digest. The existing consent provider/API now performs fresh Direct Upstream resolution and wheelhouse validation and returns exact per-wheel project/version/URL/size/SHA-256 metadata. Desktop parses this multi-wheel review response.

Developer-reported local validation on synchronized `main` at `a0e4c25a8aca10903887d8b813e62626049d8bd2`: targeted Backend Ruff passed, 108 Backend tests passed, targeted compileall completed without diagnostics, 121 focused Flutter tests passed, and root diff/show checks completed without diagnostics. Targeted Flutter analyze reported 85 info-level lint diagnostics and no warning/error diagnostics; Dart formatting was explicitly waived. See `docs/history/VALIDATION_LOG.md`.

The existing manifest-only installer still rejects Direct Upstream; approval remains fail-closed and `installable=false`. No managed venv, wheel installation, Runtime registration, activation or inference is claimed. Batch 4B4 focused source validation is closed; Batch 4B remains open. Next: integrate with the existing bounded operation/installer lifecycle without creating a parallel installer.

Relevant commits: `e742a122ffb423ef34d2e71e35184d1c8b99f53d`, `59f8f029`, `331864588e54e224ec2d794d36b834e663b6df67`, `1784f8f7087adffb239ce4c71e15f0371e717eb0`, `a0e4c25a8aca10903887d8b813e62626049d8bd2`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B2: OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS; BATCH 4B2 CLOSED)

Implemented the authenticated, read-only macOS arm64 CPU endpoint `GET /api/v1/native-inference/runtime-discovery/openvino/pypi/updates`. It checks stable PyPI releases for `openvino`, `openvino-genai` and `openvino-tokenizers`, compares managed Runtime Registry versions using PEP 440, and treats missing/ambiguous installed versions as unknown. Release dates are informational. No download, installation, activation, Runtime mutation, signing, manifest or replay mechanism is introduced.

Developer-reported local validation on synchronized `main` at `bac33b13676172af68aaea579adefa2e1b821f46` passed: 42/42 focused Backend tests, targeted Ruff, targeted compileall, root `git diff --check` and `git show --check`. Batch 4B2 focused source validation is closed. This does not establish publisher authentication, signed-candidate binding, managed venv creation, package installation, Runtime registration/activation or model inference. Batch 4B remains open; production installation remains blocked on genuine release-owned signed-candidate and trust/replay inputs. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-27 — ADR-123 Phase II Batch 4B1 CLOSED (focused local validation PASS)

Developer-reported local validation passed at `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`: 46/46 focused Backend tests, targeted Ruff, compileall, `git diff --check` and `git show --check`. OpenVINO wheelhouse acquisition now verifies actual downloaded bytes against PyPI release metadata after explicit consent and fresh fingerprint review. This remains metadata-only integrity, not publisher authentication or MYAGENT signed-candidate authorization. No managed venv, installation, Runtime registration, activation or inference is claimed. Batch 4B1 is closed; broader Batch 4B and production installability remain blocked on genuine release-owned signed candidate and trust/replay inputs. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B1: OpenVINO wheelhouse byte acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING; INSTALL BLOCKED)

Added a consent-gated OpenVINO wheelhouse acquisition path for the exact metadata wheelhouse reviewed by the authenticated PyPI review endpoint. `POST /api/v1/native-inference/runtime-discovery/openvino/pypi/acquire` requires explicit consent and the reviewed `wheelhouse_fingerprint`. Backend resolves the release set again against the measured macOS arm64 / CPython target and rejects a stale fingerprint before any download.

The acquirer revalidates the immutable wheelhouse contract, restricts every artifact to HTTPS `files.pythonhosted.org`, disables redirects and environment proxy inheritance, requires exact declared size, enforces per-wheel (256 MiB), aggregate (1 GiB) and total-time (120 s) bounds, streams raw bytes into a private staging directory, computes SHA-256 over the received bytes, and compares each result to the PyPI release metadata digest. Only a completely verified set is atomically published under the metadata fingerprint. Partial staging is removed on failure. File writes are moved off the async event loop.

**Trust and lifecycle boundary:** matching downloaded bytes to a PyPI JSON digest establishes consistency with that metadata response only. It does not verify publisher identity, a release signature, or a MYAGENT trust root. The persisted verification record explicitly says `publisher_identity_verified=false`, `signed_candidate_bound=false`, `installable=false` and `installation_status=not_installed`. No virtual environment is created and no wheel is installed or imported. Batch 4B1 is source-implemented; local validation is pending. Batch 4B remains open.

The next steps—binding this exact wheelhouse to a genuine signed Runtime candidate, authorization through the existing trust/replay/consent path, creating an isolated managed CPython environment, and offline installation—must not proceed until release-owned signed candidate data, trust configuration and replay protection are available. The current generic Manifest v2 installer remains ZIP/TAR.GZ-only; no parallel or unsigned wheel installer is introduced.

Implementation commits: `bf064c9ac6b5313d437ac27f3c7a05b0a495a9da`, `47da5dea74145d46cd7c1114c29be5d8c8a5e2ed`, `58d3eea39594e006d7a2e90dec0a80ac9c944852`, `129166320072c3be69612c83d663eb97bd4229bf`, `b6b39089f0c62517ba508e324055a6e93732dccc`, `4d801e5a18ac2da43adc23bf73c7e88147f195bd`, `d19fde69b7ef71f6e00a62a6513f0dbe63575c66` and `e73c87bf540dd5479fb9acd71488346e4b357a52`, `940dde1a9666136c34a30520d04b06013d827674`, `a073d236f26d3710cd54d1e7ef60827cf394e2fa`, `e6666b1191c57db1f6c1adebcbd1d8d672911597` and `a3f688cc9077303f9420ab67d00111eec4a28c5a`. Focused unit/API tests were added; developer-local unittest, Ruff, compileall and diff validation are pending. Do not update the Validation Log until the developer supplies successful local output.

---## 2026-11-27 — ADR-123 Phase II Batch 4A: bounded recursive OpenVINO wheelhouse resolver (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

The PyPI resolver expands the pinned OpenVINO 2026.4.1 / GenAI 2026.4.1.0 / Tokenizers 2026.4.1.0 roots into the active transitive PEP 508 dependency closure for CPython 3.11–3.14 on macOS arm64. It evaluates target markers and combined version constraints, selects compatible non-yanked binary wheels for the measured CPython implementation, enforces release-level and per-wheel Python constraints, and validates the completed graph through the immutable wheelhouse contract. Bounds include 128 packages, 512 metadata requests, 32 candidate releases per dependency, 2 MiB metadata responses, 256 MiB per wheel, a 1 GiB aggregate wheelhouse cap and a 120-second dependency-resolution deadline. The resolver does not backtrack; later constraint conflicts fail closed.

Developer-reported local validation on source HEAD `f3a0e5d068024cc0eafaa140d6b05024382ed847` passed: 38/38 focused Backend tests, targeted Ruff (`All checks passed!`), targeted compileall, `git diff --check` and `git show --check`. Batch 4A focused source validation is closed. The result remains metadata-only and `installable=false`: no wheel bytes are downloaded or verified, no publisher trust or signed-candidate binding is established, and no managed Python environment or Runtime installation is created. Batch 4B is separate. See [Runtime Discovery Contract](docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md) and [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).
---
## 2026-11-27 — ADR-123 Phase II Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

The fixed Bundled inference engine cards are connected to the existing model-scoped compatibility → signed candidate review → one-time consent → durable install operation workflow. A card's Install action is enabled only for its exact mapped Runtime ID when the current model/host compatibility response reports both `installable=true` and `inference_adapter_available=true`. The selected model/source/revision/artifact/task identity is retained, and the review list is restricted to the selected Runtime ID.

Approve reuses the existing fresh Backend trust/replay/candidate checks, durable operation manager, downloader, installer and inactive Registry publication. Desktop polls/restores operation state, displays stage/package progress, supports cancellation and refreshes installed inventory after completion. The 30-entry discovery catalog remains non-authoritative and unchanged (`install_supported=false`). No production trust, replay checkpoint, signed artifact or new installable Runtime is claimed. Developer-reported macOS validation passed: 126 focused Flutter tests, targeted Flutter analyze with no issues, and the focused Backend consent/operation suites (33 tests, reported earlier). Focused source validation is complete; production acquisition remains fail-closed.

See [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md), [Runtime install consent contract](docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), and [Desktop Local AI Setup](docs/desktop/LOCAL_AI_SETUP_SCREEN.md).

---

## 2026-11-27 — ADR-123 Phase II Batch 2: Signed Catalog & Manifest (SOURCE VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

Batch 2 extends the existing Runtime Manifest v2 signed-catalog contract to Linux and Linux CUDA targets. Linux CPU/CUDA and invalid backend/OS combinations have focused regression tests. The canonical signed catalog is a multi-package Manifest v2 payload; unsigned discovery catalogs remain non-authoritative. Existing Ed25519 signing/verifying, release trust store, durable replay checkpoint, exact artifact digest/size binding and dependency resolver are reused.

No production manifest was signed and no Runtime is declared installable: actual measured target archives, release-owned private signing key, approved artifact/manifest endpoint, bundled public trust configuration and production replay checkpoint remain external release blockers. Generic installation still accepts ZIP/TAR.GZ only. Developer-reported macOS validation passed: 95/95 focused tests, targeted Ruff, compileall, `git diff --check` and `git show --check` on source HEAD `0a962e63815754006030b5f3567fcfd36320fbf5`. This closes focused Batch 2 source validation, not production release or operational acceptance; production acquisition remains fail-closed.

Governing contracts: [Trusted Runtime Catalog](docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md), [Runtime Release Signing](docs/protocols/RUNTIME_RELEASE_SIGNING.md), and [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md).

---
## 2026-11-27 — ADR-123 Phase II activated: Runtime Installability Audit (SOURCE DOCUMENTED; LOCAL VALIDATION PENDING)

Phase II now starts with Batch 1, the 30-runtime installability audit: [docs/roadmap/RUNTIME_INSTALLABILITY_AUDIT.md](docs/roadmap/RUNTIME_INSTALLABILITY_AUDIT.md). It records each official upstream source, the Adapter's currently declared host tuple, the upstream distribution family and known execution dependencies. It explicitly distinguishes Adapter target from verified install target and does not mark any Runtime installable, active or ready based on discovery metadata.

Repository evidence at main baseline `03fadb7f7a4ec1df1914d078cf5c9d95f752f803`: the signed Manifest v2 installer is install-only and publishes inactive records; ZIP/TAR.GZ are the currently supported archive formats; Ollama Windows x86_64 acquisition and OpenVINO wheel metadata review are partial discovery/review slices; production acquisition remains fail-closed until release-owned trust configuration and replay checkpoint are provisioned. The audit is a source/documentation milestone only. No local validation, real package installation, activation or model inference is claimed.

Governing decision: [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md). Next: resolve one exact Runtime/host package candidate and its complete dependency closure without introducing a parallel installer.

---

## 2026-11-27 — BentoML and Ray fixed local embeddings adapters (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered two source-specific inference drivers:
- `BentoMLManagedInferenceAdapter` in `backend/agent/inference/bentoml_runtime_adapter.py`
- `RayManagedInferenceAdapter` in `backend/agent/inference/ray_runtime_adapter.py`

Both support only `pytorch` + `embeddings` on `linux/x86_64/generic/cpu`, using an existing app-managed Python environment and a trusted local TorchScript encoder directory containing `model.pt`, `config.json` and `tokenizer.json`. TorchScript is executable content; artifact provenance is not verified by these adapters and must be established by the existing trusted-artifact approval path.

BentoML writes a fixed MYAGENT-owned Service module into a private temporary directory and starts it on `127.0.0.1`; no user Service module or remote model reference is admitted. Ray starts a fresh local cluster bound to loopback, with one CPU, a 100 MiB object store and no dashboard, and creates only the fixed MYAGENT-owned Actor with retries/restarts disabled. It does not attach to remote clusters or accept user Actor/Worker code. Both expose task-specific `embed_text()`, reject generic `generate()`, serialize requests, bound resources/deadlines/output and terminate owned processes on cancellation or failure. Neither adapter installs dependencies or downloads models.

The registry now contains 28 implemented drivers and two deferred declarations across 30 identities. SpeechBrain and ESPnet remain deferred because their current upstream model/configuration loading paths can execute dynamic imports or model-class construction; no safe fixed model contract has been established. The initial developer-local run reported 54 tests (52 passed, two model-preflight errors), two Ruff `TRY004` findings and one `I001`; compileall and root diff-check completed without diagnostics. The two adapters now permit only macOS's canonical `/var` → `/private/var` alias while rejecting arbitrary symlinked parents, JSON type validation uses `TypeError`, the registry import is normalized, and symlink-parent regressions are added. Post-fix local unittest/Ruff/compileall/diff-check rerun is pending; no post-fix validation PASS is claimed. Remediation commits: BentoML adapter `9d3702a361ebfefa35860f9b5f22437b156dba59` / `d96f79b6a9ee84cd0078dfbc7d5abb19911f2325`, Ray adapter `779e13294f1662a493fc62f145ca3e995bb645ff` / `47da2ef61482320b3d4797141e5af3566dd87c69`, BentoML tests `10123aad1c4a813d8a2825719142e4569a6587f0` / `44d29acd415bcc27f7b9fa9cef58f3c3c96937d7`, Ray tests `ae3573e85aaed9489ac9c320ab1c22d4741b3296` / `14763b47579f36d419d420081b38373381357a52`, and registry import `3b385bb9218b8b36cf709b125fd252a2ef0460ec`. Real Linux model-backed smoke and API/Desktop dispatch are also pending.

Source commits: Ray adapter `b8f9ab6aae86d29b0bef108c03c19df046f2ea92`, Ray tests `e9ac342cd4fee3d3e97c4b492a1a082709d2e2e5`, registry Ray `bd5bd3ab664fd180ea34a18f851c90516a75983b`, Ray registry tests `20c1044c1bb479692517f8945da66f9541ccd9e5`; BentoML adapter `c761b9c18d4a4d3da8852c89ab2aa13747789a9f`, BentoML tests `d7e1d71c969e9da1062333f1cb2478e4a6d132bf`, registry BentoML `6029282761ca8db1ee8b95efb4a751b0412cc9d5`, BentoML registry tests `4ee00192deabe9a6af3f3885e4d2dc0232231d87`. Hardening follow-ups: Ray temp cleanup `f1ef9faa610affff405743fd3ab06170d7720f26`, Ray loopback binding `5eeb246b45fd6dca009e017fc7092af4262c8d05`, Ray loopback regression `5cf0197719dfa3083b3069893890c53c0dc856e0`, BentoML health-output bound `4df5e38a9097674700f837426743e2f9c0644d36`. Additional follow-ups: preserve Ray catalog format declarations `7698786ff4d81a9e6505ef4d80a378bf6aee5015`, assert declared-format regression `38f7c78b4148d11da51f823dd2ea731732e28961`, normalize JSON decode errors `5dc2afcfee0cd31c7faea5700f8a95f3e64116aa` / `77f172679ec6a93f54fb3116422b5f18491d348f`, remove redundant BentoML HTTP exception type `27be3c8bd762294bdbd6f5cdd339466acd8b54d9` and cancellation-safe BentoML health-probe cleanup `09d497e47d4eb1fe907527fd5675fa965cc67aed`, module-scope import cleanup `ef0b5e14afa1854cfa7fa1256c65f2407665f539`, and deadline-aware BentoML API request timeout `5ac7e612fb59bdc83b7cb3677e3affdfef457b02`, and correct the BentoML service test's TorchScript `.eval()` assertion `bfe23a73ef45d396c8631a58a5786b6570ebc7d2`.

Official API references: https://docs.bentoml.com/en/latest/build-with-bentoml/services.html, https://docs.ray.io/en/latest/ray-core/actors.html, https://docs.ray.io/en/latest/ray-core/api/doc/ray.init.html.

---

## 2026-11-27 — Triton ONNX embeddings adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `TritonManagedInferenceAdapter` for one local ONNX BERT-style encoder on `linux/x86_64/generic/cpu`. The adapter creates a temporary single-model repository containing only the selected `model.onnx`, starts the already-managed Triton server with `--model-control-mode=none`, HTTP bound to `127.0.0.1`, and relies only on Triton's built-in ONNX Runtime backend. It validates the generated model config for exactly `input_ids` + `attention_mask` (`INT64`) and `last_hidden_state` (`FP32`), accepts bounded token IDs, performs masked mean pooling, and terminates the owned server process on completion, timeout or cancellation. Caller-provided Triton repositories/configuration, Python/custom backends, extra ONNX files, remote endpoints, GPU and generic generation are unsupported; generic `generate()` fails closed and the task-specific entrypoint is `embed_tokens()`. The model must already have passed the app's trusted artifact approval path; this adapter does not verify provenance. Registry inventory: 28 implemented drivers and 2 fail-closed declarations across 30 identities. First developer validation on macOS ran 49 tests (47 passed, one failure and one error); both test failures traced to rejecting the canonical `/var` → `/private/var` alias. Ruff found registry import ordering (`I001`) and exception typing (`TRY004`). The path fix and lint fixes are committed in `a47a9cb94faf2671a977d3d5730a557a0094b151`, `0730485efd4c1fe20e55bf2b72631b8acb3da2ad` and `b21b8dfc54b69786fa2d10a011bea67c909929a9`; post-fix developer-local validation on pulled revision `616b790c6` passed: 49/49 focused adapter/registry tests, targeted Ruff (`All checks passed!`), targeted compileall and root `git diff --check` (both completed without diagnostics). This supersedes the initial failed run and closes source-level validation only. Real Linux Triton + ONNX model smoke, API/Desktop task dispatch and operational acceptance are unverified.

Official Triton references: https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_repository.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/model_configuration.html, https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/backend/docs/python_based_backends.html.

The two remaining declarations are SpeechBrain and ESPnet. Their configuration/model-loading paths remain fail-closed because they can load dynamic Python/configuration or model classes; no safe fixed model contract has yet been established for these integrations. BentoML and Ray now have narrow app-owned local embeddings drivers as documented above.

Source commits: adapter `e6c52f4ee9eb0b0093157df630f916c517ab4d48` and hardening follow-ups through `b21b8dfc54b69786fa2d10a011bea67c909929a9`; registry `1c8f8e70f43a79dd7b371a307b89b706b1eecf16`; focused tests `5e9d8b18abffb779c6381915340a572cbd852ffd` / `e5d7eacd4c087209e7c90b7c0b64068984db849a` / `097174bd4d492b2dc76dfab846e0245f43e354c1`; registry regressions `3e386a1f2ab136170f744a83616257b1c719ee80` / `79667c98dbecdb13663c82037e838a8cf428252f`. Focused local source validation is complete; Linux model-backed smoke, API/Desktop dispatch and operational acceptance remain pending.

---

## 2026-11-27 — TensorRT static-engine image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `TensorRTManagedInferenceAdapter` for a narrow local TensorRT image-classification contract on Linux x86_64 CUDA. It accepts one prebuilt `model.plan` plus a strict manifest, supports one static rank-4 image input and one static output, and uses TensorRT named I/O with bounded serialized child-process execution. Dynamic shapes, multiple I/O tensors, non-float tensor types, engine building, custom plugin loading, generic text generation and object detection are not supported. Generic `generate()` fails closed. TensorRT plans contain executable CUDA tactics; only app-approved artifacts may reach the adapter, and the adapter itself does not verify provenance/signatures. API/Desktop dispatch and real CUDA model smoke remain pending. Developer-reported macOS validation is complete: 48 focused adapter/registry tests passed, targeted Ruff passed, compileall completed without diagnostics, and root `git diff --check` passed. This closes source-level validation only.

The registry inventory is now 25 implemented drivers and 5 fail-closed declarations across the unchanged 30 identities. ComfyUI now has a restricted built-in-node text-to-image driver: one local `.safetensors` checkpoint, fixed core-node execution, no caller-supplied workflow, no external custom-node loading, Linux x86_64 CUDA only, bounded dimensions/steps/output/deadline and child-process cancellation. Its generic `generate()` remains unsupported; the task-specific entrypoint is `generate_image()`. SpeechBrain, ESPnet, Triton Inference Server, BentoML and Ray remain fail-closed with runtime-specific reasons and empty supported matrices. The ComfyUI source implementation and focused tests are committed; developer-local validation and Linux CUDA model-backed smoke are pending. ComfyUI source commits: adapter `cfa728dbd42e771e49f1a39c2d2e805c1e389159`, registry `42ad95e53c926a13a7ea1dc31423798486ced5e3`, focused tests `78625abce1638475d1a075c1e1f7a08be32d7908`, registry regression `82e12602331b645f2a557d0fdb5b71150ab2d075`, and hardening follow-ups `71cbe572a91a52ae760cd0beda12487aefb5dd21`, `76f4bab6b029bc3eb4cd35ec8d82f21fc022bbf6`, `ec8c6ca18184e4684cbe306dfde526e57e4fc193` and `c1c0b24f356374f39170631a82a52fc51807ee0f`.

Source commits: adapter `13381cdb5c4e508018cf154720948d1c1f2d80c2`, registry `eb05b9e4c8e5b514cf4d8b057c1e06fd2f8cb3a5`, tests `951edc7444bbbd29714270bbd19e998b65b1bbef`, registry regression `07f046b62a5786cea37cf78eb949a736e5be5373`, request-validation follow-up `90f4d22a2add93a83c9f774cc503370207cf5ce2`; artifact-layout/manifest/output hardening `734fb32d52980a0cac3e1e187ec4d06f1d3e75e1`, `650f9c253ec33eb7762ed87459882690e091a025`, `760c9619ec6a5318d53960f9f2b3b976f129eef7`, `4fac3cb787ba731bfa43a865160abe20d1dcd92d`; child-script corrections `a3e1c225582b3f74f1ca3a8ed8eec99e9376c6ac`, `c350f6470d6bb57727c35643fc7d7cd7891c9468`; linear device-tensor binding guard `67c8cc78420478986e8b3919625faf038df2b875`.

---

## 2026-11-27 — NeMo Speech local CPU ASR adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered `NemoSpeechManagedInferenceAdapter` for local NeMo `.nemo` ASR checkpoints on `linux/x86_64/generic/cpu`. The narrow contract accepts one local 16 kHz mono PCM WAV file and one local NeMo archive containing `model_config.yaml` and `model_weights.ckpt`; it uses the documented `ASRModel.restore_from(..., map_location='cpu')` and `model.transcribe(audio=[...], batch_size=1)` path. CUDA is disabled in the isolated child environment, and execution is offline, serialized, deadline/output bounded and process-group cancellation-safe. Archive members are inspected without extraction and unsafe paths, links, special files, excessive file counts and expanded size are rejected. Generic text generation, TTS, speaker recognition, GPU, other hosts, model downloads and dependency installation are not supported. The registry inventory is 23 implemented drivers and 7 deferred declarations across the unchanged 30 catalog identities. Local unittest, Ruff, compileall and diff-check are pending; Linux model-backed ASR smoke, model-specific compatibility, dependency availability and operational acceptance remain unverified.

Official API basis: https://docs.nvidia.com/nemo/speech/nightly/asr/inference.html and https://docs.nvidia.com/nemo/speech/nightly/core/api.html.

Follow-up commits: NeMo catalog format `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`; registry metadata and import-order corrections `acbf920097901b927dcd8b68fec50d19f258b4a2`, `aa35330a4ea5e6ec7758fff5e09996e044177467`; regression assertions and dispatch coverage `00b9fc4b6acd24b5d639f5b3207ea8e997f625f3`, `d039764d187890a21b5b0ef6641574049b9cf1ad`, `8df4ad76e9441196664167a857ec247c04137a37`; source hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8`, `de74dff450d68fe7cd0552cbd6f3e18f3d03377e`, `c1cd2f3e6689ac202bcaccaec8795f3495e664ae`, `20648774b0077220029129a587eac7f92ec9ca88`.

Source commits: adapter `26c94e64c9e7865e9fc20e6d807a76c583bff61a`, registry `afce335f77f7db2e02d26a0309383bf43a21c30f`, tests `27fd654e44f912b3e2a0b111024b747cc7baccbd`, WAV fixture correction `ddb30f455daee9e8756314d0b1fef4034b53d4f2`, catalog format metadata `d73b418ecfac1e77498e37e319ca0bf72cc1aaed`, archive traversal hardening `61096d38637d66d7f9b00c2e0238e8ce8ba069b8` and follow-up hardening `de74dff450d68fe7cd0552cbd6f3e18f3d03377e` / `20648774b0077220029129a587eac7f92ec9ca88`.

## 2026-11-27 — PaddlePaddle combined-model image-classification adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddlePaddleManagedInferenceAdapter` for the official Paddle Inference combined-model layout on `linux/x86_64/generic/cpu`. The supported slice is deliberately narrow: local `inference.pdmodel` + `inference.pdiparams` plus `myagent-paddle-inference.json`, with an explicit image input/output name, NCHW dimensions, RGB/BGR preprocessing, mean/std/scale, output activation and optional labels. It uses the documented `paddle.inference.Config` / `create_predictor` / tensor-handle flow, leaves GPU disabled, applies a bounded CPU thread count and returns finite top-k classification scores. Model traversal, symlinks, file count/aggregate size, manifest schema, image bytes/pixel count, output size, deadline and concurrency are bounded; the child process is offline, isolated and cancellation-safe. Generic text generation, detection, training, GPU, macOS/Windows and arbitrary Paddle dynamic-graph loading remain unsupported and fail closed. No package/model acquisition or installation is performed. Registry inventory is now 22 implemented drivers and 8 deferred declarations across the unchanged 30 catalog identities. Source and registry tests are committed; developer-reported macOS validation: focused registry suite 34/34 PASS, compileall PASS and git diff --check PASS. Initial Ruff run found SIM113; the manual counter was corrected with enumerate() in commit 5a158a6ff11792b555ad49f213167fdacbe23057. Developer reran targeted Ruff against the fix: All checks passed. Real Linux CPU model-backed classification, model/preprocessing compatibility, dependency availability, Desktop integration and operational acceptance remain unverified.

Official API basis: https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/Config/ModelConfig.html, https://paddle-inference.readthedocs.io/en/master/api_reference/python_api_doc/create_predictor.html and https://paddle-inference-docs.readthedocs.io/en/master/quick_start/python_demo.html.

Source commits: adapter `f9f6b65928e81d6c8074ebe62015124bcbdc3c7b`, registry `184f1c7b33d3a1ebdb797f9d3f8305f56f84cf6f`, tests `0ba2129c83fb30fecf42d132ecc178ecd3c37803`, source hardening `44dc7d9ab2e35a92886dadadedcb982a073632e3` and `af13adf3dfc8c1a95dc0916a5b05d8554ea80904`, catalog regression `aeae7a13a9bcb777e76acc334386711e22c9ea15`.

## 2026-11-27 — PaddleNLP local embeddings adapter (FOCUSED SOURCE VALIDATION PASS; MODEL SMOKE PENDING)

Added and registered `PaddleNlpManagedInferenceAdapter` for local PaddleNLP `paddle` artifacts and the `embeddings` task on `linux/x86_64/generic/cpu`. It uses the documented PaddleNLP AutoTokenizer/AutoModel local-directory APIs; requires root-level `model_config.json`, `model_state.pdparams`, `tokenizer_config.json` and a tokenizer vocabulary asset; forces CPU; and performs attention-mask mean pooling over a rank-3 hidden state. It rejects generation-only controls, disables network-backed lookup, validates model metadata and tokenizer files, rejects symlinks, bounds aggregate model traversal/size, prompt, output, deadline and concurrency, and owns subprocess cancellation cleanup. Health checks verify imports and CPU device selection only, not model readiness. No package installation, model download/conversion, training, GPU or other host target is claimed. Registry inventory is now 21 implemented drivers and 9 fail-closed declarations across 30 catalog identities. Developer-reported macOS focused validation passed: 30/30 bundled-adapter tests, targeted Ruff and targeted compileall. Repository diff-check was not reported; real Linux model-backed embedding, dependency availability, model/tokenizer compatibility, vector quality, Desktop integration and operational acceptance remain unverified.

Official API basis: https://paddlenlp.readthedocs.io/en/stable/_modules/paddlenlp/transformers/auto/modeling.html and https://paddlenlp.readthedocs.io/en/stable/source/paddlenlp.transformers.auto.tokenizer.html.

Source/registry/test commits: adapter `3c4a4edfb59ff28b801519a8553d51ac9ba7d9b0`, registry `118afad6006a909acb31a8a6c0187a31ce204cab`, registry/catalog regression `421a404e9ebe08de85b34a43c427d962b6582d5c` and `8a040df02b4bcd59de51565d2959997d6815ba91`; follow-up artifact contract and safety commits `b1e81cf53733baaf9cf74c747795c6a3df01abcc`, `4cb7b45dfbef4ce408e8dfc6fa14e8a4a9680fed`, `4bd0d6fe7f23798548fd924c2b3f9dd240d03904`, `770b9fba61f3ab9539442c2572625ceec6c9b1cb`, `ce3bd9e9a00fbe663040ba8b6d64c8e7f44db47d`, `66aa8cd81c8f5b90768c11d8c25604b5ffd7f656` and `4787ef610b3b52ffa7ef0953439703b4991ac22c`. Latest adapter source commit: `4787ef610b3b52ffa7ef0953439703b4991ac22c`; latest validation/documentation sync commit: `49c11ec0f19972ef6731bfb61e52e5a377ee9135`.

## 2026-11-27 — MediaPipe TextEmbedder TFLite CPU adapter (FOCUSED LOCAL VALIDATION PASS; MODEL SMOKE PENDING)

Added a source-specific MediaPipe TextEmbedder adapter for local TFLite text embeddings on macOS arm64 CPU. It requires an existing app-managed Python venv with MediaPipe Tasks and a local root-level `model.tflite` artifact (or a selected `.tflite` file). The adapter explicitly selects MediaPipe's CPU delegate, calls the documented `TextEmbedder.create_from_options()` / `embed()` API, returns the first floating-point embedding, validates the TFLite FlatBuffer identifier and finite bounded output, runs offline, serializes inference, and bounds prompt/model/output/deadline. It rejects non-default generation-only controls rather than implying that token/thread/context options apply to embeddings. The declared target is only `darwin/arm64/macos-arm64/cpu`; no GPU, Linux, Windows, image/audio, object detection or generic TFLite execution is claimed. Health checks verify imports and CPU delegate availability, not model readiness. The registry then had 17 implemented drivers and 13 fail-closed declarations across the unchanged 30-entry catalog. Developer-reported focused local validation passed: 35/35 adapter/registry tests, targeted Ruff, compileall and root diff-check. Model metadata/tokenizer compatibility and real embedding quality still require a model-backed smoke test. No package, model or Runtime is downloaded or installed.

Official API basis: https://developers.google.com/edge/mediapipe/solutions/text/text_embedder/python, https://developers.google.com/edge/api/mediapipe/python/mp/tasks/text/TextEmbedder and https://developers.google.com/edge/api/mediapipe/python/mp/tasks/BaseOptions. MediaPipe's Python Tasks setup guide lists macOS Apple Silicon support and Python 3.9–3.14: https://developers.google.com/edge/mediapipe/solutions/setup_python.

Current registry inventory after PaddleNLP registration: 21 implemented source-specific drivers and 9 fail-closed declarations across the unchanged 30-entry catalog. ONNX Runtime focused macOS source validation is PASS (38/38 tests, targeted Ruff, compileall and root diff-check); Linux model-backed inference remains unverified.

## 2026-11-27 — ONNX Runtime CPU embeddings adapter (FOCUSED LOCAL VALIDATION PASS)

Added and registered `OnnxRuntimeManagedInferenceAdapter` for local BERT-style ONNX embeddings on Linux x86_64 CPU. It requires an existing app-managed Python venv with ONNX Runtime, NumPy and Hugging Face Tokenizers, plus root-level model.onnx/tokenizer.json/config.json. The driver enforces the token input and hidden-state output tensor contract, performs attention-mask mean pooling, runs offline, serializes inference, bounds resources/deadlines and terminates its process group on cancellation. The 30-entry catalog now has 16 implemented adapters and 14 fail-closed declarations. Developer-reported macOS focused validation PASS: 38/38 adapter/registry tests, targeted Ruff, compileall and root diff-check. Real Linux model-backed inference and embedding quality remain unverified. Model-specific embedding smoke and operational acceptance remain unverified. No package/model/Runtime was downloaded or installed. See ADR-123 and docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md.

Source commit: `d38232de27c0e2c840e4e1e9041d3f87c58e83c9`; adapter tests: `d399612ed7e86c2edb3a26b4a0c7af031d1e1555`; registry composition: `38fbdf59f23a74338a99eb5646fbf7775771cad1`; registry regression tests: `21da10764d3162d7dff282a872201a0251d607cb`. Main tip before this documentation sync: `abccf3cc5bea8b330498365ac9f3408127d1d76f`.

---

## 2026-11-27 — ExecuTorch focused validation PASS

Developer-reported macOS validation against corrected main: 37/37 focused unittest cases passed; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics. This closes focused unit/regression, lint and syntax validation only. Real Linux model-backed generation and operational acceptance remain unverified. See docs/history/VALIDATION_LOG.md.

---

Developer-local unittest passed 37/37 tests and targeted compileall completed without diagnostics. Ruff reported I001 import ordering and B023 loop-variable binding in the ExecuTorch test module; both were fixed on main in commit 673cd96ae523368887ec3bd724088f7a1e137e8d. The supplied unittest/compile evidence predates this correction; rerun all three focused commands against corrected HEAD. Real Linux model-backed generation remains unverified. See docs/history/VALIDATION_LOG.md.

---
## 2026-11-27 — ExecuTorch Phase-I adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Added and registered `ExecuTorchManagedRuntimeInferenceAdapter` for local `.pte` text generation on Linux x86_64 CPU. It uses the upstream experimental Python LLM Runner bindings from an existing app-managed venv, requires exactly one root-level tokenizer, runs offline, and bounds prompt/output/deadline with process cleanup. The 30-entry catalog now has 15 implemented drivers and 15 fail-closed declarations. Focused Backend tests, Ruff and compileall passed on developer-reported macOS validation; real model-backed generation, `.pte` backend/delegate compatibility, Runtime provisioning, Desktop integration and operational acceptance remain unverified. No package/model/Runtime was downloaded or installed. Exact validation commands and limitations: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed focused test follow-up (FOCUSED LOCAL VALIDATION PASS)

The developer supplied the first post-syntax-fix focused unittest result: 28 passed, seven errors and two failures. On `main`, the seven subprocess test patches now target the inherited Transformers adapter module; DeepSpeed health checks prioritize the missing-executable reason before host rejection; the registry test now expects 16 deferred entries to match 14 implemented drivers across 30 descriptors. Correction commits: `53e99a8a9518b499ac127e94754e21ca70727bb4`, `f60354ce1beefd8a70fb31bc14dfc3a059e5dece`, `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`. Developer-local rerun passed: 37/37 focused unittest tests, targeted Ruff and targeted compileall. Actual Linux CUDA model-backed inference remains unverified. Exact evidence and commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed test syntax correction (LOCAL VALIDATION PENDING)

Corrected `backend/tests/test_deepspeed_runtime_adapter.py`: the Linux/x86_64 host patch helper is now a `contextlib.contextmanager`, and all six call sites no longer use invalid starred context-manager unpacking. Source commit: `c9eaabfaf25490cdfe68ef9816b0f04964ff1a23`. Developer-local unittest, Ruff and compileall rerun remains pending; no PASS is claimed. Detailed evidence and commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — DeepSpeed Phase-I single-GPU CUDA adapter (LOCAL VALIDATION PENDING)

Added and registered DeepSpeedManagedRuntimeInferenceAdapter directly on main. It supports only local Safetensors text generation on Linux x86_64 CUDA, one GPU, and GPT-2/GPT-Neo/GPT-J causal-LM architectures using documented DeepSpeed init_inference kernel injection. It requires an app-managed Python venv and validated local Transformers model artifacts, disables remote code and network-backed model lookup, and caps prompts at 8192 tokens and checks the model context window before generation; output/deadline/concurrency remain bounded with process-group cleanup. Health probing checks framework imports and CUDA availability only, not model readiness. The 30 catalog identities remain unchanged; DeepSpeed metadata now includes Safetensors. Inventory: 14 implemented drivers and 16 fail-closed declarations. Developer-local unittest, Ruff and compileall are pending; real Linux CUDA model-backed generation and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Source/test/registry/catalog commits: d1251d2ac0599289492c538085327afd994e3cd7, 5f3f50a1eb500c26812c779be50691738baf614e, 94e76d474d0b43cf182b18d2beaaf57f9101bb6d, a1c69094d5cd5b6e6b878b2b160b39e15b1fdfd4, e7087e761115ece7b16de0ffac76aababb07d000, add65b4e88c25039576db8b7ee33c22fd4e858c5, 5c482c14a8185126c7fe2fdab81ceef8777f28c6, 6583e29f80b7da681bdd237007b86166f1430aab. Final hardening commits: health probe 0b54038a559741b49db848cd42ba32abea2861b1; prompt/context guard 3a019aec9b99de91be6bffe8c822d4f314fb2f59 and 50181cccdf8073c5755de3f1255f4b6991afbc93; tests 9623b7ee9fb63559bf0eb6e7f0acc19e2fc9b8a1, 6aaba480a41d24f36388a5802ee2a798b3d549dc, 09b9a95f72c3dcc1cc0b635502ac0c6339b96041, 3f61d60d7b03f78fe5ea318bc707425e7f1f3e2f and f509715dfa656d8000f57955ef07f20f17d990b8. Validation commands and pending evidence: docs/history/VALIDATION_LOG.md.

## 2026-11-27 — TensorRT-LLM Phase-I offline CUDA adapter (FOCUSED LOCAL VALIDATION PASS)

Added and registered `TensorRtLlmManagedRuntimeInferenceAdapter` for local safetensors text generation on Linux x86_64 CUDA. It uses the current TensorRT-LLM Python `LLM` / `SamplingParams` API with the PyTorch backend, because the upstream 1.2 release removed the legacy TensorRT execution backend. The driver requires an app-managed Python venv and root-level `config.json`, `tokenizer.json`, and either one `model.safetensors` file or a validated sharded safetensors index. It pins model/tokenizer paths locally, sets `trust_remote_code=False`, forces offline Hugging Face behavior, disables TensorRT-LLM usage telemetry, caps prompt length at 8192 tokens and requires prompt plus requested output to fit the model context window; generation/output/deadline/concurrency remain bounded and terminates the owned process group on timeout/cancellation. Health probing checks package imports and CUDA availability only; it does not claim model readiness. No package installation, model download, engine build, HTTP serving or Runtime provisioning is included. No CPU, macOS, Windows, ARM or non-CUDA target is claimed. The Backend declaration and Desktop catalog format metadata now both expose `safetensors` rather than the removed legacy `tensorrt` checkpoint format; the 30 catalog identities and UI layout remain unchanged. Developer-reported focused local validation PASS on macOS: 39/39 adapter and registry unittest cases passed, targeted Ruff reported All checks passed!, and targeted compileall completed without diagnostics. This validates unit/regression, lint and syntax only; real Linux x86_64 CUDA model-backed generation and operational acceptance remain unverified. Upstream API references: https://nvidia.github.io/TensorRT-LLM/llm-api/ and https://nvidia.github.io/TensorRT-LLM/examples/llm_inference.html; release migration: https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/release-notes.md.

## 2026-11-27 — Phase-I SGLang offline CUDA adapter source batch (FOCUSED LOCAL VALIDATION PASS)

Added and registered SglangManagedRuntimeInferenceAdapter directly on main. Inventory is now thirteen implemented drivers and 17 fail-closed declarations across the unchanged 30-engine catalog. The adapter supports only local safetensors text generation on Linux x86_64 CUDA, using an app-managed Python venv and root-level config.json/tokenizer.json plus a single safetensors file or validated sharded index. It uses the documented offline SGLang Engine API, disables remote model code, bounds GPU memory, generation/output/deadline and process lifecycle, and checks CUDA health without claiming model readiness. Focused adapter and registry tests are authored. Follow-up developer-local validation PASS: 31/31 focused unittest cases passed, targeted Ruff reported all checks passed, and targeted compileall completed without diagnostics. The timeout-test warning did not recur. Real model-backed Linux x86_64 CUDA inference and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Source commit: 8e797638a30513c9851205172e246cc79adba1d9; registry/documentation sync: 864f1fac3a3a1e0a595bf1cf1cce3e7f9119eae0. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Phase-I vLLM CUDA adapter source batch (LOCAL VALIDATION PENDING)

Added and registered VllmManagedRuntimeInferenceAdapter directly on main. Inventory is now eleven implemented drivers and 19 fail-closed declarations across the unchanged 30-engine catalog. The adapter supports only local safetensors text generation on Linux x86_64 CUDA, using an app-managed Python venv and config.json/tokenizer.json plus a single safetensors file or validated sharded index. It enforces offline loading, trust_remote_code=False, GPU memory bounds, generation/output/deadline limits, process-group cancellation and CUDA health probing; timeout failures map to the shared deadline taxonomy, and an explicitly empty CUDA_VISIBLE_DEVICES mask is preserved. The health probe does not claim model readiness. Focused adapter and registry tests are authored; developer-local unittest, Ruff and compileall are pending, so no PASS is claimed. No package, model or Runtime was downloaded or installed. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Transformers focused validation PASS

Developer-local macOS validation from backend/: `python -m unittest tests.test_transformers_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — PASS, 25/25 tests, zero skips/failures; targeted Ruff — PASS (`All checks passed!`); targeted compileall — PASS (no diagnostics). This closes focused adapter/registry unit-regression, lint and syntax validation only; real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. Source commits: adapter/dependency probe `5943c19f64da99e70f6f44e5a91be8ea218b8877`, `3374148e347c9b5c1c23605c63d5fe09c2591be1`; tests `5b677a3b35d486b4d1e7eb04119d339365cfbc40`; registry import-order correction `7ab1b8747c991f646ae940fba66e09412501397c`; registry regression `d34a66a26ada4d687b270c3c2b75ce3c430bf080`. No package, model or Runtime was downloaded or installed.


## 2026-11-27 — Phase-I Transformers CPU adapter source batch (FOCUSED LOCAL VALIDATION PASS)

Added and registered TransformersManagedRuntimeInferenceAdapter directly on main. Inventory is now ten implemented drivers and 20 fail-closed declarations across the unchanged 30-engine catalog. The adapter supports only safetensors text generation on Linux x86_64 CPU, using an app-managed Python venv and local config.json / tokenizer.json plus a single safetensors file or validated sharded safetensors index. It enforces offline loading, disables remote model code, rejects pickle weights and symlinked artifacts, and applies bounded generation/deadline/cancellation. Focused developer-local validation passed: 25/25 tests, targeted Ruff clean and targeted compileall without diagnostics. Real model-backed inference and operational acceptance remain unverified. No package, model or Runtime was downloaded or installed. Details: docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Phase-I MLC-LLM adapter focused validation PASS

Developer-local macOS validation from backend/:
- python -m unittest tests.test_mlc_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v — PASS, 23 tests passed, zero skipped or failed.
- Targeted Ruff over the MLC adapter, bundled registry and their tests — PASS, All checks passed!.
- Targeted compileall over the same four Python files — PASS, no diagnostics.

This closes focused adapter/registry unit-regression, lint and syntax validation only. Real model-backed MLC generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. No package, model or model library was downloaded or installed. Inventory at that batch: nine implemented drivers and 21 fail-closed declarations. Details: docs/history/VALIDATION_LOG.md.

## 2026-11-27 — Phase-I MLC-LLM adapter focused validation PASS

Developer-local macOS validation from `backend/`:
- `python -m unittest tests.test_mlc_llm_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**, 23 tests passed, zero skipped or failed.
- Targeted Ruff over the MLC adapter, bundled registry and their tests — **PASS**, `All checks passed!`.
- Targeted compileall over the same four Python files — **PASS**, no diagnostics.

This closes focused adapter/registry unit-regression, lint and syntax validation only. Real model-backed MLC generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain unverified. No package, model or model library was downloaded or installed. Inventory remains nine implemented drivers and 21 fail-closed declarations across the unchanged 30-engine catalog. Details: `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Phase-I MLC-LLM adapter source batch (LOCAL VALIDATION PENDING)

Added and registered `MlcLlmManagedRuntimeInferenceAdapter` directly on `main`. Phase-I inventory is now nine implemented drivers and 21 fail-closed declarations across the unchanged 30-engine catalog. MLC-LLM support is deliberately limited to `mlc` text generation on Linux x86_64 CPU, with an app-managed Python venv, root-level `mlc-chat-config.json`, and exactly one root-level precompiled `.so` model library passed explicitly to the documented `MLCEngine` API. This avoids model JIT compilation and all provisioning/acquisition in Phase I. Adapter and registry regressions are authored; developer-local unittest, Ruff and compileall remain pending, so no PASS is claimed. No package, model or model library was downloaded or installed. Details: `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Phase-I Piper TTS adapter source batch (FOCUSED LOCAL VALIDATION PASS)

The Piper source-specific TTS adapter is implemented and registered directly on `main`. Phase-I inventory is now eight implemented drivers and 22 fail-closed declarations across the unchanged 30-engine catalog. Piper is deliberately limited to local ONNX voices, text-to-speech and Linux x86_64 CPU; it uses the already-present Piper CLI and never downloads a voice or installs a Runtime/package. Focused adapter and registry regression tests passed locally: 20/20 unittest cases, targeted Ruff clean, and targeted compileall without diagnostics. Real model-backed Piper synthesis, model readiness, provisioning, Desktop integration and operational acceptance remain unverified. Details: `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-27 — Faster-Whisper focused Backend validation PASS

Developer-local macOS validation on the updated `main` source:
- `python -m unittest tests.test_faster_whisper_runtime_adapter tests.test_bundled_runtime_inference_adapters -v` — **PASS**: 20 tests run, 19 passed, 1 opt-in real-model smoke test skipped because the already-provisioned interpreter/model/audio environment variables were not configured.
- Targeted Ruff over `agent/inference/faster_whisper_runtime_adapter.py`, `agent/inference/bundled_runtime_inference_adapters.py`, `tests/test_faster_whisper_runtime_adapter.py` and `tests/test_bundled_runtime_inference_adapters.py` — **PASS**, output: `All checks passed!`.

This closes focused unit/regression and lint validation for the Faster-Whisper adapter plus bundled registry at the developer's tested checkout. It does **not** establish model-backed transcription, model readiness, package/runtime provisioning, Desktop integration or operational acceptance. No model/runtime was downloaded or installed. Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Phase-I main-branch update: faster-whisper CPU driver and validation feedback

The `faster-whisper` source-specific driver is committed directly on `main` and registered as the seventh implemented driver at the time of its original change, restricted to `ctranslate2` + `automatic_speech_recognition` on `darwin/arm64/macos-arm64/cpu`. It uses an existing app-managed Python venv and root-level local CTranslate2 model artifacts; it does not install dependencies or download a model/runtime. Developer-local feedback: 20 focused unittest cases ran, with 18 passing, one failing (`test_rejects_non_venv_python`) and one opt-in model-backed smoke skipped because pre-provisioned artifacts were not configured. The failure was a test-contract mismatch: it expected `health_check()` to raise, although that API intentionally converts interpreter validation errors into an unhealthy `RuntimeInferenceHealth`; direct `_interpreter()` validation was not being asserted. The regression now checks the exception at `_interpreter()` and separately verifies the unhealthy health result. Ruff reported I001 and SIM117; both findings were corrected. The developer subsequently reran the focused unittest suite (20 tests: 19 passed, one optional real-model smoke skipped) and targeted Ruff (`All checks passed!`). This is source/regression validation only; the real model smoke remains unverified. The later Piper batch brings the current inventory to eight implemented and 22 deferred; Desktop catalog unchanged.

## 2026-11-27 — Phase I implementation status (ADR-123)

**Active focus: Phase I — Adapter Implementation.** The shared registry/lifecycle contract is present. Eight source-specific inference drivers are registered: `llama.cpp-cli`, `ollama`, `whisper.cpp`, `faster-whisper`, `mlx-lm`, `openvino`, `onnxruntime-genai` and `piper`. The other 22 catalog identities remain fail-closed declarations. Their descriptors now separate adapter implementation from installation: `adapter_state=deferred`, `deferred_reason=source_specific_inference_driver_not_implemented`, compatibility `execution_state=adapter_not_implemented`, and stable failure `ADAPTER_NOT_IMPLEMENTED`.

**Phase II — Runtime Acquisition & Installation** is separate and deferred. It owns official-source resolution, consent, provenance/artifact verification, dependency closure, managed provisioning/installation, activation, rollback and recovery. Existing acquisition code is preserved and is not invoked from Phase-I adapters.

The 30-entry Desktop catalog, cards and UI are unchanged. Adapter implementation, installability, installed state, activation, runtime health, model readiness and verified generation remain independent. Registry admission now rejects non-boolean implementation states, malformed/duplicate capability declarations, and deferred entries that claim executable support; focused regression tests were added. Local validation for this hardening change is pending because a local checkout could not be obtained in this environment; no PASS is claimed. Phase I is **in progress**, not complete. Local validation for the ONNX Runtime GenAI driver and its registry tests is pending; no test PASS is claimed.

Governing decision: `docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md`.
ONNX Runtime GenAI model preflight was hardened on main: required model artifacts must be root-level files; configuration/tokenizer JSON must be objects and are bounded to 4 MiB/64 MiB before parsing. Regressions cover nested-only artifacts, malformed metadata and oversized configuration. Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`; test commits: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`. Local validation remains pending; no PASS is claimed.


---

The resolver is exposed through the authenticated GET /api/v1/native-inference/runtime-discovery/openvino/pypi/review endpoint. The endpoint derives the host target and Backend CPython major/minor from the running application; clients cannot select another target or interpreter version. It remains read-only and non-installable.

## 2026-11-27 — OpenVINO pinned PyPI wheel resolver (FOCUSED BACKEND VALIDATION PASS; PROVISIONING PENDING)

Added a read-only OpenVINO PyPI wheel metadata resolver and authenticated host-derived review endpoint for macOS arm64 / CPython 3.11–3.14. The pinned OpenVINO, GenAI and Tokenizers wheels are selected by exact platform/ABI filename contract; metadata and artifact origins, size bounds and SHA-256 metadata are checked. The result is explicitly non-installable and dependency-closure-incomplete.

Developer-local validation on macOS after pulling commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947`: **27/27 focused unittest tests passed**, targeted Ruff returned `All checks passed!`, and targeted compileall completed without diagnostics. The test patch was isolated to the API module to avoid changing process-global Python version state. This is focused Backend source validation only; actual wheel byte verification, complete dependency closure, package installation, managed venv creation, UMRP admission, activation, Desktop integration and real inference smoke remain open. Exact evidence: `docs/history/VALIDATION_LOG.md`.
---

## 2026-11-27 — OpenVINO focused Backend validation PASS (OPERATIONAL SMOKE PENDING)

The developer validated the OpenVINO adapter and bundled registry on macOS after pulling source correction `eea25ad3d7544a7feac244af1ce2bff2528c8517`, at checkout `a12bade3f5f16d7d2b816822c3fc569888cc1953`: **16/16 focused unittest tests passed**, targeted Ruff returned `All checks passed!`, and targeted compileall completed without diagnostics. The prior registry composition defect is resolved at source level. This does not establish OpenVINO package provisioning, converted-model installation, Desktop integration, model-specific readiness or real generation smoke; those gates remain open. Full evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 OpenVINO GenAI CPU adapter source slice (LOCAL VALIDATION PENDING)

Added and registered a source-specific OpenVINO GenAI text-generation adapter for macOS arm64 CPU. It requires an app-managed Python venv and converted OpenVINO IR model artifacts, discovers installed device plugins through OpenVINO Core, and executes a fixed offline LLMPipeline entrypoint with bounded inputs/output/deadline and process cleanup. The adapter returns the managed inference completion/response fields expected by the existing dispatch route and parses the current GenAI DecodedResults.texts output. Only the openvino + text_generation contract and darwin/arm64/macos-arm64/cpu target are declared. Generic ONNX graph execution, macOS GPU/NPU, app-managed non-symlink venv provisioning, converted-model package/inventory integration, Desktop installation and real inference smoke remain open. Focused Backend tests, Ruff and compileall are pending. See docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — Batch 2 MLX-LM driver focused Backend validation PASS

Developer-local output confirms 13/13 focused unittest tests passed, targeted Ruff returned All checks passed!, and targeted compileall completed without diagnostics on checkout 8dbc5e602a3e7eef7ef9bec9ffaac31bdca4e5c3. This validates the MLX driver and then-current bundled adapter registry source only. Real MLX package provisioning, real model generation smoke, Desktop installation and operational acceptance remain open. Full evidence: docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — Batch 2 MLX-LM driver source slice (LOCAL VALIDATION PENDING)

Added and registered a source-specific MLX-LM text-generation driver, restricted to an app-managed Python venv on macOS arm64/Metal. It runs offline via a fixed Python entrypoint and enforces managed model-path checks, bounded generation inputs/output/deadline and process cleanup. Focused tests are authored but not locally executed. Package provisioning, Desktop installation, real model generation smoke and the other Batch 2 completion gates remain open. See `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 direct-upstream release review: focused Backend validation PASS

Developer-local Backend evidence now confirms **34/34 focused tests passed**, targeted `compileall` completed without diagnostics, and final Ruff rerun returned `All checks passed!`. The three Ruff import-order corrections are committed directly on `main`: `ca17f9af`, `737176b8` and `50b921a9`. Test and compileall evidence predates those import-only changes. Focused Backend validation is PASS; Desktop validation and operational Runtime installation/activation/probe/real-inference acceptance remain separate and open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 direct-upstream release review validation feedback

Developer-local Backend validation on the merged Batch 2 source reported **34/34 focused tests passing** and targeted compileall with no diagnostics. Ruff found four I001 import-order issues; these were corrected directly on `main` in commits `ca17f9af8ad353384801f3a11005695b12e79dbf` and `737176b8b35fa43931f3d5e08977fc0d5a3b0384`. The post-fix Ruff rerun is pending. The complete Backend validation remains open until that evidence is received; Desktop and operational runtime lifecycle acceptance are separate gates. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Provenance validation update

Developer-local report confirms 8 focused provenance tests passed, with compileall and diff-check producing no diagnostics. Two Ruff findings were corrected on `main` in commit `11680b517632000fcbe882ac8b894ec180f5d348`; post-fix Ruff validation remains pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Direct-upstream Runtime provenance model (SOURCE COMMITTED; 8 UNIT TESTS PASS; RUFF RECHECK PENDING)

On `main`, a frozen `UpstreamRuntimeProvenance` record now binds exact allowlisted repository/release/asset/target metadata to the downloaded byte count and SHA-256 evidence. It explicitly distinguishes a matching publisher-declared digest from a local-only digest and is always `upstream_release_metadata_only` / `installable=false`. The factory independently re-opens and re-hashes the downloaded archive, checking regular-file type and exact size rather than trusting only the downloader's returned digest field.

It does not fabricate signed Manifest v2 identity, enter the managed Registry, or authorize extraction/installation. Eight focused unit tests passed; compileall and diff-check produced no diagnostics. Ruff corrections are committed and final rerun is pending. See ADR-122 and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama official release acquisition source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

On main, the existing official GitHub acquirer now admits only the exact Ollama standalone Windows x86_64 ZIP asset. Installer scripts/EXE, GPU variants, macOS packages and Windows ARM64 remain rejected. This is download-only: no extraction, UMRP install, activation, Desktop action or real inference smoke is included. Developer-local Backend validation remains pending. Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70, b103a1e97ad3117964874180fed8d3825cec547c, 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting). See docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — Desktop Whisper acquisition repair: developer-local focused validation PASS

The developer pulled `main` through `9961baa16c8bad854c80de38cdb3a9423d64fbe0` and reported **127/127 focused Flutter tests passing** for NativeInferenceService, Managed Whisper ASR UI and Whisper service. Targeted analyzer completed with **83 info-level findings**, with no warning/error diagnostics in the supplied output; the remaining infos are confined to `native_inference_service.dart` and `native_inference_service_test.dart`, while the repaired screen has no reported diagnostics. Root `git diff --check` completed without diagnostics. Dart formatting was not checked. This resolves the prior screen parser/duplicate-method analyzer failure for the tested checkout but does not close real Runtime installation/activation or model-backed transcription. Exact evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Desktop Whisper acquisition source repair (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local testing on the pre-repair source checkout reported 127/127 focused Flutter tests passing, but `flutter analyze` exposed a malformed raw regular-expression literal and duplicate package-task method declarations in `native_inference_screen.dart`. The screen's syntax was repaired in source commit `e2162577033065eef5a5330d1821ad313f596dbe`. The one-file verified GGML chooser and dedicated Whisper task handoff are now represented once in the screen implementation. Do not treat the earlier passing tests as validation of this repair; formatting, focused tests, analyzer and `git diff --check` are pending rerun.

---

## 2026-11-26 — Managed Whisper model acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Hugging Face catalog and Desktop now support acquisition of a managed whisper.cpp model: exact official repository and ASR metadata gate, root-level GGML artifact list with source digest/size, explicit one-file selection, existing `whisper_cpp` package-task handoff, and refresh of the Managed Whisper inventory after successful digest-verified completion. The existing pinned revision, metadata review, consent, downloader and model store are reused.

Source HEAD: `93d42ccc77d5f1a57e532ca792827157e17a3ad8`. Backend/Dart formatting, tests and analyzer for this slice are pending. The prior 128/128 Desktop test and clean analyzer report applies to checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`, before this acquisition change. Real Runtime installation/activation and model-backed transcription remain separate acceptance gates. Evidence/commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Managed Runtime candidate review UI: developer-local validation PASS

The Desktop Runtime-candidate review UI reconnection is locally validated on macOS at source checkout `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`: focused Flutter tests **128/128 passed**, targeted analyzer **No issues found** (4 items), and `git diff --check` produced no diagnostics. A standalone Dart format check was not reported. Real Runtime installation/activation and model-backed transcription remain open; the Whisper acquisition source handoff is committed separately and awaits its own local validation.

Evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Managed Runtime candidate review UI reconnection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Native Inference screen again exposes the existing signed Runtime candidate review action for a selected model only after compatibility reports `installable=true`; review/install status and errors are visible. Existing explicit candidate approval, verified installation tracking and separate activation boundaries are unchanged. Inert tuning state and the reported analyzer cleanup items were corrected in source. Local Dart formatting, focused Flutter tests and targeted analyzer are pending; no PASS is claimed.

Source commits: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`.

---

## 2026-11-26 — Whisper multipart test transport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The transcription service correctly sends an `http.MultipartRequest` through `Client.send()`. The test previously used `MockClient`, whose handler receives a flattened `http.Request` after streaming, so asserting the original multipart type was invalid. Replaced that test transport with a focused `BaseClient` capture that inspects the multipart request before serialization while returning the expected streamed API response. Commit: `1b7e5db97d4a65d61ef037c2510e2de8b14cf369`. Local Flutter rerun remains pending; no PASS is claimed.

---

## 2026-11-26 — Whisper Desktop validation fixes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the audio picker to use the `file_picker` v12 single-file API (`FilePicker.pickFile()`), matching the pinned dependency and existing Desktop usage.
- Initialized the native local-backend authentication channel in the Whisper service tests and asserted the bearer header for both inventory and multipart transcription requests.
- Developer-local validation reported two service-test failures caused by missing test authentication setup and one analyzer error from the removed `FilePicker.platform` API. The source fixes are committed; the focused rerun is still required. Existing analyzer warnings/info outside these fixes are not claimed resolved.
- Source commits: `5668d778db8f76ef557cebb31b94e41bd332295b`, `4c1399d0b74ec3dc4542ef6e66769e16b4399b90`, `642171bef2b3041cfcf15dfa6a1cd49c003867b5`.

---

## 2026-11-26 — Managed whisper.cpp Desktop ASR workflow (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop Native Inference now has a dedicated Whisper ASR section backed by the existing authenticated Backend API and NativeInferenceService: verified model inventory refresh, explicit model/audio selection, exact active-Runtime gating, transcription dispatch and transcript/error rendering. It reuses existing UMRP Runtime activation and introduces no parallel installer or model store. At the time of this entry, the panel used only already-managed models; the later 2026-11-26 acquisition handoff entry supersedes that limitation with explicit verified GGML artifact selection and managed download.

Scope is the Desktop interaction layer only. Flutter format, focused widget tests, analyzer and real model-backed transcription smoke require developer-local validation. The Runtime's currently declared host remains macOS 15+ arm64 CPU.

---

## 2026-11-26 — Whisper source metadata normalization fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Hugging Face metadata review canonicalizes pipeline_tag hyphens to underscores. The whisper_cpp package gate and inventory now require automatic_speech_recognition, matching the actual review contract. Source commits: 2750d25184b71c16a892bc7cf4365f7e0430f33c, 3f0a9f01655537f69da6ca36e3dce5ece64a7a87, b2b97fd573137f99bbdcb35bec10fa24bbda6691. Local validation remains pending.

---

## 2026-11-26 — whisper.cpp request-level resource serialization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed ASR API now serializes model hashing, temporary audio staging and Runtime dispatch through an app-owned one-slot semaphore, closes the upload and releases the slot on all paths. Commits: db0eea5db8cbfc567605cfde0cfdc5bfc0e5eb50 and 484bd1e366d9809050dc7f6cb5e2801840ca808a. Latest source commit: 484bd1e366d9809050dc7f6cb5e2801840ca808a. Backend and Desktop local validation remains pending.

---

## 2026-11-26 — whisper.cpp concurrency bound (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The source-specific driver now serializes ASR to one in-flight subprocess per adapter instance, preventing concurrent Whisper model loads from exhausting memory. A focused concurrency regression was added. Source commits: a3d03439d7688cefba7722bb2e2b133c9cd69efe, a4b29e9a4e7bceb8d7e66d6a0752aaaee01a970c, 9c0c9ac7fbbbee9e203ba8bc2e421a8da2f03010. Latest source commit: 9c0c9ac7fbbbee9e203ba8bc2e421a8da2f03010. Local Backend/Desktop validation remains pending.

---

## 2026-11-26 — whisper.cpp host-floor enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed ASR route now enforces the build-lock minimum host of macOS 15+ arm64 before reading the Whisper model inventory or dispatching. The unsupported-host regression was added in commit a1aa7253eba9f8f15d09c023c85b6c2adf45de1a; API gate commit 429347f0ff2105bad94de0770d7d5c7b947def76. Latest source commit for this slice: a1aa7253eba9f8f15d09c023c85b6c2adf45de1a. Backend and Desktop local validation remains pending.

---

## 2026-11-26 — whisper.cpp Desktop client source sync (LOCAL VALIDATION PENDING)

Desktop NativeInferenceService now has authenticated model-inventory and multipart transcription methods. The first insertion was found corrupted during source review and was repaired in commit e08248b3411a19db2c1fa75bafb13c4d86b992ea before finalizing this slice. Follow-up source hardening includes no-follow model hashing/private audio staging (026a6b7f8e7cf8665ba2e4fdadbd45e5178c4b56) and official quantized model filename support (0c164c827f7d7a502d9c6993c871054000e3a6dc, 6f9d45537afb763ba6920d56cad06a2ca90aa5fd). The current implementation head for this slice is e08248b3411a19db2c1fa75bafb13c4d86b992ea. Backend and Desktop local validation remains pending; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — whisper.cpp managed ASR API and model lifecycle slice (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Backend now accepts only a source-pinned whisper_cpp model package from ggerganov/whisper.cpp, inventories completed digest-verified models, and exposes authenticated multipart transcription through the exact active whisper.cpp Runtime and its execution lease. Audio staging is temporary and bounded; model SHA-256 is rechecked before execution. Desktop NativeInferenceService now has Whisper model-inventory/transcription methods, and python-multipart is pinned in Backend requirements.

Implementation commits: b1e2bb3fbbf76c5a33e66a17947239aa79775d64, b1408791abbe9904404733e496f974ef5d3a1176, 07a4e119e8875a29e2d653127ed2a018c08f97a0, 05f830b007fcb90d228b85221365d2a2ae636a84, 68c762d1b3bdc9fca0d5ffc807cdcc45dffdf416, 9b890403edecd32ad737b92893b3dc6b49da8b2d, 47a32cca713f03f62e5ffcfa12f85b34baaf98bd, e466e33cff7eb08010ad870e53ce5b697792aeba, 7db33511f72638fd4451f442e4118af9a28639cb, 49cdc8a1f23abd4ce2587850f96087b1ae9e35d1, 19aa70c4b3fec4d45f225c1c4e3c6cc7713076e7, 23ed88f4c353959ab2ca5d62e4b56aaf1b92eccd, ffac0c89431bafd1262c8f139cb36d6fe6ad82e6.

Validation has not yet been executed locally for this slice. New focused tests, Ruff, compileall, Dart format/analyze and git diff --check are pending. Real signed Runtime installation/activation, actual model acquisition and transcription smoke remain separate gates. The Native Inference screen workflow is not yet complete. See docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md and docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — whisper.cpp source-driver focused validation PASS

Developer-local macOS validation on `main` through `7724182081005258b47ae250e35e8a5eb6674d95`: targeted Ruff passed and 28 focused Backend unit tests passed. Targeted compileall and root `git diff --check` also passed in the preceding run. The adapter is source-validated, but not operationally accepted: authenticated ASR dispatch, managed model acquisition/inventory, signed Runtime installation/activation and real transcription smoke remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — whisper.cpp adapter local validation update

Developer-local macOS report: **28/28 focused Backend tests passed**, targeted compileall passed, and repository-root `git diff --check` passed. Targeted Ruff identified one `RUF012` mutable class-attribute issue; fixed on `main` in `79cab3b8585fe791d7e279deae827eae6baf0d77`. Post-fix Ruff and focused test rerun are pending. Authenticated ASR dispatch, installation/model lifecycle and real transcription smoke remain incomplete. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 started: whisper.cpp ASR driver source slice

A source-specific whisper.cpp adapter is committed in the existing registry. It implements bounded CLI-backed ASR using the pinned upstream source and declares only macOS 15+ arm64 CPU. Registry dispatch remains fail-closed until authenticated ASR API/audio staging/model inventory/active lease integration is complete. Local validation and real runtime smoke are pending. See `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Current implementation state: Batch 1 native adapter lifecycle contract

**Implementation source commit series:** `613761db1d110cc8acb8321d8b0eed54d502ee7c` (core contract), `88d821619f91f579c7dacb0b46cab88a9e275099`, `3091f5608fa48db0c470ef0f91634691c9556acb`, `61c2721d585644b3eca2c261e027fa6e5552d5d0`, `039922d2393932f9238a41d75188e920e59a066c`, `afeb01fedf709bc866da2d71860f15c206dad288`, `c6d85a7d37098df86848c75488ae51a1d1a41789` on `main`.

The Batch 1 shared lifecycle contract is source-committed: common adapter health/readiness types and registry probes, model-readiness separation, stable failure taxonomy and reason-preserving resolution, bounded deadlines, cancellation propagation, and llama.cpp/Ollama health probes. Managed generic inference supports request deadlines up to 1800 seconds; managed Ollama is bounded to 600 seconds by its existing inference client.

**Validation:** developer-local macOS focused validation PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 unittest tests, targeted Ruff, compileall and root `git diff --check` all passed. Real installed-runtime smoke and Windows execution remain separate gates. Do not treat GitHub Actions as acceptance evidence.

See `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`, and the newest entry in `docs/history/VALIDATION_LOG.md`.

---

**Latest validation:** Developer-local macOS Batch 1 focused validation PASS on source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b` — 129 Backend unittest tests, targeted Ruff, compileall and root diff-check passed. Full evidence: `docs/history/VALIDATION_LOG.md`.

**Previous locally validated source baseline:** `main` at `54592f873d87860024fbe0daa540486ca74eacf2`. The Ollama managed native driver and focused source-level regressions passed developer-local macOS validation (156 tests, Ruff, compileall and diff-check); real runtime installation/activation and live inference smoke remain pending.

## 2026-11-26 — Current implementation: Ollama managed native driver

## 2026-11-26 — Batch 2 first target: managed native Ollama driver (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

The existing managed adapter registry now composes a source-specific `ollama` driver alongside `llama.cpp-cli`. The driver starts only the exact executable returned by the trusted active Runtime controller using fixed argv (`ollama serve`), a filtered environment, a dynamically selected loopback port and a bounded `/api/version` readiness probe. It owns the process group through Backend shutdown, bounds concurrent generation to two requests, and uses the existing local request cancellation path.

The new authenticated `POST /api/v1/native-inference/ollama/generate-managed` route requires the exact active Runtime ID `ollama`, an execution lease and an exact host-target match. The release composition selects its primary Runtime before startup with trusted `MYAGENT_PRIMARY_RUNTIME_ID=ollama`; the default remains `llama.cpp-cli`. Model identity is an Ollama model tag, not a filesystem path. The driver checks the local `/api/tags` inventory before generation, rejects cloud tags, and never invokes model pull. Only text generation is supported in this slice; vision and embeddings remain deferred.

Host gates follow official upstream documentation: macOS 14+ arm64 (CPU/Metal) or x86_64 (CPU), and Windows 10 22H2+ x86_64 (CPU). Metal is declared only for macOS arm64; CUDA, Vulkan and other GPU backends are not declared. Official references: https://github.com/ollama/ollama/blob/main/docs/macos.mdx and https://github.com/ollama/ollama/blob/main/docs/windows.mdx.

Runtime acquisition, model download, installation, activation/recovery provisioning and real inference smoke remain separate gates. This source batch does not download or install any executable, package, model or dependency. Developer-local focused source validation passed on `54592f873d87860024fbe0daa540486ca74eacf2`; real Ollama installation and live inference smoke remain pending.

---

## 2026-11-26 — Adapter declaration scope clarification

The remaining 25 non-llama.cpp entries are fail-closed declarations only. Five source-specific drivers are registered (llama.cpp-cli, Ollama, whisper.cpp, MLX-LM and OpenVINO). Adapter state is independent of installation; no runtime files are downloaded or installed in Phase I, and the 30-driver goal remains incomplete.

## 2026-11-26 — Bundled inference adapter declarations committed (LOCAL VALIDATION PENDING)

The existing managed adapter registry contains all 30 catalog identities: llama.cpp-cli, the source-specific Ollama driver, and 28 fail-closed declarations. Ollama supports managed local text generation through an app-owned `ollama serve` process and an authenticated active-Runtime route; exact host and version checks are enforced. The 28 remaining declarations are not executable. Local validation and a real Ollama runtime/model smoke remain pending; this is not completion of the 30 native execution drivers. No runtime files, dependencies or models were downloaded or installed.

See ADR-121, docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md, docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md and docs/history/VALIDATION_LOG.md.

Source commits: d5e9ba8695b2bcbaddb21cae05f078b8d74fd7f3, 188f458164e1425e631ac325b13476769d8be8db, 707e90e3d25e56d4de18d3ca8a0412be56eade80, 24a4d5a96a5507c9be54a983ae3855b0dc73ac3d, d67dd64db5cc200d5a429c9564793dec69ac0a70, bd45929b93a69bc17a1e0d99d072a3cb5383d2a2.

---
## 2026-11-26 — Native adapter host-target registry slice locally validated

Developer-provided macOS validation on `main` HEAD `0b2fba0029d6740e90ecb94fac80696aa58199b1`: focused adapter tests **10/10 PASS**, targeted Ruff **PASS**, targeted compileall **PASS**, and root `git diff --check` **PASS**. This validates only the exact host-target registry slice; Batch 1 lifecycle contract work remains open. No additional runtime or Windows support is claimed.

---
## 2026-11-26 — Batch 1 native adapter host-target registry foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing managed inference adapter registry now supports explicit exact host target declarations `(OS, architecture, ABI, backend)`, validated at trusted registration and exposed in adapter descriptors. `resolve_for_host()` requires an exact runtime/model-format/task/host match and fails closed when no host matrix is declared. Existing `resolve()` and llama.cpp registration remain unchanged. No additional runtime or new Windows/macOS support is claimed. Developer-local tests and static checks remain pending. See ADR-121, `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, and `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`.

Source commits: `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`, `4110678c6e0cde3492c77264ee20a5636c0d039d`, `647036b3c10246712e1003b25108db585c2da025`.

---
## 2026-11-26 — ADR-121: native adapters for 30 bundled inference projects (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted the Windows + macOS native-local execution architecture for the 30-entry Bundled inference engines catalog. The catalog is project identity metadata, not runtime support evidence. The existing managed adapter registry remains canonical; only `llama.cpp-cli` is currently registered. Each adapter must declare verified host targets, formats/tasks, local execution lifecycle, health, bounds and cancellation. Platform support is per-runtime and fail-closed. See ADR-120, `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`, and `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md`. No additional adapter or platform support is claimed.

---
## 2026-11-26 — Remove Signed Runtime Extensions Desktop panel

The standalone Signed Runtime Extensions ZIP review / capability-grant / revocation panel has been removed from `NativeInferenceScreen`, and its dedicated Desktop widget file has been deleted. The import and panel invocation are gone. The adjacent Divider and the separate UMRPM signed Runtime candidate review / approval / installation UI remain unchanged. Backend Extension trust, consent APIs, state store, contracts and Runtime Extension lifecycle were not removed or modified.

Developer-local macOS validation on the matching source state:
- `flutter test test/managed_runtime_inference_section_test.dart`: **3/3 PASS**.
- `git diff --check`: PASS, no diagnostics.
- Targeted `flutter analyze lib/screens/native_inference_screen.dart lib/screens/managed_runtime_inference_section.dart`: **not clean**; it reported 3 warnings (unused `_runtimeConsentError`, `_runtimeConsentMessage`, and `_reviewRuntimeCandidates`) plus 3 info-level lints. These are recorded, not represented as a passing analyzer result.
- The user-provided diff confirmed only the screen import/invocation removal and deletion of `runtime_extension_consent_section.dart`.

Source commits on `main`: screen update `e9315f11f35733a663b09a8a2c562be7bcba3192`; widget deletion / resulting source HEAD `7c81315f480b116e89f56c1c2019169174c58f22`. No Backend consent or UMRPM install lifecycle code was changed.

## 2026-11-26 — Bundled Runtime catalog validation passed

The developer ran the focused Runtime catalog validation locally on macOS against main source HEAD `380c7b180081291222d4891b03cabfc8c735517d`. Both service and widget suites passed (6 tests total), targeted analysis reported no issues across the four catalog/service/widget/test files, and `git diff --check` completed without diagnostics. Dart format was not included in the supplied command output and is not claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-26 — Bundled Runtime catalog loading isolated from widget-test scheduling (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Bundled Runtime catalog JSON parsing and asset loading now live in `RuntimeEngineCatalog`, with a validated injectable loader on the widget. Widget tests load the real packaged asset once in suite setup, then inject the parsed immutable catalog into each widget instance; a separate service test verifies the packaged asset contains 30 unique records and rejects malformed documents. This removes repeated asynchronous platform-asset reads from individual widget-test fake-async lifecycles. No Runtime installability or managed lifecycle behavior changed. Source commits: `b2a1566418dc642d6c6502469ed2c29186ff9f2f`, `d5054f377c884fd3c7406d404eec963dc8c84fc3`, `4b1427a6639bfe222163857293b0b6140698c4cf`, `f4c2b040e2431d4c90c6e555f0bbd5e7f3409a37`. Local Flutter tests, formatter and analyzer remain pending. See Validation Log and Changelog.

## 2026-11-26 — Bundled Runtime widget-test synchronization correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The fixed 30-engine Bundled inference widget tests now wait for the catalog GridView through a bounded pump helper instead of `pumpAndSettle()`, which timed out while the indeterminate loading indicator kept scheduling frames. Production UI behavior is unchanged. Developer-reported pre-fix result: 1 test passed, 3 timed out; root `git diff --check` completed without diagnostics. Source commit: `90d9519541d3f05634d6a7bf8ebbd121bfe42941`. Post-fix local formatter, focused test and analyzer validation remain pending. See Desktop setup documentation, Changelog and Validation Log.


## 2026-11-26 — Move the fixed 30-engine catalog into Bundled inference engines (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop now loads a fixed 30-entry official Runtime project catalog from an app-owned asset and renders it in Bundled inference engines, independent of model selection or a Discovery Runtime search. Each card reports Installed only when its declared managed Runtime ID exactly matches the installed Runtime Registry inventory; the only currently registered mapping is `llama.cpp-cli` → `llama.cpp`. All other entries remain Not installed unless a future exact mapping and managed installer are implemented. Every not-installed card shows an Install button, currently disabled because no source-specific managed installer is available; llama.cpp's existing direct-upstream path downloads an archive only and does not install it.

The Discovery Runtime Desktop section, widget and widget test were removed. Model compatibility, consent/installer lifecycle, activation, managed inference and the Backend Runtime Discovery API/contracts were not deleted. No parallel installer or Registry was introduced.

Source commits: catalog asset `4028fc8142b964946345e52a85500ce32b1c099b`; pubspec `8172a3a9614dd7452f872dea33ea74efc47e82b0`; Bundled UI `7eb2a092da506869dc3d86e0165194194735c85c`; widget tests `e428d3f9639697f6d06b02c2fa4aa10c74d22f4a`; screen removal `b84d11c31ec55598022aaa07135652b6f774ae06`, `c5795cc1636c608e9a1690a94768b0f46227ed7a`; Discovery widget/test deletion `d9b77dc2c53393987c6b5d9df98ed75f25a7e498`, `712667cd66a73cbe2a20e0ba77d9509517564177`.

Developer-local Flutter format/test/analyzer and root diff-check are pending. The UI migration does not establish that any additional Runtime is installable, installed, active or ready. See Desktop setup documentation, Changelog and Validation Log.

## 2026-11-25 — Runtime Discovery catalog expanded to 30 engines (LOCAL VALIDATION PENDING)

The existing official upstream Runtime catalog and model-scoped Discovery Runtime grid now cover 30 curated project identities. The API defaults to and permits 30 results, and Desktop requests the full catalog. The 30 records span language, general ML, ONNX, diffusion/image/video, speech, edge/mobile, serving and distributed inference. This is discovery-only: repository allowlisting does not verify release artifacts or establish host compatibility/installability/readiness. Only llama.cpp retains its existing registered direct-acquisition adapter; the other 29 remain discovery-only. Backend/Desktop local validation is pending. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, ADR-118, Changelog and Validation Log.

## 2026-11-25 — Official Runtime Discovery engines displayed as cards (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing Discovery Runtime UI now presents every source-verified official upstream Runtime returned by the current model-scoped discovery response in a responsive grid of cards styled after Bundled inference engines. The current app-owned catalog contains nine official project identities: llama.cpp, Ollama, MLX-LM, MLC LLM, whisper.cpp, vLLM, OpenVINO, TensorRT-LLM and SGLang. Community search results and Runtime Extension descriptors remain outside the official grid and retain their existing provenance treatment. The existing llama.cpp acquisition action remains consent-gated; no other engine is made downloadable/installable by this UI change. Backend catalog, API, trust, compatibility and lifecycle behavior are unchanged.

Source commits: UI `7683541f48c8cf42f3774f13dfd9f4407756a910`; widget regression `fbdb4cc50260e5e3db85a50a738be45130af11a9`; callback type correction `97a03d2b5cb5fd2d52982d4d8d7a23ca9da4d195`. Developer-local Flutter format/test/analyzer and root diff-check are pending. See `docs/history/CHANGELOG.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-25 — Batch 06 integration validation: developer-local PASS

After pulling `c3481b10fca7847ef54689bcbdf5cc2f19630d4d`, developer reported:
- Focused pytest across Debug acceptance, Release acceptance/preflight, Activation composition, and Backend lifespan: **36 passed in 0.79s**.
- Targeted compileall: PASS.
- Targeted Ruff: PASS (`All checks passed!`).
- Root `git diff --check`: PASS.

These are source-level integration and static-validation results. They do not close operational Batch 06: real signed Development manifest/artifacts, explicit replay provisioning, acquisition/install, live probes, activation/rollback, fresh-process recovery, and managed inference still require actual local evidence. Production Release acquisition remains fail-closed pending release-owned trust configuration and replay state.

## 2026-11-25 — Batch 06 Debug rollback exact artifact identity: local tests PASS

Developer pulled through `b954bdf731aad25b17ab611febbb4cc17fecc71c` and reported:
- Ruff: PASS.
- `tests/test_runtime_batch06_debug_acceptance.py`: 10 passed in 0.15s.
- compileall: PASS.
- `git diff --check` passed on the prior revision before the fixture correction; a post-pull rerun remains outstanding.

The focused Batch 06 Debug acceptance harness is locally validated. This does not close the operational UMRP acceptance gates: genuine signed Development trust/configuration and replay checkpoint, real acquisition/install, activation/recovery/rollback, and managed inference remain unverified. Production Release acquisition stays fail-closed.

## 2026-11-25 — Batch 06 rollback test fixture correction

Developer-local run against the prior Batch 06 rollback identity commit: Ruff passed, compileall passed, root diff-check passed, but focused pytest found 1 failed / 9 passed because two test assertions used `self._Controller` rather than the module-level `_Controller` fixture class. Corrected both references in source commit `edaa9ba0e37de41060660e05fd2f5cce50cc5cac`. Validation Log and Changelog now record the observed results. **Post-fix local validation remains pending**; do not infer pytest success until rerun against the updated main.

## 2026-11-25 — Batch 06 Debug rollback exact artifact identity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A source audit found that the Debug acceptance harness's rollback gate compared only Runtime ID/version, while `RuntimeActivationController.status()` exposes only those two fields. That was insufficient to prove restoration of the exact previously active artifact. The harness now resolves the active `RuntimeRecord` and compares target, package SHA-256, Manifest sequence/digest, candidate fingerprint, package directory, entrypoint and installation timestamp. Fresh-process Backend recovery emits and compares the same exact identity. A regression covers the false-positive case where Runtime ID/version remain unchanged but the artifact digest/fingerprint differs.

Source commits: `1337c6ba8a14b80ce23982348c80a4fa3038fab5`, `b44ba53c83903684d55096cecf7ce3615271480d`, `c43de362968dfdebde2d2e6a75c260dba1035066`.
Documentation commits: Validation Log `92d7ba647337c62d43e223b6761e851122ecf5f6`; Changelog `7e2b7479998a910bba2a374b41a040c6fffcd39d`; Native Inference Runtime Checklist `e1cff040b431c50554bd293399019bc832540640`.

**Validation: PENDING on developer macOS.** Ruff, focused pytest, compileall and root diff-check must be run against the latest `main`; no PASS is inferred from source commits. The production/Release trust configuration remains fail-closed. A real external Development public trust config and matching private signing key under developer control, plus explicit replay provisioning, are still required for actual activation/rollback/recovery acceptance. Private signing material must not be committed or shared.

Next: run the exact commands in `docs/history/VALIDATION_LOG.md`, then continue the signed Development Runtime install → activation → recovery → managed inference acceptance.

---

## 2026-11-25 — ADR-119 implementation slice 1: typed durable model-adapter binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The existing `RuntimeExtensionStateStore` now persists a distinct `RuntimeExtensionModelAdapterBinding` record. It binds the full active Runtime candidate including `candidate_fingerprint`, exact signed Extension identity, immutable ZIP package SHA-256, ABI, model format and task. Creation requires an active Runtime record, matching signed declaration and durable `inference.model_adapter` grant; revocation blocks new bindings. Existing schema-v1 state migrates in memory to schema v2 without dropping custom-protocol bindings. Regression tests cover persistence, consent/revocation, exact candidate/declaration matching and migration. Local macOS Ruff/pytest/compileall/diff-check are pending. No API bind route, execution lease, WASM prepare/finalize or managed inference execution is implemented. See ADR-119 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-25 — ADR-119 whitespace recheck PASS; model-adapter implementation remains pending

The developer confirmed a successful fast-forward to `356625a84c74299582609a13c8b7204466f83a34` and a clean `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD` (no diagnostics). Modified and untracked local runtime/application data under `backend/data/` and `data/` was left untouched. This is documentation whitespace evidence only; it does not validate or implement managed Extension model-adapter execution. Next: inspect the existing durable binding store, Wasmtime invocation lifecycle, active Runtime controller synchronization and managed generation route before making a bounded implementation change.

## 2026-11-25 — Runtime Extension model-adapter execution design (ADR-119 ACCEPTED; IMPLEMENTATION PENDING)

The next Runtime Extension slice is now specified: `inference.model_adapter` is a constrained two-phase WASM pre/post-processing adapter around an existing trusted app-owned Runtime inference driver. It does not execute engines, access model files or choose executable/Runtime identity. Prepare/finalize use the existing no-import Wasmtime ABI in separate fresh instances; the host owns model paths, driver execution, exact active Runtime candidate identity (including `candidate_fingerprint`), consent/revocation checks and lifecycle synchronization. Typed model-adapter binding and `generate-managed` integration are not implemented yet. See ADR-119 and `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.

## 2026-11-25 — Signed Runtime Extension model-adapter capability (FOCUSED MACOS VALIDATION RECORDED)

Added a separate `inference.model_adapter` capability. Its exact signed Manifest v1 may include `model_adapter` with ABI `myagent-model-adapter/1` and bounded supported-format/task lists. Backend admission rejects missing, malformed, duplicate or unpaired declarations; review exposes the verified support matrix; Desktop can explicitly grant/revoke the capability. Existing Manifest v1 packages without this optional field remain compatible. This is **not yet an executable managed inference adapter**. ADR-119 now defines the host-mediated ABI and security boundary; typed active-Runtime binding, registry integration and `generate-managed` execution remain the next implementation slice. No WASM host filesystem/network/process/model-file access is added.

Source commits: `f9bf80e586efd7645321e18dc4730a4203d712c5`, `a962887e67d01d13e29d28af373cef2dbd12d7ea`, `7079824bdb4d5281dd69181fcea68dabfe2a2dfc`. Developer-reported focused macOS validation: Backend Ruff PASS, 61 pytest tests PASS, compileall PASS, Flutter service tests 115/115 PASS, root diff-check PASS. Targeted analyzer reported 73 info-level findings; exit status was not captured. Managed Extension adapter execution remains pending. See ADR-111 and the Runtime Extension contracts.

## 2026-11-25 — Runtime Extension immutable package store (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

After explicit approval of a currently supported Extension capability, the exact signed Extension ZIP is stored once in a private, bounded, immutable SHA-256 content-addressed store under the Application State Root. Review and decline do not persist bytes. Binding and dispatch accept either the existing `package_base64` form or the stored `package_sha256` digest. Every use reloads and hashes the object, then rechecks current durable consent/revocation and re-admits the publisher signature, manifest and WASM module digest. The standard managed GGUF inference route and WASM isolation boundary are unchanged.

Store bounds: 65 MiB per archive, 128 objects, 256 MiB total; POSIX directories/files are 0700/0600. Objects are immutable and no retention/deletion policy is inferred. Source commits: `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3`, `9218c3d852d3e6b4bc0cceafe1026f3e55601970`. Developer-reported macOS validation: Ruff PASS, 49 focused tests PASS (0.89s), compileall PASS. Initial `git diff --check` found an extra blank line at EOF; that whitespace-only issue is corrected in a follow-up commit and requires a final diff-check rerun. See ADR-114 and `docs/protocols/RUNTIME_EXTENSION_PACKAGE_STORE_CONTRACT.md`.
## 2026-11-25 — Debug local Backend Runtime trust handoff (SOURCE COMMITTED; MAC VALIDATION PENDING)

The local launcher previously started Uvicorn without binding the selected app bundle version and without consuming the documented external Development acquisition-config path. It now reads `CFBundleShortVersionString` from the exact selected `desktop.app`, and optionally accepts `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH` through the existing Batch 06 bounded loader. The loader requires an external, regular, non-symlink file, strict bounded JSON, a valid acquisition schema and a `myagent-debug-*` Trust Domain; the config must also remain outside the selected app bundle. The launcher sets `MYAGENT_RUNTIME_DEBUG_MODE=1` and passes only the validated public trust document. With no explicit path, it clears inherited acquisition/debug variables and remains fail-closed. It never creates replay state or generates trust keys.

Source commits: loader `ff789263129ef6ad3ee0989eff0ed61feaa30403`; regression `c99af93cd0b1b6ade8177a728746889866cd7d42`; launcher `34369773dfe869ceb4326f650fe927963d402a0b`; shell escaping correction `572a39093ec1520b40d8cf932ffa412dfdbe8535`; final launcher correction `71c8261fb4be5f4962796cba091d50040d44280b`.

**Validation status: PENDING on developer macOS.** No config, key, manifest, artifact, replay checkpoint, installation, activation or inference was created by this source change. T6 remains OPEN. The developer must supply a real Development public trust config and keep its matching private signing key outside the repository/app bundle, then explicitly provision the sequence-zero replay checkpoint using the existing harness. See the Native Inference Runtime Checklist.

## 2026-11-25 — native macOS arm64/Metal llama.cpp archive created; audit pending

Developer-reported native build/install succeeded: **331/331** Ninja steps and all enabled Tools installed. Builder created `/private/tmp/myagent-llama-v1.0.0-darwin-arm64-metal/runtime-all-tools-v2.tar.gz` (77 entries, 22,490,805 bytes; unpacked 66,528,009 bytes), entrypoint `bin/llama-cli`, builder-reported SHA-256 `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`. Independent audit, independent digest capture, extraction and CLI smoke are pending. No provenance/trust/release approval is claimed; T6 remains operationally OPEN.

---

## 2026-11-25 — llama.cpp builder focused tests PASS; native build pending

The developer reports `python -m unittest tests.test_build_llama_cpp_runtime` completed successfully on macOS: **5 tests passed**. This is unit-test evidence only; native CMake build/install, archive, independent audit, SHA-256 and CLI smoke checks remain pending. Next step is a fresh native macOS arm64/Metal build using new paths. T6 remains operationally OPEN; acquisition remains fail-closed.

---

## 2026-11-25 — macOS temporary-path assertion portability fix (LOCAL REVALIDATION PENDING)

The developer's focused test run after the all-tools build correction reported 4 passed and 1 failed. The failure was a raw-string comparison between macOS temporary-directory aliases (`/private/var/...` and `/var/...`). The test now compares resolved `Path` values. Test commit: `416e1f46ef579a44c564fc0c1858bac41b3dd459`.

The revised test has not yet been rerun. Native build/archive/audit remain pending; no PASS is claimed. T6 remains operationally OPEN and acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp enabled-tools install dependency correction (LOCAL VALIDATION PENDING)

The second developer-run macOS arm64/Metal build passed the five focused builder tests and all 277 Ninja steps, but CMake install expected an unbuilt helper library (`libllama-batched-bench-impl.dylib`) because the builder built only the CLI/server targets while all Tools install rules were enabled. The builder now builds the complete default target set with Tests and Examples disabled and Tools/Server enabled; regression coverage verifies the unrestricted build and build-scope report. The runbook now documents this dependency.

Commits: builder `44428518e5c04c73d265f2316e9e77c0e216ecec`; test `3f2d22a6709f0718d6255ccf95cef33f826b7d6e`; runbook `9caf7dd13350d07e1c3c1940b18b313c0c9dc2b8`; validation `13ecfbb4b1d8e291ca3e55041929bb4b633b978a`.

Latest local validation remains pending. No archive/digest/audit/CLI smoke PASS or trust approval is claimed. T6 remains operationally OPEN and acquisition remains fail-closed.

---

## 2026-11-25 — llama.cpp native build install correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's native macOS arm64/Metal build compiled and linked all 277 Ninja steps, then failed during CMake install because `LLAMA_BUILD_EXAMPLES=ON` caused installation to request the unbuilt `llama-batched` example while the builder had built only `llama-cli` and `llama-server`. The builder now disables examples and explicitly enables tools; a regression test asserts the CMake configuration and build-report fields. The native runbook now requires a fresh build directory/output path after a failed partial build.

Commits: builder `62e528d8bc8c5ae5ac4163c678ebfcbd334345f6`; test `fa897cc4e31f70aacaf373090620868ab5e90748`; runbook `9bf17e066926e4a7c4b8d0bab7b530cc100952ba`; validation record `4b60efc08d785eb1f9ec602199d6a861a6f9b54d`; changelog `33a0b817e526d04d6ca28d63da66db7cc429af21`; Project Context `33dd869dcc79bd95b0d81d98e7c4afedd8f883f6`.

**Validation remains pending:** no post-fix local unit-test run, runtime archive, digest, independent audit or CLI smoke result is claimed. Re-run the focused Backend test and native build with a fresh empty build directory and a new output path. T6 remains operationally OPEN; no trust or acquisition approval is inferred. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`.

---

## 2026-11-24 — T6 source follow-up commit

The Desktop managed-inference visibility gate was tightened to require `model_ready=true`, `readiness=ready`, `inference_adapter_available=true`, GGUF and `text_generation` before showing the prompt panel. Source commit: `785d9f240c5ab843ca6ff8ffdeefcd23469192aa`. Local validation remains pending; see the T6 commands in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T6 managed Runtime → adapter → inference (SOURCE WIRED; LOCAL VALIDATION PENDING)

The existing Backend managed generation route revalidates startup recovery, the exact active signed Runtime candidate, model compatibility and the app-registered adapter. Desktop now exposes a prompt/result panel only when `model_ready=true` for the supported `llama.cpp-cli` + GGUF + `text_generation` vertical, calling the existing managed inference service. No bundled or external-daemon fallback is introduced. Widget tests and docs are committed; developer-local Backend/Flutter validation remains pending. Real signed Development trust/replay, actual install/activation and model-backed inference evidence are still required; T6 is OPEN. See `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md`, `docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Native-only Runtime catalog focused validation PASS

Developer-local rerun after pulling the corrected assertion: `flutter test test/native_inference_service_test.dart` **115/115 PASS**; `flutter test test/discovery_runtime_section_test.dart` **10/10 PASS**; targeted Flutter analyzer reported 82 info-level diagnostics with no warning/error diagnostics in the supplied output (exit code not separately captured); root `git diff --check` **PASS**. Backend focused Ruff, 19 tests and compileall were previously reported PASS after the TypeError correction. Focused validation is closed for these scopes only. Runtime artifact download, publisher signature verification, signed UMRP candidate, install, activation, readiness and live inference remain unproven and out of scope.

---

## 2026-11-24 — Native-only Runtime catalog Desktop validation correction (LOCAL REVALIDATION PENDING)

The developer's NativeInferenceService Flutter suite passed 115/115. The Discovery widget suite exposed one stale test assertion: it expected `signed UMRMP candidate binding`, while the UI correctly renders `signed UMRP candidate binding`. The test-only typo was corrected in commit `e7880b80d42a7a177e1e205154155674fefe2cfb`; no production UI behavior changed. Targeted analyzer output contained 82 info-level findings and no warning/error diagnostics, but its exit code was not captured. Root `git diff --check` passed. Re-run both focused Flutter suites, analyzer and root diff-check on latest `main` before recording Desktop PASS.

---

## 2026-11-24 — T5 Desktop native-only discovery regression correction (LOCAL REVALIDATION PENDING)

The developer's focused Desktop run passed all 115 Native Inference service tests. The Discovery widget suite had two failures because tests still expected the obsolete “Install unavailable” literal, while the cards now render source-specific discovery-only explanations. The targeted analyzer output showed 82 info-level findings and no warning/error diagnostics; its exit code was not captured. The UI no longer emits stale Homebrew/package-manager wording for discovery records and explicitly states that catalog metadata does not authorize installation. Widget tests now assert the rendered discovery-only reasons and the absence of an Extension install action. Commits: UI `b05619909d0a3db58d67b91f8287868bf6f23296`; tests `9be3dbd3893f0862a81e8d59a320ae4ce5d99924`. Re-run both focused Flutter tests, targeted analyzer and root `git diff --check` on latest `main` before recording PASS.

---

### Runtime catalog validation correction (2026-11-24)

Developer ran the focused Backend suite: 19 tests passed; `compileall` passed. Ruff reported one TRY004 issue at `backend/agent/inference/runtime_discovery.py:43`; it was corrected to `TypeError` in commit `ddb8bd2087abab8ef81092ec7fc8c55ad6e9878a`. Post-fix local Ruff and regression validation remain pending.

## 2026-11-24 — Native-only Runtime catalog integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

MYAGENT Runtime Discovery now loads its nine exact official upstream Runtime project identities from the versioned `backend/agent/inference/runtime_discovery_catalog.json` rather than a Python hardcoded tuple. The existing authenticated, model-scoped Desktop discovery API remains the integration boundary; bounded public GitHub search continues to return unverified community sources separately. Homebrew formula discovery and the Runtime Discovery Homebrew installation endpoint were removed. The catalog policy is native host packages only: no Docker/container engine or external package manager is invoked. Exact GitHub Release metadata remains read-only and is not installation authorization. ADR-118 and the Runtime Discovery contract record the decision. Local Backend/Desktop validation is pending; no download or real install is claimed. Source snapshot: `e40fe356c61f3f48ab6982773663d7700b7d4ac7`. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, `docs/architecture/ADR-118-native-runtime-catalog.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T5 Real installable Candidate binding (BACKEND VALIDATION PASS; OVERALL T5 OPEN)

T5 source now connects the exact Downloaded Models source selector to the current signed UMRP v2 candidate review path and rechecks that selector plus exact signed Manifest/candidate identity at approval time (ADR-117). The Backend reuses the T3 inventory resolver, approved-root inspector, signed compatibility profiles and measured host target; it creates a review session only when the exact signed Manifest sequence/digest plus runtime/version/target/candidate-fingerprint tuple matches a current signed catalog review and both installability and registered inference-adapter gates are true. Desktop forwards and verifies source kind/model/revision/artifact/task and binds approval to that complete selector. The existing one-time consent, fresh signed-manifest/replay/candidate revalidation and UMRP installer remain authoritative.

Ollama daemon-owned payloads remain outside managed UMRP installation. Homebrew remains system-managed. Extension discovery remains non-installable until real publisher-signed descriptor envelopes and release-owned descriptor trust are available; no trust material or signatures are fabricated. Installation remains inactive and does not imply activation or readiness.

**Status:** T5 implementation and regression tests are committed to `main`; latest T5 code/test correction is `5a38ebf6e2d4c702cc18c5a6c4bbb3d41ba9f283` (earlier implementation commit `aad23fc4f4466d924ad672e0fa90ede2c33c7708`), and ADR-117 is `5620a3726fad8bacada3547ad364c745caf9082d`. Developer-local Backend focused validation on source HEAD `28982dbde` is now PASS: Ruff clean, 127 focused unit tests passed, and targeted compileall completed without diagnostics. Overall T5 remains OPEN / NOT ACCEPTED pending Desktop Flutter tests/analyzer, root `git diff --check`, and genuine signed Release candidate evidence; current acquisition/trust inputs remain fail-closed. No real installation, activation or readiness is claimed. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T4 Unified Discovery (FOCUSED DESKTOP VALIDATION PASS)

T4 Unified Discovery source is committed on `main`, including the follow-up UI wording correction at `44a77db7b6783ed914f5f6caced080b5f3c38064`. Developer-reported local validation passed: Discovery widget tests **10/10**, Native Inference service tests **112/112**, targeted analyzer **78 info / 0 warnings / 0 errors**, and repository-root `git diff --check` with no diagnostics. Formatter-only local changes were reverted; no formatter change remains in the Desktop source.

**Status:** T4 is accepted within the focused Desktop Unified Discovery scope. Legacy and Runtime Extension records remain represented in the shared discovery flow; provenance, trust and host compatibility remain distinct, and Extension discovery does not authorize installation. This is not full application/E2E or managed Runtime install/activation/readiness/inference acceptance. The next Local AI Setup task is T5 — Real installable Candidate binding. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

---

## 2026-11-24 — T4 Discovery UI follow-up (SOURCE COMMITTED; REVALIDATION PENDING)

Developer-local validation exposed two Discovery widget assertion mismatches: legacy-only results expected the upstream-specific heading, and the Extension card expected canonical UMRMP wording. The UI now selects “Upstream Runtime results” for legacy-only records and “Unified Runtime results” when Extension records are present; the Extension explanation uses “signed UMRMP candidate binding”. Follow-up commit: `44a77db7b6783ed914f5f6caced080b5f3c38064`.

The preceding local run reported Native Inference service tests **112/112 passed**, Discovery widget tests **2 failures**, and targeted analyzer **78 info / 0 warnings / 0 errors**. These results predate the follow-up source commit. Re-run formatter, both focused tests, targeted analyzer and root `git diff --check`; T4 remains OPEN until the new source is validated. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T4 Unified Discovery Desktop rendering repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop unified Runtime result-card block contained 22 literal escaped-newline sequences inside Dart expressions, causing the reported parser cascade and secondary type diagnostics. The block is repaired and formatted in `desktop/lib/screens/discovery_runtime_section.dart`. The shared list retains Legacy and Runtime Extension provenance; Extension trust/compatibility remain distinct and Extension discovery records remain non-installable. Existing service/widget regressions cover merge behavior, Legacy fallback when Extension discovery is unavailable, and Extension provenance/non-installability.

Commits: `9d1fc062b21cae4f09c88d6d268ad63d79a8d637`, `c86d2dd26bad9c9303ab7efc6f15290af372d206`. Developer-local Dart format, focused Flutter tests, analyzer and diff-check are pending; no T4 PASS is claimed. See `docs/history/VALIDATION_LOG.md`.

---


---

## 2026-11-24 — T3 Compatibility-backed Runtime Recommendation (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T3 source changes are committed on `main`: model compatibility requests now preserve exact Hugging Face/Ollama/local-file source identity and resolve it against Unified Model Inventory; managed artifacts are inspected through the approved-root bounded inspector; runtime profiles come only from the current verified signed Manifest v2 catalog and are matched against the measured host target. The API exposes `compatible`, `incompatible`, `unknown`, and `requirements_incomplete`. Ollama daemon-owned models remain `unknown` for UMRP managed-runtime recommendation. Adapter availability, installability, installation, activation and readiness remain separate. Desktop sends source identity and displays the recommendation outcome while keeping install review gated on an exact installable signed candidate.

**T3 implementation source snapshot:** `main` at `ae455d57797b9e9f052ff8de774a7ef3ff74f310` before the documentation-only sync; this is not a validation PASS. The focused developer-local validation suite is recorded as pending in `docs/history/VALIDATION_LOG.md`.

**Status:** implementation committed; developer-local Backend Ruff/unit/compileall and Desktop format/Flutter tests/analyzer/diff-check remain pending. No T3 validation PASS is claimed. See `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`, `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, and `docs/history/VALIDATION_LOG.md`. T4 remains next after T3 local validation passes.

---

## 2026-11-24 — T2 source-aware model handoff validation PASS

Developer-local validation on `cb3f35e0384deabe881092f539fd168e27b3eb2d`: Desktop formatting passed; `native_inference_service_test.dart` passed **109/109**; targeted analyzer reported **83 info-level findings and zero errors/warnings**; Backend Ruff passed; focused Runtime Discovery + Model Inventory tests passed **30/30**; targeted compileall and both `git diff --check` invocations completed without diagnostics.

**Status:** T2 — Downloaded Models → Runtime Discovery source-aware handoff is accepted for the scoped Hugging Face/Ollama/Local File entry flow. T3 — Compatibility-backed Runtime Recommendation is the next task. This does not establish compatibility, installability, trust, installation, activation, readiness or end-to-end inference. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`.

---

## 2026-11-24 — T2 Desktop validation findings and targeted fixes (VALIDATION STILL OPEN)

Developer-reported local results on the pre-follow-up Desktop revision:
- `flutter test test/native_inference_service_test.dart`: **PASS, 109/109 tests**.
- `dart format --output=none --set-exit-if-changed` reported that `lib/services/native_inference_service.dart` and `test/native_inference_service_test.dart` need formatting. Because `--output=none` was used, neither file was rewritten.
- Targeted `flutter analyze`: **FAIL, 2 errors**: undefined `_searchController` in `native_inference_screen.dart`, and removed `FilePicker.platform` API in `runtime_extension_consent_section.dart`. Remaining findings were info-level lints.
- `git diff --check 0ce3db915148d4c7ba2896e7e21cb17910ea4b37..HEAD`: no diagnostics.

Follow-up source fixes committed directly to `main`:
- `0acf2679c193b1bd8a99e1039bd39d928d4e16ee`: refresh Runtime Discovery with the empty query instead of referencing a search controller owned by the extracted child section.
- `e3705aaa15834a65bdcdf71e841da37b223d88d6`: migrate Extension package selection to the `file_picker` v12 `FilePicker.pickFile()` API and its nullable single-file result.

The 109 passing tests predate these two fixes and do not validate them. Re-run formatting, the focused test suite and targeted analyzer after pulling these commits. Backend T2 validation is also still required. **T2 remains OPEN; do not start T3.**

---

## 2026-11-24 — Repair Desktop Native Inference service for Local AI Setup T2 (SOURCE COMMITTED; DESKTOP VALIDATION PENDING)

The historical healthy Desktop service baseline was identified at commit `67fd1792452106a8abf9e1ab9c0177cb677a24f3` (3,691 lines; unique method declarations). The later Runtime Extension consent insertion left a truncated regular expression and repeated service method blocks; the pre-repair `main` file contained 6,649 lines and duplicate declarations.

Restored the service from the healthy historical baseline, then reapplied only the source-aware Runtime Discovery client contract: required `source_kind`, optional exact `revision` (up to 71 characters for Ollama SHA-256), `artifact_id` and canonical `task`, plus response identity checks. Reconstructed the Runtime Extension consent service methods required by the existing Desktop consent screen and regression suite, without retaining duplicated service tails.

Commits:
- `d69438cb4a16edd9b8ab4dc14bc7f1254b008646` — restore healthy Native Inference service and reapply source-aware T2 client.
- `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd` — add task-forwarding and source-kind response-mismatch Desktop regressions.

Static repository review confirms one declaration per service method, all NativeInferenceService references in the two affected screens and focused test file resolve, and the test file contains seven source-aware Runtime Discovery cases plus six Runtime Extension consent cases. These are source inspections, not executed Flutter validation.

**Status:** T2 remains OPEN. Developer-local Flutter test, analyzer, formatter and diff checks are required before acceptance. T3 must not start until those checks pass.

---

## 2026-11-24 — PRIORITY BATCH REGISTERED: Local AI Setup — Model-to-Runtime Integration Audit & Completion

**Priority:** Current Local AI Setup integration priority. Track: [GitHub issue #339](https://github.com/MiladShzDev/workflow/issues/339).

**Execution order (do not reorder without an evidence-based dependency reason):**
1. **T1 — Unified Model Inventory Contract:** audit and define one source-aware inventory contract for Hugging Face and Ollama; include stable model/source identity, revision, format, architecture, task, artifact references and inspection/validation state. Include models present only in the Ollama daemon. Unknown metadata remains unknown.
2. **T2 — Install engine entry flow:** preserve model ID, source kind and task from Downloaded Models into Runtime Discovery for both providers; handle stale model references, unavailable Ollama daemon and incomplete metadata.
3. **T3 — Compatibility-backed Runtime Recommendation:** derive recommendations from inspected model requirements and measured host capabilities; expose compatible, incompatible, unknown and requirements-incomplete outcomes.
4. **T4 — Unified Discovery:** converge Legacy Runtime Discovery and Runtime Extension Discovery into one Desktop-consumable flow without erasing provenance, trust or installability distinctions.
5. **T5 — Real installable Candidate binding:** map discovery results only to exact, trust-verified candidates with immutable artifacts, target and dependency closure; use signed Manifest v2, explicit consent and UMRP for installation.
6. **T6 — Managed Runtime → Native Adapter → Inference:** connect install, Registry publication, activation, health/readiness and the matching native inference adapter; keep Installed, Active and Ready distinct.
7. **T7 — End-to-End acceptance:** validate Hugging Face and Ollama from model acquisition/discovery through real inference, including preinstalled Runtime, incompatible Runtime, untrusted candidate and install/activation/readiness failure cases.

**Acceptance:** both model sources must reach actual inference through the managed lifecycle; search visibility or Homebrew system installation alone is not acceptance. Discovery, trust, compatibility, installability, installation, activation and readiness remain separate states. No fabricated signing keys, signatures, manifests or artifact digests.

**Execution discipline:** repository/context and contract audit precedes implementation; each task receives focused regression tests; final acceptance requires local validation evidence. After validated milestones, sync domain docs, validation log, changelog, project context and this root index. Do not expand Connector/Adapter catalog work unless the integration audit proves it necessary.

**Current status:** T1–T4 are accepted within their documented focused scopes based on developer-reported local validation. T5 — Real installable Candidate binding is source-implemented on `main`; its focused Backend validation slice is PASS (Ruff, 127 unit tests, targeted compileall) on source HEAD `28982dbde`. Desktop service structural recovery is committed as `ecff22273300576949a79b8ad6e0e88b2bcaeb25`; developer-local focused Flutter tests passed 125/125; targeted analyzer reported 83 info-level lints and no error/warning diagnostics in the supplied output; root `git diff --check` passed. Formatting was intentionally omitted; analyzer exit code was not captured. Overall T5 remains OPEN; genuine signed Release candidate evidence is not currently available because checked-in acquisition/release trust inputs remain fail-closed. Extension discovery has no publisher signature envelope, and Ollama daemon payloads remain outside managed UMRP. Do not proceed to T6 acceptance until the remaining T5 gates are satisfied.

---

## 2026-11-24 — Host Collector / Runtime Extension Discovery integration (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

Added the authenticated read-only Runtime Extension discovery endpoint. The existing SystemProfiler feeds the HostCapabilityInventory mapper and descriptor target/dependency/requirement resolver. The app-owned source registry now includes the first official connector for the pinned llama.cpp GitHub Releases source. The connector converts stable-release assets with upstream SHA-256 metadata into unverified Descriptor v1 records; it never promotes source metadata into signature trust or installability. The Host Collector/Discovery/Resolver slice passed developer-reported focused Backend validation (Ruff, 30/30 tests, compileall). The new connector slice is source-committed and local validation is pending.

This closes the Host Collector/Discovery application-wiring slice and adds the first official source connector only. Additional official connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion and installer execution, live inference dispatch, the four managed adapters, Desktop E2E and real Release trust provisioning remain open. See `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension resolution Batch 2 focused validation PASS

Developer-reported local validation on the corrected main revision: targeted Ruff passed; `tests.test_runtime_extension_resolution` passed **13/13**; targeted `compileall -q` completed without diagnostics. This verifies the import-order correction and closes the focused pure-mapper lint/unit/compile gate. Live host collector/API wiring, production connectors, descriptor trust, Manifest v2 mapping, managed lifecycle, inference and Desktop integration remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension resolution mapper import correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-local validation reported one Ruff I001 import-order issue in the new resolution test module. The focused suite passed 13/13 and targeted compileall completed without diagnostics before the correction. The test import block has now been reordered in commit `b7ee93dd021d8665cd03a78ee388dd9ec4a2b89c`; runtime code is unchanged. Revalidation on corrected HEAD is pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — Runtime Extension host-inventory mapping foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a pure mapping boundary from measured `SystemProfile` values into `HostCapabilityInventory`. It normalizes OS/architecture aliases and reports measured RAM, storage and GPU memory in bytes/GiB while requiring explicit ABI and accelerator/backend inputs. It deliberately does not infer hardware capabilities or claim to be a live host collector. Regression tests cover measured-value mapping and unsupported architecture rejection.

Source commits: `f1a29a75d3325d0fff950906f9fa919947424039`, `a073f457ada1b8a0ba137f9f4c6cc5ec1714e877`, `7988caa4f60607482f193aac197bf3ebb57d5766`.

Local Ruff, focused unittest and compileall are pending. Exact commands are in `docs/history/VALIDATION_LOG.md`. The live host collector/API wiring, trusted descriptor catalog, executable install-plan mapping and signed Manifest v2 integration remain open.

---

## 2026-11-24 — Runtime Extension focused Backend validation PASS

Developer-local validation of source commit `fe39ca8a4e07ff4be13e699eb82b47a45e46d932` is confirmed: targeted Ruff clean, focused Backend unittest suite **57/57 PASS**, and targeted `compileall` completed without diagnostics. This is focused validation, not full Backend/Desktop or signed Extension end-to-end acceptance. Detailed commands and scope are recorded in `docs/history/VALIDATION_LOG.md`; project status is synchronized in `docs/00_PROJECT_CONTEXT.md`.

---

## 2026-11-24 — Runtime Extension release/API lint correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

Corrected the two reported Ruff findings in the Runtime Extension release module and API tests. The change is limited to import source/order and does not intentionally alter runtime behavior or API contracts. Developer-provided pre-correction evidence was 57/57 focused Backend tests and successful targeted compileall; Ruff reported UP035 and I001. Revalidation on this corrected source is pending. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.

---

## 2026-11-24 — Runtime Extension durable authorization and dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Batch 3 source now includes durable consent decisions, permanent Extension and capability revocation tombstones, exact package-identity capability grants bound to the publisher signing-key ID, exact Runtime ID/version/target bindings, and a signed Extension protocol dispatcher. Dispatch requires the bound managed Runtime to be active and re-verifies the signed manifest and module digest before invoking the sandbox. The dispatcher is registerable through the app-owned ManagedRuntimeInferenceAdapterRegistry; no descriptor/model metadata can inject dispatcher code.

The bounded state file lives under the existing Application State Root, uses the managed Runtime cross-process lock, private atomic writes and fsync, and stores authorization metadata only (never module bytes or secrets). Revocation blocks future dispatches but does not forcibly stop an in-flight guest call.

Source commits: 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24, 05fc6cadf5f876a7b6a6a9481ac33927a65acac7. Developer-local Ruff, focused tests and compileall are pending. The dispatcher still requires explicit application composition. No HTTP consent endpoint, automatic FastAPI startup wiring, Manifest v2 mapping or complete Batch 3 acceptance is claimed. See docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md, docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md and ADR-111.

## 2026-11-24 — First official Runtime source installer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Universal Runtime Discovery flow now includes a first source-specific installation path for macOS Homebrew core:
- Exact app-owned runtime IDs: `homebrew:llama.cpp`, `homebrew:ollama`, `homebrew:whisper-cpp`, `homebrew:openvino`.
- Backend revalidates formula name, tap, stable version and enabled/deprecated state through the official Homebrew Formula API.
- Desktop presents an explicit installation confirmation and calls the authenticated local Backend endpoint. The Backend invokes the bounded Homebrew executable with a fixed argument vector; no client-supplied URL, formula, filesystem path or command is accepted.
- Homebrew handles its own package integrity and dependency installation.

This is a **system-managed installation**, not a UMRMP-managed Runtime. The result is deliberately not registered in the managed Runtime Registry and is not marked active, model-compatible or inference-ready. Homebrew must already be installed. Windows/Linux, direct GitHub Release adapters, managed Runtime registration/activation, and additional Runtime sources remain open.

Source commits: `8df3f98968b829a167783bb5eace4a3e0ccd5559`, `f7795b42783975d8e41ef5a8fb9af0f2fa5713a8`, `0163ec4a50dd4891117e0a18b5cdfa704b7d3e71`, `99668aecbd0c670a33cea6a424b9a2c89362dd38`, `8ddead648b353c6a4e648648f151405e07986601`.

**Validation:** developer-local Backend tests, Ruff, compileall, Flutter tests and targeted analyzer are pending. No local PASS or real installation/activation/inference acceptance is claimed.

## 2026-11-24 — Existing UMRMP install path: Debug configuration handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Repository audit confirmed that the existing model-scoped review, explicit consent, durable install operation, Runtime Manifest v2 downloader/installer, inactive Registry publication, activation, signed probes and rollback are already connected. The missing Debug integration was the trust-config handoff: macOS Runner previously read only the bundled resource, which is intentionally `{}`.

Source changes reuse that same path:
- macOS Debug may read an explicit external `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH`; the bounded reader rejects symlinks, non-regular/oversized files, app-bundle-contained files and trust domains without the `myagent-debug-` prefix.
- Release behavior remains bundle-resource-only and never inherits a caller-supplied trust config.
- Backend Debug mode independently enforces the Development Trust Domain. The approved install path now reuses the same canonical acquisition-context initializer as review/activation.
- Native Inference status reports whether the validated config and pre-existing replay checkpoint are available, without fetching a manifest or mutating state.

Setup and local commands are recorded in `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`. This change does not supply a signing key, signed manifest, artifact hosting, dependency closure or signed probe policy. It does not claim that an actual Runtime can yet be installed until those real Development release inputs are available.

**Validation:** pending developer-local Runner XCTest, Backend focused tests/Ruff/compileall and Desktop focused tests/analyzer. No runtime installation, activation, readiness or inference PASS is claimed.



## 2026-11-23 — Universal Runtime Discovery Desktop focused validation PASS

Developer-reported local validation on `88b83f02b3615fb0e0b69ffe679a5e985430b0e6`: the focused Flutter suites `test/native_inference_service_test.dart` and `test/discovery_runtime_section_test.dart` passed **108/108**. Targeted analysis of `native_inference_screen.dart`, `native_inference_service.dart` and `discovery_runtime_section.dart` reported **62 info-level diagnostics, with no warnings or errors**. The two prior widget-test failures were addressed by scrolling the install button into view before tapping and accounting for the intentional project-name/vendor duplicate label. Dart formatting is not a gate. This PASS is limited to the reported focused Desktop checks; signed Runtime acquisition, installation, activation, model readiness and end-to-end inference remain unaccepted/open.


### Universal Runtime Discovery Ruff whitespace correction (2026-11-24)

Developer-provided Ruff `--select I --diff` output identified the remaining I001 cause precisely: one excess blank line after the third-party `httpx` import. The source now removes only that blank line. Focused tests previously passed 10/10; Ruff recheck after this correction is pending.


### Universal Runtime Discovery Ruff import-order follow-up (2026-11-24)

Developer-reported focused Backend tests passed 10/10. Ruff continued to report two I001 import-order findings after the first attempted fix; the exact ordering has now been corrected (standard-library `import` statements before `from` statements). Final Ruff recheck is pending.


### Universal Runtime Discovery lint correction (2026-11-24)

Developer reported focused Backend tests passed 10/10 and compileall completed without diagnostics. Ruff initially failed with two I001 findings and one SIM117 finding. The three exact findings have been corrected in source; re-run focused tests and Ruff after pulling the correction. Final lint PASS is pending. No Desktop validation or Runtime installation acceptance is claimed.
## 2026-11-23 — Universal Runtime Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

A new authenticated, read-only Runtime Discovery path is connected to Downloaded Models. The Backend revalidates the handed-off model ID against the managed model inventory and returns bounded model context (format, inspected architecture when available, trusted task metadata when available, source kind and size). Runtime discovery is not blocked when the model task is unknown; compatibility assessment remains unavailable until task metadata is reliable.

Current upstream sources:
- GitHub public repository search, with exact upstream repository allowlisting for recognized projects. Public community repositories remain visible but are explicitly marked unverified.
- Homebrew Formula API for the currently allowlisted inference formulae: llama.cpp, Ollama, whisper.cpp and OpenVINO, including stable formula version and package metadata.
- Hugging Face Hub and Ollama Library remain model-catalog sources, not general Runtime binary catalogs. They are not misrepresented as Runtime registries.

Security boundary: all upstream discovery records are non-installable. Discovery does not download or execute binaries and does not create a trusted Runtime candidate. Installation still requires an app-owned installer adapter, exact signed immutable package/dependency closure, signed probe policy, trust/replay validation and explicit consent. GitHub public search rate limits and partial source availability are surfaced as source status.

Source commits: 3cf5c62e9ec1cfea5fca7b22b826b11067452857, df66d014e801f8d1a5b0e43d4baec2540d07aa52, b2354141192d13a7308fb981c4d52b1531077636, 8e9af615873784c3e0e4098af648a2bc1d49eaf2, b050b114c3558d48e69568bedaa4e560781cd7c5, 752fef8f7e96070151948e771cf05d5f1f9d0c89, a6506bdb78eb96175f6f38b12fcfaca0c3971959, 100deb60ca36ebc4507859db9ff06962b869fd1b, b35c3ef74f562d6f7faaddd9f5e013499ac0648d, 2fbf81570b92510a57024190166d2b714fb0fd95, 0937dc1919f309e5ea5e5a73fc21f0dfd58ecc4b, 32dcbb4f05452239d3e8ae251337b53db17449b0, 6f07386889ab34a5048758906ec70f8435885649, 93c3264fcac70a637d9a150d4b6c72aa81a510a6, a0a9124d117d849e5efb5f09aa7cc1f3540866db, d49e5d72f4412e95a1f0d8058026182cc2ba47e7, a5700b15d1b3fb9a69c456ec8dfbd4b4ff6ab75f, 65e09e797a648c84ce5620f4266e990b0aac1a7c, da27508ca308ffd7f40b02c53de33a53410938a6, 87a596277e6d8dfe6176fb2f5f4aa2bbbc78e473, 3773651c746ff8e9dd041c921328221d7491c9d9, 3c7daf69c4dea1a415572c0459c052dc786d9a3f, b15fff4d1941f0ce2169ee24e4869eb487793252. a3d6f9794cc5919f19a3a432897d4581a158acbb.

**Validation:** local Backend and Desktop validation pending. This batch does not implement generic installation adapters for every discovered Runtime and does not close UMRMP managed install/activation/inference acceptance. See docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md.

---

## 2026-11-23 — Independent Runtime Storage focused validation correction

Developer-reported first focused run on the preceding source HEAD:
- Backend focused unittest command: **FAIL** — 52 tests, 25 errors and 3 failures.
- Main common cause for 25 installer errors: Runtime Manifest v2 installer compared the lexical parent path with its resolved parent, rejecting macOS temporary paths exposed through the `/var` alias.
- Other failures: packaged executable precedence over explicit executable was not preserved; the new legacy-pointer fallback regression fixture wrote literal backslash-n characters instead of line terminators; the application-state symlink error was normalized to the wrong public error code.
- Ruff on the listed eight Backend files: **FAIL**, 6 findings (UP037, BLE001, two I001, two SIM rules).

Corrective source commit: `58e6597a711f5ab947b53ce4a4a56425aa581c59`.
Changes: canonicalize existing root ancestors while retaining final-component symlink/type checks; restore bundled executable precedence with managed Runtime fallback; catch only the typed storage configuration error; preserve the specific application-state symlink error; correct the fallback fixture; and resolve all six reported Ruff findings.

**Revalidation is pending.** The original failing command and Ruff command must be rerun on the new HEAD. No PASS is claimed. macOS sandbox access to an external Runtime volume and actual signed Runtime installation remain separate acceptance gates.

## 2026-11-23 — Runtime root bootstrap and validation fixture follow-up

Follow-up source commits:
- `99299ae91dfd64c7f6cacad6ed2398769038d696` — packaged Runtime bootstrap retains the independently configured managed Runtime root as fallback while preserving bundled-executable precedence; Runtime-root environment overrides now fail closed instead of silently ignoring UI configuration.
- `51c7f3b1f83a9f3e4d32d7648f9dbf31de68bb3d` — isolates storage API test configuration from the developer's real per-user storage settings and covers the Runtime-root environment override.

These are source/test changes only. Developer-local Backend and Desktop validation remain pending. Packaged macOS access to an external Runtime volume still requires a real sandbox acceptance check; no permission grant is inferred from path configuration.

## 2026-11-23 — Independent Model and Runtime Storage roots (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Managed inference now resolves Application State, Model Storage and Runtime Storage as separate roots. Optional `model_root` and `runtime_root` values are persisted in the existing per-user storage configuration; absent values retain the previous `app_state_root/models` and `app_state_root/runtimes` defaults. Registry, replay, consent and transaction metadata remain under Application State Root. Runtime installation/recovery accepts a Runtime root independent of that state root.

Desktop now exposes Model Storage on its existing destination and Runtime Storage under System & Inference Engines. Path updates change configuration only; no existing data is moved or deleted. Debug and Release use the same configured Runtime root rather than a fixed packaged-launcher override.

Source commits: `a93ffe01d60da382c6e4bde6a5fabe9843f71ffc`, `31e5698c91d62a316606c8fe60edaf1b5a3ad109`, `7b4c8f5c9900f4c306f6766a716ed21791c000b9`.

**Validation:** pending developer-local Backend and Desktop commands recorded in `docs/history/VALIDATION_LOG.md`. macOS sandboxed external-volume access and real signed Runtime installation remain unverified; UMRMP Batch 13 remains OPEN.

## 2026-11-23 — Normalize imported package and loose-folder inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The separate `GET /models/local-packages` inventory now uses schema version 2. Verified imported package entries and discovered loose model folders expose stable discovery and inspection state without claiming format compatibility or inference readiness. Loose-folder traversal now enforces a maximum depth of 32, a 20,000-file bound and a 2 TiB aggregate-size bound; symlink directories are excluded and existing package marker/file digest-size/path checks remain in force. The API remains read-only and does not mutate user model files.

Regression coverage was added for a digest-verified imported package and an unverified loose folder. This source change is part of Batch 09; local Backend validation remains pending.
## 2026-11-23 — UMRMP Batches 09–13 source implementation update

UI Preview approval was explicitly provided by the developer. The source implementation slices for Batches 09–12 and the Batch 13 acceptance matrix are now committed on `main`. Developer-local validation has **not** yet been run against this revision.

Implemented source changes:
- Batch 09: the managed model inventory now uses a versioned schema envelope and normalizes identity, discovery and inspection status. Top-level Safetensors artifacts receive bounded header/config architecture inspection. ONNX artifacts are visible with an explicit `FORMAT_INSPECTOR_NOT_REGISTERED` outcome; verified package manifests preserve ONNX as unsupported rather than selecting it as a runnable primary artifact. Arbitrary files and symlinks are not promoted to model entries.
- Batch 10: signed-catalog candidates that satisfy model/host capability matching remain visible even when signed review metadata, dependency closure or probe policy is missing. Installability is a separate per-candidate fact with reason codes.
- Batch 11: the app-owned adapter registry exposes typed descriptors for the actual dispatch capabilities. The only registered managed inference vertical remains `llama.cpp-cli` / GGUF / `text_generation`; no new runtime adapter or artifact was fabricated.
- Batch 12: Desktop consumes the generic model inventory API contract, renders compatible-but-not-installable candidates, and gates Install per candidate on its own installability and adapter facts. Installed, Active and Ready are populated from exact lifecycle identity evidence rather than inferred from compatibility.
- Batch 13: a source-level acceptance matrix and real-host validation runbook were added. Existing opt-in real-model and lifecycle suites remain the evidence path for actual execution and managed installation.

Source commits:
- `8f46904387eb560b755cc816cee0511a3554059e` — generic Safetensors/ONNX inventory discovery.
- `bd65a053069a47ada90bcbf953fb84c84d8bc628` — retain compatible non-installable candidates.
- `6029363df7a19e2e333e336dd017dddd3f5ae763` — candidate-specific installability and Desktop status rendering.
- `8c6cc8a3b2e734d3e9e4df6fd8df2ac9a3d6a659` — typed adapter capability descriptors.
- `2dbf88dcdad254c49911710262539a4ed82d0f20` — generic Desktop inventory service and candidate workflow.
- `6051db67ff7cffdb5e8ec0f009eebfa318d9cc55`, `69f0514c911fb4a935e0a6da92df8cd073b53ec6`, `a19d7c7a5d5447a9dccde8dd65d2b1c2eaf15645` — inventory and compatibility regression tests.
- `04ea8bf80e300c39b464aa5baef95061b9366585`, `194c3582c3269337e0d488c4d4b2ad69aee01f70` — normalized inspection states and precise package blockers.
- `35cc2848c7106b302876454f04e80a9662e78248`, `779cba01fd9eba0706814cf9b8cbb56946598ce3` — acceptance matrix and exact managed lifecycle-state reporting.

Operational limitations remain explicit:
- `desktop/macos/Runner/runtime-acquisition-config.json` is `{}`.
- The official llama.cpp source catalog is discovery-only and does not authorize installation.
- No signed immutable, host-targeted install candidate with verified dependency closure and probe policy is currently configured.
- Safetensors has metadata inspection but no managed inference adapter; ONNX has no registered graph inspector or adapter.
- The existing real-model smoke test exercises download and generation with a separately configured llama.cpp executable; it does not prove the managed signed install → activation → model-specific readiness chain.

**Validation:** pending developer-local execution. No tests, formatter, analyzer, real install, activation or model inference result is claimed for this implementation revision. Batch 13 remains open until the managed-runtime acceptance path is exercised with a real signed package on the target host.
 
---

## 2026-11-23 — Remove duplicate comma blocking Dart parsing (SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-local validation on the preceding UI commit reported 107 focused Flutter tests passing, but Dart formatting and targeted analysis both failed to parse `desktop/lib/screens/native_inference_screen.dart` at line 2125 due to an accidental duplicate comma (`},,`).

Source correction:
- Commit `be510b3a081f400e93367c6a0ffd573a3a9660a7` removes the duplicate comma only. No runtime detection, model-card layout, navigation or lifecycle behavior is changed.

**Validation status:** the 107 passing tests are useful evidence for the test suite but do not override the parse failure, and do not establish validation of this correction. Re-run Dart format, focused Flutter tests and targeted Flutter analyze against this commit. The three analyzer infos previously reported are non-error lints; confirm the parse error is gone. UI visual approval and Batches 09–13 remain blocked pending revalidation and explicit visual review.
 
---

## 2026-11-23 — Place Downloaded Models runtime status beside task label (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Downloaded Models card now places its runtime indicator or **Install engine** action directly beside the task-specialty chip beneath the model name. The separate lower-card **Inference engine: ...** line and its bottom-row install action are removed. The task/runtime row uses a wrapping layout so narrow cards can move the action to a second line without horizontal overflow.

Runtime recognition is deliberately evidence-based:
- A managed runtime badge is shown only when the model declares a runtime ID that exactly matches an entry in the installed managed-runtime inventory; the badge includes the runtime icon and compact runtime name, with the exact ID/version available in its tooltip.
- Ollama-managed model entries retain their explicit Ollama badge.
- Models without a recognized installed runtime show **Install engine** in the header row and retain the model-specific handoff to System & Inference Engines.
- MLX image preparation and auxiliary projector behavior remain distinct; this UI change does not infer a runtime from a filename or claim model readiness.

Source commit: `2027e940674ce379138cb188696ee3a7c2236736`.

**Validation pending:** Dart formatting, focused Flutter tests, targeted analyzer and narrow-width visual inspection must be run locally against this commit. No local PASS is claimed. UI Preview approval and Batches 09–13 remain blocked until validation and explicit visual approval.
 
---

## 2026-11-23 — Remove direct Add to chat action from Downloaded Models (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer clarified the product's Provider lifecycle: downloaded local models are discovered through **Providers → Add local AI Providers**; the user explicitly adds one to **Active Providers** there; Active Providers are then surfaced in Chat's **Add Models** picker. Downloaded Models is not an alternate Provider-registration or direct-to-chat workflow.

Source change:
- Commit `eaf96c40e39f531d1b27a19f070c0be23564820f` removes the **Add to chat** action and its direct ProviderDefinitionService create/enable path from Downloaded Models cards, along with the now-unused per-card loading/added state.
- The card retains the model-scoped runtime handoff, with the button label changed from ambiguous **Install** to **Install engine**.
- Provider discovery, explicit admission/activation in Providers, and Chat's Add Models selection flow are not modified.

**Validation pending:** this source change has not yet been run through local Dart formatting, Flutter tests, analyzer or manual UI review. Verify Downloaded Models exposes only the appropriate runtime action (or the existing Ollama-managed status) and that the Providers → Add local AI Providers → Active Providers → Chat Add Models flow remains intact. UI Preview approval and Batches 09–13 remain blocked.
 
---

## 2026-11-23 — Compact Downloaded Models runtime action (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported UI layout failure: the Downloaded Models card action row overflowed horizontally (114 px, with additional 18 px cases) at a card content width of 227 px. The long **Install inference engine** outlined button was the primary width pressure.

Source fix:
- Commit `80865d900c37c45f05031b7e022becb80cd8fa62` changes the action to a compact `TextButton.icon` labeled **Install**, preserving its stable key and model-specific navigation callback.
- The trailing action area in the shared model-card compatibility row now uses a loose `Flexible`, allowing its internal `Wrap` to receive bounded width and wrap the Install / Add to chat actions instead of forcing horizontal overflow.
- No model handoff, runtime discovery, install consent or lifecycle behavior changed.

**Validation pending:** no local formatter, Flutter test, analyzer or manual UI verification is claimed for this commit. Re-run the focused Desktop checks and inspect Downloaded Models at narrow card widths; confirm there are no horizontal or vertical RenderFlex overflows. UI Preview approval and Batches 09–13 remain blocked.
 
---

## 2026-11-23 — Fix System & Inference Engines navigation reference (SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-local validation on the preceding UI revision:
- `dart format --output=none --set-exit-if-changed`: clean after formatting the three changed Dart files (0 files changed on the dry run).
- Focused Flutter tests: **107 passed**.
- `flutter analyze`: **1 error, 1 warning, 12 info**. The error was an obsolete call to undefined `_runtimeManagementPage()`; the warning was the newly renamed `_systemAndInferenceEnginesPage` method being unused. The method declaration and navigation call were inconsistent.

Corrective source commit:
- `c1913cb3dd38579cd1b2fd6ede405a73a6a426a3` — update the navigation switch to call `_systemAndInferenceEnginesPage()`. This removes the undefined-method reference and makes the renamed page reachable from the existing navigation route.

**Validation status:** the 107 passing tests and clean formatter result apply to the pre-fix revision, not this corrective commit. The analyzer and focused tests must be rerun on the new HEAD. No local tests have been run by the assistant. UI approval and Batches 09–13 remain blocked pending clean revalidation and visual review.

---

## 2026-11-23 — Remove redundant Runtime model selector; use Downloaded Models handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The redundant **Select a model** card, downloaded-model dropdown and manually editable task field have been removed from **System & Inference Engines**. Model context now enters this page only through the model-specific **Install inference engine** action in **Downloaded Models**; that handoff preserves the model ID and trusted task metadata and immediately checks compatibility when the task is known. Discovery Runtime no longer offers a second model-selection workflow. If the page is opened without a model context, it shows a concise empty state and an **Open Downloaded Models** action. If task metadata is missing, discovery remains unavailable with an explicit reason; the UI does not ask the user to invent or manually type a task.

The page flow is now ordered: **Discovery Runtime → Review & approve installation** (only after exact candidates are returned) → installed-runtime activation/status and **Bundled Inference Engines**. Installation progress remains operation-backed. No Backend API, trust, consent, install, activation, rollback or inference semantics changed.

Source commits:
- `2898fe7d4862d981493f83692f6374d6d133f1c6` — remove model/task selector and retain Downloaded Models handoff.
- `89a512a4a11d07d79ddcb5bb63de9733961e1ceb` — add Discovery Runtime empty state and navigation action.
- `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755` — add empty-state widget regression.
- `2856118ffc6edf7d5d39ad90c6494161ec68549c` — preserve local-import handoff and automatically check compatibility when trusted task metadata exists.
- `4214b2313606ce32e197d580762ca8d525527739` — cover missing task metadata and keep compatibility discovery disabled without it.


Local-import handoff is also preserved: when exactly one imported model is identified, its model identity is carried into Discovery Runtime and compatibility is checked automatically only when the imported metadata contains a task.

**Validation:** no local Dart formatting, Flutter tests, analyzer or manual UI verification has been run for these commits. Previous local test results predate this revision and do not validate it. Developer-local validation and visual review are pending; Batches 09–13 remain blocked pending explicit UI approval.

---

## 2026-11-23 — Consolidate Runtime installation entry point (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Updated `System & Inference Engines` to use **Discovery Runtime** as the single primary installation path. The top card now only selects model/task context; duplicate compatibility and candidate-review controls were removed. The separate **External Runtime Review & Consent** heading/button was removed; exact signed candidate approval appears only after Install returns candidates. Installed-runtime activation/rollback and bundled-engine inventory remain separate lifecycle/status information. No Backend trust or lifecycle semantics changed. Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`. Focused local validation and manual visual review are pending; UI approval and Batches 09–13 remain blocked. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.

---

## 2026-11-23 — Discovery Runtime test fixture correction (LOCAL RERUN PENDING)

Second developer-local run: Dart formatting was applied to all four targeted files and the formatter check then reported 0 changes. The three Discovery Runtime widget tests still failed with a 40 px root-column overflow because their test harness constrained the widget to a finite Scaffold body height, unlike the production page's SingleChildScrollView. Test commit `b601bf4cf222972f05e75f69b25205139a60db14` updates the fixture to match production scrolling. Targeted analyzer: 0 errors, 0 warnings, 14 info-level lints (including style infos and one deprecated DropdownButtonFormField.value). Focused tests must be rerun before UI review; Batches 09–13 remain blocked. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-23 — Discovery Runtime preview overflow correction (FIX COMMITTED; LOCAL RERUN PENDING)

Developer-local focused Flutter tests exposed vertical RenderFlex overflow in three Discovery Runtime candidate-card widget tests (21 px and 7 px). The initial combined test command failed; 101 tests passed but three new widget tests failed. Targeted analyzer completed with 0 errors, 0 warnings and 4 info-level lints. Formatter dry-run reported four Dart files needing formatting; no files were rewritten by the `--output=none` command. Corrective source commit `e111068354c4cc1aed2681e6bcfae5bd7f883fe2` increases candidate-card grid extent to 260 logical pixels. Re-run formatting, focused tests and analyzer locally before visual review. UI approval and Batches 09–13 remain blocked. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-23 — Local AI Setup hardware/runtime page separation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Local AI Setup navigation now separates **Hardware & Model Tuning** from **System & Inference Engines**. Hardware specifications and all hardware-tuning controls are confined to the Hardware page. Runtime status, model/runtime compatibility, trusted candidate review, installation progress, activation/rollback, and Bundled Inference Engines are grouped under System & Inference Engines. Model Storage, Discovery Models and Downloaded Models remain independent destinations. Runtime handoffs from model import/download now open System & Inference Engines. Source commits: `47faa5ada8d4383982164ed95622c0df8a0f1aa9`, `c393636f3890034a531e3e4cebb7d992730f2188`. Developer-local formatting, focused Flutter tests, analyzer and manual navigation/UI verification are pending. This is a UI organization change only; it does not close UMRMP lifecycle or inference acceptance gaps. See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — UMRMP Runtime Management UI focused Flutter validation (PARTIAL PASS)

Developer-reported validation from `desktop/`: the focused native inference service suite passed (**89 tests**); targeted Flutter analysis completed with 14 info-level lints and no reported errors/fatal infos. Dart formatter changed `lib/screens/native_inference_screen.dart`; clean formatter rerun and local formatting diff commit status remain unverified. This is not full Desktop or UMRMP end-to-end acceptance. See `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`. Batch 06 remains OPEN; Batch 07/08 remain open.

---

## 2026-11-22 — UMRMP Runtime Management UI handoff (SOURCE COMMITTED; VALIDATION PENDING)

Local AI Setup now exposes a dedicated Runtime Management destination. Verified GGUF artifact/package downloads and local model imports navigate there with contextual guidance; MLX image packages identify the MLX-Gen 0.38.0 prerequisite and disclose its incomplete UMRMP lifecycle integration. The page reuses existing UMRMP consent/activation controls and preserves fail-closed trust behavior. This is a UI discoverability and handoff improvement only: automatic model-specific compatibility resolution, signed v2 installability, release trust/replay provisioning, persistent Batch 07 operation recovery and Batch 08 inference wiring remain open. Desktop validation is pending; see `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and `docs/history/VALIDATION_LOG.md`. Runtime inventory and the source-grounded lifecycle/UI gap matrix are documented in [UMRMP Runtime Integration Audit](docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md).

---

The Debug acceptance script bootstraps the Backend package import path for direct path-based invocation. The validated-config snapshot correction has developer-reported local validation PASS: 35 focused tests passed (0.76s), compileall completed without reported errors, Ruff passed and `git diff --check` was clean. Source/test commits `0a818003c260dd5e22c1ca5f56037bd860d72716` and `394666a27a201e426e0da9c5086ef78c01aaca2e`. Real signed-artifact lifecycle acceptance remains pending. Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 06 Debug acceptance scope (ADR-106)

Batch 06 remains OPEN and will be accepted against the real developer Debug Backend, not a built Desktop Release bundle. The UMRMP contract is unchanged: Health Check, Capability Probe, Atomic Activation, Active Runtime Pointer, Rollback and Runtime Recovery. Required evidence: isolated Development Trust Domain; signed manifest, immutable real Runtime artifacts and signed probe policies; explicit sequence-zero replay checkpoint; real installed dependency-closure activation and exact rollback; fresh Backend process recovery; developer-local validation. Debug does not bypass signature, replay, hash, path, probe-policy or process-supervision checks. See [Native Inference Runtime Checklist](docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md) and ADR-106.

A separate Debug harness is committed at `backend/scripts/runtime_batch06_debug_acceptance.py` with focused tests. It provisions only an explicitly confirmed sequence-zero checkpoint and uses the existing signed-catalog, activation and probe implementation; fresh-process verification enters the actual Backend lifespan. Local validation and real signed artifact execution are pending. Commands and constraints are documented in the [Native Inference Runtime Checklist](docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md).

Production macOS hard memory isolation remains unsupported under ADR-104 and blocks Production security/release readiness, not Debug lifecycle acceptance. Windows-native Job Object acceptance remains a separate deferred platform task. ADR-066 inference readiness is separate from Batch 06; model/runtime integration and Text/Image/Video E2E remain Batch 08.

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance compileall re-validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- After the three Ruff-driven corrections recorded immediately below, the developer reran the targeted compile check from `backend/`:
  ```sh
  .venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
  ```
- The command completed and returned to the shell prompt with no output or reported error. Record as **compileall PASS** for the nine listed source/test paths on the developer's macOS environment.
- Combined focused evidence remains: **31 passed, 5 skipped, 4 subtests passed** across the two pytest runs; targeted Ruff PASS; `git diff --check` completed without reported errors; this post-correction compileall PASS.
- This does not convert the five skipped tests into Windows-native evidence and does not establish production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance focused validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- Corrected the Ruff import-order issue in `backend/scripts/runtime_batch06_acceptance.py`, replaced explicit stdout/stderr PIPE capture with `capture_output=True` in the codesign preflight subprocess call while retaining `stdin=DEVNULL`, timeout and error handling, and removed an unused local binding in the acceptance regression.
- Code commits on `main`: `f4991e082f2daf74155640a2f096cae7c09638ae`, `387ec12603aeecdcc9cfbd9ea861a4a809600634`, `860af8592c6e798ca1a5a8b3030d8a89777377c3`.
- Developer-reported local commands from `backend/`:
  - `.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py` — **17 passed in 0.17s**.
  - `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **14 passed, 5 skipped, 4 subtests passed in 2.14s**.
  - Targeted `.venv/bin/ruff check ...` over the nine affected source/test paths — **All checks passed!**
  - `git diff --check` — completed with no reported errors.
- Aggregate evidence: **31 passed, 5 skipped, 4 subtests passed** across the two pytest commands; Ruff and diff checks passed. The five skipped tests are not Windows-native acceptance evidence.
- This is focused local validation only. It does not establish Windows-native Job Object behavior, production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**
- `compileall` was not rerun after these three Ruff corrections; do not infer a post-correction compileall result from the earlier run.

---

## 2026-11-22 — Batch 06 release startup composition integration (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Gap addressed:** Runtime activation composition previously depended on an external release launcher calling configure_release_runtime_activation() before Backend lifespan. The ordinary lifespan path did not compose a controller, so startup recovery remained not_configured even when release-owned trust/replay inputs were present.

**Implementation:** RuntimeConsentCandidateProvider.activation_target() now resolves the exact local host target using the same SystemProfiler/Metal capability logic as signed catalog resolution. It first requires the validated app-state storage, release acquisition configuration and an already-existing replay checkpoint; it does not fetch a manifest, create trust/replay state or provision directories. Backend lifespan now attempts release composition before setting the lifecycle-started guard, then runs the existing fail-closed startup recovery before serving requests. Missing/invalid release inputs leave the controller unset, mark activation recovery failed and keep lifecycle APIs unavailable without preventing unrelated Backend startup. A controller injected by a release launcher remains supported.

**Source/test commits on main:** bc960d11834b94e1df109ee4bf0bdc649a28cae9; 549952ed007fee15ede0deefe4620bb91f3bd5bb; ccc0ddc0a8972822a90637cd78b4c436b7c44cb0; 53186e71acf0d1507fd2d8b0bf09e3e359318b69; 5a5835a15e8d37912a156311f6084fdb997d5eb1; 13e411fb7575d892118d91ac74a315f86ce63f8d; 2fc20b0a66b7de4f6ff29b00490e277e3a9894f0.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py
- .venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
- .venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py

**Developer-reported local validation from `backend/`:** pytest **92 passed, 22 subtests passed in 3.57s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**. Corrections after that run: `d52a6f6ef30528c8170b7d3c4c188b15a83b3d7a` and `4dccb6892955c91fef1dd413c51d1ac3bbf6b8f7`.

**Status:** Focused macOS startup-composition integration validation PASS. This does not provision or validate production trust anchors, signed probe policy, replay checkpoint, Windows-native Job Objects, packaged restart/recovery, or actual inference. Batch 06 remains OPEN pending those external acceptance gates. Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 Runtime Probe runner timeout validation (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

`RuntimeProbeRunner.run()` now rejects NaN/infinity and timeout values whose float conversion raises overflow/value errors, including extremely large integers. The normalized finite timeout is used consistently for platform dispatch and process/CPU timeout calculations.

Developer-reported local validation from `backend/`: **14 passed, 5 skipped, 4 subtests passed in 2.99s** for `tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py`; targeted `compileall` completed without reported errors; targeted Ruff returned **All checks passed!**. Five skipped tests do not establish Windows-native acceptance. Implementation commits: `a115ed678554d5f4db9c0b8931b23c2ac07152d6`, `a018774f9f0519ad1c7ebc1e78f807a282201a13`, `e30227d81d4df6fd299c9cd66b068f3a8ed15ae0`. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 signed Probe argument policy validation (PARTIAL PASS; Ruff rerun pending)

Developer-reported callback tests passed (**18 passed, 11 subtests passed in 3.36s**) and targeted compileall completed without reported errors. Ruff found one test import-order issue, fixed in commit `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`; final Ruff confirmation is pending. This is focused macOS evidence only. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 signed probe argument validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`RuntimeProbePolicy` now enforces argument count, per-argument and aggregate UTF-8 byte limits, and rejects NUL/invalid UTF-8 at construction. This duplicates the runner's final pre-execution checks intentionally, so malformed signed policy cannot exist as a valid typed policy object. Source: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; regressions: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`. Local validation is pending; the previous 17-test callback run predates this change. See `docs/history/VALIDATION_LOG.md`. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Runtime Probe callback validation update (FOCUSED LOCAL PASS — macOS; DEVELOPER-REPORTED)

The developer reran `tests/test_runtime_probe_callbacks.py` from `backend/`: **17 passed, 6 subtests passed in 2.64s**. Targeted `compileall` completed without reported errors and targeted Ruff returned `All checks passed!`. This supersedes the previous 14-test callback-suite result. Scope is limited to the callback resolver suite on macOS; Windows-native acceptance, signed release trust/probe provisioning, packaged Runtime lifecycle and actual inference remain open. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 Runtime Probe nested package-path symlink rejection (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Gap:** Callback resolution previously checked whether the final package root was a symlink and then checked entrypoint components beneath it. Nested package_directory values are valid Registry paths, so this missed a symlink in an ancestor directory of the package root.

**Change:** The resolver now walks every component from the canonical Runtime Root through the package-directory and entrypoint paths and rejects any symlink. A regression covers a symlinked parent of a nested package directory.

**Source commit:** 006a2f42fbb403e43408824feb829b795eb42551.
**Regression commit:** 0457e632ee53a258b14cc15838ad353b6f543761.

**Required local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_probe_callbacks.py
- .venv/bin/python -m compileall -q agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py
- .venv/bin/ruff check agent/inference/runtime_probe_callbacks.py tests/test_runtime_probe_callbacks.py

**Developer-reported focused macOS validation:** 14 passed, 2 subtests passed; targeted compileall and Ruff passed. Static symlink-component checks do not eliminate concurrent path-replacement races or general external-writer interference. Windows-native acceptance, signed release policy/trust inputs, packaged Runtime lifecycle and real inference remain open. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Runtime Activation path resolution and the independent probe-callback resolver now inspect every component between the managed Runtime Root and the entrypoint. Any symlinked package directory or intermediate entrypoint directory is rejected, even when its resolved destination remains inside the Runtime Root. This closes the gap where checking only the final file and final resolved containment could accept an internal directory symlink.

**Source commits:** Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`.
**Regression commits:** Activation `c848e683f0160e451ba9551598eeee743ce33b87`; probe callbacks `f705aabd66c9de7278005dd0d2e6b340bd2c5865`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`

**Developer-reported focused macOS validation: PASS** — **37 passed, 2 subtests passed in 3.04s**; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`. Exact commands and evidence boundary are recorded in `docs/history/VALIDATION_LOG.md`. This does not establish concurrent path-replacement race resistance, general external-writer protection, signed release bootstrap, Windows-native acceptance, packaged Runtime acceptance or real inference. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 POSIX Runtime Probe descendant cleanup (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- POSIX process-group supervision now kills descendants immediately after the primary probe exits, including when a child retains inherited stdout/stderr handles; the successful primary exit is no longer held open until timeout.
- Added regression `test_primary_exit_terminates_descendants_holding_pipe_handles`.
- Source commit: `ec4f61d64e76df7577bba3df64711f06b01109e1`; test commit: `7280ef1418a60d8f41ca56380016c670c60af37f`.
- Windows Job Object process-tree supervision already exists in source; Windows-native acceptance remains pending. No aggregate process-tree quotas or OS sandbox are claimed.
- Developer-reported macOS validation: **13 passed, 5 skipped in 4.02s**; targeted compileall and Ruff passed. The five skips are not Windows-native acceptance evidence. Batch 06 remains open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Batch 06 Registry/Activation focused validation recorded

- Developer-reported macOS validation against main commit `fe0adbfbde0a332de45b2ba957f46013136c2306`: combined Registry/Activation pytest **45 passed, 11 subtests passed in 0.35s**; targeted compileall completed without reported errors; targeted Ruff returned `All checks passed!`.
- The corrected rollback fsync-count regression is now locally validated in this focused scope. This is not full Backend validation or Batch 06 acceptance. Windows-native tests, actual signed Runtime probe policy and binaries, release-owned trust/replay provisioning, packaged lifecycle and real inference gates remain open.

---

## 2026-11-22 — Batch 06 activation rollback fsync regression correction (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

- Updated test_pointer_directory_fsync_failure_restores_previous_activation: the correct expected runtime-directory fsync count is three (backup, failed new pointer, restored previous pointer). Registry reconciliation is already synchronized to the previous activation and deliberately skips a redundant Registry write.
- Developer-reported pre-fix run: 44 passed, 1 failed, 11 subtests; compileall completed and Ruff passed. Post-fix developer-reported rerun passed: 45 tests, 11 subtests; targeted compileall and Ruff passed. Details: docs/history/VALIDATION_LOG.md.
- No production behavior changed. Batch 06 remains open.

## 2026-11-22 — Batch 06 Registry test syntax correction (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION RECORDED)

- Fixed backend/tests/test_runtime_registry.py test fixture at line 201: literal \\n sequences were replaced with actual newlines after developer-reported SyntaxError during collection.
- Production code is unchanged. Developer-reported combined Registry/Activation validation subsequently passed: 45 tests, 11 subtests, targeted compileall and Ruff. The exact evidence is recorded in docs/history/VALIDATION_LOG.md.
- Batch 06 remains open; no new acceptance gate is claimed closed.

## 2026-11-22 — UMRMP Batch 06: atomic activation-closure Registry synchronization (SOURCE COMMITTED; VALIDATION PENDING)

- Implemented one-publication Registry synchronization for an exact installed Runtime dependency closure; activation and recovery no longer update active flags through a sequence of per-record writes.
- The API validates immutable installed-record metadata, rejects missing/drifted/duplicate identities, supports scoped activation/deactivation and full deactivation, and skips a disk write when state is already synchronized.
- Added Registry tests for one-write dependency closure publication, missing/drifted record rejection, one-write full deactivation, and an activation integration regression.
- Source commits: `384437456e0457f5484d5f3263c43438b2117f51`, `0ea6700b326e18af7d1ec0f22dd932ad7cf7bcbd`, `446daa7906a0095b73239ec7a0018d9ddaefe942`, `663215e9fa53fa4ca9c0be4c91383823eadc9c96`, `fcd43fb76a1fb6afaf19e25393628362fab750e5`; test commits: `e88bd211de17d49f5fad5c6ca879a2deeb8bb4a3`, `78eeeda56e2d3a14ca8e711c7b1185a2424e4d9d`, `0d3631c9478429d30fa563d9e5a0bb93a7648ca2`, `e792853d18a09cb016173d856ab3f64d438a1927`. Exact required local commands and full commit record: `docs/history/VALIDATION_LOG.md`. Developer-local pytest, compileall and Ruff validation are **PENDING**.
- Pointer and Registry remain separate durable files. Release Bootstrap, concrete signed trust/replay/probe inputs, actual Runtime binaries, Windows-native acceptance, and real inference remain open. Batch 06 is not complete.

## 2026-11-22 — UMRMP Batch 06 activation crash/restart tests: focused local validation PASS

- Developer ran the focused validation locally on macOS from `backend/`:
  - `.venv/bin/pytest -q tests/test_runtime_activation.py` — **22 passed in 0.30s**.
  - `.venv/bin/python -m compileall -q tests/test_runtime_activation.py` — completed successfully.
  - `.venv/bin/ruff check tests/test_runtime_activation.py` — **All checks passed!**.
- This supersedes the PENDING status for these two process-crash/restart regressions only.
- Scope remains limited to `tests/test_runtime_activation.py`; no claim is made for the full Backend suite, real Runtime binaries, power-loss durability, packaged Release Bootstrap, Windows-native acceptance, or model inference.
- Batch 06 remains open. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — UMRMP Batch 06: activation recovery across process restart (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added child-process regressions at two transaction boundaries: process exit after backup publication but before pointer replacement, and process exit after pointer publication but before Registry synchronization.
- A fresh manager in the parent process runs recovery and verifies retention of the correct activation plus Registry reconciliation.
- Tests: `test_process_crash_after_backup_commit_keeps_previous_activation` and `test_process_crash_after_pointer_commit_is_recovered_after_restart` in `backend/tests/test_runtime_activation.py`.
- Required local validation from `backend/`: `.venv/bin/pytest -q tests/test_runtime_activation.py`; `.venv/bin/python -m compileall -q tests/test_runtime_activation.py`; `.venv/bin/ruff check tests/test_runtime_activation.py`. Status is **PENDING**; the assistant did not run these commands.
- This covers one process-crash boundary only. Power-loss guarantees, packaged Release Bootstrap, actual release trust/replay/probe inputs, Windows-native acceptance and real inference remain separate open gates. Batch 06 is not complete.

## 2026-11-22 — UMRMP Batch 06: POSIX package-tree durability (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- Installer re-walks the extracted staging tree without following links, fsyncs regular files and directories bottom-up on POSIX, then fsyncs both sides of the staging-to-final rename before registry publication.
- Post-rename directory-fsync failure preserves the final package and ownership marker for next explicit-install reconciliation.
- Source: `7d559b985166fe12a65114da5237715f16f7019c`; regression tests: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`; ADR-103; contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.
- Developer-reported local macOS validation: **62 tests + 11 subtests passed** across installer, registry and activation; targeted compileall, Ruff and `git diff --check` passed. The assistant did not execute these commands; exact evidence is in `docs/history/VALIDATION_LOG.md`.
- Windows package-tree durability, universal power-loss acceptance, release-owned production trust/probe inputs and full Batch 06 acceptance remain open.

---

## 2026-11-22 — UMRMP Batch 06: durable registry publication and ambiguous installer commit recovery (FOCUSED LOCAL VALIDATION PASS — macOS)

- POSIX registry replacement now includes parent-directory fsync. If the post-replace sync fails, the registry attempts exact previous-state restoration and reports a stable recovery error if that cannot be confirmed.
- Installer retains renamed package directories and ownership markers after ambiguous registry recovery so the next explicit install can reconcile safely.
- Source: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`, `a4886e40875a0e5bf81d4880542e33caa28c9d74`, `ab29cc14791c073617476d9deff8ee6ff9a9652b`; regressions: `919a71760242460eaadb9f94d53fb36560fc82cd`, `a9369f33c17711d78a31d063e9583168a95d6c66`.
- Developer-reported focused macOS validation: the newer combined installer/registry/activation run passed **62 tests + 11 subtests**, targeted compileall, Ruff (`All checks passed!`) and `git diff --check`; this supersedes the earlier 59-test result. Activation regression correction: `eb8a41a149b38982ec06f2718058fcc3f6c57bc2`.
- This does not establish full filesystem power-loss durability, Windows behavior or Batch 06 acceptance.

---

## 2026-11-22 — UMRMP Batch 06: Darwin Runtime Probe resource-limit correction (FOCUSED LOCAL VALIDATION PASS — macOS)

- Developer-reported macOS focused re-validation passed: pytest **12 passed, 5 skipped in 2.56s**, targeted compileall completed without reported errors, and targeted Ruff returned **`All checks passed!`**.
- Darwin applies the per-process CPU limit but does not attempt RLIMIT_AS; non-Darwin POSIX retains the address-space limit. Lower inherited limits are preserved. The five skipped tests are not PASS evidence; Windows-native Job Object integration still requires a Windows host.
- **macOS has no hard per-process memory cap in this slice.** CPU, wall-clock, output, concurrency and process-group controls remain; native macOS memory isolation requires a separate design.
- Source commit: 46fa1a2c3b0655af06de68779993eafcd4b6b2f0; tests: 42a1f2e6afd03d3bc28a4df2474938a86472a877 and ea1c7b25b8129a122d36a3f964abbb228e36919d.
- Exact commands and evidence are in docs/history/VALIDATION_LOG.md. Batch 06 remains open.

---

## 2026-11-22 — UMRMP Batch 06: per-process Runtime Probe CPU and platform-qualified memory ceilings (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Added per-process CPU-time and memory ceilings to the existing bounded Runtime Probe runner. The CPU budget is min(30 seconds, ceil(signed probe timeout)); memory is 512 MiB per process.
- POSIX uses a trusted standard-library bootstrap to set RLIMIT_CPU and RLIMIT_AS before execve of the validated entrypoint; it respects lower inherited hard limits and avoids preexec_fn.
- Windows configures Job Object per-process CPU-time and committed-memory limits before resuming the suspended child.
- Added POSIX inherited-limit and Windows limit-configuration/dispatch regressions. POSIX virtual address-space and Windows committed-memory are distinct native metrics. These are per-process ceilings, not aggregate process-tree quotas or an OS sandbox.
- Source commits: 47a897effedd4b8f2f3b70f1072181b775e54710, 8ba81aa771edaeb5a1c903d43ec202650e7cc76b; tests: 6b509995187612f5cf44c4ffe22fd8e672af731d, 941daaa8485f74ffcd9b7da1d5326f0baf6d8284, e5908ca46f87b0635ad83a8e6f3a96d8cb8c2f2d.
- Developer-reported corrected macOS validation: **12 passed, 5 skipped** across the POSIX runner and cross-platform dispatch suites; targeted compileall and Ruff passed. The five skipped tests include Windows-native integration and do not establish Windows acceptance. Darwin has no hard per-process memory cap in this slice. Exact commands: docs/history/VALIDATION_LOG.md. Batch 06 remains open.

---

## 2026-11-22 — UMRMP Batch 06: signed probe-policy freshness enforcement (FOCUSED LOCAL VALIDATION PASS)

- Removed the indefinite converted-policy cache from TrustedRuntimeProbePolicyResolver. Every health/capability policy lookup now consults the provider; the provider remains the sole owner of the bounded cache for unexpired, sequence/digest-matching verified manifests.
- Added regressions for repeated lookup, provider rejection after a previous successful lookup, and re-evaluation of a missing policy.
- Source commit: 876087e30380ca6931ba956e1fb234b034d4bfa4; tests: 5f2ac10da99aa6577924ecbb24a2beb7fa24ea3e. Developer-reported local macOS validation: **31 passed, 2 subtests passed in 2.73s**, targeted compileall clean, Ruff `All checks passed!`; exact commands: docs/history/VALIDATION_LOG.md.
- This is a freshness-boundary correction only. Windows-native acceptance, OS resource isolation, packaged trust/replay, concrete release policy values and real inference routing remain open; Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: ambiguous active-pointer commit recovery (FOCUSED LOCAL VALIDATION PASS)

- Activation attempts to restore the previous active pointer and reconcile registry flags when pointer publication raises after a possible atomic replace; failed recovery clears active flags best-effort and raises `runtime_activation_commit_recovery_failed`.
- Initial local run: 46 tests + 4 subtests; compileall completed; Ruff reported three findings. Correction commit: `a60ad280b6f62c8a2033361d97f4069b767bc085`.
- Second local run against that correction: 46 tests + 4 subtests passed; compileall completed; Ruff reported one F841 unused exception binding. Source-only correction: `0ee94f2b152a935e28776f727cbe1bab5044a1d4`.
- Final developer-local validation against `0ee94f2b152a935e28776f727cbe1bab5044a1d4`: **46 passed, 4 subtests passed in 0.67s**; targeted compileall completed without reported errors; Ruff **`All checks passed!`**. Exact commands and scope: `docs/history/VALIDATION_LOG.md`.
- This PASS covers the focused activation/controller/composition/API automated suite and targeted compile/lint on local macOS only. General power-loss durability, external writers, Windows-native acceptance, packaged acceptance and full Batch 06 remain open.

---
## 2026-11-21 — UMRMP Batch 06: durable active-pointer deactivation (FOCUSED LOCAL VALIDATION PASS)

- `RuntimeActivationManager` now fsyncs the runtime directory after deleting an existing active pointer during deactivation/recovery; atomic pointer writes use the same directory-fsync helper.
- POSIX regressions cover successful fsync and fail-closed behavior on fsync failure. Contract and history are synchronized.
- Source commit: `afe73b627ea43f05c3abd6a55c625b6beb8a52e1`; tests: `c37d1ce26a2611c08c8c41aa8ca6edb9bac2d1ec`; contract: `22fb90ab783a81a33af708dec79e0393ba456447`.
- Developer-reported local validation: **45 passed, 4 subtests passed in 0.81s**; targeted compileall completed without reported errors; targeted Ruff returned **`All checks passed!`**. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This PASS covers activation/controller/composition/API regression suites and targeted activation source/test compile and lint on local macOS only. Whole-filesystem power-loss guarantees, arbitrary external writers, Windows-native validation, packaged acceptance and full Batch 06 remain open.
- This improves the durability of pointer removal only; whole-filesystem power-loss guarantees, external writers, Windows-native validation, packaged acceptance and full Batch 06 remain open.

---
## 2026-11-21 — UMRMP Batch 06: preclaimed runtime staging ownership recovery (SOURCE COMMITTED; FOCUSED LOCAL VALIDATION PASS)

- Installer now writes and fsyncs an exclusive ownership sidecar before creating each cryptographically unique private staging directory. Explicit-install recovery is capped at 8,192 direct children, checks exact marker size before reading, and handles both marked abandoned directories and marker-only claims left by interruption before directory creation.
- Unknown/unmarked entries, malformed markers, symlinks and unrelated data remain preserved. Added simulated process-crash and ordinary mkdir-failure regressions.
- Source commits: `edace0563a3da18e56b4e6fb27e9b8b30bc4400e`, bounded recovery hardening `a27d396534195e2295f787fa6e59886c8bd3d763`; test commits: `0e46cb98439512c8e485aec98ff96ae139e71fdb`, `f390d3a756bf43a77c5bb13a44897405ee980cce`, `7009e054c658df30b247fb4cfacf01b0e9833c07`, fixture correction `5bf906a59b88b8e5740ab2338fec4e3b7a9fe156`, bounded enumeration regression `317683d7c5c3e1fe314a14e06e3accbfde4ac638`.
- Developer-reported local validation: focused pytest **96 passed, 15 subtests passed in 2.10s**; targeted compileall completed without errors; targeted Ruff returned **`All checks passed!`**. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This PASS covers the focused installer/registry/activation suite and the targeted installer source/test compile and lint scope only. Windows-native probe integration, packaged production acceptance, power-loss durability and arbitrary external writers remain open. Batch 06 is not complete.
- This closes the previous staging-directory/ownership-marker process-crash interval in source only. Power-loss durability, arbitrary external writers, managed inference routing, signed release policy/provisioning and packaged production acceptance remain open. Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: installer publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

- User-reported validation against the corrected installer recovery tests: **92 passed, 15 subtests passed in 1.90s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!**.
- The final test-only Ruff correction combines two nested context-manager pairs in the publication crash regressions. Commit: `e0364bebad5917fddfccadc8ce0011773cda5eb4`.
- Exact commands and scope: `docs/history/VALIDATION_LOG.md`.
- This PASS covers the focused installer/registry/activation regression suites only. At the time of this earlier publication-reconciliation validation, the staging-directory/adjacent-marker creation window remained open; the newer preclaimed-staging slice above supersedes that gap and awaits local validation. Power-loss durability, external writers, managed inference routing and packaged production acceptance remain open. Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: interrupted installer final-directory publication reconciliation (FOCUSED LOCAL VALIDATION PASS)

- Newly extracted package directories receive a private package-local marker containing the canonical inactive RuntimeRecord identity before staging-to-final rename.
- On the next explicit install, under the established install-lock then runtime-transaction-lock order, exact registry matches retain the directory and clear the marker; marked directories with no registry identity/path reference are removed as interrupted pre-publication orphans. Conflicting references fail closed; unknown/malformed markers, symlinks and unmarked entries are preserved. The recovery scan is capped at 8,192 direct-child entries and marker files at 4 KiB.
- Marker cleanup after atomic registry publication is best-effort and recoverable on a later explicit install. No startup sweep or active-state mutation is introduced.
- Added crash-window regressions for interruption after rename/before registry publication, interruption after registry publication, post-commit activation, and unknown-marker preservation.
- Source commits: c10198d48c301e5859dea2c8f433179b6d98318d, 58726743426e232716521397b3b66feeee13b41f, c49039b4cbebdccadd2bd7282ab89906d68dd02c, 0ad5660cb25e1f4f7739472e12687c62b830352b, 0d81dcc2f286ab1bf1cfb5567560e8cf18ae1bd6; test commits: 5a6304525a98508e4ffd3264cddc7878c6fc8de4, f50acf9fa2b38149598142df7c6c0f76d6f7a767, 2915cbdafe9febb12726231fd1b9236e032d117c, 9b6374ff2c2304f5a1a68a7e9e0a3744806ecab7. Developer-reported focused local validation for the installer/registry/activation suite passed: **92 pytest tests + 15 subtests**, targeted compileall and Ruff; see docs/history/VALIDATION_LOG.md. This is focused automated coverage, not packaged production acceptance or general power-loss acceptance.
- At the time of this earlier source commit, the staging-directory/adjacent-marker creation window remained open; the newer preclaimed-staging slice above supersedes that gap and has its own focused local validation PASS recorded in docs/history/VALIDATION_LOG.md. Power-loss durability, external writers, managed inference routing and packaged production acceptance remain open. Batch 06 is not complete.

---

## 2026-11-21 — UMRMP Batch 06: ownership-marked abandoned staging recovery (FOCUSED LOCAL VALIDATION PASS)

- Runtime Manifest v2 installer marks newly created extraction staging directories with a private adjacent ownership sidecar.
- At the beginning of a subsequent explicit install, while holding the installer lifecycle lock, it removes only direct-child staging directories with the exact MYAGENT marker; unmarked directories, malformed/unknown markers, symlinks and unrelated entries are preserved.
- Normal cleanup removes owned staging markers. Regression tests cover stale marked staging removal and preservation of unknown/unmarked entries.
- Developer-reported post-correction local validation: **87 pytest tests + 15 subtests passed in 1.98s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!** Exact commands and scope: docs/history/VALIDATION_LOG.md.
- The marker-creation crash window and crash after final-directory rename but before registry publication remain open. No startup sweep or inference-routing change is introduced. Batch 06 and packaged production acceptance remain incomplete.
- Source commits: installer 8652401ac531a0c5f6967992aa4d40db90844505 / bc10b1fd45819d8b9e3628fd18fb9532726381b5; recovery enumeration hardening f32da05c2e84e732e094581efa9da6208046353a; tests 7c74bc5d4249708b3fd8a602f1d5e60744990f94 / d6b6f848e03ae4894fb70dc55ed9129de9a3cd84. Ruff correction: 1f4102f37750cf858d75792316cb522da23bf1f0.
---

## 2026-11-21 — UMRMP Batch 06: completed startup recovery prerequisite for lifecycle API (FOCUSED LOCAL VALIDATION PASS)

- Runtime activation status, activate and rollback API operations now require an injected controller and a successful startup recovery result (`active`, `rolled_back` or `deactivated`).
- Missing, `not_configured`, `not_run`, `failed` or unknown recovery state fails closed with HTTP 503; controller injection alone is insufficient.
- Backend initializes recovery state explicitly and API regression tests cover all three lifecycle operations.
- Rollback and rollback-availability reject boolean backup schema versions; recovery, rollback and controller-status regressions cover this strict schema boundary.
- Developer-reported local validation PASS (2026-11-21): **49 pytest tests + 7 subtests**, targeted compileall completed without errors and Ruff returned `All checks passed!`. This validates the five focused Backend suites only; it is not full Batch 06 or packaged production acceptance.
- Details: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — UMRMP Batch 06: Windows runtime probe process supervision (MACOS FOCUSED VALIDATION PASS; WINDOWS-NATIVE ACCEPTANCE DEFERRED)

- Added a Windows-native Job Object process supervisor and routed the existing RuntimeProbeRunner through it on Windows; the POSIX process-group path remains unchanged. Preserve this source and its tests.
- Windows creates probes suspended, assigns them to a kill-on-close Job Object before resume, restricts inherited handles to explicit standard streams, enforces bounded stdout/stderr reader threads and terminates descendants when the primary process exits.
- Added cross-platform dispatch coverage and Windows-only integration tests for success, timeout, output overflow and descendant cleanup.
- Developer-reported macOS validation: Ruff **All checks passed!**; focused pytest **10 passed, 4 skipped**; targeted compileall completed without errors. The four skipped tests are Windows-native integration tests and remain unexecuted without a Windows host.
- This does not establish Windows-native acceptance, an OS sandbox, CPU/memory quotas, packaged production acceptance or full Batch 06 completion. Windows compatibility is deferred until the complete macOS product scope is implemented and accepted; only then will a fresh repository/architecture audit define a dedicated numbered Windows phase. See docs/roadmap/ROADMAP.md.
- ADR-098 and the UMRMP contract are updated. Exact source commits and validation evidence: docs/history/VALIDATION_LOG.md.
---

## 2026-11-21 — UMRMP Batch 06: managed runtime startup recovery gate (FOCUSED LOCAL VALIDATION PASS)

- Extracted startup activation recovery orchestration into `backend/agent/inference/runtime_activation_startup.py`; synchronous recovery executes via a worker thread.
- Accepts only `active`, `rolled_back` and `deactivated`. Missing recovery method, exception or unexpected result records a fail-closed error for runtime lifecycle API operations.
- Startup without explicit release controller is recorded as `not_configured`; no runtime readiness is implied.
- Added startup lifecycle tests and API regression. User-reported local validation after the B023 fix: targeted Ruff `All checks passed!`; focused pytest `44 passed, 3 subtests passed in 0.74s`. Targeted compileall was not rerun in this follow-up. This is a focused validation slice only; see `docs/history/VALIDATION_LOG.md`.
- Source commits: `e522c1541489e50df2fcba04b77cb47eea17f239`, `ca1e8152e2c2cc21b65366d171e4351feb5345c5`, `534c47fde577d5186cf1ca4e1b410ff23f90cbac`, `246685c807de12e63dbfb78370e19fea6f50ba4b`, `f3c63ab35abdca515cf93b478c423542b55610a7`.

---

## 2026-11-21 — UMRMP Batch 06: fail-closed runtime recovery snapshot handling (FOCUSED LOCAL VALIDATION PASS)

- Recovery now accepts the previous pointer only when the backup has the exact schema-v1 envelope, points to the exact installed closure and passes health/capability probes.
- Corrupt or untrusted backup state results in deactivation instead of aborting before registry reconciliation. If pointer replacement/removal fails, registry active flags are cleared before the error is propagated.
- Added regressions for corrupt backup JSON, unsupported schema, unhealthy previous runtime and symlinked active pointer.
- Source commits: recovery `5bd5acc6fc9d75e5d34787587124d0b13bc18942`, `11f43d7bf498aa7effd97d5aa55b248ca6934af9`; tests `5547b5b2cc7d1c5ebe60309381cc0654319cf31a`, `d2d13a6eacf8f49e7f8ec77b51ea7f707dcd32d7`.
- User-reported focused local validation passed (2026-11-21): 37 pytest tests passed in 0.74s across activation/controller/composition/API; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Full Batch 06 remains incomplete.

---

## 2026-11-21 — UMRMP Batch 06: signed-manifest runtime probe policy integration (FOCUSED LOCAL VALIDATION PASS)

- Runtime Manifest v2 packages may carry an optional signed `probe_policy` defining bounded health/capability argv, timeout and allowlisted environment.
- Candidate fingerprints bind the policy when present while preserving legacy fingerprint canonicalization when the optional field is absent.
- The consent provider resolves policy only for exact installed artifact identity in a trust-verified dependency closure. The callback policy resolver re-queries the provider on every resolution; only the provider may reuse its bounded, unexpired verified-manifest cache with matching sequence/digest.
- Activation composition and the Backend release hook now construct probe callbacks from this signed policy path. Desktop/HTTP cannot supply probe arguments or environment; missing policy fails closed.
- Contract, fingerprint, provider, resolver and composition regression tests were added. User-reported local validation: pytest **104 passed, 38 subtests passed in 5.46s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** after correction commit `5b3be23a455bd6651cf4bc5b90ebadb98055aed0`. The fixture timeout was increased to 10 seconds before the successful pytest rerun; see `docs/history/VALIDATION_LOG.md`.
- ADR-100 and `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md` define the boundary. Actual signed release policy values, Windows process-tree supervision, OS sandbox/resource quotas, packaged trust/replay and real inference routing remain open. Batch 06 and production acceptance are not complete.

---

## 2026-11-21 — UMRMP Batch 06: bounded runtime probe process runner (FOCUSED LOCAL VALIDATION PASS)

- Added `backend/agent/inference/runtime_probe_runner.py` and focused tests. The POSIX-only runner uses shell-free argument vectors, package-root executable containment, explicit allowlisted environment, a 30-second timeout ceiling, 64 KiB per-stream output caps enforced while streaming, and a two-process concurrency ceiling. Timeout/output overflow terminates the process group.
- It is an execution primitive only: no llama.cpp command arguments or capability mapping are invented; no default activation callback is wired. Windows process supervision, OS sandboxing, CPU/memory quotas, production release policy, packaged activation and inference routing remain open.
- Developer-reported local validation passed on 2026-11-21: focused pytest 9 passed in 1.75s, targeted compileall completed without errors, and targeted Ruff returned All checks passed!. Exact commands: `docs/history/VALIDATION_LOG.md`. See ADR-098.

---

## 2026-11-21 — UMRMP Batch 06: installer and activation publication lock domains (FOCUSED LOCAL VALIDATION PASS)

- Final developer-reported local validation: **73 tests passed, 11 subtests passed in 1.86s**, targeted compileall completed without errors, and targeted Ruff returned All checks passed!.
- Final test-only import-spacing correction: 46d598eccc07e65c35dce16acd2ed59613e72dca; full commands/evidence are recorded in docs/history/VALIDATION_LOG.md.
- The installer lock serializes cooperating installer lifecycles; the shared runtime transaction lock is acquired only for final package publication and registry commit. External writers and interrupted-install crash recovery remain outside the guarantee.
- This is focused validation only, not Batch 06 or production acceptance. Concrete probes, packaged activation and actual inference routing remain open.

---

## 2026-11-21 — UMRMP Batch 06: installer and activation publication lock domains (FOCUSED LOCAL VALIDATION PASS)

- Added `.managed-runtime-install.lock` to serialize cooperating installer lifecycles across shared resumable downloads and staging.
- Installer final version-directory publication, registry reconciliation/publication and failure cleanup additionally use `.managed-runtime.lock`, shared with activation/rollback/recovery and registry mutation. Network download/extraction do not hold the activation transaction lock.
- Lock ordering is installer lock then runtime transaction lock. Recursive same-thread install attempts are rejected, and progress/checkpoint callbacks stay outside the transaction lock. Both locks are advisory; arbitrary external writers remain outside the guarantee. Interrupted installer crash recovery remains open.
- Source commits: lock primitive `741346dd125ce65a4bbedf69a508fb72eb128f83`; installer `e2d525d60cb1508e49fb5ff4fac0de8518329bbd`, import fix `36ced89d32c77f84d209cdf04902f40682a12e2d`, lock error handling `46ff8744c614cc7f7240a52eaf2d971942d40f39`; lock tests `416cfa34d17d62fffd0fd6c4c2a668b4d537188f`; installer tests `24c3f516add81d6804954d12b9d50febbd1ed2fb`, import fix `37a223406892b554583ddc030d100c8e8f6d6fa3`.
- Final local validation passed: 73 tests, 11 subtests, targeted compileall and Ruff. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — UMRMP Batch 06: cross-process activation transaction lock (FOCUSED LOCAL VALIDATION PASS)

- Managed-runtime registry mutations and activation/rollback/recovery transactions now coordinate through a shared advisory lock under the existing application state root. Controller status uses the same lock for a consistent snapshot.
- The lock is reentrant within a thread, serializes cooperating Backend processes, rejects symlinked/non-regular/multiply-linked lock files, and is not provisioned by read-only registry operations.
- Added a spawned-process exclusion regression and registry lock lifecycle assertions.
- Source commits: lock primitive `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`; registry `93439eeef42a959e8448d780d5ff14c035175e34`; activation manager `7d6b4468c702adeafa4f32104e12183154b0596f`; controller `df8830070a2e83cd3bad349214dc933cb85f870a`; tests `1f3f62659edf203377caf44b399d5a37132a98d8`, `73be612604a73d4bacfd300a1fdde533706f616a`.
- Developer-reported focused validation passed: **68 pytest tests and 11 subtests**, targeted compileall without errors, and Ruff **All checks passed!** This does not provide concrete release-owned probes or change ADR-066 inference routing. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-21 — UMRMP Batch 06: bounded capability probe evidence (FOCUSED LOCAL VALIDATION PASS)

- Activation bounds capability evidence to the v2 manifest maximum of 64 identifiers and validates the manifest identifier grammar for probe output and signed required-capability inputs. Malformed, oversized, duplicate or non-string required IDs fail before active-pointer publication.
- User-reported local validation: **60 passed, 11 subtests passed**, targeted compileall completed without errors, targeted Ruff **All checks passed!**
- This is not a concrete platform probe and does not establish timeout/process isolation or llama.cpp invocation semantics.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- See `docs/history/VALIDATION_LOG.md`.


- Activation now bounds capability evidence to the v2 manifest maximum of 64 identifiers and validates the manifest identifier grammar for both probe output and signed required-capability inputs. Malformed, oversized or duplicate required IDs fail before active-pointer publication.
- This is not a concrete platform probe and does not establish timeout/process isolation or llama.cpp invocation semantics.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, malformed-input hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, non-string input regression `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- Local pytest, compileall and Ruff validation are pending. See `docs/history/VALIDATION_LOG.md`.


### Batch 06 — explicit release activation composition hook (FOCUSED LOCAL VALIDATION PASS)

- Added a release composition builder and `configure_release_runtime_activation()` hook in `backend/main.py`. It composes the current trusted-candidate provider, exact installed-closure resolver, transactional manager and controller over one shared registry.
- Composition validates the release configuration and opens only the existing replay checkpoint; it does not fetch a manifest or provision state. Release bootstrap must supply the exact host target and bounded non-shell health/capability callbacks before lifespan startup.
- Normal Backend startup remains controller-disabled. Late configuration and controller replacement are rejected. ADR-066 app-bundle inference isolation is unchanged.
- User-reported focused validation: **56 tests + 11 subtests passed in 0.79s**, targeted compileall completed without reported errors, and targeted Ruff returned **All checks passed!** Exact commands and source commits are recorded in `docs/history/VALIDATION_LOG.md`.

---

### Batch 06 — activation trusted-candidate lookup bridge (FOCUSED LOCAL VALIDATION PASS)

- `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` returns only an exact current candidate from the consent workflow's trust-verified signed catalog and existing replay checkpoint.
- Missing release configuration/checkpoint, invalid identity or absent/incomplete candidate fails closed. No replay provisioning or startup network access occurs.
- User-reported focused validation: 41 tests + 11 subtests passed; targeted compileall completed without errors; targeted Ruff returned `All checks passed!` after commit `94b71f6d467f47605714cba8261576949adb6946`.
- This validates the lookup bridge only; release composition/probes, packaged activation, inference routing and real model inference remain separate gates. See `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

### Batch 06 follow-up — routing-boundary test lint corrections (2026-11-21)

- Fixed Ruff RUF012 by declaring `RuntimeRegistry.SUPPORTED_PLATFORMS` as `ClassVar[set[str]]`.
- Fixed Ruff I001 import ordering in `test_runtime_bootstrap.py` and corrected the fixture to contain a valid newline-terminated managed active pointer and executable script, so the competing managed candidate is genuinely valid.
- User-reported post-fix validation: 8 bootstrap tests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!`. Commits: `163b44c2da68729684b0cc3d0fd254fa73859fda`, `499b6389e5b16c82b3ddf3ea389766da8f19485a`; evidence in `docs/history/VALIDATION_LOG.md`.

## 2026-11-21 — UMRMP Batch 06: Managed activation and bundled inference routing boundary (FOCUSED LOCAL VALIDATION PASS)

- Added a regression test proving that a Desktop-launched macOS app resolves llama.cpp only from its signed app bundle even when a different explicit executable and managed active pointer are configured. This preserves ADR-066 and prevents managed activation from bypassing bundle verification.
- The unbundled development path retains managed-pointer resolution. Managed activation state is not itself inference-readiness evidence; actual bundled verification and model-backed generation remain required.
- Source commit: `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`. Focused local pytest (8 passed), compileall and Ruff passed; see `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`.
## 2026-11-21 — UMRMP Batch 06: Activation Controller Concurrency Hardening (FOCUSED LOCAL VALIDATION PASS)

- Serialized activation-controller status, activation, rollback and recovery. Status obtains one transaction-consistent snapshot of inventory, active identity, rollback availability and recovery status.
- Added a threaded regression proving status waits for the activation-manager transaction lock.
- User-reported validation: **30 tests + 11 subtests passed**, targeted compileall completed without errors and targeted Ruff returned **All checks passed!**
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `13563d285c1a8a9ba65c71b885ecc1c574c29481`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- The controller remains unconfigured by default; trust/replay release configuration, reviewed probes, packaged acceptance and real model inference remain open.

- Serialized activation-controller status, activation, rollback and recovery. Status obtains one transaction-consistent snapshot of inventory, active identity, rollback availability and recovery status.
- Added a threaded regression proving status waits for the activation-manager transaction lock.
- Source commits: `efe64095e3cd9b7726bcce35f41e7273c91fd38d`, `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Focused local pytest, compileall and Ruff validation are pending. The controller remains unconfigured by default; trust/replay release configuration, reviewed probes, packaged acceptance and real model inference remain open.

## 2026-11-21 — UMRMP Batch 06: Runtime Activation, Health Check, Rollback & Recovery (CORE AND API/DESKTOP INTEGRATION FOCUSED VALIDATION PASS)

- Added `RuntimeActivationManager` over ManagedRuntimeRegistry. It requires the full installed dependency closure and verifies package containment, executable entrypoints, health and required capabilities before activation. Atomic active-pointer publication, durable last-known-good snapshot, explicit rollback and recovery are implemented.
- Core local validation previously passed: pytest **35 passed, 11 subtests passed**, targeted compileall completed without errors, and targeted Ruff returned `All checks passed!`.
- Added authenticated activation status/activate/rollback API, conditional Startup Recovery hook, installed-runtime inventory, Desktop service calls and explicit confirmation controls. User-reported local validation passed: Backend 44 tests + 11 subtests, compileall and Ruff; Desktop 89 tests and scoped analyzer (39 info-level lints, no warnings/errors).
- Added `InstalledRuntimeClosureResolver` and `RuntimeActivationController` to bind a trusted exact candidate to the complete installed dependency closure using package digest, target, manifest identity, candidate fingerprint and entrypoint. Required capabilities come from signed package metadata. User-reported controller validation: 29 tests + 11 subtests, targeted compileall and targeted Ruff PASS (`All checks passed!`); the import-order correction is committed in `d0eb00d3050f5eb58fbc40500dc7c434851802d0`. Evidence: `docs/history/VALIDATION_LOG.md`.
- The controller remains unset by default pending release-owned trusted-candidate lookup and reviewed bounded non-shell health/capability probes. Packaged trust/replay provisioning, packaged platform validation and real inference smoke tests remain open.
- Contract: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; ADR-097; Validation Log.

---

## 2026-11-21 — UMRMP Batch 05: Runtime Downloader & Secure Installer (FOCUSED AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

- Added resumable allowlisted HTTPS downloads with candidate-bound partial state, strict Range/Content-Range validation, exact byte-count and SHA-256 verification, and atomic artifact publication.
- Added secure bounded ZIP/TAR.GZ extraction, dependency-first installation, immutable version directories and one atomic inactive ManagedRuntimeRegistry publication for the complete dependency closure.
- Authenticated Approve revalidates signed manifest/replay/candidate state and consumes the exact one-time approval before installation; Decline/Defer do not download or install. Desktop handles strict installed-but-inactive results.
- User-reported local validation: Backend **52/52 tests PASS**, Ruff PASS and compileall PASS; Desktop focused tests **85/85 PASS**. `flutter analyze --no-fatal-infos` completed with **0 errors, 0 warnings and 96 info-level lints**. Dart formatter validation was not run.
- Focused local scope is validated. Packaged acquisition remains pending release-owned trust configuration and replay checkpoint provisioning. Activation, active-pointer mutation, executable health-check, model loading and inference enablement remain Batch 06 scope.
- Contract: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; API: `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; ADR-096; Validation Log.

---

## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow (CLOSED; ANALYZER DEBT ACCEPTED)

- Added candidate-bound Approve/Decline/Defer workflow, authenticated review/decision API, signed-manifest/replay revalidation, bounded one-time approvals and explicit update confirmation.
- User-reported local validation: Backend **142/142 tests PASS**, compileall PASS, Ruff PASS; Desktop service tests **83/83 PASS**, formatter verification **0 changed files**, macOS Runner **10/10 PASS**.
- Scoped Flutter analyzer exited 1 with **2 unused-field warnings** and **49 info lints**; this known analyzer debt is accepted and documented, not reported as PASS.
- Consent remains approval-only. No download/install/activation/health-check/rollback is enabled. Packaged candidate review remains fail-closed until release trust configuration and the existing replay checkpoint are provisioned.
- Contract: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; decision: ADR-095; validation: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution (VALIDATED)

- Added `TrustedRuntimeCatalogResolver` over trust-verified Runtime Manifest v2 objects. It performs exact target, app-version and capability matching; pins exact package versions; and resolves required dependencies in dependency-first order, validating each dependency's app-version and capability requirements.
- Candidate fingerprints bind signed manifest sequence/digest and package artifact, entrypoint, resource, dependency, capability, license and provenance metadata. Incomplete review metadata remains visible but not review-ready.
- The resolver is pure/read-only. No trust roots, replay provisioning, consent, API/Desktop wiring, download, install, activation, health-check or runtime execution is enabled.
- Contract: `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`; decision: ADR-094.
- User-reported local validation: **44/44 focused tests PASS**, compileall PASS and Ruff PASS. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — UMRMP Batch 02: Model Inspection & Runtime Compatibility (VALIDATED)

- Added engine-neutral `ModelRuntimeInspector`, immutable `ModelCapabilityRequirements` / `CapabilityRequirement`, declarative `RuntimeCapabilityProfile`, and `RuntimeCompatibilityResolver`.
- Inspection reuses the approved-root/symlink guard and bounded GGUF metadata parser. The task is explicit input; model architecture is read from GGUF metadata. Safetensors and ONNX remain unsupported because bounded metadata inspection is not implemented for them.
- Compatibility requires exact OS, architecture, backend and ABI matching, plus model format, architecture, task and all required capability IDs. All compatible profiles are returned; no runtime is selected or activated.
- Unsupported/incomplete model states and structured profile rejection reasons are explicit. No runtime catalog, trust, install, API, Desktop, startup or inference wiring was added.
- Contract: `docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md`; decision: ADR-093.
- User-reported local validation: **20/20 focused tests PASS**, **46/46 adjacent regression tests PASS**, compileall PASS and Ruff PASS (`All checks passed!`). Batch 02 focused automated scope is **VALIDATED**. Exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — UMRMP Batch 01: Managed Runtime Registry & Data Model (SOURCE COMMITTED; LOCAL VALIDATION PASS)

- Added `RuntimeRecord` and a separate `ManagedRuntimeRegistry` for durable installed-runtime inventory. The existing inference-time `RuntimeRegistry` remains unchanged.
- Runtime identity binds runtime ID/version and OS/architecture/backend/ABI, with package SHA-256, signed manifest sequence/digest, candidate fingerprint and safe managed-root-relative package/entrypoint paths.
- Registry reads/construction do not provision storage; persistence is atomic/private and validates schema, identities, digests, paths, symlinks and the one-active-version-per-runtime/target invariant.
- No downloader, installer, startup wiring, active-pointer integration, model compatibility, API or Desktop flow is enabled.
- ADR-092 and contracts: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`, `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`.
- User-reported local validation: **14/14 focused tests PASS**, compileall PASS, Ruff PASS (`All checks passed!`). Packaged-runtime and end-to-end acquisition acceptance remain out of scope. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Inline conversation message copy/edit (FOCUSED AUTOMATED VALIDATION PASS; MANUAL ACCEPTANCE PENDING)

- User and assistant text turns expose Copy; eligible user turns expose an inline Edit editor with Send/Cancel.
- Send atomically truncates the backend transcript from the selected user message onward, then submits the revised text through the existing route. Earlier context is retained; all later transcript turns are removed and the answer is regenerated.
- Message IDs are returned by append APIs and retained in Desktop state. Attachment-backed turns and suffixes linked to Computer Use operations/proposals are guarded. Independent assets/operation records are not deleted.
- Validation: Backend store tests 8/8, compileall and Ruff PASS; Desktop focused tests 74/74, formatter check PASS; analyzer has seven info-level lints only and no errors/warnings. Manual macOS interaction/reopen acceptance remains pending. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


- User and assistant text turns expose Copy; eligible user turns expose an inline Edit editor with Send/Cancel.
- Send atomically truncates the backend transcript from the selected user message onward, then submits the revised text through the existing route. Earlier context is retained; all later transcript turns are removed and the answer is regenerated.
- Message IDs are returned by append APIs and retained in Desktop state. Attachment-backed turns and suffixes linked to Computer Use operations/proposals are guarded. Independent assets/operation records are not deleted.
- Backend and Desktop focused tests, formatting, analyzer and macOS acceptance are pending. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Source-less edit handoff guard (VALIDATION PENDING)

- Structured edit handoff without an available source image now returns a source-image prompt rather than exposing the internal control envelope. Commit: 2e3a265dc1af89e5b8c0f0e4a73c676b99a4287d. Validation pending.

## 2026-11-20 — Image handoff prompt and regression fixture correction (VALIDATION PENDING)

- The strict image-task handoff instruction is now attached to the ordinary local Chat inference request; Computer Use prompt/session handling is unchanged.
- Corrected the test envelope fixtures to use actual newline separators. Commits: 2a6069f884edc8c8745b12a5eef4832df3dbb649 and 4262d83abf60b83a465407668cee569c0f7680ab. Focused Flutter validation remains pending.

## 2026-11-20 — Image-generation intent routing and bounded text-model handoff (FOCUSED AUTOMATED VALIDATION PASS)

- Direct Persian generation prompts using natural delivery wording (for example «یک تصویر ... به من بده») are now recognized before text dispatch.
- If first-pass intent classification misses, an eligible local text model can signal an image task through a strict internal envelope. Desktop validates task, schema and exact original prompt, then dispatches unchanged user text to the exact locally selected image model. The intermediate text answer is suppressed and the user turn is not duplicated.
- No automatic model selection/substitution, cloud fallback, fan-out or retry. Computer Use/text-file flows are excluded; editing requires a valid source image.
- Fresh isolated-worktree validation: formatter check **PASS** (0 changed files); policy tests **14/14 PASS**; related Chat model-router, Composer and Native Inference tests **98/98 PASS**; scoped analyzer **PASS** (`No issues found!`).
- Code and protocol commits are recorded in docs/history/CHANGELOG.md. Real local-model marker compliance and end-to-end image generation/edit handoff remain pending.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (FOCUSED AUTOMATED VALIDATION PASS)

- Fresh isolated-worktree formatter verification passed with **0 changed files**; conversation timeline Widget tests passed **22/22**.
- Scoped analyzer: no errors or warnings; three info-level interpolation style lints remain.
- The conversation-wide Persian RTL / English LTR behavior and its regression tests are now syntactically and automatically validated. Manual macOS visual acceptance remains pending. See `docs/desktop/CONVERSATION_VISUAL_ACCEPTANCE.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — RTL/LTR source syntax repair (REVALIDATION PENDING)

- Corrected literal escaped newline sequences in the conversation direction declarations in `desktop/lib/widgets/conversation_timeline.dart`.
- Repair commit: `292808883c168438f541fd8bd25feefd3a704750`.
- Formatter, focused Widget tests and analyzer must be rerun from latest main before acceptance.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (SOURCE COMMITTED; VALIDATION PENDING)

- Chat direction is inferred from user-authored message script and applied consistently to all turns, text, user image attachments and generated images; the image-generation placeholder stays centered.
- Persian RTL and English LTR regression tests added. Formatter, focused tests and analyzer remain pending.

## 2026-11-20 — Particle animation formatting and focused tests (PASS)

- Both Dart files formatted; formatter verification reports **0 changed files**.
- Focused Widget suite passed **20/20** after formatting.
- Analyzer has no errors/warnings; three info-level style lints remain.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Particle animation focused validation (PARTIAL PASS)

- Fresh isolated worktree: focused Widget suite passed **20/20**; analyzer found no errors/warnings and three info-level style lints.
- Formatter check still reports two Dart files require formatting. Formatting and post-format revalidation remain pending.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Image particle alignment test correction (REVALIDATION PENDING)

- User validation exposed a one-logical-pixel mismatch in the test expectation for the final image's left alignment (actual offset 13, expected 12). Corrected the regression assertion; production layout was not changed.
- Test correction commit: `e5d7248ddbfe1a4790e5c2a4658d19b90dfbd45f`. Focused tests must be rerun; no PASS is claimed yet.

## 2026-11-20 — Particle animation compile repair (REVALIDATION PENDING)

- User validation caught an orphaned fragment from the previous glass-light painter and a missing `PointMode` import in the particle painter.
- Repaired source in commit `91337a9ba74818b6eeb1e2074b7fc3a23fea4a03`. Formatting, widget tests, analyzer and macOS visual acceptance must be rerun before claiming success.

## 2026-11-20 — Image-generation particle morph animation and alignment

- The image-generation loading state now follows the supplied HTML reference using a 2,000-particle Flutter painter. Particles morph through sphere, torus, wave sheet and trefoil forms with 3D rotation, perspective and blue/violet/cyan hues.
- Loading frame: horizontally centered. Completed image: standard left-aligned Chat transcript position. Both use a 1:1 frame capped at 380 logical pixels; Save-on-hover remains on the completed image.
- Source commits: `766fb705ae439980244738b070e8ddaf07385a8a`, `f036fd1793d01140260c1f696cb483e0e6c4ebb7`, `978685765bd4a769cebf3c48d96a5c7ea14cf553`, `d951cc61098c486d712cd14daf651ccbee92bd27`, `89a76391240d6636344feb4b11452a63e211c888`, `83079de7bcb8d406635fd28ab1384963aa54b00c`, `32886cf4238f791a69516b2165ce2631b526880c`, `d5599065d5ecf6b3eb789821e6eb910b66f02d80`; test commit: `d11845b5f281424deac844c6a580790a8d64db7b`.
- Flutter formatting, focused tests, analyzer, macOS rendering/performance and manual visual acceptance remain pending.

## 2026-11-20 — Lazy Chat conversation persistence (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- App startup and New Chat now use an ephemeral in-memory draft; no empty conversation is created until the first valid user submission. Attachment selection alone does not persist History.
- Backend History excludes empty records without deleting legacy files. Desktop/Backend local validation and macOS lifecycle verification remain pending. See ADR-091, `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.
- Desktop commits: `d1aaef53c33759bf029d2ed0a1e065ea5842889d`, `640b866119aaae5e77fe445750087b7c9d466493`; Backend commit: `29b7a7aacda33922d618a6fc8fba049ba9eede54`; store test commit: `5e0f8237457b119ee78c8b5ea1f7253eb83f9857`.

## 2026-11-20 — Attachment/prompt adjacency test correction (RERUN PENDING)

- Corrected the attachment placement Widget test to allow adjacent attachment and prompt layout bounds to touch; containment in the black prompt input surface remains explicitly tested.
- Formatter and scoped analyzer passed in the developer attempt; focused Flutter tests must be rerun after test correction commit `f9eeff66157ff67bec05741dd5d87be52a3bd0f8`. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Place selected attachments inside the prompt input surface (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Pending image previews and non-image filename chips now render inside the black prompt-input surface, directly above the prompt TextField. The prompt remains available and editable below the attachment; no attachment preview remains in the surrounding glass Composer frame.
- Regression assertions cover image and non-image placement and prompt continuity. Source commit: `bdfa0d60603027bbd3e6cc410f62bcd114f33a2c`; test commit: `7e8694657d92e41495b4f5b5d8f13b5339aa707c`.
- Local Flutter validation is pending. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Generated Chat image presentation and Save As (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generated/edit result images render directly in the Chat timeline without the assistant message bubble or the “Image generated. Save it to keep it in your local image library” instruction.
- The Save icon is an overlay at the image's upper-right corner, hidden until pointer hover. It opens the native save dialog and exports the original PNG/JPEG/WebP bytes to the user-selected path. Cancelling the dialog leaves the transient asset unchanged; no filesystem path is written into Chat history.
- This is a file export, not an implicit save into the managed Chat image library. The existing backend asset ownership/retention contract is unchanged.
- Source commits: desktop/lib/main.dart 754e0cb093adc56a3de2e74d28a81ba96e55d3d0 and callback cleanup ee830566e9eb06c770326d85e955ec11aef8382b; desktop/lib/widgets/conversation_timeline.dart 7eb6d2116e5d7415387bbc27c3bf199f5563715e, key correction 867d25d55dd6fbd51470c0252971b1bf01722bdc, FilePicker API correction f7926da0b566982b762ffdb211bc2d74d5423067 and legacy diagnostic visibility correction c1890a450513154d594c7bc0c3d8f9f8f45c7bff and small-preview hover hit-area correction b6ca4a590a605fc005ac32d28830cf76959a4bb2; timeline regression test 008fa63d60e3ee62dfba8baa691f213f65106607 and legacy-message fixture correction 23d7433373f756e4d3000ad3fff12532492a5954.
- Validation: PENDING. From desktop/, run flutter test test/widgets/conversation_timeline_test.dart, dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart, and flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart. Then verify on macOS that hover reveals the icon and Save As writes the image to the chosen location.

---

## 2026-11-20 — MLX image RAM-gate removal focused Backend validation PASS

- Developer reran validation after correction commit `29a29a135d4ef1e687498adff051481f8981334d`: focused image-generation/API Backend tests **12/12 PASS**, targeted `compileall` completed without errors, and Ruff returned `All checks passed!`.
- Validation log commit: `c3a1456f01c3b4abf80e568b320b712167625312`; changelog commit: `4e0db9eabeaf49fc11732e3e18fb0f6b2b4bd4e0`.
- This is focused code validation only. Actual MLX-Gen runtime activation, FLUX generation/editing, memory-pressure/OOM behavior and asset lifecycle remain unverified. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — MLX RAM-gate removal Ruff correction (SOURCE COMMITTED; RERUN PENDING)

- Developer-local focused Backend tests: 12/12 PASS; targeted compileall completed without reported errors. Ruff identified two unused profiler-result assignments in Generate/Edit after the RAM threshold was removed.
- Kept the profiler calls (preserving system-profile availability checks) and removed only the unused assignments. Correction commit: 29a29a135d4ef1e687498adff051481f8981334d.
- Focused tests, compileall and Ruff rerun after this correction are pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — MLX image-generation RAM admission threshold removed (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Removed the fixed 8 GiB available-RAM rejection from MLX-Gen activation, generation and editing. Available RAM remains diagnostic telemetry, not a hard admission gate.
- Platform/Metal checks, pinned runtime/model integrity and capability verification, serialized generation, dimension bounds, timeout/cancellation and temporary cleanup remain enforced. Low-memory runtime allocation/OOM remains possible.
- Source commit: d5430797e8fff15d0519b0be16d491326a1ef9dc; contract commit: 52141da4b9a2502536a7b60ff30e46ee5efc7e08. Backend local tests, compileall, Ruff and real device generation are pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-generation intent regression validation PASS (FOCUSED)

- Fixed the overly broad edit-intent pattern that interpreted `make a car picture` as an edit request. Noun-qualified generation prompts now resolve to `generate`, even if a prior user image exists in the conversation; explicit edits and contextual follow-up edits remain supported.
- Developer-local Desktop validation: policy tests **12/12 PASS**; combined four-target Flutter suite **110/110 PASS**; scoped analyzer **No issues found!**.
- Source commits: classifier `a42a3b7bc0559be463ef69027c9fe2d203fda125`; regression tests `dcc80397b6697b4ce191055f22e6bb4878c9b396`.
- This is focused routing validation only. Actual MLX-Gen/FLUX activation, real generation/editing, asset save/reload and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-edit intent and source-image continuity validation PASS (FOCUSED)

- Chat now classifies named-object color changes (such as `change color M to gold`) as image-edit intent and can reuse the latest valid user-provided image from the conversation when a follow-up prompt omits a new attachment.
- Developer-local Desktop validation: dedicated policy tests **11/11 PASS**; combined Chat policy/model routing/Provider panel/native inference suite **109/109 PASS**; scoped analyzer **No issues found!**.
- This is a focused routing/dispatch regression PASS only. Real MLX-Gen/FLUX activation, actual image edit execution, asset save/reload and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`.

---

## 2026-11-20 — Focused MLX-Gen Image Provider Desktop validation PASS

- Developer-local targeted Flutter tests: **98/98 PASS** across Chat model routing, Active Providers and NativeInferenceService.
- Seven targeted Dart files were formatted; the follow-up check-only formatter passed with **0 changed files**.
- Scoped Flutter analyzer completed with **0 errors and 38 info-level style lints**; no zero-issue analyzer claim is made.
- Focused Backend gates remain PASS (15 tests, compileall, Ruff). Real Apple Silicon MLX-Gen activation, Generate/Edit, Chat asset lifecycle and macOS visual QA remain pending. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Developer-local Backend validation PASS

- Focused MLX-Gen image Provider Backend validation passed locally: 15/15 unit tests, compileall, and Ruff. Evidence is in `docs/history/VALIDATION_LOG.md`.
- Desktop Flutter tests, Dart format check and Flutter analyze remain pending; real MLX-Gen runtime acceptance remains separate.

---

## 2026-11-20 — Active Image Provider UI polish (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Add Image Provider omits already-registered models; toggling a selected Provider refreshes its runtime-verification details.
- Source commits are recorded in `docs/history/CHANGELOG.md`; focused local validation remains pending.

---

## 2026-11-20 — Final Image Provider inventory binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Chat exposes an image Provider as executable only when persisted enabled state, current runtime/model fingerprints and VERIFIED capability-registry evidence match exactly.
- Active Providers displays runtime revalidation state; disabled providers remain inspectable and removable.
- Desktop list/add/enable/remove, Active Providers Widget and Chat Image specialty regression tests have been added. Local validation remains pending.

---

## 2026-11-20 — Image Provider execution-time enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Image Generate/Edit re-check typed Provider enabled state and exact runtime/model fingerprints at execution time. Disabled verified Providers are blocked; the initial declared capability-verification generation remains a narrow exception. Stale fingerprints fail closed.
- Desktop Active Providers displays runtime verification state; typed Provider service and Chat specialty tests have been added.
- Focused local validation commands are in `docs/history/VALIDATION_LOG.md`; no local PASS is claimed.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a separate typed MLX-Gen Provider registry and authenticated lifecycle API; no generic ProviderFactory/HTTP/Ollama route is used.
- Active Providers can add, enable, disable and remove exact pinned image models. New records start disabled; enabling requires VERIFIED capability evidence bound to exact runtime/model fingerprints. Remove affects only Provider metadata, never model files.
- Chat Add Model exposes Image Generation Provider status as an independent role alongside Text and Vision. Chat chip removal is conversation-local and does not disable the Provider. Existing MLX-Gen Generate/Edit and ChatAssetManager asset lifecycle remain in place.
- ADR-090 and the Backend/Desktop/multimodal contracts were updated. Source commits are recorded in `docs/history/CHANGELOG.md`.
- Local Backend/Flutter tests, formatter and analyzer are pending; run the exact commands in `docs/history/VALIDATION_LOG.md`. No validation PASS or real-device runtime acceptance is claimed.

---

## 2026-11-20 — FLUX.2 Klein Diffusers folder discovery correction (FOCUSED BACKEND VALIDATION PASS; RUNTIME PENDING)

- Backend discovery recognizes the FLUX.2 Klein Diffusers structure (`model_index.json` + `transformer/config.json`) and retains the existing root-`config.json` layout. The premature root-config precondition was corrected in source commit `720b07e656ab848091826c7c7c6b7bc61b3a2116`.
- Developer-local focused Backend suite: **24/24 PASS**; targeted compileall: **PASS**; targeted Ruff: **PASS**. See `docs/history/VALIDATION_LOG.md`.
- Discovery is inventory-only: candidate remains `runtime_verified=false` and `generation_enabled=false` until the pinned MLX-Gen capability probe succeeds. Actual running-Backend inventory, activation, generation/editing and asset lifecycle remain unverified. No Provider auto-registration or model-file mutation is introduced.

---

## 2026-11-20 — Focused Provider specialty inventory Desktop validation

- Developer reran the corrected Widget test after pulling `061bf5df56f9f1f93c63dc392cb95d8f3a545e95`: `provider_panel_dynamic_test.dart` **11/11 PASS**.
- Three touched Dart files were formatted and the no-change formatter check passed (`Formatted 3 files (0 changed)`). Scoped Flutter analyzer completed with two info-level curly-brace style findings in `provider_panel.dart`; no errors/warnings. See `docs/history/VALIDATION_LOG.md`.
- Validation documentation commits: log `f95986038c1661122b6840c17a2f7c6b4a48cc31`; changelog `fe3308b5e790aa84c1be3599df0567025ae81fc8`.

---

## 2026-11-20 — Local Provider specialty Widget viewport follow-up

- Developer rerun showed the test reached the Unclassified specialty after scrolling down, then failed when selecting Image because the specialty ListView remained at the bottom. Updated the test to scroll back to the top before selecting Image and its inventory item (commit `81b29ca56b85b6a8ea05fadbde1310840a3b9072`). Rerun pending.
- Backend focused validation remains 86/86 PASS, compileall and Ruff PASS; scoped Flutter analyzer PASS. Focused Widget suite is still pending a successful rerun. Formatter check reported three files requiring formatting; it did not modify files because `--output=none` was used. Developer's git status/diff showed no changes in those three paths.
- See `docs/history/VALIDATION_LOG.md` for evidence and status.

---

## 2026-11-20 — Local Provider specialty Widget test correction (SOURCE COMMITTED; VALIDATION PENDING)

- Backend correction validated locally: 86/86 focused tests passed, targeted compileall emitted no errors, and targeted Ruff returned `All checks passed!`. Scoped Desktop analyzer returned `No issues found!`.
- The focused Provider Widget test then failed because the unclassified specialty was below the visible viewport in a lazily built ListView. The test now scrolls the specialty list before selecting that item (commit `72477562ecb9232bb399a1edbf85f03f115d4111`). Rerun is pending.
- Developer's `dart format` command formatted three files locally; preserve those local modifications when pulling subsequent commits. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Local package specialty annotation correction (SOURCE COMMITTED; VALIDATION PENDING)

- Imported package inventory rows are now annotated using their `package_id` identity, while copied folders continue using `model_id`. This restores `detected_capabilities` for package entries without creating Providers or enabling inference.
- Developer validation on the preceding source reported 85/86 focused Backend tests passing, one missing-`detected_capabilities` error, successful targeted `compileall`, and one Ruff `I001` finding. Both source issues were corrected in commit `9110ea80424ae6c750c056a355b69dd343086838`; local rerun is pending.
- See `docs/history/VALIDATION_LOG.md`. Runtime activation and real model inference remain independently unverified.

---

## 2026-11-19 — Unified local-model validation follow-up (corrections committed; rerun pending)

- Developer-reported initial focused Backend suite: 85/86 tests passed; the one failure was a lexical /var vs canonical /private/var path comparison. Regression now compares resolved paths.
- New reconciliation module import separation corrected; obsolete standalone image-model section removed from the unified Downloaded Models UI.
- Correction commits: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7, 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6, a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53.
- Focused Flutter Widget suite passed 10/10 before the final cleanup. Ruff reported 26 findings; Dart formatter reported three files requiring formatting. Post-correction rerun is pending; runtime activation and real FLUX generation/editing remain unverified. See docs/history/VALIDATION_LOG.md.

## 2026-11-19 — Chat Add Model image-inventory refresh regression PASS

- Add Model now refreshes the downloaded local image-generation inventory before opening the picker, avoiding a stale image-model list.
- Developer-local focused Widget suite passed **12/12 tests** on `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`; the regression verifies that a refreshed FLUX-like folder model is visible under Image generation & editing.
- This is a focused UI/inventory handoff PASS only. Actual FLUX folder discovery by the running Backend, MLX-Gen capability activation, generation/editing and asset lifecycle remain unverified. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-19 — Focused Chat model/provider Flutter regression PASS

- Developer-local focused Flutter suite: **93/93 tests passed** across Agent Home Provider selection, ChatModelRouter, Vision Provider picker and NativeInferenceService on test commit `7e1791e6787eae9843f3aa75110c55ba76a46b29`.
- Scoped analyzer reported 27 info-level lints and no errors/warnings; formatter check reported six files needing formatting. These gates are not marked PASS. Full Desktop suite and actual MLX-Gen/FLUX runtime activation, generation/editing and asset lifecycle remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Local image-folder Backend validation PASS

- Developer-local focused Backend suite passed: **22/22 tests** (`test_local_image_folder`, `test_image_generation_mlx`, `test_image_generation_api`). Targeted `compileall` completed without reported errors and targeted Ruff returned **`All checks passed!`** after source commit `9db50ea6231425221a3e2855a4d968c2040e4d16`.
- Flutter validation and actual Apple Silicon MLX-Gen/FLUX activation, generation, editing and asset lifecycle acceptance remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Ruff I001 exact separator correction

- Latest developer-local run: **22/22 focused Backend tests passed** and targeted `compileall` emitted no errors; Ruff continued to report `I001`. Source inspection identified the remaining discrepancy precisely: two blank lines after the final import where Ruff expected one. Removed the extra blank line in commit `9db50ea6231425221a3e2855a4d968c2040e4d16`. Post-correction local rerun remains pending.

## 2026-11-19 — Final import-spacing adjustment

- Applied a final Ruff-oriented import-spacing normalization in `backend/agent/inference/local_image_folder.py` (`57d42641e8e36754305cb80b32ec339b0e68e3cc`). The isolated canonical-path symlink fixture is committed. Developer-local tests, compileall and Ruff rerun remain pending.

## 2026-11-19 — Canonical-path test fixture and Ruff correction follow-up

- Developer rerun after the prior import-spacing change: 21/22 focused Backend tests passed; the canonical-path alias regression errored with `FileExistsError` because its fixed symlink path collided under the shared temporary parent. Ruff continued to report `I001`; targeted `compileall` emitted no error output.
- Committed a unique `TemporaryDirectory`-scoped symlink fixture and another Ruff import-layout correction (`6039e02637be3baa965fa991dd6b806b64007960`, `c693a6c113862dca584ccfb40268e1817f03eb5b`). Local rerun remains pending; real MLX-Gen capability activation and FLUX generation/editing remain unverified.

## 2026-11-19 — Local image-folder validation follow-up

- Developer-reported focused Backend validation after the macOS canonical-path correction: **22/22 tests passed** across `test_local_image_folder`, `test_image_generation_mlx` and `test_image_generation_api`; targeted `compileall` completed without reported errors.
- Ruff reported one remaining `I001` import-order finding. The import-section spacing correction is committed; rerun of Ruff and focused tests after that correction remains pending. Real MLX-Gen capability activation and FLUX generation/editing remain unverified.

## 2026-11-19 — Manually managed MLX image-folder activation (SOURCE COMMITTED; VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now includes eligible model folders copied directly into the managed model root. The existing Hugging Face package path remains supported.
- Backend uses a folder-derived identity, validates the local MLX model layout and requires explicit MLX-Gen text-to-image capability probing before activation. Generate/Edit revalidate the folder inventory. No absolute path is accepted from Desktop and no source model file is moved or rewritten.
- ADR-089 and contracts: `docs/backend/IMAGE_GENERATION_RUNTIME_CONTRACT.md`, `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.
- Implementation commits and required local validation commands are recorded in `docs/history/VALIDATION_LOG.md`. **Local validation and real FLUX runtime acceptance remain pending.**

## 2026-11-19 — Manually copied model-folder discovery (SOURCE COMMITTED; VALIDATION PENDING)

- Downloaded Models now has source support to discover direct child folders inside the configured managed model root and display them as **Folder detected · runtime not verified**. A refresh control re-queries the folder and GGUF inventories.
- Discovery is read-only and does not import, hash, modify, move, activate or enable generation. It excludes hidden folders, reserved `local-packages/`, completed Hugging Face package directories and symlinks; file counting is capped at 20,000.
- ADR-088 and the local model lifecycle contract define the boundary. Backend/API, Desktop and regression source commits: `11ffc6ee21d20eb1158695a4271aeeec20334b4d`, `76a5a8f239347f5a20ad4d641106a7f6e09b490e`, `f99fc8406e37608080001906e9387dfe45f9a9b7`, `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`, `1802b6bd9f950056154885eff90cf99e12ac4ca5`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`.
- Local Backend/Flutter validation and manual FLUX visibility verification remain pending; this does not claim runtime support.

---

## 2026-11-19 — Local model ZIP diagnostics expanded (SOURCE COMMITTED; VALIDATION PENDING)

- Desktop no longer suppresses `unzip` output during generated model ZIP preflight. Failure feedback now includes stdout/stderr, exit code and archive byte size; diagnostic text is bounded to 4,000 trailing characters.
- Invalid archives are still rejected before upload. Real FLUX folder import remains pending.
- Source commit: `00eb51aa9d0bbe704fa06e21d277a601469ddc03`. Local formatter, analyzer, focused tests and macOS import validation have not yet been run for this change.

---

## 2026-11-19 — Local model ZIP diagnostic focused validation (PASS; actual FLUX import pending)

- Developer-local Backend package tests: **8 passed**; targeted Python `compileall` completed without errors.
- Developer-local Desktop focused native-inference and macOS permission tests: **78 passed**. Scoped analyzer reports **0 errors, 0 warnings, 2 info-level lints** in `native_inference_screen.dart`.
- The ZIP-corruption regression passes locally. Real external-volume FLUX folder import, managed-storage inventory and source-preservation verification, and runtime activation are still pending. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-19 — Local model ZIP integrity diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Desktop validates the generated macOS model ZIP with `/usr/bin/unzip -tqq` before uploading. Local archive failures now stop before transfer and expose the unzip exit code/diagnostic.
- Backend differentiates non-ZIP input (`INVALID_MODEL_PACKAGE_ARCHIVE`) from archive corruption detected after ZIP recognition (`CORRUPT_MODEL_PACKAGE_ARCHIVE`). A regression test corrupts compressed payload bytes while preserving ZIP structure.
- Commits on `main`: Desktop `611613e6f9cba8464e6495f8768704b63d6370ee`; Backend `db652ff4dc2004b95abf5b51cd4398031b3d6710`; regression `111cbec174e93ee0ed87611cfde842bbb71e6b1e`. Local validation and real FLUX folder import are pending; no PASS is claimed.

---

## 2026-11-19 — Bound macOS sandbox access for local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the generic local-model staging boundary: Desktop now obtains a short-lived security-scoped grant from a native macOS folder panel for the exact configured managed model root before creating the temporary ZIP. The scope remains active through `ditto`, Backend upload and temporary archive cleanup, then is released; outstanding grants are released on app termination.
- App Sandbox remains enabled. Debug and Release declare user-selected read/write access; no Full Disk Access or persistent bookmark is introduced. Backend import validation and package/runtime contracts are unchanged.
- Implementation commits: `029b58e45f78aa83078c23d944e671bbd8847c0c`, `74986939dceefb2a2fcd7a427eba19946bcda345`, `ed36a4391599ba3d8f441be25391ddabdad551e7`, `8d7b0d6eb6443322e52cd9ccf7112ad7322ac8d3`, `551780692c35a4728bfe171a61030a681af09447`, `57dd5d172faf6ab241bf9a4a834fea97fe97dadf`; regression commits: `d76f69a3199140bfc15c230ebc269916a6e1af3c`, `789c68e8c5ab80219fcb37caa570d3daaffe1784`, `3b3527a851812889de8e92c2bbcb8445d79f2515`, `3c56b95d9429bcf39471a380b7ff563f14a6d280`, `6aa108d0bfb36952dd01e78e5f5add7ef61dff0a`, `1ff4079e63536a640bc78a16b5493157fd6f08a6`.
- Flutter/macOS build, focused tests, analyzer/formatter and actual external-volume import have not yet been run locally. No end-to-end import PASS is claimed. Details: ADR-087, Desktop local AI setup contract and local model lifecycle protocol.

## 2026-11-19 — Generic local model import focused validation (PARTIAL PASS)

- Developer-reported Backend: **7 focused tests passed** and targeted `compileall` succeeded.
- Developer-reported Desktop: **72 focused tests passed**; scoped analyzer has no errors or warnings (29 info-level lints).
- Formatter dry-run still flags three Dart files; Backend Ruff reports 24 findings. Neither check is marked PASS.
- Picker correction commit: `4f15ee09f7737eee9eec3550e88341654a0b9afa`; Backend canonical-path correction: `3cd73baee8fc93a42776594cd043b1ae8740d1f1`.
- macOS visual QA and real file/folder import remain pending. Imported generic packages remain runtime-unverified; no all-format inference support is implied. Details: `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`, `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-19 — Generic local model import (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- **Load model from this computer** moved to Downloaded Models and now accepts local files or complete model folders.
- Backend stores generic packages under `models/local-packages/` after bounded ZIP validation and per-file SHA-256 inventory; source files/folders are not moved or deleted.
- Generic packages remain runtime-unverified. Nested GGUF files become Chat candidates only after GGUF parser inspection; other formats require compatible runtime adapters.
- Backend importer/API tests added. Developer-local Python/Flutter validation, formatter/analyzer and macOS visual QA remain pending. See `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`, `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and ADR-086.

---
## 2026-11-19 — Increase spacing above selected Chat model chips

- Increased the selected-model rail top inset from 8 to 14 logical pixels (+6 px) so the chips sit slightly farther below the glass Composer frame. Other insets, chip styling, hover removal and Provider behavior are unchanged.
- Strengthened the focused Widget regression to require at least 14 px of separation.
- Production commit: `62d944f63847174df75b7c2a916c3370f5fe7acd`; test commit: `19beaa47473446671ed5108e535399be8e087976`.
- Local formatter, focused Widget test, scoped analyzer and macOS visual QA are pending; see `docs/history/VALIDATION_LOG.md`.

## Chat model chip hover regression compile correction — 2026-11-19

- Replaced unsupported WidgetTester mouse movement calls with a persistent mouse `TestGesture`; neutralized the hover close glyph using `MyAgentTokens.textSecondary`.
- Source: `7cdb6678ace52e1d42476bc74ceda104c45cba57`; test: `9b0846fdc08f1cd0ab383499366b287536407420`. Local validation pending.

## 2026-11-19 — Compact selected Chat model chips
- Increased chip corner radius to 12 logical pixels, matched the fill to `MyAgentTokens.glassFrame`, neutralized the border/task-role text, and removed chip shadows and specialty neon styling. The hover-only remove action remains unchanged.
- Source commit: `8e47220f2f0e8291d18e54f4780c67102ef9bf34`; regression test commit: `59d614d59787b8a5d9707cf6816f8a0015af8423`.
- Local formatter, focused Widget test, scoped analyzer and macOS visual QA are pending; no validation PASS is claimed.

## 2026-11-19 — Remove icons from selected Chat model chips
- Selected-model Composer chips now show the model name and task-role/specialty text without an icon. The hover-only upper-right remove overlay is preserved.
- Source commit: `1d3371e1b63b1c7b6e195e78d319b4b1cfe53433`; regression test commit: `1793e928eb3cca5e41e7b3edb2de2f5c6a9e2f51`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending; no validation PASS is claimed.

## 2026-11-19 — Show Chat model-chip close action only on hover
- Source commit: `8b2e9b54459e0e38df4133f52c6ad834cd8d3cd6`; regression test commit: `650f200f077175dea94baf8a7280a4be8454f76c`.

- Removed the inline close icon from the selected-model chip layout. The remove control now appears as a compact elevated close button over the chip's upper-right corner only while the pointer hovers over that chip; it disappears on pointer exit.
- Converted `ChatModelChip` to a stateful hover-aware widget. The chip label, specialty styling, explicit semantics container, enabled-state behavior and remove callback are preserved. The overlay retains the existing remove tooltip and stable key.
- Added Widget regression coverage for hidden-by-default, hover reveal, upper-right overlay placement and hover-before-remove interaction.
- Local Dart formatting, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed.

## 2026-11-19 — Place selected Chat model chips below the glass Composer frame

- Moved the selected-model rail to a sibling immediately below the glass Composer frame. Chips remain wrapped, specialty-coloured, accessible and removable.
- Prompt input, operational controls, attachment/source previews, Provider assignment and exact task-role dispatch remain unchanged.
- Widget regression updated to assert the rail is outside and below the glass frame.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Remove task-selection guidance beneath the Chat prompt

- Removed the redundant sentence `Select one model per task type to keep routing unambiguous.` from the Chat Composer, including its conditional empty-selection presentation. The black prompt inset, selected-model chips, Add Model action, explicit task-role assignment and routing behavior are unchanged.
- Updated the focused Agent Home Provider-selector Widget regression to require that the sentence is absent.
- Source commit: `3be3bdbfb6a770934bc2e801324c56e7ad54075c`; test commit: `b1c6ffaca66da7c1f23acf8bd6cbe5aaa553d363`.
- Local formatter, focused Flutter test, scoped analyzer and macOS visual QA are pending. No validation PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat model chip accessibility test harness correction (LOCAL REVALIDATION PENDING)

- The developer's rerun after commit `881924494` passed the prior ambiguous-text assertion but failed to find the chip's explicit accessibility label. The production `ChatModelChip` already provides a `Semantics(label: ...)`; the focused Widget test simply had not enabled semantics collection.
- Added `tester.ensureSemantics()` and teardown disposal to the test, preserving the exact accessible-label regression. Test-only commit: `a5cabfba572d2b56d35e7a00c965a78b8a6e4af0`. Local formatter, focused test and analyzer rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Vision selected-model chip assertion follow-up (LOCAL REVALIDATION PENDING)

- Developer-reported `flutter test test/screens/agent_home_provider_selector_test.dart` failed at line 391 because the global `Image understanding` finder matched three Text widgets. Repository review identified an ambiguous presentation-text assertion, not a production routing failure.
- Updated the test to inspect the keyed `chat-model-chip-local-vision` `ChatModelChip` fields (`specialty.id` and `taskRoleSummary`) while retaining the accessibility-label assertion. Production UI, Provider identity and dispatch are unchanged.
- Test-only commit: `54eb52a183d9a93c4826fad81326af583ae65b3d`. Local formatter, focused test and scoped analyzer rerun remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Desktop Chat model-label source repair (LOCAL VALIDATION PENDING)

- Developer-reported Flutter compiler output identified duplicated UI class declarations and malformed regular expressions in `desktop/lib/main.dart`. The source was restored from the last known-good parent snapshot and the model-label normalization was reapplied in one existing helper.
- Current source commit: `6fffa661d51dec41aee6bf9d68c09b8995ec633a`. Repository-side structural checks confirm one declaration for each duplicated widget class; local format, test, analyze and visual QA are still pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Selected Chat model chips use concise model names (LOCAL VALIDATION PENDING)

- Composer model chips now present only a friendly model name and its assigned specialty. GGUF labels prefer the configured main-model filename and omit repository namespace, artifact extension, quantization/instruction tags and projector metadata; accessibility labels use the same concise wording.
- Added regression coverage for the supplied long Gemma GGUF display-name pattern and the two-line `Gemma 3 4B` / `Image understanding` presentation. Provider IDs, task-role selection and dispatch are unchanged.
- Source commits: `9ef8e06e39104cd6345408643183b54e53fe3a63`, `fa4b7d18ca71ae870d77fac8f9e225bc82f7b518`, `6363010405825c14b4e9d92f144001c0bedf9079`, `4858d2d780e1143f1da731e8fcb56094898de551`; regression commit: `77b7f12273b3c6a013a6b572f91e9c35492b3356`. Local formatter, focused test, analyzer and macOS visual QA remain pending.

## 2026-11-18 — Chat Composer glass-frame guidance removal (LOCAL VALIDATION PENDING)

- Removed the sentence “Text, image understanding and image creation use their assigned models.” from the glass Composer frame. Selected model chips, role labels and routing behavior are unchanged; the no-selection guidance remains available when no model is assigned.
- Updated the focused Provider-selector Widget regression to assert the sentence is absent. Local Flutter validation, formatter/analyzer and macOS visual QA remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat specialty picker scroll target correction (LOCAL REVALIDATION PENDING)

- Developer-reported rerun exposed that the active Provider-results `ListView` lacked the `chat-model-picker-list` key used by the Widget test to scroll to Vision candidates. Added the stable key to the Provider specialty list; no runtime selection/routing behavior changed.
- Source commit: `8b254b28ad372e622e870238b5349b846c5143c3`. Focused local rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat specialty multi-capability test follow-up (LOCAL REVALIDATION PENDING)

- Latest developer test run exposed a stale assertion expecting a multi-capability Provider to appear twice in one specialty page. The redesigned picker mounts only the active specialty; test now navigates Text → Coding → Text and asserts the Provider in each page.
- Test-only commit: `7c43932a7e50781dce7b1f8f6f7ad2e45860ae85`. No Production behavior changed. Rerun pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Add Model image-selection Widget test follow-up (LOCAL REVALIDATION PENDING)

- Developer-reported Flutter test run found two test-only issues: an ambiguous specialty-label finder and an unbounded `pumpAndSettle()` timeout.
- Corrected the finder to target the sidebar subtree and replaced unbounded settle calls with bounded pumps. No production behavior changed.
- Test commits: `11c4d42c3bc6e14db917d7c36ffb6ff86d52701b`, `ee64cf639b52eca6135b28566cb84f65318f77df`. Local rerun remains pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat image-generation model selection moved into Add Model (LOCAL VALIDATION PENDING)

- Chat → Add Model → Image generation & editing now lists downloaded local image-generation models and selects the exact model revision for the active conversation.
- Removed the image-model dropdown and No image model hint from the Composer. Generate/Edit remains gated on explicit selection; Image understanding remains a separate Vision Provider assignment.
- Added focused Widget regression coverage. Source/test commit SHAs, commands and pending local validation: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Chat Composer operational controls placement (LOCAL VALIDATION PENDING)

- Moved the full operational control row into the black prompt inset beneath the input: attachment, web search, Computer Use, Add Model, image controls, Voice and Send/Cancel.
- Selected-model chips and supporting previews/guidance remain outside the inset. Existing callbacks and routing are preserved.
- Added a compact-width Widget regression. Local Flutter validation, formatting, analyzer and macOS visual QA remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — GGUF Chat exit-code-1 root cause and source correction (LOCAL VALIDATION PENDING)

- Developer's exact bundled llama.cpp build rejected Backend's `--no-conversation` argument. The same Gemma GGUF generated successfully with `--single-turn` and closed stdin (`LLAMA_EXIT=0`).
- Backend text inference now passes `--single-turn`; regression test asserts the supported flag and rejects the obsolete one. Backend local tests and Chat end-to-end verification remain pending.
- Details and exact evidence: `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty sidebar validation follow-up (LOCAL REVALIDATION PENDING)

- Developer's first local run on `72ea61451` found Provider candidate ListTile ink-effect framework assertions and a Widget test finder that matched both the sidebar specialty label and the active results heading.
- Follow-up main commits add a local Material surface to candidate rows, scope the test finder to the sidebar, and simplify the sidebar separator callback: `0ba48d633a41e10ec0790dce5006a3746b56865c`, `959d6373ee88a81d05ed20947e7743da678ab038`, `2519e7c9d4977ea5ba9133d05e8cee7c1582ad51`.
- The first formatter dry-run after formatting reported 0 changed. The first scoped analyzer run reported three infos; two Provider-panel curly-brace findings require fresh verification.
- **Post-fix focused tests, analyzer and macOS visual QA are pending.** Exact evidence and next commands: `docs/history/VALIDATION_LOG.md`.

## 2026-11-18 — Specialty picker redesign (LOCAL VALIDATION PENDING)

## 2026-11-20 — MLX image output-size lookup correction (SOURCE COMMITTED; VALIDATION PENDING)

- Corrected Generate/Edit output-size checks to use the shared MAX_IMAGE_BYTES constant from agent.inference.image_input; ChatAssetManager does not expose this constant as a class attribute.
- Source commit: 53e971f84ac9f060ebfa80e209f6764ddbc302a. Focused Backend tests, compileall, Ruff and a real generation retry remain pending.

## 2026-11-20 — MLX image output-size correction focused validation

- Developer-reported focused Backend validation after source commit 53e971f84ac9f060ebfa80e209f6764ddbc302a: 35/35 tests passed; targeted compileall completed without reported errors; targeted Ruff returned All checks passed!.
- Live Backend launch then exited because MYAGENT_LOCAL_CLIENT_TOKEN was not configured in that terminal. Real generation, generated-asset retrieval/save and Edit remain pending; see docs/history/VALIDATION_LOG.md.

## Generated Chat image presentation — validation status (2026-11-20)

The generated-image Timeline change is committed on `main). Focused Desktop Widget tests pass 19/19; the three-file formatter check passes after formatting; scoped analyzer has zero errors/warnings and three non-blocking style infos. Validation was performed in an isolated worktree. macOS hover reveal and writing image bytes through the native Save As dialog to a chosen path remain pending. See `docs/history/VALIDATION_LOG.md`.

## Chat Composer saved-image picker removal (2026-11-20)

The saved generated-image library button and its Composer picker dialog callback have been removed. Attachment input, image generation, generated-image Save As and Backend saved-asset storage remain unchanged. A focused regression assertion was added; local Flutter validation is pending. See `docs/history/VALIDATION_LOG.md`.

## Chat Composer saved-image picker removal — validation (2026-11-20)

The saved generated-image picker was removed from the Composer and the focused regression test passes (12/12). The targeted formatter check passes after formatting, and `flutter analyze lib/main.dart` reports no issues. Validation ran in an isolated worktree; formatter-produced local changes remain uncommitted there. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — MLX-Gen subprocess failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- Generate/Edit failures now emit the nonzero subprocess exit code and bounded stderr tail to the local Backend log; stable API error codes remain unchanged. Source commit: `c4a5984d531de81a63ee2696e711a79d91e398da`.
- The root cause of the reported second image-generation failure is not yet known. Focused local validation and one reproduced failure with Backend diagnostics are pending.

## Image-generation loading presentation

The Desktop conversation timeline now has a dedicated design target for active local image-generation requests: a square 1:1 placeholder (maximum 420 logical pixels wide) with an inset dark surface, rounded 18 px corners, subtle teal border/glow, rotating orbital rings, radial glow, technical grid, sweeping arc and shimmer. It displays the current generation stage. The completed assistant image must replace the placeholder in the same timeline item and same frame via a 420 ms fade transition. The final image is clipped inside the rounded frame and retains Save-on-hover. Text-only and non-image task loading retain the generic indicator. Implementation is committed; focused automated validation and manual macOS visual acceptance are pending.

### Image-generation loading frame correction

The initial Flutter test/analyzer run exposed a malformed interpolation string and missing active-request state plumbing in `AgentHome`. These are corrected in commits `545b46718ef16fe7596d4fbc5e2ceb6f9f727853` and `12968d4ba848f6082038108d314174c79ce484ad`. Re-run formatter, focused widget test and analyzer; do not mark validation PASS until real output is available.

### Image loading frame — state wiring correction

The latest user validation ran 20 focused timeline tests successfully, but Flutter analyzer found four scope errors because the two `AgentHome` timeline call sites referenced parent-only `_imageProgressLabel` and `activeRequestId`. Both call sites now use the explicit `AgentHome` fields `imageProgressLabel` and `activeImageGenerationRequestId` (commit `d0df4a063f6c070a94ba17cc7debdd76c3e1da8a`). Re-run formatter, focused tests and analyzer against latest main before claiming validation complete.

### Image generation loading frame — validation status

User validation on the fetched main worktree: `flutter test test/widgets/conversation_timeline_test.dart` passed 20/20; Dart formatting check passed with 0 changed files after formatting; Flutter analyzer reported no errors or warnings and three non-blocking info-level interpolation lints. Manual macOS visual acceptance of the animated placeholder and image replacement remains pending.

## 2026-11-20 — Image-generation loading visual refinement

- Desktop image-generation placeholder now uses a single softly blurred light moving randomly beneath a semi-transparent themed glass layer; the prior orbital/scanning/shimmer elements are removed. The 1:1 rounded frame and same-frame image replacement remain. Source/test commits: `cb034eb540405705961b76c3354c7fbc0b2550cc`, `2492930a8377191e325e46b2c5cb2a1c50dd17b9`. Local validation and manual visual acceptance pending.

## 2026-11-20 — Icon-only Chat message actions

Copy and Edit controls beneath Chat text are now compact icon-only buttons. Their Persian labels appear as tooltips on pointer hover; no persistent action text is rendered. Clipboard and inline-edit/regeneration semantics are unchanged. Source commit: `85c71ef8d4288339b889e68c60dcaf0b2c4c9677`; regression test commit: `d882c46b5b7d729708b3d1289822b538f76e0b3c`. Focused validation and macOS hover acceptance are pending; see `docs/history/VALIDATION_LOG.md`.

### Icon-only Chat message actions — focused validation update

The user-reported Timeline Widget suite passed 24/24. Scoped Flutter analysis reported no errors or warnings, with three non-blocking interpolation info lints. The formatter command reported two changed files, so a no-write formatter verification remains pending. Manual macOS hover-tooltip acceptance remains pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — UMRMP Batch 03 validation complete

- Trusted Runtime Catalog & Package Resolution focused local validation is PASS: 44/44 tests, targeted compileall exit 0, and targeted Ruff `All checks passed!` (user-reported).
- The resolver remains read-only; runtime acquisition, consent, installation, activation, health checks and execution remain outside this batch and fail-closed. Exact evidence and commands: `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow (CLOSED; LOCAL VALIDATION RECORDED)

- Added a lazy trusted v2 candidate provider, authenticated review/decision API, candidate-bound consent identity and private atomic decision journal.
- Review and approval are bound to signed manifest sequence/digest, complete candidate fingerprint, runtime ID/version and OS/architecture/backend/ABI target. Every decision re-fetches and verifies the manifest and re-resolves the candidate; drift or removal requires new review.
- Approve, Decline and Defer are explicit actions. Review sessions and decisions expire after 15 minutes; approvals are single-use. Active managed runtime replacement requires a separate confirmation dialog and explicit update approval, and the approval is bound to the exact previous installed version.
- Desktop Native Inference UI displays manifest/package digests, exact target, license, source, revision, provenance, dependencies and candidate fingerprint. No downloader/installer/activation is called.
- API routes: `POST /api/v1/native-inference/runtime-consent/review` and `POST /api/v1/native-inference/runtime-consent/decisions`; both require local Desktop authentication.
- The checked-in macOS runtime acquisition config remains `{}`; the Backend uses `MYAGENT_APP_VERSION` passed only from the signed Desktop bundle's `CFBundleShortVersionString` and replay state is not provisioned by this batch. The candidate provider therefore fails closed until release-owned trust configuration and the existing replay checkpoint are supplied. Native Inference remains OPEN / NOT ACCEPTED.
- ADR-095 and contract updates are recorded. Backend and Flutter local validation remain pending; see `docs/history/VALIDATION_LOG.md`.

### UMRMP Batch 06 — trusted candidate lookup bridge (focused validation pass)

`RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` now resolves only an exact current candidate from the trust-verified catalog shared with consent review. It requires release-owned acquisition configuration and the already-provisioned replay checkpoint; no provisioning or activation is performed. User-reported local validation: 41 passed, 11 subtests passed, targeted compileall completed without errors, and Ruff passed after commit `94b71f6d467f47605714cba8261576949adb6946`. This remains a focused implementation validation, not packaged production acceptance.


## 2026-11-21 — Windows runtime probe supervision: macOS validation result

- Focused macOS validation against source commit `0525dd1f7d82c4ef2fcb37af193172e691f1a0fa` passed: Ruff `All checks passed!`, pytest `10 passed, 4 skipped in 1.14s`, and targeted compileall completed without errors.
- This validates the POSIX runner and cross-platform dispatch tests on macOS. Four Windows-native integration tests were skipped and remain pending execution on a Windows host; do not infer Windows Job Object acceptance from this result.
- OS sandboxing and CPU/memory quotas are not implemented or claimed. Batch 06 and packaged production acceptance remain open. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

### Batch 06 — latest focused validation evidence (2026-11-22)

The nested Runtime Probe package-directory symlink hardening is developer-reported focused PASS on macOS: 14 tests passed, 2 subtests passed, targeted compileall completed without reported errors, and targeted Ruff passed. The evidence is recorded in `docs/history/VALIDATION_LOG.md`; it does not establish Windows-native acceptance, production release trust/probe provisioning, packaged Runtime acceptance or real inference. Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 RuntimeProbePolicy environment validation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

RuntimeProbePolicy independently enforces the signed environment allowlist (HOME, LANG, LC_ALL, PATH, TMPDIR), runner-aligned per-value and aggregate byte ceilings, strict UTF-8 encodability and NUL rejection. Regression coverage includes unsupported keys, NUL/invalid UTF-8, oversized values and aggregate overflow.

Source commits: 62fa5aa1f6364773677489ad81a226ab191f435c and b4b9f10c25fbb56ee6cc677924f22ec9cd879aee. Regression commits: aebd1bc90b378ed8eb6c4d351db93bc5f78ea6fb and e1f3153faa1253f9efea80f0143d53f4dcd262ed. Local validation is pending. Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 RuntimeProbePolicy argument-vector validation (FOCUSED macOS PASS)

RuntimeProbePolicy now validates directly constructed health/capability argument vectors against runner limits: argument count, empty/NUL values, strict UTF-8 encodability, per-argument bytes and aggregate bytes. Runner-side final validation remains in place. Developer-reported local validation: 18 passed, 11 subtests passed; targeted compileall completed without reported errors; targeted Ruff reported `All checks passed!`. Source: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; tests: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`; import-order correction: `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`. This does not establish Windows-native or packaged production acceptance. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 RuntimeProbePolicy timeout boundary validation (FOCUSED macOS PASS)

`RuntimeProbePolicy` now rejects NaN and positive/negative infinity and converts timeout normalization failures—including integers too large for float conversion—into the stable `RuntimeProbePolicyError`. Regression coverage exercises all four cases. Developer-reported focused macOS validation: 19 tests passed, 15 subtests passed in 2.78s; targeted compileall completed without reported errors; targeted Ruff reported `All checks passed!`. Source: `7a19fc8f66908e2a549cd101d7db1a61f11e0fca`; test: `dd4bb2ca8396379441247daabe9da8a7d2381930`. This is focused callback-module evidence only. Batch 06 remains OPEN pending Windows-native, release-owned signed probe/trust provisioning, packaged Runtime lifecycle and real inference acceptance. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-22 — Batch 06 Windows-native tests registered (DEFERRED)

Windows validation is not blocked on this assistant's environment: the existing native test suite is recorded for the developer to execute later on Windows. `backend/tests/test_runtime_probe_windows.py` contains five `os.name == "nt"` integration tests covering suspended process assignment to Job Object, configured per-process CPU/memory limits, timeout termination, output-limit termination and descendant cleanup. `backend/tests/test_runtime_probe_runner.py` provides complementary dispatch and limit-structure checks. Exact Windows pytest/compileall/Ruff commands and evidence requirements are recorded in `docs/history/VALIDATION_LOG.md`. The current macOS skip results are not Windows PASS evidence. Windows package/state durability and packaged lifecycle acceptance also remain pending. Batch 06 stays OPEN.

## 2026-11-22 — Batch 06 release-input preflight harness

Source and regression tests for a read-only macOS packaged release-input preflight are committed on `main`. It checks the app-bundled trust config, existing replay checkpoint, signed manifest, exact host target, review metadata and signed probe policy closure. It does not provision trust/replay state, install or execute a Runtime, or claim inference readiness. macOS hard memory isolation remains unsupported and ADR-066 inference separation is preserved. Local pytest/compileall/Ruff are pending; no validation PASS is claimed. Batch 06 remains OPEN. See `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md` and `docs/history/VALIDATION_LOG.md`.


**Latest Batch 06 implementation commit:** `32b0fba84a4ce9b0d76e0b0cca5ada9228f7ae7f`. The release-input preflight and regression tests are source-committed; local validation is still pending. No production trust, replay checkpoint, signed manifest, Runtime artifact or inference acceptance is claimed. Batch 06 remains OPEN.


Preflight evidence is deliberately narrow: `release_policy_inputs_verified` does not mean packaged release acceptance. App-bundle code signature, Runtime artifact bytes, real probe execution, install/activation/rollback, macOS memory isolation and actual inference remain independent gates. Local validation is pending.


Latest preflight source/test commits: `fdf9f1e90f20e814d4fb69f12fcb8ada5ecd56a6` and `c8a82f72ddf5828ef6c696fcd71d49aa2f39e367`. Source review is complete; developer-local pytest, compileall and Ruff remain pending. The five release/acceptance areas are not all closed; Batch 06 remains OPEN.


## 2026-11-22 — Batch 06 preflight validation-driven correction

The developer's first local run reported 1 passed / 3 failed, with the app-state path check masking config/policy diagnostics and rejecting macOS temporary-directory aliases. Ruff reported EXE001, B008 and SIM117. Corrected the validation order, canonicalized existing app bundle/state paths after rejecting symlink leaves, removed the unused shebang and corrected test style. Source/test commits: `7dbea02e075ba9d889180f41597023f41c738227`, `0404de306f01b067dcfd2988ec84831a487b9afd`, `629e99c39eaa86e3c79b38f93d91412693dcd7ed`, `6beb2554c41d9f73b5bfdf53d9a57e6b6489de89`. Corrected local validation is pending; the earlier FAIL is retained as evidence, no PASS is claimed, and Batch 06 remains OPEN.

 Follow-up test fixture assertion now expects the canonicalized state-root path (commit `59942b4068661a7cb7804b2ab69a6379ac06566a`). Corrected local validation remains pending.


## 2026-11-22 — Batch 06 missing-state fixture correction

Second local macOS run: 3 passed / 1 failed; Ruff, compileall and diff-check had no reported errors. The sole failure came from a stale invalid-config fixture in the missing-app-state test, which now mocks valid config parsing so it reaches the intended state-path assertion. Test commit `f78931e750ddf7f723b63acf6fac3ab6f9d22367`. Corrected local rerun is pending; Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 preflight corrected validation (MACOS PASS)

Developer-reported local commands from `backend/`: focused pytest **4 passed in 0.05s**; targeted compileall completed without reported errors; targeted Ruff **All checks passed!**; `git diff --check` completed without reported errors. This closes the focused preflight test/lint/compile validation only. It does not prove production trust/replay provisioning, signed probe policy acceptance against actual Runtime binaries, packaged lifecycle/crash-restart/rollback, Windows-native acceptance, Darwin hard memory isolation, or real inference. Batch 06 remains OPEN. Full evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 packaged acceptance harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Preflight now verifies macOS app-bundle code-signature integrity using the platform `codesign` verifier. Added `backend/scripts/runtime_batch06_acceptance.py` with explicit activation/health/capability/rollback verification against a real already-installed signed Runtime candidate and a separate recovery operation for a fresh process after packaged relaunch. The activation exercise requires a prior LKG rollback target and checks exact restoration. The harness does not provision trust/replay inputs, install/download artifacts, simulate power loss, or change ADR-066 inference routing. Tests and documentation are committed; local pytest/compileall/Ruff/diff-check are pending. Windows-native acceptance, Darwin hard memory isolation, production trust/probe inputs and real inference remain open. Batch 06 remains OPEN. Details: `docs/protocols/RUNTIME_RELEASE_SIGNING.md`, `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`, `docs/history/VALIDATION_LOG.md`.
Packaged acceptance dispatch is now part of `backend/packaged_entrypoint.py`; the macOS PyInstaller script explicitly includes the preflight and acceptance modules. The documented commands invoke the signed app's `Contents/Resources/backend/myagent-backend --batch06-acceptance ...` binary, not source-checkout Python. Entry-point tests were added. Expanded local pytest/compileall/Ruff/diff-check and actual signed app execution are pending. This improves the real package exercise but does not close trust/replay provisioning, Windows-native acceptance, Darwin hard memory isolation or ADR-066 real inference. Batch 06 remains OPEN.
Windows Runtime Probe Job Objects now enforce both a 512 MiB per-process and 512 MiB aggregate job committed-memory ceiling (ADR-105). Structural regression tests are updated; developer-local validation and Windows-native execution remain pending. This is not a complete OS sandbox and does not resolve Darwin hard memory isolation under ADR-104. ADR-066 inference readiness remains separate. Batch 06 remains OPEN.
Added a packaged-backend `provision-replay` operation for the explicit initial sequence-zero checkpoint. It verifies app-bundle signature integrity, reads only the bundled release trust config, requires `--confirm-provision-replay`, and refuses to overwrite existing replay state. It does not fetch a manifest or change trust roots. Tests/local validation and use with a real release-approved trust config remain pending; the checked-in `{}` config is intentionally rejected. Batch 06 remains OPEN. See `docs/protocols/RUNTIME_RELEASE_SIGNING.md`.
Added a packaged `inference-smoke` operation for ADR-066: verify the bundled llama.cpp inventory, candidate metadata, exact artifact digest/size, signatures and arm64 architecture, then execute a real GGUF text-generation request against a supplied local model. The result records response length and SHA-256 only. It does not use UMRMP trust/replay or change routing. Local validation and actual signed app/model execution remain pending; this proves only llama.cpp text inference, not all four engines or Vision. Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 07/08 Integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implemented on main:
- Runtime consent approval now starts a SQLite-backed install operation and returns HTTP 202 with an operation ID. Latest/by-ID status and cancellation APIs are available; installer progress reaches the operation journal. Restarted in-flight operations are marked interrupted, not automatically resumed.
- Flutter polls/restores operation status, displays progress, and offers cancellation. Inactive package installation remains distinct from health check/activation.
- Managed GGUF compatibility is now resolved through a server-owned model inventory path and explicit user-selected task. Runtime profiles are read only from the signed Manifest v2 package model_compatibility declaration; the profile is included in the candidate fingerprint.
- Model-scoped candidate review filters to exact signed compatible candidate identity. Desktop disables install review/approval unless a matching installable candidate exists.
- The unsigned manifest draft CLI accepts explicit model format/architecture/task declarations and signed health/capability probe arguments. A model profile without a complete probe policy is not installable. These claims require release-owner evidence and signing.

**Not accepted yet:** no local Backend/Flutter validation was executed in this environment. The checked-in macOS runtime acquisition config remains {} and no real signed manifest/profile/artifact/replay checkpoint was supplied; actual Runtime download/install therefore remains fail-closed. The inspector remains GGUF-only; Safetensors/ONNX, Ollama/MLX lifecycle adapters, video runtime and inference dispatch remain open. Batch 07/08 is SOURCE IMPLEMENTED / VALIDATION PENDING, not accepted.

Contracts and runbook: docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md, docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md, docs/protocols/MODEL_RUNTIME_COMPATIBILITY_CONTRACT.md, docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md, docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md, docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md.


## 2026-11-23 — Latest focused Backend lint evidence

Developer-reported local validation: the exact 14-file UMRMP Batch 07/08 Ruff command, rerun from `backend/` after the source formatting correction, returned **`All checks passed!`**. This is lint-only evidence. Python focused tests/compileall and Desktop formatting/tests/analyzer remain pending; packaged signed-artifact lifecycle and real inference gates are separate. Batch 06 remains OPEN; Batch 07/08 is not yet operationally accepted. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-23 — UMRMP focused Backend + Desktop validation (DEVELOPER-REPORTED PASS)

Developer-reported macOS local validation completed for the focused Batch 07/08 scope: 14-file Backend Ruff **PASS**; seven Python unittest modules **151/151 PASS**; focused Desktop Flutter test **92/92 PASS**; Dart format check **3 files, 0 changed**; targeted Flutter analyze completed with **64 info-level diagnostics** and no reported warning/error diagnostics. A SQLite unclosed-connection `ResourceWarning` occurred during one passing Backend test and remains a cleanup item.

This is focused test/lint/format/analyzer evidence, not full UMRMP operational acceptance. Batch 06 remains OPEN; Batch 07/08 remain OPEN pending release-owned signed trust/replay/artifact inputs and real packaged install/activation/rollback/recovery/inference acceptance. See `docs/00_PROJECT_CONTEXT.md`, `docs/history/VALIDATION_LOG.md`, and `docs/history/CHANGELOG.md`.

## 2026-11-23 — UMRMP open-world model discovery architecture (SOURCE IMPLEMENTATION PARTIAL; VALIDATION PENDING)

The UMRMP product invariant is now explicitly open-world: users may download models across specialties, and the application must discover each model's execution requirements rather than enforce a fixed model/task/engine allowlist. ADR-107 and the UMRMP protocol amendment define trusted format inspectors, open bounded identifiers, exact matching against freshly verified signed Runtime declarations, model-scoped Runtime recommendation, and fail-closed unknown states.

Source changes on main remove the fixed model-task allowlists from Backend API/Desktop service and signed Runtime Manifest compatibility parsing; add open model format/task identifiers; recognize normalized format extensions; and provide an application-owned ModelFormatInspector injection/registration boundary. Regression tests were added for an injected custom format inspector and custom task/manifest declarations.

This is not end-to-end arbitrary-model support yet. The managed inventory/API still has GGUF-oriented assumptions; no non-GGUF format adapter is registered by default; automatic download-completion discovery, model-specific Runtime Management handoff, generic package inventory and per-runtime inference dispatch remain open. Local validation has not been run by the assistant and is pending developer execution. Batch 08 remains OPEN. See ADR-107, the UMRMP contract amendment and UMRMP Runtime Integration Audit.

## 2026-11-23 — UMRMP generic download-to-inference implementation (SOURCE COMMITTED; VALIDATION PENDING)

The previous open-world architecture has been connected through the registered adapter set:

- Hugging Face Discovery now searches without a fixed task filter. Display labels come only from source-declared pipeline metadata; names/tags are not used to guess tasks.
- Non-GGUF repositories are exposed as complete revision-pinned generic model packages. Every file must have a source digest and size; server-side review obtains task/architecture metadata from the pinned revision.
- Durable download records and atomic completion markers persist model metadata. Managed inventory exposes one generic model identity per package revision.
- GGUF and Safetensors have bounded metadata inspectors. Safetensors validates its header and reads architecture from package config; no downloaded model code is executed.
- Runtime capability declarations are filtered against capabilities contributed by trusted registered runtime inference adapters, not a fixed engine allowlist.
- Runtime candidate review filters out engines without a registered inference adapter. Model readiness requires exact active signed Runtime identity, host target/fingerprint and a matching adapter.
- Desktop automatically hands completed packages to Runtime Management, rechecks after activation/rollback, and provides a managed inference action after readiness.
- Generic managed inference dispatch is adapter-based; only GGUF text generation through `llama.cpp-cli` has a concrete adapter today.

**Important limits:** Safetensors inspection is implemented but no Safetensors inference adapter/runtime is registered. ONNX, PyTorch pickle/bin, Diffusers, video and other formats/tasks still need concrete inspectors, signed Runtime package definitions and trusted execution adapters. Arbitrary bytes are not self-describing. Real signed release inputs, ADR-104/105 isolation and local validation remain outstanding. This latest batch has not been locally validated; earlier developer-reported PASS evidence does not cover these commits. Batch 08 remains OPEN.

## 2026-11-23 — UMRMP artifact/task boundary hardening (SOURCE COMMITTED; VALIDATION PENDING; main 981e097922b98c9fea3ac85910c7a434204ced1f)

Generic model packages no longer select the largest file as the model artifact. The managed inventory selects supported GGUF/Safetensors weights deterministically; unsupported or ambiguous packages remain visible but non-runnable. Pinned pipeline task metadata is authoritative, and Desktop preserves exact task identifiers including hyphens. Conflicting client task overrides fail closed. The only concrete managed inference adapter remains llama.cpp-cli for GGUF text_generation; Safetensors discovery is not inference support. Local validation is pending and Batch 08 remains OPEN. Canonical details: [UMRMP audit](docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md), [contract](docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md), [validation](docs/history/VALIDATION_LOG.md).


## 2026-11-23 — ADR-107 focused validation checkpoint

Developer-reported local validation at source baseline `425ade9e4e5aedf37f23aaf51e3cdc5172294862`: Backend focused suite **227/227 PASS**, compileall over 23 files PASS, Ruff over 15 files PASS; Desktop model presentation **15/15 PASS**, native inference service **95/95 PASS**, formatter check **4 files / 0 changed** after formatting, and Flutter analysis **69 infos / 0 warnings / 0 errors**.

**Acceptance boundary:** ADR-107 focused source regression validation is PASS. UMRMP Batch 08 remains OPEN for production signed trust/replay inputs, real Runtime package installation/activation/rollback/recovery, platform-native isolation, additional inference adapters and packaged end-to-end model inference. Formatter-only local diffs were not committed; unrelated local Backend data remains outside repository changes. See `docs/history/VALIDATION_LOG.md`, `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md` and `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.


## 2026-11-23 — UMRMP Batches 09–13 implementation contract (PLAN RECORDED; UI APPROVAL GATE BLOCKING)

A durable execution plan is recorded at [UMRMP Batches 09–13 Implementation Plan](docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md). The mandatory order is: refresh source audit on current `main` → build the Desktop UI preview first → present the model-scoped engine discovery/compatibility/download/install/activation/health/rollback flow and truthful unsupported/failure states → obtain the developer's explicit UI approval → only then begin Batch 09 through Batch 13 in order. Batch 09 generic model/package inventory; Batch 10 compatible-vs-installable runtime recommendation; Batch 11 real engine adapter/lifecycle integration; Batch 12 uniform Downloaded Models-to-System & Inference Engines workflow; Batch 13 real end-to-end acceptance. All five batches remain NOT STARTED/BLOCKED pending the UI gate. Planning commit: `5af85de7dd2054295dc8122a7a13c303171465a6`. Last known `main` at plan registration: `5af85de7dd2054295dc8122a7a13c303171465a6`. No implementation code or UI has been changed by this plan-recording step; no test result is claimed.


### UI Preview clarification — Discovery Runtime (2026-11-23)

Developer-specified UI behavior is recorded in Section 10 of `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md`: each Downloaded Models card displays its inference engine; if the app has not discovered that engine, show **Install inference engine** on that card. It opens **System & Inference Engines** with the selected model context, where a **Discovery Runtime** section presents the model-associated runtime in a Bundled Inference Engines-style card with a bottom **Install** action. Discovery Runtime also supports user-entered runtime search. Only genuinely installed and inventory-confirmed engines may appear in Bundled Inference Engines. Search/discovery, compatibility, trust, installability, installation, activation, health and readiness must remain distinct. No fake install progress or success: before real operation contracts exist, the UI must label the flow as preview-only. This remains part of the mandatory UI gate before Batch 09.


## 2026-11-23 — Discovery Runtime UI Preview source implemented (LOCAL VALIDATION / DEVELOPER APPROVAL PENDING)

The first UI Preview source slice is committed on `main`. Downloaded Models cards display known engine identity/status and expose **Install inference engine** when no engine is discovered; this navigates to System & Inference Engines with selected model context. The System page now has **Discovery Runtime** cards from real model-scoped compatibility responses, a search field that filters those candidates, and an Install CTA that enters the existing exact signed-candidate review and explicit-consent flow. Global catalog-wide runtime search remains unconnected and is disclosed in the UI. Installed managed runtimes appear in the Bundled Inference Engines area only after real operation/installed-inventory confirmation; Installed and Active are separate. The bundled build manifest is unchanged and its engines remain unverified/not packaged.

Source commits: `23e7a05ad457ee765985939841a71118a266c6fb`, `f28e3a16b54213a99e959aae35850fba60f2f68b`, `bf8efb14d799dd19bdd623062546b7e0a916fc3e`, `fb7956e74f251cac70da5acd72f3403d46a96481`, `a678c36f09d5d7fd8ce67da37879433084115acd`, `031ad2b7b01bfea463ed51b856065fa2520632fd`. New widget tests are committed but have not been run by the assistant. Local Dart formatting, focused Flutter tests/analyzer and manual UI verification remain pending. Developer review/explicit UI approval remains pending; Batches 09–13 backend/operational implementation remain blocked. Detailed behavior and commands: `docs/desktop/LOCAL_AI_SETUP_SCREEN.md` and Section 11 of `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md`.


### Discovery Runtime preview follow-up — exact Active identity (2026-11-23)

The installed managed-runtime card now labels a runtime ACTIVE only when both runtime ID and version exactly match the active-runtime pointer. Missing identity data cannot produce a false ACTIVE badge. Source commit: `7d9aab37678edb07da017c4422a30a91d1c5faa0`; Changelog update: `21725ec0c81585753744938823d06fe4c754ddcb`. Current main at this note: `21725ec0c81585753744938823d06fe4c754ddcb`. Local validation and developer UI approval are still pending; Batch 09–13 remain blocked.


### UI Preview final source point — 2026-11-23

Latest Discovery Runtime preview source correction: `e2b2b34e471a698bd74f889a3a6868f808dd7e8b` (task-label rendering); plan ledger update: `ed02b05343ddc26e57d65acc086a5638c7530792`; Changelog: `524c4164099c0c0fb21f8ce52f7789121978f6cb`. Current `main` at this context update: `524c4164099c0c0fb21f8ce52f7789121978f6cb`. Source review confirms the Discovery Runtime section, model-card handoff, signed candidate review gating, installed-runtime inventory cards and exact ACTIVE identity guard are present. No local formatting/test/analyzer execution is claimed. Developer local validation and UI approval remain pending; Batch 09–13 are blocked.


### Independent Model/Runtime Storage follow-up — recovery alias correction (2026-11-23)

Focused developer-local validation reported 52 tests: 49 passed, 2 errors and 1 failure. The errors were caused by strict equality between a resolved parent and a macOS non-canonical path alias during startup recovery. The failure was caused by a test fault-injection path comparison that did not account for installer canonicalization. The correction canonicalizes the existing state root/runtime parent in recovery and compares canonical paths in the fsync test. Local revalidation remains pending; no PASS is claimed.


### Independent Model/Runtime Storage — focused Backend tests PASS (2026-11-23)

Developer-reported focused Backend validation passed **52/52 tests** after the recovery alias correction. Ruff identified one I001 import-format issue in runtime_bootstrap.py; that import has been reformatted. Ruff recheck is pending, and Desktop validation remains outstanding. This is not full managed Runtime installation or end-to-end inference acceptance.


### Independent Model/Runtime Storage — Desktop partial validation (2026-11-23)

Developer-reported Backend Ruff passed and Desktop service tests passed 96/96. Flutter analyze printed 56 info-level suggestions with no warning/error severity shown; exit status was not explicitly captured. The Dart format check identified all three target files as needing formatting, and `--output=none` meant no changes were written. Desktop formatting is still pending; full managed Runtime E2E is not established.


### Validation scope decision (2026-11-23)

Dart formatting is not required for this batch per developer direction; no format-only edits are planned. Flutter analyzer info-level suggestions are accepted as non-blocking. Backend focused tests (52/52), Backend Ruff, and Desktop service tests (96/96) are developer-reported PASS. This does not establish full managed Runtime install/activation/model-inference E2E acceptance.


## 2026-11-24 — Repair duplicated Native Inference screen class body (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop analyzer report exposed a malformed splice in `native_inference_screen.dart`: a byte-for-byte duplicate of 3,914 source lines had been inserted between the Runtime Discovery search method and its continuation. The duplicate also contained a second `NativeInferenceScreenState` method body and a misplaced duplicate painter declaration, prematurely closing the State class. The repair removes only that exact duplicate block, restores the split task-slug regular expression using the Backend's `[a-z][a-z0-9._-]{0,127}` contract, and leaves one canonical copy of each method and painter. No model/runtime behavior is intentionally changed.

Developer-reported Flutter analysis failed before this correction with cascading scope errors and duplicate declarations. Re-run focused Flutter tests and targeted `flutter analyze`; no local validation PASS is claimed for this correction.


## 2026-11-24 — Runtime Discovery method continuation correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The prior splice repair removed the duplicate class body but left the Runtime Discovery method's split expression incomplete. This follow-up restores the complete task-slug validation, conditional assignment, source-status update and `setState` closure. The remaining class body is retained once. Local Flutter analyzer and focused test results are still pending.


## 2026-11-24 — Remove residual duplicate task assignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Final source inspection found one residual duplicated assignment in the reconstructed Runtime Discovery method. The duplicate line is removed; the method now has a single task assignment followed by the anchored task-slug check, source-status update, and complete async error/finally handling. Local Flutter validation remains pending.


## 2026-11-24 — Fix Runtime Discovery const-expression compile errors (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Desktop validation after the Native Inference screen splice repair found three compile-time const-expression issues in `discovery_runtime_section.dart`: interpolated managed-model metadata was placed inside a const widget subtree; `OutlinedButton.icon` was incorrectly invoked as const; and a conditional `widget.task` expression was placed inside a const Text. Removed only those invalid const qualifiers while retaining const on static child values. Existing focused widget coverage exercises upstream results with managed model metadata and unknown task. Developer-reported service suite reached 100 passing tests, but both focused test files failed to load because the shared screen dependency did not compile. Targeted analyzer reported 2 errors and 63 info-level lints. Re-run analyzer and both focused Flutter test files after pulling; no Desktop PASS is claimed.


### Universal Runtime Discovery Desktop widget-test follow-up (2026-11-24)

Developer-reported validation on `f06ec469616bc3177c90f1e7ef410cb1b4b3aaec`: targeted Flutter analysis completed with **62 info-level diagnostics and no warning/error diagnostics**. The focused Flutter run reported **106 passed / 2 failed**. Both failures are isolated to `discovery_runtime_section_test.dart`: the install action was tapped while below the 600 px test viewport, and the upstream Ollama card intentionally renders the same label for both project name and vendor. The test now scrolls the install action into view before tapping and explicitly expects the two name/vendor labels. Re-run the focused Flutter tests and analyzer after pulling this test-only correction. Dart formatting is not a gate. No Desktop validation PASS is claimed yet.


### Universal Runtime Discovery — Backend focused validation PASS (2026-11-24)

Developer-reported validation on `main` baseline `cadd470321a985d9b3b58927f9baeb772752db64`: targeted Ruff passed (`All checks passed!`), the two Runtime Discovery unittest modules passed **10/10**, and targeted compileall completed without diagnostics. This closes only the focused Backend discovery validation gate. It does not establish GitHub Release asset acquisition, generic installer adapters, signed package installation, activation, model readiness or end-to-end inference.


### Universal Runtime Discovery — GitHub Release metadata endpoint (SOURCE COMMITTED; LOCAL VALIDATION PENDING, 2026-11-24)

Added `GET /api/v1/native-inference/runtime-discovery/releases/latest?repository=...` for exact official upstream repositories. The endpoint exposes latest stable release identity and bounded asset metadata, filters URLs to the exact repository's HTTPS GitHub release-download path, and labels publisher-provided SHA-256 as unverified. It does not infer platform/architecture, download artifacts, or authorize installation. Focused tests were added; local validation is pending.


## 2026-11-24 — Fix GitHub Release asset URL userinfo filtering (VALIDATION PENDING)

The developer-reported 14/15 test run exposed that the valid GitHub asset was rejected. HTTPX represents absent URL username/password as empty strings, not `None`; checking `is not None` therefore rejected every ordinary asset URL. The URL validator now rejects non-empty `url.userinfo` instead, while preserving HTTPS/host/repository-path/port/query/fragment checks. The regression fixture now also includes a credential-bearing github.com URL and asserts that only the valid repository asset remains. Ruff, focused unit tests and compileall must be rerun locally.


## 2026-11-24 — GitHub Release metadata discovery focused Backend validation PASS

Developer-reported local validation on `d7a2cb0ead5d8af9aeb69b79a3e7f96e7ba2980a`: targeted Ruff passed, Runtime Discovery service/API tests passed **15/15**, and targeted compileall completed without diagnostics. This closes focused Backend validation for the read-only latest Release metadata endpoint only. No artifact acquisition/verification, installability, managed Runtime lifecycle, model readiness or end-to-end inference is claimed.


## 2026-11-24 — Universal Runtime Extension Platform foundation (BATCH 1 SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The product direction is no longer a fixed list of Runtime engines. ADR-111 defines a Universal Runtime Extension & Management Platform: signed versioned Runtime Descriptors, dynamic source connectors, host/dependency resolution, declarative installation plans, signed sandboxed Extensions for unsupported behaviors, standard inference protocols and the existing UMRMP Manifest v2 lifecycle as the sole managed installation/activation boundary.

Repository gap analysis and the four-batch plan:
- docs/architecture/ADR-111-universal-runtime-extension-platform.md
- docs/protocols/RUNTIME_EXTENSION_CONTRACT.md
- docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md
- docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md

Batch 1 adds the strict bounded Descriptor v1 parser and regression tests; developer-reported focused validation passed (13/13 tests, Ruff and compileall). Batch 2 source adds a Runtime-ID-independent trusted-core connector registry, bounded discovery, source-kind/origin binding, unverified discovery state, host requirement/target evaluation and deterministic dependency-first planning. Batch 2 local validation is pending. Neither batch verifies publisher signatures, downloads artifacts, executes installers, installs packages or establishes readiness. Main source commit: d3c3a50453f6018303199516ceed312967269c05.


## 2026-11-24 — Universal Runtime Extension Platform Batch 1 validation and Batch 2 source

Developer-reported local validation for Descriptor v1 Batch 1 passed: 13/13 focused unittests, targeted Ruff passed, and targeted compileall completed without diagnostics. This closes only the parser/contract validation gate.

Batch 2 source adds a Runtime-ID-independent registry for explicitly injected trusted-core source connectors, bounded query/result limits, source-kind and HTTPS-origin binding, explicit unverified/not-assessed discovery state, host capability requirement evaluation, exact target matching, and deterministic dependency-first planning. Required missing dependencies and cycles fail closed; optional missing dependencies are warnings. The implementation does not yet provide network connector implementations, signature verification, signed Extension loading, artifact download, Manifest v2 candidate mapping, install execution, activation, inference dispatch or Desktop integration.

Batch 2 local validation is pending developer execution. See docs/protocols/RUNTIME_EXTENSION_RESOLUTION_CONTRACT.md and docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md.

 
## 2026-11-24 — Batch 2 local validation confirmed

Developer-reported commands from `backend/`: targeted Ruff across Descriptor v1 and resolution modules/tests PASS (`All checks passed!`); combined unittest suite PASS (24/24); targeted compileall completed without diagnostics. Batch 2 is validated for its focused unit/lint/compile scope. This is not production connector, signature, sandbox, artifact, Manifest v2, install, activation, readiness or inference E2E evidence. Next planned phase: Batch 3 signed sandboxed Extension Host and standard inference protocol host.

 
## 2026-11-24 — Batch 3 implementation source update (LOCAL VALIDATION PENDING)

Implemented source foundations:
- Signed Extension Manifest v1 with strict bounded JSON parsing, duplicate-key rejection, ABI and capability validation.
- Detached Ed25519 signature verification against the existing release-owned Runtime Manifest Trust Store, using a separate `runtime-extension-*` trust domain, explicit signing-key-to-publisher binding and extension-ID revocation policy.
- Bounded raw WebAssembly package admission with exact module size/SHA-256 checks and an explicit capability-grant subset. Admission never imports or executes module code.
- A fail-closed sandbox dispatch boundary. Execution is denied unless an application-owned sandbox declares the complete isolation profile (no filesystem/network/process/environment plus bounded memory/fuel). The repository does not yet ship a concrete WASM sandbox engine; test doubles validate gating only and are not isolation evidence.
- A bounded OpenAI-compatible Chat Completions adapter with exact origin allowlisting, loopback-only cleartext HTTP, redirects and ambient proxy environment disabled, fixed request path, and prompt/token/timeout/response bounds.

Files added:
- `backend/agent/inference/runtime_extension_host.py`
- `backend/agent/inference/runtime_openai_protocol.py`
- `backend/tests/test_runtime_extension_host.py`
- `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`

**Still open before Batch 3 acceptance:** integrate a concrete maintained WASM runtime with enforceable fuel/memory/time limits and no WASI filesystem/network/process capabilities; persist consent-backed capability grants and extension revocations; connect extension identity and protocol dispatch to the runtime registry/adapter lifecycle; add real sandbox integration tests. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate. No local validation PASS is claimed.


## 2026-11-24 — Runtime Extension Host Batch 3 focused validation PASS

Developer-reported local validation on corrective source commit `5fb1bc04f8cbc4d77da3c8216c1f3c79838dde13`:
- Targeted Ruff for `runtime_extension_host.py`, `runtime_openai_protocol.py` and `test_runtime_extension_host.py`: PASS (`All checks passed!`).
- `python -m unittest tests.test_runtime_extension_host`: **18/18 PASS**.
- Targeted compileall for both implementation modules: completed without diagnostics.

This closes the focused lint/unit/compile gate only. Batch 3 remains OPEN pending a concrete maintained WASM sandbox with real isolation tests, durable consent-backed grants/revocations, and runtime-registry/protocol dispatch integration. Batch 4 descriptor-to-Manifest-v2 mapping and managed lifecycle remain separate. See `docs/history/VALIDATION_LOG.md`, `docs/history/CHANGELOG_RUNTIME_EXTENSIONS.md` and `docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md`.


## 2026-11-24 — Concrete Wasmtime sandbox source implementation (LOCAL VALIDATION PENDING)

Implemented the next Batch 3 source slice:
- Added `backend/agent/inference/runtime_wasmtime_sandbox.py` backed by pinned Bytecode Alliance `wasmtime==51.0.0`.
- All module imports are rejected; no WASI context or host functions are linked.
- Each invocation receives a fresh Engine, Store and Instance. Store limits bound linear memory, tables, memories and instances; Wasmtime fuel and epoch interruption bound guest execution.
- Defined Extension ABI v1: exported `memory`, `alloc(i32)->i32`, and `invoke(i32,i32)->i64`. Host validates signatures and input/output memory ranges.
- Added real-WASM tests for signed Extension Host dispatch, success, WASI import rejection, ABI validation, output bounds and fuel exhaustion.

Changed files: `backend/agent/inference/runtime_wasmtime_sandbox.py`, `backend/tests/test_runtime_wasmtime_sandbox.py`, `backend/requirements.txt`, and the Runtime Extension contract/ADR/roadmap/changelogs/context.

**Local validation pending:** run targeted Ruff, both sandbox/host unittest modules, and compileall from `backend/`. Do not record PASS until the developer supplies local output. This does not establish OS-process isolation, durable consent/revocation, runtime-registry dispatch, or Batch 4 Manifest v2 integration.


## 2026-11-24 — Wasmtime Runtime Extension sandbox focused validation PASS

Developer-reported local validation after `git pull --ff-only origin main` to `d865afbdb89a5129163bea2abf2727b801619acb`: Wasmtime 51.0.0 installation succeeded; targeted Ruff returned `All checks passed!`; combined Extension Host and Wasmtime sandbox unit tests passed **29/29**; targeted compileall completed without diagnostics. The epoch watchdog test deterministically verifies timeout mapping. This is focused Backend validation only; it does not establish separate OS-process isolation, durable consent/revocation, runtime-registry dispatch, Manifest v2 integration, managed lifecycle or end-to-end inference.


## 2026-11-24 — Durable Runtime Extension authorization/dispatch focused validation

Developer-reported local validation after fast-forwarding to `c707ebf60131ee93dae7fb84655d972ca19b6639`: targeted Ruff passed; combined Runtime Extension runtime, inference adapter, Extension Host and Wasmtime sandbox suites passed **45/45**; targeted compileall completed without diagnostics. This closes the focused Backend lint/unit/compile gate for durable consent-backed grants/revocations and Runtime Registry/protocol dispatch composition. Full Batch 3 remains open for release-owned Extension trust provisioning, user-facing consent workflow, signed descriptor-to-Manifest-v2 mapping, managed install/activation integration and end-to-end inference. Wasmtime is not separate OS-process isolation.


## 2026-11-24 — Runtime Extension release trust and consent source update (LOCAL VALIDATION PENDING)

The source now contains a dedicated Release-owned Extension trust configuration path, strict trust-domain/publisher-key validation, bounded signed ZIP package review, authenticated approve/decline, effective-grant listing and exact-package capability-revocation endpoints, durable package-scoped consent and a Desktop review/grant/revocation panel. macOS Release reads only the signed bundle resource; Debug requires a separately selected external config in the isolated Debug trust domain. Only `inference.custom_protocol` is grantable; unsupported host capabilities are not exposed as approvals. Consent does not install, bind, activate or execute an Extension.

The checked-in Release trust resource remains `{}` intentionally. The delivery mechanism is implemented, but production approval stays disabled until Release/Security owners provide reviewed public-key and publisher-binding values. Backend, Desktop and Runner local validation remain pending. Contract: `docs/protocols/RUNTIME_EXTENSION_CONSENT_CONTRACT.md`.
## 2026-11-24 — Host Collector / Runtime Extension Discovery integration (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The existing SystemProfiler is connected to the HostCapabilityInventory mapper and descriptor target/dependency/requirement resolver through the app-owned source connector registry and authenticated read-only discovery endpoint. Developer-local focused tests passed 30/30 and targeted compileall completed without diagnostics. Ruff reported UP035 and B008; both exact findings have been corrected in source commits `7db02e8dcfa13f9ff9fdf7e4712cf245f4b7ea65` and `c0255dfd4f98cac0e122a7cdedb064f265e1adff`. Re-run the same focused Ruff, unittest and compileall commands on corrected HEAD before declaring this batch validated. Official production source connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion/installer execution, live inference dispatch, managed engine adapters, Desktop E2E and real Release trust provisioning remain open.

## 2026-11-24 — Runtime Extension Discovery import-order correction (LOCAL REVALIDATION PENDING)

The latest developer run passed the focused Discovery/Resolution/API tests (30/30) and targeted compileall emitted no diagnostics. Ruff reported one remaining I001 in the Discovery module. The standard-library import order is corrected in commit `ba3731d9b847d1740ee5697afa64a4fa3a386ec3`. Re-run focused Ruff, unittest and compileall on this HEAD before marking validation PASS.



## 2026-11-24 — Host Collector / Runtime Extension Discovery focused validation PASS

Developer-reported local validation on corrected `main`: targeted Ruff passed (`All checks passed!`), focused Discovery/Resolution/API unittest suites passed **30/30**, and targeted `compileall -q` completed without diagnostics. This closes only the focused Backend lint/unit/compile gate for Host Collector → Discovery → Requirement Resolver integration. Official production connectors, publisher-bound descriptor signatures, signed Manifest v2 conversion and installer execution, live inference dispatch, managed engine adapters, Desktop E2E and real Release trust provisioning remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — First official Runtime Extension source connector (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the default trusted-core connector for the exact official `ggml-org/llama.cpp` GitHub Releases source. It reads only the pinned source catalog entry, rejects redirects and malformed/oversized metadata, disables ambient proxies, checks release/asset identity and emits Descriptor v1 only for supported archive assets with an upstream-reported SHA-256. Missing digests are not fabricated. CPU support is not inferred from accelerator asset names.

The connector remains discovery-only: the upstream digest is not local artifact verification or publisher signature, and every result remains unverified/non-installable. The source registry now permits multiple trusted-core connectors to share a source kind using stable connector IDs, with a shared per-kind result cap. The source catalog still has only one runtime. Additional official connectors, publisher-bound descriptor trust, signed Manifest v2 conversion, UMRMP installation and end-to-end inference remain open. Local Ruff, focused tests and compileall are pending.

## 2026-11-24 — Official llama.cpp Runtime Extension connector focused validation PASS

Developer-reported local validation on corrected `main` commit `a8475702a09b4baf7e3695249f1ee89eb20f9050`: targeted Ruff passed (`All checks passed!`), the combined focused Backend unittest suite passed **42/42**, and targeted compileall completed without diagnostics. This closes the focused validation gate for the first official llama.cpp GitHub Releases connector, multi-connector registry behavior, Host Collector discovery/resolution and Descriptor v1/catalog regressions. Discovery remains read-only, unverified and non-install-authorizing; descriptor publisher signatures, local artifact verification, signed Manifest v2 mapping, UMRMP installation/activation, additional connectors, managed adapters, live inference dispatch, Desktop E2E and production Release trust provisioning remain open. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Descriptor publisher-signature admission foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implemented a reusable bounded detached Ed25519 admission boundary for exact Descriptor v1 bytes, with active release-key enforcement, explicit key-to-publisher binding, descriptor-ID revocation and typed verified results. Release trust config now supports optional descriptor-specific publisher bindings/revocations; Backend composition exposes the policy only when those bindings are explicitly provisioned. The Release trust resource remains `{}` and the llama.cpp GitHub connector does not provide a signed descriptor envelope, so discovered records remain unverified/non-installable. No keys or publisher identities were fabricated. Local Ruff, focused tests and compileall are pending. See ADR-112, `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Extension → UMRMP v2 candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implemented a bounded authenticated review route that verifies publisher-signed Descriptor v1 payloads and binds their measured-host dependency plan to one exact candidate from the current independently signed/replay-checked UMRMP Manifest v2 catalog. No Manifest or signature is synthesized from descriptor fields. The bridge enforces exact root/target/dependency/artifact URL/SHA-256/size/archive-format agreement, the existing archive-installer operation contract, complete review metadata and signed probe policy. Successful review enters the existing UMRMP candidate consent session; the existing decision/operation/downloader/installer path handles approved installation.

The implementation is committed on `main`; local Ruff, focused unit tests and compileall are pending. The live llama.cpp connector still has no signed Descriptor envelope and Release trust configuration remains `{}`, so live review remains fail-closed. Batch 4 is not accepted. See ADR-113, `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Extension active Runtime binding/dispatch API (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added authenticated Backend operations to explicitly bind a signed, consented Extension to the exact active managed Runtime and invoke its custom protocol through the existing inference adapter registry. The request cannot choose Runtime identity, target, grants or executable. Package signatures/digests and durable consent are revalidated; dispatcher checks binding, active Runtime and revocation before Wasmtime execution. The signed ZIP is re-supplied on each request and not persisted. The standard managed GGUF generation route remains unchanged; this does not claim a new native model-engine adapter.

Source commits: API `b61cda518c55b36fbf09a9eb0273b27f40cf6f41`, active-binding guard `dbe4b84c98ec18e876b60b0f2c2e4c330b78d6f4`, API regression tests `e3e81c5d3fc4dca382c27f5c330a451a26acb947`, bounded dispatch concurrency `f2b744fde4919677787e3f67de16a8d767382abb`, inactive-binding regression `d67c0b1d3cfcdac2e8ff35fcab913068ddfdbcb9`, final test-import/OpenAPI correction `b022bd45bb506fb10b0d336c316b8f2be289c804`. Latest implementation/test commit in this batch: `b022bd45bb506fb10b0d336c316b8f2be289c804`; subsequent documentation synchronization is recorded in Git history. Developer-local validation confirmed on 2026-11-24: Ruff clean, 62 focused Backend tests passed, compileall and `git diff --check` clean. Batch 3 acceptance still requires a real signed Extension + active managed Runtime smoke test. Production Release trust remains blocked by the intentionally empty trust resource.

## 2026-11-24 — Local AI Setup T1 accepted

T1 — Unified Model Inventory Contract is accepted for the implemented source-aware Hugging Face/Ollama inventory contract and read-only aggregation endpoint. Developer-local validation after fast-forwarding `main` to `8ac5fa953` passed: Ruff clean, 89/89 focused/regression Backend tests, targeted compileall and `git diff --check`. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence. This closes T1 only; T2–T7 and broader UMRMP runtime lifecycle/inference acceptance remain open. Re-inspect current `main` and relevant contracts before starting T2.


## 2026-11-24 — T2 Install engine entry flow (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Runtime Discovery now resolves selected models through the canonical source-aware inventory rather than the legacy managed-GGUF-only list. Desktop carries source kind, canonical model ID, revision, artifact ID and task from Downloaded Models; Ollama inventory refresh is included. Backend distinguishes stale/ambiguous references, task mismatch and Ollama daemon unavailability. Unknown metadata remains unknown and read-only discovery remains separate from compatibility and install authorization.

T2 source commits are on `main`. Developer-local Backend Ruff/unit/compileall and Desktop formatting/test/analyzer validation are pending; exact commands and scope are in `docs/history/VALIDATION_LOG.md`. T2 is not validation-accepted. T3 remains the next task.

## 2026-11-24 — T3 Compatibility-backed Recommendation accepted

T3 is locally validated within its focused scope on `main` source HEAD `4b48e617d312dc0803a6fcd2d0a5655491b9a485`. Developer-reported Backend validation passed targeted Ruff, 152 focused/regression unittest cases and targeted compileall. Desktop validation passed 119 focused widget/service tests; targeted analyzer reported no errors (82 info-level lints remain), and `git diff --check` completed without diagnostics. The final Desktop corrections fixed runtime handoff identity references and the widget tests' duplicated reason-code match expectations.

Acceptance is limited to the compatibility recommendation API and named Backend/Desktop validation scope. It does not imply full-suite/E2E acceptance, runtime installation/activation/readiness or live inference. T4 remains the next separate milestone and is not started. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`; Desktop evidence: `docs/desktop/DESKTOP_TESTING.md`.

## 2026-11-24 — T4 Unified Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

T4 source implementation now converges Legacy Runtime Discovery and Runtime Extension Discovery into one Desktop-consumable search/result flow. The Desktop service preserves the source-aware model context from Legacy Discovery and independently queries the measured-host Extension descriptor endpoint. Both result families appear in one list with explicit discovery provenance.

Extension descriptors remain unverified and non-installable in the shared flow; trust state and host compatibility are displayed separately. Extension discovery failure is isolated from Legacy results. No discovery result authorizes installation or bypasses publisher-signature admission, exact signed UMRMP candidate binding, consent or the existing lifecycle.

Changed Desktop source/tests: `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart`, `desktop/lib/screens/discovery_runtime_section.dart`, `desktop/test/native_inference_service_test.dart`, `desktop/test/discovery_runtime_section_test.dart`.

Implementation commits: `ff78d533597a8ee2854227c7d8b65b21867ff890`, `34fc0fe2806e53473cdc7fd391f8e76262067801`, `4bdfa959a4e4d3fe077fafa041d13fe7c8750389`, `200d4652878ecbdca68c7f0048464675adc49b8e`, `f4e44d5332576b3966deb1d29fed5f54399621fa`, `d9e3da503671c38aa1793067b6201f46a01fd0fe`. Documentation synchronization follows in the commits after source changes.

Focused local Flutter tests, analyzer and `git diff --check` are pending; no T4 validation PASS is claimed. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md`, `docs/architecture/ADR-115-unified-runtime-discovery.md` and `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-24 — T6 Backend validation follow-up (REVALIDATION PENDING)

The developer reported 130 passing tests, 2 failures and 42 passing subtests in the focused Backend suite, plus one Ruff import-order error. Source follow-ups on main defer Wasmtime sandbox import until Runtime Extension host creation, stabilize the Ollama cancellation test's request-state fixture, and sort imports. Commits: b0ca87c629517ad3aeb953612650d997307e2079, 37768ab254c621afad500b5a08e21dc933e1a5b8, 08cae0ae49e57b6d67a505e48f35ca760bd5791f. The pinned Wasmtime dependency remains required when Runtime Extensions are composed. Local revalidation is pending; T6 remains OPEN and real signed-runtime/model inference evidence is still required.

## 2026-11-24 — T6 Backend validation milestone

Developer-local focused Backend validation is PASS: 132 pytest tests, 42 subtests, Ruff, compileall and git diff --check all passed. Desktop validation is the next pending gate. T6 remains operationally OPEN until genuine signed-candidate installation, activation/probes, restart recovery and real managed-adapter model inference are demonstrated.


## 2026-11-24 — T6 Desktop validation PASS; operational proof pending

Developer-reported local Desktop validation after pulling `191ebc2d66988406fb8856993200982fbb8ad9fb`:
- Focused Flutter tests: **118/118 PASS** (`managed_runtime_inference_section_test.dart` + `native_inference_service_test.dart`).
- Targeted analyzer: completed with **79 info-level findings**, no warning/error diagnostics.
- Repository-root `git diff --check`: PASS, no diagnostics.
- Dart format was not run, as explicitly requested; it is not an acceptance gate.

Together with the previously recorded Backend validation (132 tests + 42 subtests, Ruff, compileall and diff-check clean), focused T6 validation is PASS. Operational acceptance remains OPEN until genuine signed Development Candidate/replay provisioning, actual install/activation and signed probes, Backend restart recovery, and real non-mocked inference from a real model artifact through the managed adapter are proven. No fallback inference is accepted.

## 2026-11-24 — Runtime Discovery source-origin badges (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Discovery Runtime result cards now display a green `official source` badge for exact app-allowlisted upstream repositories and an orange `informal source` badge (`#F2994A`) for community/unverified results and Runtime Extension records without verified publisher signatures. This is presentation-only provenance and does not grant trust or installability; signed UMRP candidate review and explicit consent remain mandatory. Widget coverage was updated for both labels and semantic colors. Developer-local Flutter test/analyzer and root diff-check remain pending. See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

Source commits: UI `487af5c9d5f25d92e4bd859695cb04ca08e5374a`; widget tests `8086714d049267bb0a5c5a2a4714ac675c6d783c`, `fc70fc43c351f3024e43d838a7e6e0f0ca55c66b`. Documentation sync commits: `18a51c07d7f4f9dadced7073730b621509533979`, `98fae54f2487112920c9536c5c4a2eae5f6dc28b`, `87c2cf43c4e81c41935068d0e3c132491d83ef44`, `0e2f119ff2fea6552d46b4a35d441f5dbfec058b`, `195467a8d7fb64a3f498f8b4ce159fc86f677e95`.
Desktop screen documentation sync: `314ebc320b9384484eb28b847db2b96aac3c07e6`.
Final orange badge correction commits: design token `88080b26a5e4c9d1751608cd39135186076cf757`, UI `a64e8210d040c3034ed33e42fa01cbb4ec7cf9aa`, widget test `d4af56baea2a2241fa7434c595523616b4caa001`. Final contract/changelog/validation/desktop-doc/project-context sync commits: `8cd990dff6b8e5ceddbaea8f4de4326647499642`, `6d374c7996b04021e01b6366aa261c0674fa87ba`, `16e4faaf56b614487224f5dda58cf501e0b6384f`, `7bdea137d90a99e92a6254b572ccef41ad1150cf`, `c5c91187c5ee61bfad374fa17d22f19badac74f8`, `6c8824b706ecdb2f1d890612529d1f312e187b70`.
Final Validation Log synchronization: `525b7e47bdef7e99f733e4f8c5c8aba0a496af9c`; final Changelog synchronization: `47f7fe796d41e95edfa3a865506cf203362d234a`.

## 2026-11-24 — Runtime Discovery source-origin badge validation PASS

Developer-reported local macOS validation after fast-forwarding to `55cecb62265ffa7a90fd4bcfd57fa558eaf52e39`: Discovery Runtime widget test **10/10 PASS**; targeted analyzer completed with 3 info-level `prefer_interpolation_to_compose_strings` diagnostics and no warning/error diagnostics; root `git diff --check` PASS. No Dart formatter run; not an acceptance gate. The source-origin badge slice is locally validated. This does not close T6 operational acceptance, which still requires genuine signed Development Candidate/replay provisioning, actual UMRP installation/activation and signed probes, fresh-process Backend recovery, and real GGUF model output through the active managed adapter. Full evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — T6 Release Candidate build preparation (BUILD BLOCKED BY HOST)

Repository audit confirmed the existing llama.cpp native builder and archive auditor are present and already enforce immutable source revision, exact upstream origin, clean checkout, initialized submodules, native target matching and safe output paths. A provisional evaluation pin is recorded: upstream release label `v1.0.0`, commit `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`. GitHub reports the commit signature verified, but the tag object is unsigned and release metadata is not immutable; no release approval or trust is claimed.

The current execution host is Linux x86_64, while the required macOS arm64/Metal build must run natively. The builder rejects cross-compilation. Therefore no artifact, digest, build report or audit result was produced. Exact native build/audit commands and required evidence are in `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`; T6 remains OPEN pending native-host execution and release review.

## 2026-11-24 — macOS arm64 llama.cpp Build/Audit preparation

The developer confirmed Apple Silicon arm64. The Runtime Release Runbook now has a complete pinned native Metal build and audit sequence for `b1b770d90d94cad9e9ea5b993bdbc383a522fb28`: Apple toolchain preflight, CMake/Ninja checks, source/submodule cleanliness, native build, independent archive audit, SHA-256 capture, extraction and CLI smoke checks. The procedure does not use Homebrew or containers. It is prepared but NOT executed; the assistant cannot run commands on the user's Mac. No binary, digest, audit report or local validation PASS is claimed. T6 remains OPEN pending actual native-host evidence and later signed release/managed lifecycle acceptance.


## 2026-11-25 — llama.cpp macOS RPATH correction (REVALIDATION PENDING)

Native macOS arm64 Build produced a 77-entry TAR.GZ and the archive audit/digest/extraction checks succeeded. The first extracted CLI launch failed because `LC_RPATH` was absent although `libllama-cli-impl.dylib` was present. A diagnostic-only RPATH addition to the extracted binary enabled `llama-cli --version` and `--help`; required adapter flags were present. The builder was corrected to set `CMAKE_INSTALL_RPATH=@loader_path/../lib` and a regression assertion was added. The previous artifact predates this source fix and must not be used as evidence for the corrected builder. Backend regression tests and a fresh native macOS rebuild/audit/CLI smoke are pending. `otool -L` also exposed absolute Homebrew OpenSSL dependencies; portable external dependency handling remains unresolved. Runtime trust, source-artifact linkage, provenance, signed Manifest v2 and T6 operational acceptance remain OPEN. Details and exact evidence: `docs/history/VALIDATION_LOG.md`; procedure: `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`.

The RPATH flag is restricted to Darwin targets so Windows builds do not receive a Mach-O-specific linker setting; follow-up builder commit `1114aa0ae4d4cc52842a9fb49fa5c3d6d9d87f9a`.


## 2026-11-25 — llama.cpp v3 native macOS package diagnostic update

Developer-reported v3 archive evidence: audit report created, SHA-256 `2d9dd3342f04269a2de513229e342e69dd351df06f043c5c3240401bee132511`, extraction succeeded, packaged CLI contains `LC_RPATH @loader_path/../lib`, and unmodified `llama-cli --version`/`--help` pass. The dependency scan still finds absolute Homebrew OpenSSL 4 dylib paths in the CLI/server and implementation/common dylibs; those libraries are not bundled. Therefore RPATH/CLI smoke is PASS but clean-host portability is BLOCKED. No GGUF inference, provenance, source-artifact linkage, runtime trust or Release/T6 acceptance is claimed. Next step is to inspect the exact pinned source's OpenSSL configuration and assess disabling optional HTTPS for the supported local-GGUF inference scope. Acquisition remains fail-closed. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md`, `docs/history/VALIDATION_LOG.md`, and `docs/history/CHANGELOG.md`.


## 2026-11-25 — macOS llama.cpp OpenSSL dependency correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's v3 dependency scan found absolute Homebrew OpenSSL 4 references in seven packaged Mach-O files. The pinned upstream CMake option `LLAMA_OPENSSL` controls optional cpp-httplib HTTPS support. Because the current managed inference path uses `llama-cli` with a local GGUF and does not require that HTTPS integration, the Darwin builder now passes `-DLLAMA_OPENSSL=OFF`; the packaged `llama-server` therefore has no HTTPS/TLS capability. The flag is scoped to Darwin; Windows keeps its previous default. Regression coverage was added.

Commits: builder `6329e68ec85397a0f7fd5b10ae92067a71e9518c`; test `823d7572af62e1ae57a9ef69da9d8e53d6fde739`; runbook `ffd20c91431b3996ea7c6a39af658622d13698a6`; Validation Log `4d26c90d7d1638714c0259a8391a7957d92839da`; Changelog `8e36c2e4d92fd398cb8c14a876cf7e46f62367c3`; Project Context `b9da0963ce39e486ab17330adb04302b85682533`.

**Next:** pull and run `python -m unittest tests.test_build_llama_cpp_runtime`; then rebuild from a fresh empty build directory and new archive path. Inspect all Mach-O files for `/opt/homebrew` and `/usr/local`, audit the archive, run extracted CLI `--version`/`--help`, and perform a real local GGUF inference smoke. Local validation is pending; the v3 archive is unchanged and remains non-portable. Runtime trust, Release approval and T6 operational acceptance remain OPEN; acquisition stays fail-closed.


OpenSSL metadata follow-up commits: builder `83a14e49b537508c29c4efb794cbb7b9a542a782`; regression tests `6d5fdc809b96cb40168d50124916171923e4efc5` and `724394c000b55daff369305a17bfd930e43aa39e`; runbook `22faf6cb9d037db1758dc6f866c5bcd810394f41`. Report fields now describe the builder's configured option/default rather than implying that OpenSSL was found on non-Darwin hosts. Local validation remains pending.

## 2026-11-25 — ADR-119 model-adapter execution (SOURCE IMPLEMENTED ON MAIN; LOCAL VALIDATION PENDING)

The three planned implementation batches are source-committed directly to `main`: package-store-backed active-candidate binding API; Runtime lifecycle execution lease plus host-mediated prepare/finalize execution; and `generate-managed` integration with focused regression tests. The trusted app-owned Runtime adapter remains the only component with model-file/executable/process authority. No-binding inference preserves the existing managed adapter path. The package, signature, module digest, current consent/revocation and complete Runtime candidate fingerprint are revalidated at execution.

**Validation is pending on the developer's macOS.** No local Ruff, pytest, compileall, diff-check or real signed-package/model-backed smoke PASS is claimed. Exact commands are recorded in `docs/history/VALIDATION_LOG.md`. ADR-119 is source-implemented but not validation-accepted or operationally accepted. Latest documentation synchronization commit: `a97eb98ad2a7017cb6b0f9a3026b48aa27b31ba5`.


### ADR-119 source follow-up — 2026-11-25

Follow-up hardening on `main` adds writer-priority for queued lifecycle mutations (so new inference leases cannot indefinitely starve activation/rollback), bounded streaming and strict UTF-8/content-type validation for the model-adapter binding request, and test/import cleanup. Latest source commit at this synchronization: `9f0e411555060f5e646a03c42f1aa57bd73e37a1`; latest contract synchronization: `c371568b0a75dc86c35c58cc66f692fae7b7bedf`. Validation remains pending; no Ruff, pytest, compileall, diff-check or operational smoke PASS is claimed.


## 2026-11-25 — ADR-119 fail-closed composition follow-up

Managed generation now fails closed if a durable model-adapter binding exists but its executor cannot be composed, rather than silently bypassing the Extension and invoking the unmodified driver. Latest source commit: `c236a0ec710d94ddd6e137df7e054599e38ca8d9`. Local validation remains pending.


## 2026-11-25 — Developer validation feedback

Developer-local validation against commit `7804f19801c25e36499c74c3e62aea596ad4eded`: 152 focused tests passed (20 subtests; one AnyIO/Pytest deprecation warning); compileall and diff-check passed. Ruff failed with seven findings. Source fixes were committed, latest `main` source commit `36d8e119e4ea88567955464991d04ee25ba795d3`. Re-run Ruff and focused pytest against this latest commit; previous passing tests predate cancellation cleanup changes. ADR-119 remains validation-pending.


## 2026-11-25 — ADR-119 developer-local validation progress

Developer-reported macOS evidence: focused pytest **152 passed, 20 subtests passed, 1 AnyIO/Pytest deprecation warning** (2.64s), targeted compileall PASS and root diff-check PASS on source snapshot `c5dbb0dd3a8dc081624492ecd058e2416e70c5eb`. After the final Ruff import-formatting correction, source commit `2a85514c08cea9ac18d3485bb14ac78f9841d75e`, Ruff 0.17.6 reports **All checks passed** and targeted compileall passes. A consolidated pytest + diff-check rerun on latest main is still requested; the intervening source change is whitespace-only. ADR-119 remains focused-validation partially complete, not operationally accepted. A real signed Extension + active managed Runtime + model-backed `generate-managed` smoke test remains outstanding. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-25 — ADR-119 focused validation and remaining operational gate

The three ADR-119 implementation batches are source-implemented on `main`. Developer-reported focused validation on the synchronized macOS checkout at `b18cbe5de` passed: 152 tests and 20 subtests in 2.60s, with one non-failing AnyIO/Pytest `CallSpec2` deprecation warning. Ruff 0.17.6 and targeted compileall passed on source commit `2a85514c`; the subsequent commits through `b18cbe5de` were documentation-only. Root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD` completed without diagnostics.

The checked-in Release Extension trust configuration remains intentionally empty. Production approval requires reviewed public keys and publisher bindings. Debug testing requires an explicitly selected external trust configuration and the isolated Debug trust-domain prefix. Operational acceptance remains pending a real signed Extension bound to an active managed Runtime and a model-backed `generate-managed` smoke test.


## 2026-11-25 — ADR-120 direct official-upstream Runtime acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Product owner approved direct acquisition from exact official upstream sources without a MYAGENT-hosted manifest/artifact service or mandatory MYAGENT-signed Manifest. ADR-120 supersedes ADR-118's exclusive signed-manifest install gate. The first source slice adds an allowlist-backed GitHub Releases resolver/downloader for Darwin/Windows x86_64/arm64, explicit consent, bounded asset size, restricted HTTPS release-CDN redirects, publisher SHA-256 comparison when supplied, and local SHA-256 recording. Authenticated `POST /api/v1/native-inference/runtime-discovery/releases/acquire` stores the artifact under managed Runtime download storage and returns `not_installed`. Focused mocked-HTTP tests were added. Source branch: `feature/upstream-runtime-acquisition`; latest source/doc commit at this context update: `32aaa9ca114e277c3146a437d7b9294c438d8308`.

**Important boundary:** this is real source download acquisition, not Runtime installation. The typed upstream candidate has not yet been connected to the existing consent, installer, Registry, activation, rollback and recovery pipeline. No Runtime is claimed Installed/Active/Ready. PyPI/vendor-specific adapters and the Ollama/whisper/OpenVINO/MLX-LM package-specific lifecycle remain outstanding. Local macOS Ruff, pytest, compileall and diff-check are pending; do not infer success.


### 2026-11-25 — Direct upstream acquisition Desktop handoff

The first direct-upstream adapter is deliberately registered only for `ggml-org/llama.cpp`. The Backend marks this source with `acquisition_supported=true`; other official repositories remain discoverable without a download action until their own distribution adapters are implemented. Desktop now shows the download action only for a registered source, asks for explicit consent, calls the authenticated Backend acquisition endpoint, validates the returned path and SHA-256, and reports that the artifact is downloaded but not installed or active. Source branch remains `feature/upstream-runtime-acquisition`; latest implementation/docs commits include Backend acquisition, Desktop service/screen/widget and regression tests.

**Remaining:** connect the downloaded archive to typed upstream candidate review/consent and the existing managed installer/Registry/activation/recovery path; implement Ollama, whisper.cpp, OpenVINO and MLX-LM source-specific distribution adapters; add resumable operation/progress persistence; local Backend and Flutter validation is pending.


### PR handoff — direct upstream llama.cpp acquisition

Draft PR: [#342](https://github.com/MiladShzDev/workflow/pull/342), branch `feature/upstream-runtime-acquisition`, latest branch tip (see PR). It contains the first working-source slice for official llama.cpp GitHub release resolution/download and the Desktop consent/download action. The downloaded archive is not yet admitted to the managed installer/Registry/activation lifecycle. Backend and Flutter CI status was not yet available when recorded; local validation is pending. Do not merge or call the feature complete until validation and managed-install integration are done.

### Latest local validation — MediaPipe adapter

MediaPipe TextEmbedder focused validation is PASS on the developer's macOS checkout: 35/35 focused adapter/registry tests, targeted Ruff, compileall and root diff-check passed. This is source-level focused validation only. Real TFLite model-backed embedding, model/tokenizer compatibility, embedding quality, provisioning, Desktop integration and operational acceptance remain open. See `docs/history/VALIDATION_LOG.md` for exact evidence and scope.

### Current source batch — TensorFlow Lite embeddings (focused validation PASS; operational proof pending)

A TensorFlow Lite BERT-style text-embedding adapter is committed for `darwin/arm64/macos-arm64/cpu`, with local TFLite/config/tokenizer preflight, static token-input and float-output validation, offline CPU interpreter execution, bounded process lifecycle and registry/catalog synchronization. It is a narrow `tflite` + `embeddings` contract, not generic TensorFlow/TFLite support. Developer-reported focused validation on the pulled `8ef2a991c065113dd09e2054ea485d92b9542277` checkout passed: 34/34 unit tests, targeted Ruff, compileall and repository diff-check. Evidence is recorded in `docs/history/VALIDATION_LOG.md`. Real model-backed embedding, model/tokenizer compatibility, quality, provisioning, Desktop integration and operational acceptance remain open.


### Current source batch — PyTorch TorchScript embeddings (local validation pending)

A narrow offline PyTorch adapter is committed for BERT-style embeddings from local TorchScript bundles on `darwin/arm64/macos-arm64/cpu`. It uses an app-managed Python environment, local `model.pt` + `config.json` + `tokenizer.json`, CPU-only `torch.jit.load`, a fixed two-/three-input forward contract, and bounded serialized subprocess execution. State-dict/pickle loading, MPS/GPU, other OS/architectures, generic PyTorch execution, training and package/model provisioning are not supported. Backend and Desktop catalogs declare PyTorch embeddings; the 30-entry registry now has 19 implemented drivers and 11 fail-closed declarations. Focused local tests, Ruff, compileall and diff-check are pending. Real model-backed embedding, tokenizer compatibility, quality, provisioning, Desktop integration and operational acceptance remain open.

## 2026-11-27 — Diffusers CogVideoX video adapter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added and registered a task-specific offline Diffusers adapter for local CogVideoX text-to-video on Linux x86_64 CUDA. It pins `CogVideoXPipeline`, requires local Safetensors model files, disables network-backed model resolution, bounds prompt/frames/steps/guidance/FPS/seed/deadline/output size, serializes requests, and terminates/reaps its owned process group on timeout/cancellation. It validates the generated MP4 signature and returns bytes to the caller. The registry now has 20 implemented drivers and 10 fail-closed declarations across 30 catalog identities. The existing ChatAssetManager remains image-only; video asset persistence/API and Desktop playback are not included. Developer-local tests, Ruff, compileall and diff-check are pending; real CUDA model-backed generation and operational acceptance are unverified. Official API basis: https://huggingface.co/docs/diffusers/main/using-diffusers/cogvideox.

### 2026-11-27 — ComfyUI focused source validation PASS

The restricted ComfyUI text-to-image adapter's focused macOS validation passed: 48 adapter/registry unittest cases, targeted Ruff, targeted compileall and root `git diff --check`. A false rejection of macOS's canonical `/var` → `/private/var` system alias was corrected while retaining rejection of arbitrary symlinked parents; a regression covers symlinked-parent rejection. ComfyUI is one of 25 source-specific drivers in the 30-entry registry; five declarations remain deferred. Linux x86_64 CUDA model-backed generation, trusted checkpoint approval, API/Desktop image dispatch integration and operational acceptance remain unverified. See `docs/history/VALIDATION_LOG.md`.
 to the existing model-scoped compatibility → signed candidate review → one-time consent → durable install operation workflow. A card's Install action is enabled only for its exact mapped Runtime ID when the current model/host compatibility response reports both `installable=true` and `inference_adapter_available=true`. The selected model/source/revision/artifact/task identity is retained, and the review list is restricted to the selected Runtime ID.

Approve reuses the existing fresh Backend trust/replay/candidate checks, durable operation manager, downloader, installer and inactive Registry publication. Desktop polls/restores operation state, displays stage/package progress, supports cancellation and refreshes installed inventory after completion. The 30-entry discovery catalog remains non-authoritative and unchanged (`install_supported=false`). No production trust, replay checkpoint, signed artifact or new installable Runtime is claimed. Developer-local Flutter/Backend validation remains pending; production acquisition remains fail-closed.

See [ADR-123](docs/architecture/ADR-123-runtime-adapter-provisioning-phase-boundary.md), [Runtime install consent contract](docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md), and [Desktop Local AI Setup](docs/desktop/LOCAL_AI_SETUP_SCREEN.md).

## 2026-11-28 — OpenVINO PyPI optional metadata regression validation

Developer-reported macOS validation on `main` at `00cbe96db5f43472b65a40cc89e0b1a563e13935` passed: 34 focused tests across PyPI resolution, wheelhouse contract/acquisition and Runtime candidate; targeted Ruff; targeted compileall; and `git diff --check`. The test fixture was corrected to produce Python 3.14-compatible wheel tags, after which the complete focused suite passed.

This remains source-level validation. Real PyPI review/acquisition and managed installation are not yet operationally accepted; Batch 4B remains open. Batch 5 activation/readiness and Batch 6 model-backed inference remain outstanding. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-28 — MLX-LM Desktop candidate-review latency fix

The Desktop candidate-review request now has a 60-second timeout instead of 15 seconds. The change follows a measured 22.588128-second local Backend response and includes a 16-second delayed-response regression test. Developer-reported focused Flutter validation passed 125/125 tests; formatting and git diff --check completed. Targeted analyzer output contained 86 info-level diagnostics and no warning/error diagnostics; it is not clean.

The live review returned a Direct Upstream PyPI candidate, but it remains pypi_release_metadata_only trust: publisher identity is unverified, signed-candidate binding is absent, and review metadata is incomplete. This does not establish package installation, Registry publication, Runtime activation/readiness or Metal inference. See docs/history/VALIDATION_LOG.md and docs/desktop/LOCAL_AI_SETUP_SCREEN.md.


## 2026-11-28 — Latest Desktop UX slice (implementation pending local validation)

See `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`: MLX-LM first-click Install now chains explicit consent, exact wheelhouse acquisition/verification, fresh candidate review, one-time approval and the existing durable install operation. The redundant second candidate button is removed from this path. All Bundled inference engine cards have fixed 300 px height and compact candidate identity display. Local formatter, Flutter suites, analyzer and root diff-check remain pending in `docs/history/VALIDATION_LOG.md`; no PASS is claimed. Runtime installation still publishes an inactive record.

## Latest validation — 2026-11-29

Developer-local macOS validation for the Downloaded Models engine handoff/focused navigation UI passed on synchronized `main` revision `dd7faf660`: 17 focused Flutter tests passed and targeted `flutter analyze` reported no issues. See `docs/history/VALIDATION_LOG.md` and `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.

This does not establish a provisioned signed llama.cpp release, managed installation, Runtime activation/readiness or GGUF inference. Release artifact, trust and replay prerequisites remain separate.



## 2026-11-29 — llama.cpp release audit implementation

The native macOS package audit now optionally inspects every Mach-O executable/dylib with `otool -L` and `otool -l`, rejecting machine-local Homebrew dependency and RPATH references. Focused regression tests are committed. Developer-local tests/Ruff/compileall/diff-check are pending. This does not produce a trusted signed candidate or provision release trust/replay state; the in-app managed installation path remains fail-closed until real release-owned artifact, key, host, app-bundled public trust config and replay inputs are reviewed and supplied. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — llama.cpp audit validation follow-up

Developer reported 17/17 Python unit tests passing for the audit/build/artifact inspection suites. Ruff reported three diagnostics (EXE001, I001, UP035); assistant fixed all three in commit `141f2cb8`. Ruff rerun remains pending. The same commit restored the complete `docs/00_PROJECT_CONTEXT.md` historical contents after an accidental truncation. No signed release or managed llama.cpp installation is yet established.


## 2026-11-29 — llama.cpp portability audit validation update
- Developer-local Ruff rerun passed for `backend/scripts/audit_llama_cpp_build.py` and `backend/tests/test_audit_llama_cpp_build.py` (`All checks passed!`) after the lint corrections committed in `141f2cb8`.
- The focused 17-test suite passed on the preceding revision; no rerun was reported with this Ruff result.
- Native macOS build/archive scan, CLI smoke, source-to-artifact linkage, signed Manifest/trust/replay provisioning, managed installation/activation/readiness and model inference remain unverified.


## 2026-11-29 — Backend inference lint remediation checkpoint
- Continued the focused Ruff cleanup on `main`: modernized collections typing imports across inference/runtime-manifest modules, removed selected unused imports and an unused exception binding, and migrated UTC handling to `datetime.UTC`.
- Changes are source-reviewed but not locally validated. Current Ruff/test status must be established by rerunning the developer's local validation commands; the original JSON report is only a baseline snapshot.
- See `docs/history/VALIDATION_LOG.md` for the commit list and validation boundary.


## 2026-11-29 — Ruff follow-up report
- Developer-provided Ruff output: 678 diagnostics, 492 marked fixable, 53 unsafe fixes available. Applied targeted style/unused-variable changes to selected test modules on `main`.
- The pytest path `backend/tests/test_api_vision.py` is not present in the repository; use `backend/tests/test_api_vision_inference.py`.
- Validation remains pending; no fresh Ruff or pytest execution is claimed. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — llama.cpp direct-release review contract
Desktop's runtime review parser now recognizes the `direct_upstream_release` candidate kind used by the official `ggml-org/llama.cpp` acquisition path. It validates release/tag/asset identity and size binding, the exact macOS arm64/Metal target, metadata-only trust fields, and the inactive install state. Source commit: `79139e1956d36f4361a1599df992dd9517e41056`. Desktop validation and live review remain pending; installation is not established.


## 2026-11-29 — Desktop inventory-unavailable widget regression assertion corrected

Developer-reported focused Flutter validation after the test correction: 144 tests passed. Targeted analyzer completed with 83 info-level diagnostics and no warning/error diagnostics. Formatter, diff-check and live application restart verification remain pending. The pull also exposed accidental truncation of the four documentation files in commit `0f7847b2`; full contents are being restored from parent `f898fc38` before adding this note. No restart persistence acceptance is claimed.


## 2026-11-29 — Downloaded model card installed-engine badge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The installed inference engine indicator now uses a compact cyan/mint neon badge in the same metadata row as the model specialty, replacing the default Material Chip that previously consumed enough width to wrap below the specialty. The badge uses a dark teal gradient, luminous outline, restrained glow and memory icon; the exact Runtime ID/version remains in its tooltip. Ollama uses the same visual treatment. Runtime resolution, inventory, install/activation behavior and model classification are unchanged. Source commit: `ec171de3`. Local Desktop formatting, focused Flutter tests, scoped analyzer and diff-check are pending.


## 2026-11-29 — Lapis-blue downloaded-model runtime badge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The installed inference engine badge on downloaded-model cards now uses a lapis/azure blue neon palette instead of mint/teal: `#4F7DFF` accent, `#0A1D4A` dark gradient base and `#DCE7FF` label. Compact inline placement, memory icon, luminous border/glow, tooltip and runtime behavior are unchanged. Source commit: `5b686442`. Local formatting, focused Flutter tests, scoped analyzer and diff-check are pending.


## 2026-11-29 — Wan 2.2 GGUF Runtime misclassification fix (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Root cause: Desktop inferred a Runtime from artifact format alone. Since the catalog mapped GGUF to llama.cpp, the installed llama.cpp runtime was shown for Wan 2.2 video weights. Runtime resolution now combines format and task metadata, normalizes `Text-to-Video` to `video_generation`, and fails closed for ambiguous combinations. The catalog maps GGUF + `text_generation` to `llama.cpp-cli` and GGUF + `video_generation` to `stable-diffusion.cpp`; the catalog contract is now 31 unique engines. The stable-diffusion.cpp entry is compatibility metadata only (`install_supported: false`), not a claim of managed installation/activation support. Regression tests cover both task paths and format-only ambiguity. Source commits: `e9150f40`, `47842620`, `2678d506`, `45f2f955`, `9977278f`. For the exact artifact `off-grid-ai/Wan2.2-TI2V-5B-GGUF:Wan2.2-TI2V-5B-Q4_K_S.gguf`, the upstream model card specifies stable-diffusion.cpp and companion UMT5 encoder + Wan2.2 VAE. Local formatting, tests, analyzer and diff-check pending.


### Follow-up — Wan 2.2 task-label and install-boundary refinements

The actual model catalog display label is `Text To Video` (space-separated); task normalization handles it as `video_generation`. For GGUF video models requiring stable-diffusion.cpp, Desktop shows **Requires stable-diffusion.cpp** and explains that MYAGENT does not currently manage installation, rather than offering a nonfunctional Install engine action. Commits: `51589423`, `9bd880ca`, `40896e13`. Local validation pending.


### Static review correction — Runtime catalog integrity guard

The unique-repository count guard now consistently expects 31 entries (`644a0a72`). Task normalization's whitespace/hyphen regular expression was corrected to match space-separated Hugging Face display labels (`af474173`). Local validation remains pending.


## 2026-11-29 — VG-01 baseline and preliminary upstream audit

VG-01 is now the active implementation focus. The repository baseline map and preliminary official-source matrix are recorded in `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`. Source review confirms: the registered Diffusers driver is CogVideoX T2V on Linux x86_64 CUDA only; the ComfyUI driver currently executes T2I only despite the broader catalog declaration; stable-diffusion.cpp has catalog identity but no MYAGENT video adapter or managed installer. The shared Runtime registry still exposes a generic generation protocol, and Chat assets remain image-only. Official upstream feature/platform statements are not treated as MYAGENT support evidence.

VG-01.0 remains open pending exact developer-local Mac hardware/OS/Python/accelerator facts and completion of the integration map. VG-01.1 is a preliminary audit only; exact pinned sources, dependency closures, licenses, provenance and host-specific operational evidence remain pending. No VG-01 tests, installation, model-backed generation or Chat delivery are claimed. See `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md` and issue #349.


## 2026-11-29 — VG-01 developer host facts and macOS candidate assessment

Developer-provided host output confirms MacBook Air Mac16,12 with Apple M4 (10-core), 16 GB unified memory, macOS 27.2.1, arm64, Metal 4 and project Python 3.14.6. PyTorch is absent from the active .venv, so MPS capability has not been tested. Do not modify that environment during candidate research.

ComfyUI is prioritized for a disposable, pinned macOS feasibility spike because official upstream installation documentation explicitly names Apple M1-M4 and Python 3.14. This is not a MYAGENT support claim: its current adapter remains Linux/CUDA T2I-only, and a fixed core-node video workflow, managed installation, exact model package, memory profile and offline smoke are still required. Diffusers remains conditional because its current driver hardcodes Linux/CUDA; stable-diffusion.cpp remains unproven on this host despite upstream Metal support. The 16 GB unified memory is not dedicated VRAM.

VG-01.0 host facts are now recorded, but integration tracing and trust/release boundary review remain open. VG-01.1 remains open pending pinned versions, dependency closure, licenses, provenance, install/update/removal policy and exact host smoke evidence. No tests or model-backed generation are claimed.

## 2026-11-29 — VG-01 host-target foundation validation

Developer-reported local macOS validation passed for the hardware-family-neutral Runtime target foundation: 28 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`. Apple Silicon M1/M2/M3/M4 with the same positive Metal probe share one host-family target; Intel macOS remains separate. This is not evidence of Diffusers/PyTorch installation, macOS video generation or Chat delivery. See `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — VG-01 signed Python wheelhouse provisioning source checkpoint

The signed Runtime Manifest v2 contract and candidate fingerprint now bind a CPython minor version plus a bounded, complete wheelhouse manifest. The existing managed installer verifies each wheel and installs the explicit wheel set offline into a new managed venv in private staging, then performs dependency and exact-version checks before inactive Registry publication. The active project `.venv` is not modified. Windows candidates fail closed until process-tree cancellation is supported there. Generic provisioning source-validation passed locally (108 focused unittests, Ruff, compileall and diff-check); actual engine wheelhouse installation and video execution remain unverified. See `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.


## 2026-11-29 — Ruff remediation: application intent test imports

A bounded source-only cleanup consolidated all test-local imports in `backend/tests/test_computer_use_application_intent.py` into its module-level import block. The change removes the 15 import-order findings associated with that file in the supplied historical Ruff report. No Ruff or pytest execution has been reported for this source revision; local validation remains pending. The 698-diagnostic JSON is a historical snapshot and must not be treated as the current count.


## 2026-11-29 — Computer Use application-intent test cleanup validated

The import-only cleanup in `backend/tests/test_computer_use_application_intent.py` is locally validated on exact `main` HEAD `b251f83ca6bf587a9fe2ecd86dc8ac916dc25cfd`: targeted Ruff passed and focused pytest passed (30 tests, 25 subtests). See `docs/history/VALIDATION_LOG.md`. This is file-scoped evidence, not a claim that the full Backend Ruff report is clean.


## 2026-11-29 — macOS Computer Use verification test lint cleanup

A bounded source-only cleanup in `backend/tests/test_macos_computer_use_verification.py` consolidated imports, replaced `timezone.utc` with `datetime.UTC`, and aliased the imported process manager to distinguish it from local test doubles. All 16 test methods remain. Source commit: `472f274daaa5539c91ac3dedf905c03379615f2a`. Developer-local Ruff and focused pytest validation are pending; no PASS is claimed.

## 2026-11-30 — ADR-080 CU-A Session Store validation checkpoint

Developer-reported local macOS validation for the Session Store directory-descriptor hardening: 53 focused tests passed in 0.45s with one non-blocking AnyIO `PytestRemovedIn10Warning`; targeted Ruff reported `All checks passed!`; targeted compileall and repository-root `git diff --check` completed without diagnostics. This validates only the focused Session Store/lifecycle/Provider-correlation regression slice. Live macOS TCC responsible-process attribution remains unproven. CU-A remains PARTIAL, CU-B remains BLOCKED, and ADR-080 E2E remains deferred until CU-A through CU-H and required dependencies are complete. See `docs/history/VALIDATION_LOG.md`, `docs/history/CHANGELOG.md` and `docs/roadmap/CURRENT_PHASE.md`.


## 2026-11-30 — Diffusers macOS arm64 CPython 3.14 wheelhouse builder (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/scripts/prepare_diffusers_macos_wheelhouse.py` with focused tests. It is a target-host release builder (Apple Silicon macOS, CPython 3.14.6+, macOS 15+), not an application downloader. It resolves the audited pinned roots with pip, accepts binary wheels only, verifies downloaded wheel bytes against the resolver report. Execution of downloaded wheels is disabled by default; an isolated offline venv / `pip check` / CogVideoX pipeline import / MPS availability smoke requires explicit post-review opt-in only (no generation test; video-export dependency review remains open). The optional torchvision root remains opt-in.

The output consists of a deterministic wheelhouse ZIP, exact hash lock, pip resolution report and audit JSON. It remains PyPI-metadata-only, unsigned and non-installable. Native dylib closure, full licenses/SBOM, provenance, signed probes, signed Manifest v2, trusted endpoint/replay configuration and application installation remain open. No MPS inference support is implied. Source commits: `4c40f4da823e7571a2225cdcac20f634127f78c3`, `05e6a62ea3639acc78e693e2fc731378d4ec004b`, `b79dc250697e48080cc019685d2f4ced0e26d743`, `31b922c444aec168d176a80fac0d8e3e7d697531`, `698fdfbaff2030861d2f397af360cbdc27577266`, `8bcfb4d9e7e91ac4667d8785dccbc61711e0e8f3`, `f132a0240d2a834dea80a1c2bd4439214e69fd21`, `adda9d88cfc5dd4878f0362b3577e5d150d63d52`, `f191f4ed710a29a4ad286e1d45e3a24257462932`, `a52b47700e5f22e9fbc1ba4efa8dda9650992966`, `291c0a99cb1ce3e2a497595756169b961f4dab62`; tests: `c48bae12fbc16bb9869e6a53646d7f9fa9eecdcc`, `8b45eef92e660067a2bdeac2f4dd671b240b132d`, `6810675b4e0895df81d531c31a81ca6e9ad40d90`, `0a7a3b6f67bfbdcece59cd29b48ab3cc78bf51bf`, `199a5fb7f5c9322198e599e7669663e4aae82f15`. Documentation commits are recorded in `docs/history/CHANGELOG.md`. Local validation and target-host build are pending.

## 2026-11-30 — Diffusers otool test-fixture correction

The developer-reported v2 supply-chain audit CLI generated reports for 49 packages and 66 Mach-O binaries. Its native and license review statuses remain `manual_review_required`; publisher identity is unverified, the report is unsigned and non-installable. The subsequent focused suite reported 17 passed / 2 failed because the two mocked `otool` fixtures contained literal backslash-`n` sequences rather than line breaks. Corrected the test fixtures only (commit `0b84ff8bbc710ccb60fe1158018f313cbc4ba591`); production parser unchanged. Local test/Ruff/compileall/diff-check rerun is pending. No offline installation, signing, acquisition enablement or CogVideoX MPS support is claimed.

## 2026-11-30 — Diffusers offline video-export smoke implementation (LOCAL VALIDATION PENDING)

The target-host wheelhouse builder's explicit disposable-venv smoke now covers the actual `diffusers.utils.export_to_video` helper using synthetic frames and validates a bounded MP4 output. This closes the prior gap where the smoke checked package installation, CogVideoX import and MPS availability but did not exercise the Python video-export path. The smoke remains opt-in and was not run; no inference, installable runtime, signed manifest, or MPS CogVideoX support is claimed. Source: `3e66e4d5d0687573cfdced7b6b496fa14504af2e`; tests: `829997ce5337410e0e7b6125373f9310fac19200`, `84bd621f8901191436dca04fe2724e94f3deda11`.

## 2026-11-30 — Diffusers focused validation checkpoint

Developer-reported focused builder tests passed (10 tests); targeted compileall and repository-root `git diff --check` completed without diagnostics. Targeted Ruff initially reported one `I001` import-order issue in the test module. Import order was corrected in commit `a39fc7ff0d41b49947c59cec363be9004a01066c`; Ruff rerun on the corrected HEAD remains pending. Validation details are recorded in `docs/history/VALIDATION_LOG.md`. This does not validate offline package installation, MP4 export on the target runtime, inference, native dependency closure, licensing, or publisher provenance.


## 2026-11-30 — Diffusers wheelhouse builder targeted Ruff revalidation (PASS)

Developer-local macOS Ruff rerun after the test import-order correction passed for `backend/scripts/prepare_diffusers_macos_wheelhouse.py` and `backend/tests/test_prepare_diffusers_macos_wheelhouse.py` (`All checks passed!`). This closes the targeted Ruff follow-up only; it is not a repository-wide lint result. The previously reported 10 focused unittest cases, compileall and diff-check remain recorded in the Validation Log. No offline installation smoke, actual MP4 export in the disposable environment, inference, supply-chain/license/native review approval, publisher identity verification, signing or installable Runtime is claimed. Canonical evidence: `docs/history/VALIDATION_LOG.md`; history: `docs/history/CHANGELOG.md`.


## 2026-11-30 — Diffusers offline wheelhouse SBOM dependency graph

Continued the Diffusers macOS arm64 CPython 3.14 release pipeline by adding resolver-bound SPDX dependency relationships to the wheelhouse audit. Active PEP 508 dependencies, target-host markers and transitive extras are evaluated; missing/incompatible dependencies, orphan wheels, direct-URL dependencies and incomplete root declarations fail closed. Builder dependency metadata is cross-checked against the pip resolver report.

Source and regression tests are committed; developer-local validation is pending. This does not authorize offline package execution, application acquisition, signing or installation. Native dependency, license, publisher provenance, release-owner probe and trust/replay gates remain open. The Runtime remains unsigned/non-installable; CogVideoX MPS execution remains unsupported/unproven. See `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`, `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Diffusers install-time host policy validation (FOCUSED PASS)

Runtime Manifest v2 installation now independently checks the actual host immediately before Diffusers artifact download. macOS eligibility requires Apple Silicon, macOS 15+ and a positive Metal capability probe; Linux eligibility requires x86_64 and verified NVIDIA device/memory evidence. Unsupported target tuples or inconclusive probes fail closed. This is package-install eligibility, not a claim of CogVideoX/MPS inference support.

Developer-reported local validation: 71 focused unittests passed; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` completed without diagnostics. See `docs/history/VALIDATION_LOG.md` for commands and evidence provenance. Diffusers remains unsigned/non-installable until native dependency and license review, publisher/provenance assessment, signed probes, external signing and trust/replay provisioning are complete. No offline install or model inference is claimed.

## 2026-11-30 — ADR-080 CU-B concrete Provider adapter pair registry (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added a closed `ProviderToolAdapterRegistry` that binds the OpenAI Chat Completions request projector to its matching response decoder and the Ollama Chat request projector to its matching response decoder. Binding construction accepts only the exact reviewed concrete pairs; unknown IDs, mismatched pairs, duplicate IDs, mutable binding collections and Session capability adapter-identity drift fail closed. Capability-based resolution requires the negotiated adapter ID to equal the Session-bound lease adapter ID.

This is a composition/allowlist primitive only. It does not select Provider configuration, perform capability discovery or network transport, wire TaskRunner/ProviderBridge, admit Tool Calls, dispatch Tools, create Operations, authorize Actions or access Workspace. No provider-specific live call is made. Regression source covers the closed pair catalogue and fail-closed conditions.

Scope: `backend/agent/computer_use/provider_tool_adapter_bindings.py`, `backend/tests/test_provider_tool_adapter_bindings.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use runtime, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; TaskRunner/Provider transport integration and trusted dispatch remain open.

## 2026-11-30 — ADR-080 CU-B Provider Tool transport declaration immutability

ProviderToolTransportRequest now snapshots Provider-facing declarations as bounded canonical JSON bytes at construction. Its public declaration accessor and wire projection return fresh objects, so mutations to the caller's input, a retrieved declaration, or a previous wire payload cannot alter the transport request. Construction rejects non-JSON values, non-string object keys, non-finite numbers, excessive nesting, more than 64 declarations, and payloads above 256 KiB. Added focused regression source in backend/tests/test_provider_tool_transport_request.py.

This is transport-payload integrity hardening only. It does not compose capability discovery, enable Provider transport, dispatch Tools, create Operations, authorize Actions, or access Workspace. Tests and static validation were NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — ADR-080 CU-B trusted Provider capability profile resolution

Added `ProviderToolCapabilityProfileResolver`. It resolves a trusted capability ceiling only when the exact Session destination still matches an enabled API/Local `DynamicHTTPProvider`, its immutable Provider/Model fingerprint, and an explicitly configured adapter from the closed OpenAI Chat Completions / Ollama Chat request-response pair registry. The profile's Tool names and schema versions come exclusively from the Backend-owned closed Tool Schema Registry; Provider configuration cannot add Tool names. Empty Registry remains an empty profile. Runtime-definition drift, ambiguous Model configuration, disabled/non-dynamic Providers, stale destination fingerprints and unsupported adapters fail closed.

This is trusted profile resolution only. It does not perform a remote Provider capability handshake, create a Session capability lease, send Tool declarations, wire TaskRunner/ProviderBridge, admit/dispatch Tools, create Operations, authorize Actions or access Workspace. Added regression source in `backend/tests/test_provider_tool_capability_profile_resolver.py`.

Source commit: `e5367caa881eb1711dd7a49d157095a451344201`; regression source commit: `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operations or E2E were executed. No PASS is claimed.


## 2026-11-30 — ADR-080 CU-B Session-bound capability negotiation composition

Added a discovery-adapter allowlist and Session-bound negotiation service. The service composes trusted profile resolution with the reviewed transport catalogue, performs the injected asynchronous discovery handshake, then re-reads the durable Session and rejects stale revision or destination changes. This is descriptive in-memory capability state only; no concrete remote discovery adapter or production RequestWorker/ProviderBridge wiring is present. Regression source is committed; validation was NOT RUN by request and no PASS is claimed. CU-B remains partial.


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion

Capability negotiation now brackets asynchronous discovery with the RequestStateManager cancellation/deadline/identity fence. It checks the exact Request/Conversation/Provider/Model/fingerprint binding before and after discovery, then re-reads and validates the durable Session while the Request fence is held. Network I/O remains outside the lock. Regression source added for cancellation during discovery; validation NOT RUN by explicit request, no PASS claimed. Concrete discovery adapters and production RequestWorker/ProviderBridge wiring remain open.


### 2026-11-30 — Semantic classifier import-spacing follow-up

Applied the exact Ruff `I001` diff supplied by the developer: removed one extra blank line between the `get_all_providers` import and `_logger` in `backend/agent/semantic/nlu.py` (commit `0ee9ef13d1cb3b300a3c96d0d4ff156da0434e14`). The previously reported focused pytest (5 passed, 2 subtests) and compileall/diff-check results predate this final whitespace-only source commit. Latest Ruff and regression rerun are pending; do not claim final clean validation until reported.


### 2026-11-30 — ChatGPT outbound prompt mismatch diagnostics

The Desktop WebView Fetch probe now distinguishes invalid JSON from parsed JSON that does not contain the exact original Stage-A prompt, and emits bounded metadata only: body source, parse status, expected prompt character count, visited string count and longest string length. The exact-match fail-closed gate is unchanged. No prompt, request body, object keys, hashes, cookies or tokens are logged. Source commits: `6834b8cb6ca839d94807b08cca2e6fd7a8039b34`, `fcc3cc41cbc229f70f037c3c72973707b8f95c92`. Local Flutter validation and live macOS E2E remain pending; see `docs/protocols/SEMANTIC_REQUEST_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Provider output-only request contract update

Generic requests bypass Provider-backed semantic classification. ProviderBridge sends the original request with an output-only contract, without embedding internal interaction labels in prompt text. Explicit local project admission remains unchanged. Provider output remains untrusted and all Workspace mutation continues through ActionProtocol → ActionValidator → ActionExecutor. See docs/protocols/PROVIDER_CONTRACT.md, docs/protocols/SEMANTIC_REQUEST_CONTRACT.md, docs/history/CHANGELOG.md and docs/history/VALIDATION_LOG.md. Local validation and live WebView E2E are pending; no PASS is claimed.


## 2026-12-01 — Per-wheel Diffusers structural security review (SOURCE + REGRESSION; VALIDATION PENDING)

Added a review-only structural inspector for each exact wheel in the Diffusers macOS ARM64 CPython 3.14 wheelhouse. It binds the existing archive, builder audit and Trust Decision report; verifies nested wheel metadata, tags and RECORD digests; and surfaces native binaries, startup hooks, scripts and entry points for a prioritized human-review queue. This is not source-code analysis or malware detection. All 49 wheels remain pending manual review; no security approval, installation or Runtime activation is granted. Local validation and the real wheelhouse scan remain pending. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.


## 2026-12-01 — Diffusers macOS offline installation plan recorded

The canonical six-batch implementation contract is `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`. It covers the offline bundle contract, macOS bundle builder, managed offline Runtime installer, Consent/API/Desktop integration, real macOS acceptance, and a separate MPS inference follow-on. Initial target is Apple Silicon arm64 / CPython 3.14. The existing macOS sandbox failure remains a security blocker; no unsandboxed fallback is authorized. This is a plan-only documentation update: no implementation or new validation was performed.



## 2026-12-01 — Diffusers Offline Release Bundle Contract (Batch 1 source committed; validation pending)

Added the v1 offline release manifest contract and focused regression tests. The manifest binds the fixed macOS arm64 / Metal-intent / CPython 3.14 / cp314 target, exact Diffusers root versions, lock-file size and SHA-256, canonical wheel inventory, wheel tags and active dependency closure. Its deterministic SHA-256 fingerprint excludes only the fingerprint field itself; a separate candidate identity is derived from local manifest data without a PyPI resolver. The online PyPI wheelhouse contract remains unchanged. The field-level contract is documented at docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md.

Source/test commits: a119b036bd67bafea3df7c567d27799dd12f2a26, 3ccecb24a00ec1e5d8bdad1417a53190a937aed6, b11fab422dcb04c3983578efad48278785f24d70, 70e1ee2ca1be20bdb645c1be5fed13e67d9bb50f, c0cdbc01ec787052ea21edfcaf43676493d8c690; protocol documentation commit: c4784c5a8d800c76066166c87b17ffe30439d399.

This is source and test authoring only. No local pytest, Ruff, compileall, diff-check, builder run, archive byte verification, installation, or macOS runtime validation was performed in this execution. Batch 1 is not declared PASS; developer-local validation is required.


## 2026-12-01 — ADR-080 CU-E verify Request terminalization after Session admission failure (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner now checks the parent Request transition after Task-level Session creation fails. It reports computer_use_session_admission_terminalization_rejected when the transition returns false and computer_use_session_admission_state_unavailable when it raises; both set request_terminalized=false and return before Worker admission. Exception/traceback logging was replaced with Request-ID/exception-type diagnostics. Two regression cases were added. This is not a RequestStore/SessionStore transaction and does not guarantee orphan-Session repair after a partially durable SessionStore.create failure.

Source commits: ae512d41170e4fda5f6d305692577a625814873f, 5fc9a661ac6bf41d97987b191011f9e2465e0718.
Regression commits: 9b622d6aeba758b7a0aead41f4150805e64bdda4, 47e4df9ff4a53d09cb44940474cbf97c03099e55.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E recover interrupted Task-level Session admission (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager startup recovery now fails a created Request only when its complete persisted identity proves Task-level Computer Use admission: exact Request ID, conversation ID, Provider ID, Model ID and lowercase SHA-256 Provider fingerprint. The live Request is re-read under the admission/cancellation lock before the transition. It is failed with reason computer_use_session_admission_interrupted; the existing terminal callback reconciles the matching Session event ledger and preserves any active Operation reconciliation fence. Ordinary Requests and local-chat created Requests without Task-level binding remain unchanged.

Source commits: 5073eafbfedb34a787871ed287e2246606fc04ee, fb0e09f2488ff772cc3ae106817d3ff4ebf6d152.
Regression commit: 8d2a10569fef8af9c2fd3bcd0fe2328755ee2a91.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E isolate malformed startup recovery candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.recover_interrupted_requests no longer deep-copies the entire Request map in one operation. Each candidate is independently validated and copied under the admission lock; invalid Request IDs, non-dictionary states, key/state identity mismatches and ordinary copy failures are logged using metadata-only diagnostics and skipped. Before terminalization, the live Request ID and observed status are revalidated under the same lock. A regression case verifies that an uncopyable/non-dictionary record cannot block recovery of a separate interrupted Task-level Request.

Source commits: dfa0110e81d40de14c4700c922d0703c846530bb, f8815c2102aa057a546f1c12cfc9cdceedd5e342.
Regression commit: 62e5fc23c3da3436c2c3551404217c4eb675c777.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E isolate startup Recovery persistence failures (SOURCE + REGRESSION; VALIDATION NOT RUN)

Request startup recovery now isolates RequestStore persistence failures per candidate. If save raises, Backend reads back the exact Request record and confirms Request ID, target status, update timestamp and recovery reason before treating a post-replace transition as committed. If read-back does not prove the transition, the candidate remains unchanged in memory and terminal cleanup is not invoked; independent Requests continue. An uncertain durable-completion write is not followed by a contradictory interrupted-failure transition. Metadata-only diagnostics are retained.

Source commit: ba172a672e94eaa42a502cd7c862413a1d31275d.
Regression commits: f7ff7548648aff0b1137ad2260216ef21c637260, 44d3df65c69baf15dd77eda369a6d326e3238c18. Three cases cover pre-replace save failure, post-replace confirmation, and uncertain completion persistence without failure downgrade.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Batch 3 archive verification slice (FOCUSED TESTS + RUFF PASS)

Added a read-only verifier for transferred Diffusers release ZIPs. It validates the detached archive checksum, exact ZIP inventory, safe member paths/types, v1 manifest contract/fingerprint, lock bytes and wheel digests without extraction or package execution. It does not create a Managed Runtime, invoke pip, import packages, publish Registry state or activate a Runtime. Developer-reported local pytest: 6 passed; targeted Ruff: all checks passed. `compileall` for the verifier source and `git diff --check` passed before the final test-only lint cleanup and were not rerun afterward. This is a focused verifier validation result, not an installer or installability PASS. The existing macOS process-isolation blocker remains unresolved. See `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.


## 2026-12-01 — Diffusers offline Runtime candidate identity (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Added an offline-only Runtime candidate derived from a verified transferred bundle. Candidate construction re-verifies the archive checksum and exact bundle identity, then fingerprints the target, CPython version, archive digest/size, bundle fingerprint and sorted wheel inventory. The candidate uses `source_kind=offline_bundle`, is not interchangeable with the PyPI-bound candidate, and remains `installable=false`. No installation, package execution, Registry publication or Runtime activation is introduced. Focused local pytest/Ruff/compileall/diff-check are pending; no PASS is claimed.

## 2026-12-01 — Diffusers Batch 3 offline candidate focused validation

Recorded developer-local focused validation for the read-only transferred-bundle verifier and dedicated offline candidate identity: 9 pytest tests passed with 2 warnings; targeted Ruff passed after import-order correction commit `3d10746d3eed8f80ea5b0cd5d203604fe5d58b07`; compileall and `git diff --check` completed without reported diagnostics. PASS applies only to this verifier/candidate slice. The candidate remains non-installable; publisher identity/signature remain unverified; no pip execution, package installation, Registry publication, Runtime activation or MPS inference is claimed. Managed installer integration remains blocked until a supported macOS process-isolation boundary is available.

---

## 2026-12-01 — Diffusers Batch 3 macOS isolation primitive

Added a dedicated fail-closed macOS Seatbelt runner and focused tests. The runner uses a deny-by-default profile, denies network access, limits writes to private staging, restricts reads to system and selected Python runtime roots, and requires a successful sandboxed `/usr/bin/true` preflight before package-controlled commands. It is not yet wired into `RuntimeManifestV2Installer`; no offline install or Registry publication is enabled. Local validation is pending and the known target-host sandbox SIGABRT remains a blocker.

---


## CPC-001 Batch 4 focused Flutter validation — 2026-12-01

The developer-reported command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` completed successfully with `00:01 +54: All tests passed!`. The result covers only the two named focused test files after the nullable metadata fix. It does not prove provider-specific live DOM selectors, real image extraction, full Desktop/Backend integration, or live WebView E2E. Those remain deferred until all CPC batches are implemented and integrated acceptance is run. See `docs/history/VALIDATION_LOG.md`.


### CPC-001 Batch 4 all-provider request correlation test

Added a source-level Flutter matrix for all five cloud WebView Providers (short and canonical IDs), asserting execution/planning admission, retired-mode rejection and exact request-ID capture correlation. Commit: `2fa262442e78e4eeb7e9a604b8fa19b856bde137`. The test was added after the reported 54-test run and therefore still requires a local rerun. It does not constitute live WebView E2E evidence.


### CPC-001 Batch 4 updated Flutter validation — PASS

The updated command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` completed with `00:01 +55: All tests passed!`, including the all-five-provider short/canonical ID contract matrix. This validates the two focused test files only and does not claim live WebView E2E or full Desktop/Backend integration. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-01 — Diffusers Batch 3 Managed Offline Runtime Installer source integration

Added `RuntimeManifestV2Installer.install_diffusers_offline_bundle()`, which accepts only the offline-specific candidate and transferred archive. It revalidates the archive, extracts only declared wheels into owned staging with size/SHA-256 checks, runs venv/pip/check/import/MPS commands exclusively through the network-denying macOS Seatbelt runner, and uses the existing managed Runtime publication/recovery/Registry lifecycle. The new Registry `offline_bundle` source kind records bundle fingerprint and archive digest/size without fabricating PyPI provenance. Regression tests cover candidate drift, fail-closed sandbox preflight and Registry provenance round-trip. Local validation is pending; the known host `sandbox-exec` SIGABRT still blocks real installation. No security approval, publisher identity, Runtime activation or inference is claimed.

---

**Implementation commit anchors:** Managed installer `fd7d9f6b9ca249a4c761de122cf6fe73491644b2`; isolation runner `35508307cd50e4b6974a4c8476bf2b2481efb719`; Registry provenance `e3cf0a08afd33aa75ea899b9589c0934f65ab850`. Follow-up hardening/test commits and validation commands are recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-12-01 — Diffusers Batch 3 managed offline installer validation

Developer-reported local focused suite: **76 passed, 2 warnings, 15 subtests passed** across offline candidate/verifier/sandbox/installer, Runtime Registry and managed installer tests. Targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics. The target-host Seatbelt preflight was then executed and failed with `diffusers_offline_isolation_preflight_failed`. Consequently the Batch 3 source/test slice is validated, but real package installation remains blocked. No network-isolation bypass or unsandboxed fallback is allowed; Runtime activation, publisher identity, signature, security approval and MPS inference remain unverified.

## CPC-001 Batch 4 validation update — 2026-12-01

Developer-reported macOS focused Desktop validation:
`flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart`
Result: `00:01 +57: All tests passed!` This run follows the Provider-scoped assistant response extraction and selector regression changes and supersedes the earlier 56-test report. It validates only the two named focused test files. Provider live DOM compatibility, actual image-byte capture, Backend API tests and integrated/live WebView E2E remain pending; Batch 4 remains PARTIAL. Dependency resolution reported 22 newer versions incompatible with existing constraints; no dependency changes were made.


## 2026-12-01 — Diffusers Batch 3 managed installer validation update (77 TESTS PASS; SEATBELT BLOCKED)

Developer-reported local validation on macOS Apple Silicon / CPython 3.14.6: the six focused pytest files completed with **77 passed, 2 warnings, 15 subtests passed**. Targeted Ruff reported **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics. The actual Seatbelt preflight still fails with `diffusers_offline_isolation_preflight_failed`, return code `-6`, signal `SIGABRT`. This updates the earlier 76-test report and confirms that the diagnostic propagation added in commits `848ef6075d83de0e512bcffce7f299ae144eae68` and `c1a5e4cc4c09a1561fe2f3462d684ed9658eab78` is observable. Focused source/test validation is PASS; real installation, package execution, Runtime publication/activation and inference remain BLOCKED/NOT VERIFIED. No unsandboxed fallback or network-denial relaxation is permitted.


## 2026-12-01 — ADR-080 CU-E startup Request snapshot identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.snapshot_requests` to reject invalid Request-store keys, unreadable embedded Request IDs and key/state identity mismatches before copying or returning a recovery candidate. Failures are isolated per candidate with metadata-only diagnostics; independent valid snapshots continue. Regression source covers all three rejection cases. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 exact assistant-node capture provenance (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

The generated-image capture path now binds asynchronous media retrieval to the exact completion-probe object and assistant DOM node selected at capture start. Request ID, integral generation, probe identity, source-node identity and connectivity are rechecked during retrieval and before capture completion; Desktop rejects final metadata unless all provenance assertions hold. The completion observer also restarts its stability interval when the selected assistant node changes, even if replacement content is identical. Backend regression coverage now proves that a late upload for a tombstoned cancellation generation is rejected. Source commits: `5e7ca5853f902472281c82cc26423e1d2b5bb77d`, `156745fcdb98df8cfc57d4a4647b3ea7c928243d`; tests: `01d30e723d140eec1817a390d8d0bfe2a95b8d33`, `b49a62e9bede79f0a65962d7f31b9dbb408ff5dd`, `e426d17b03db5afc7939325c435c71fae6f64ecd`. Validation after this follow-up is pending; the previous 57-test Flutter result predates these changes. Live WebView E2E remains deferred; Batch 4 remains PARTIAL.


### CPC-001 Batch 4 per-chunk provenance update

Desktop revalidates exact Request/generation, capture completion, probe object, assistant node identity/connectivity and stable idle controls for every Base64 chunk, then performs a final provenance check before consuming capture buffers. Source commit: `2d39f70e9e39dbb8fd4b7a44223ab6f9df109cec`. Validation after this change is pending; Batch 4 remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E built-in Request snapshot identity types (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup Request snapshot identity checks to require exact built-in string types for the Request-store key and embedded `request_id`. The embedded identity is type-checked before equality, preventing arbitrary objects or string subclasses from executing custom comparison behavior during recovery enumeration. Added regression source with a comparison-raising identity object. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `658badb07edca52a51bc6ce4e20036f9477ea2da`.
Regression commit: `a93bb159cfbf682235b62f386afd3ce9f909ac4b`.


## 2026-12-01 — Diffusers Batch 3 cancellation cleanup regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime` in `backend/tests/test_diffusers_offline_runtime_installer.py`. It seeds an existing active offline-bundle Runtime, cancels at the first staging checkpoint, and asserts that sandbox preflight/payload process launch do not occur, the Registry remains unchanged, and owned staging is cleaned. Commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

Validation has not been run after this addition. The prior 77-test PASS predates this regression. macOS Seatbelt preflight remains blocked with SIGABRT (-6); real install and package execution remain blocked. Do not bypass network denial or use an unsandboxed fallback.


## 2026-12-01 — Diffusers Batch 3 cancellation cleanup regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime` in `backend/tests/test_diffusers_offline_runtime_installer.py`. It seeds an existing active offline-bundle Runtime, cancels at the first staging checkpoint, and asserts that sandbox preflight/payload process launch do not occur, the Registry remains unchanged, and owned staging is cleaned. Commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

Validation has not been run after this addition. The prior 77-test PASS predates this regression. macOS Seatbelt preflight remains blocked with SIGABRT (-6); real install and package execution remain blocked. Do not bypass network denial or use an unsandboxed fallback.



## 2026-12-01 — ADR-080 CU-E feedback-resume built-in snapshot fence

The central feedback-resume entry now rejects custom Request and Session mapping subclasses before field access or event-ledger inspection. The final Worker Session guard independently requires an exact built-in dictionary, preserving the queued claim and fail-closed Request behavior when proof is malformed. Session resource-budget metadata is type-fenced before comparison. Regression source committed; no tests or static validation run by explicit user instruction. CU-E remains PARTIAL.

Source commits: `581907f7b26f6380aeb5eead0e77a95ba5e1deef`, `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`; regression: `466296c85d382005837bc7ae7619732647bdf456`.


## 2026-12-01 — ADR-080 CU-E bounded canonical feedback JSON tree

The digest-bound Operation-feedback and approval-rejection validators now require exact built-in JSON trees before field access and digest comparison. Custom nested mappings/lists/scalars, non-string keys, cycles and structures exceeding the depth/node bounds fail closed. Regression source committed. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source: 1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b; regressions: 2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E approval-rejection retry exact-ledger type fence

Latest implementation update: `backend/api/computer_use_approvals.py::_has_durable_approval_rejection_event` now requires exact built-in Request/Session/event/payload dictionaries and a built-in list ledger, validates the complete ledger before accepting a match, and type-fences immutable binding and ApprovalDecided candidate values before equality. Regression source added in `backend/tests/test_computer_use_operation_api.py`.

Source commit: `b07730887ccb1fba507fd673cf0f64b6b2dd380f`; regression commit: `e6b8fd8447b8d3370a5ee868bb83a0a13a19829c`. Tests and static validation were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.


## 2026-12-01 — ADR-080 CU-E complete feedback-candidate validation

Latest implementation update: `backend/agent/task_runner.py` now uses one shared complete-ledger selector for live feedback resume and startup recovery. Every candidate's Operation identity, event-specific status/decision/digest, feedback dictionary and outcome type is checked before selecting the latest event; malformed older candidates cannot be hidden by a newer valid event. Startup rejects the malformed Request candidate without stopping independent recovery. The approval retry helper additionally verifies that both the Request snapshot and returned Session match the exact caller Request ID.

Source commits: `e1c2ef62c824b9e78f682185c8e77ed9b3185261`, `bc69edc1dcf0f5834185fc3fc273279728921157`; regression: `a7b14ac4e5d298f1b32360406a9884b025ce1140`. Tests/static validation NOT RUN by explicit instruction. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E feedback source and reconciliation proof hardening

Latest implementation update: operation_feedback.py now validates exact built-in Session/Operation source snapshots as bounded canonical JSON trees before building verified or approval-rejection feedback. Replay validators independently fence Session snapshots and Operation identity/status/digest arguments. session_lifecycle.py now validates Request/Operation/fresh Session snapshots and the complete prior Session event ledger before cross-store terminal Operation reconciliation accepts OperationVerified/Reconciled evidence.

Source commits: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df; regression commits: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945. Tests and static validation NOT RUN by explicit instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E terminal Request reconciliation identity fence

The shared Request/Session binding assertion now rejects mapping subclasses and requires exact built-in strings for immutable binding fields. Terminal Request-to-Session reconciliation validates bounded Request and fresh Session snapshots before lifecycle reads or Session event writes; active Operation identity is type-fenced before reconciliation. Source commit: cca24399e93ded3a0425716a2a0d51cefce36b62; regression: 20793cae1a0f61c94a6cab95d616b16f3d5933e2. Tests/static validation NOT RUN by explicit instruction; CU-E remains PARTIAL.


## 2026-12-01 — Diffusers Batch 3 macOS Seatbelt loader compatibility follow-up

The target-host diagnostic on macOS 27.2.1 / CPython 3.14.6 demonstrated that the old restricted-read profile aborts /usr/bin/true, while a diagnostic profile with explicit system read roots and executable-mapping permissions returns 0. The production sandbox profile now includes the tested narrow system configuration/metadata read roots, root-vnode existence permission, and file-map-executable for system frameworks and /usr/lib. The blanket diagnostic rule (allow file-read* (subpath "/")) was deliberately excluded. Deny-by-default, deny-network and staging-only writes remain unchanged.

Source commits: 0cb41e8242103ccffd443849acf505885c7192a1, 2bef3994d62ae12095af64a2322c7dc9670c239c; regression: 9f466f8be5c4150eb29d00e18bb3fba0bb301aef. Local validation and the actual production preflight rerun are pending. The diagnostic only launched /usr/bin/true; host/staging Python, pip, package installation, Registry activation and MPS inference are not verified. Batch 3 remains PARTIAL/BLOCKED pending validation and separate human wheel security/publisher review.

## 2026-12-01 — Diffusers Seatbelt bounded diagnostics and macOS integration regression

Added opt-in bounded stderr capture and subprocess exit/signal diagnostics to the offline sandbox runner. Added a macOS-only regression that creates a copied venv and executes its interpreter under the production Seatbelt policy. Local validation of these latest changes is pending; Batch 3 remains PARTIAL/BLOCKED. No install, Registry activation or MPS inference is claimed.

Source: `5aeac291be7db54ed54708d8e9b259825ab1d252`, `154fdce63e2e0a319dbc302044a31059fcdf2eda`. Tests: `5cb8833ffd7da3b4f18b1aed8ef0cec0ce3cd5b1`, `aea465f5f4f2b4f46aff43330dc3fddcb90c10dc`, `7015abe5bd91a527e613a8ea5e034f8a25f22911`, `3d461a7029f9dcaf252270a71d7dda4fcdce1cb5`.

## 2026-12-01 — macOS Seatbelt executable mapping correction

The host integration test reported `sandbox-exec` exit 71 (`Operation not permitted`) when executing the host virtualenv Python. The profile now grants executable mapping only to the exact host interpreter launcher/realpath and executables inside the private staging directory; narrowly scoped read rules cover launcher traversal. Regression assertions were added. Local validation is pending; Batch 3 remains PARTIAL/BLOCKED.

Commits: `8570b8e5717af2d0e1a8a238a9245c3ea90911f5`, `5e84305777b338e2d35337508f5bbf14e5f83b5b`, `665607e08eca450f3b975814b4a486b74465c2b0`.



## 2026-12-01 — ADR-080 CU-E Session lifecycle scalar proof fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

The CU-E feedback Session admission boundaries now require exact built-in lifecycle scalar types before comparison. Details and contract amendment: [Session Contract](docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md), [Validation Log](docs/history/VALIDATION_LOG.md). Implementation: `backend/agent/task_runner.py`; regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`. Source commits: `d9d1ed08c89f248e8f29e1eb4b318d2435f71880`, `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``; regression: `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`. Validation NOT RUN; CU-E remains PARTIAL.



## 2026-12-01 — Project/Conversation context ownership isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

ExecutionEngine now resolves durable ProjectContext by Project ID rather than reusing the default ProjectContext across projects. Response-only CHAT/QUESTION requests do not create or update Project task-history entries and do not return unrelated Project context; prior-turn context remains bound to the explicit Conversation ID. The production global ContextEventListener subscription was removed to prevent Provider/action events from unrelated requests being written into the default Project context. Provider/action metadata is recorded at the project-scoped execution boundary. Added regression source for cross-project context isolation and single-/multi-Provider Chat exclusion. Local Backend validation has not been run; no PASS is claimed. Existing default-project data is preserved without migration or deletion. See ADR in docs/03_ARCHITECTURE_DECISIONS.md and docs/backend/CONVERSATION_MEMORY_CONTRACT.md.

## 2026-12-02 — ADR-080 CU-E startup terminal snapshot retry retention (SOURCE + REGRESSION; VALIDATION NOT RUN)

Startup Request snapshot enumeration now retains eligible terminal Computer Use Request IDs for the existing in-process cleanup retry sweep when an individual initial deep-copy fails. The candidate remains unchanged and is not sent to cross-store cleanup during that pass; independent Requests continue. Implementation: `backend/agent/core/request_state.py`; regression source: `backend/tests/test_request_state_response_contract.py`. Source commit: `25eb26babdac6914b2835c7f2027faa3cd911c48`; regression commit: `e5164c8470d681207573a4f331b2c4d5a6edf7ec`. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL. Details: [Session Contract](docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md), [ADR-080](docs/03_ARCHITECTURE_DECISIONS.md), [Validation Log](docs/history/VALIDATION_LOG.md).



## 2026-12-02 — Diffusers Seatbelt configured Python alias follow-up

The target-host diagnostics showed that `sys._base_executable` resolves into Homebrew Cellar while CPython's configured executable alias under `sysconfig.BINDIR` resolves through Homebrew `opt` to that same binary. The sandbox now grants only the exact configured alias when strict resolution proves identity with the verified base executable; metadata traversal remains metadata-only and no Homebrew subtree read is allowed.

Source: `4e27bac85f32f71daa94dd298e9a11a7ed090d0f`. Regression: `e2ecdb1342860006b6037a95c5a4c743925e62cd`. Local validation pending; prior test result remains 1 failed / 11 passed. No PASS or install claim.


---

## 2026-12-02 — Diffusers Seatbelt exact Homebrew opt/bin alias follow-up (SOURCE + REGRESSION; VALIDATION PENDING)

Developer diagnostics confirmed that the EPERM path `/opt/homebrew/opt/python@3.14/bin/python3.14` is a symlink whose strict target equals the verified Homebrew Cellar `sys._base_executable`. The runner now derives this exact formula-prefix/bin alias only for the expected CPython framework layout, requires a symlink and strict target equality, and adds exact-file read/metadata/executable-mapping plus metadata-only ancestor and symlink-vnode permissions. No broad Homebrew subtree grant or unsandboxed fallback is added.

Implementation: `backend/agent/inference/diffusers_offline_sandbox.py`; source commit `be863e241a462134df68a88c8da4563826ac487d`.
Regression: `backend/tests/test_diffusers_offline_sandbox.py`; test commit `aef1bb7784745a3ea4ffb81a24fe036978a2c53b`.

Validation after these commits: NOT RUN. The previous developer-local run remains 1 failed, 12 passed, 1 warning. Diffusers Batch 3 remains PARTIAL/BLOCKED; no offline installation, Registry activation or MPS inference is claimed.


## 2026-12-02 — ADR-080 CU-F scope and approval decision

CU-F is the next single implementation Batch: Workspace Agent Integration through the independent Local Agent boundary. Its fixed Tool surface is inspect_workspace, read_workspace_file, propose_workspace_changes, execute_workspace_action and run_workspace_tests. Every Workspace mutation and every test/process execution requires a separate explicit, immutable Operation approval; Computer Use UI approval does not grant Workspace authority. All execution must reuse ActionProtocol → ActionValidator → ActionExecutor and the existing ProcessManager policy. Direct Provider filesystem/shell/process access is prohibited. See docs/roadmap/CURRENT_PHASE.md and docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md.


## 2026-12-02 — Conversation-owned context routing Ruff follow-up

The developer reran the focused RequestWorker/ExecutionEngine context unittest selection: 8 tests passed. The same run's targeted Ruff check found two remaining findings in `backend/agent/execution/request_worker.py` (I001 import formatting and UP041 timeout alias). Both were fixed in source commit `a6f822995509fc2c6dfa183e45d20e753effe117`. The post-fix Ruff and behavioral reruns are still pending; see [Validation Log](docs/history/VALIDATION_LOG.md). Do not mark the wider backend or E2E scope complete.


## 2026-12-02 — Conversation-owned context routing focused validation PASS

Developer reran the focused RequestWorker/ExecutionEngine context regression selection after the Ruff follow-up. Result: 8/8 unittests passed and targeted Ruff reported `All checks passed!`. This closes the focused test/lint validation for Conversation-scoped ProjectContext suppression while preserving normal execution, plus Project-context isolation/deletion and response-only exclusion. It does not claim full backend or Desktop E2E acceptance. Exact commands and evidence boundary are recorded in [Validation Log](docs/history/VALIDATION_LOG.md).


## 2026-12-02 — Batch 3 CPython packaging source slice (VALIDATION NOT RUN)

`backend/scripts/package_macos_backend.sh` now includes source logic to acquire the pinned PBS 20261124 CPython 3.14.10 ARM64 install-only asset, verify exact size and SHA-256, reject unsafe tar paths/types/links, extract to fresh staging, preserve runtime notices and write provenance. Source commit: `b5874714e1b3dfc4618864ff1ca23d48954b6fa4; link-target hardening 2494d268aaefeda5de793be9455952ca6f19d493; bounded tar-reader 7eec7b8a8cb5a3459086dae4fb2b47aa35e68366; executable-mode correction a6ed4140c6f2aef01de37acba59d8c1fccbbaea3`. No local shell/archive/Xcode/signing validation has been run for this change. XPC service/worker and Backend bridge are not implemented; Batch 3 remains PARTIAL/BLOCKED, and installation/Registry activation/MPS inference remain unclaimed.


## 2026-12-02 — ADR-080 CU-F read-only Workspace Tool source slice

Added the first bounded CU-F implementation slice on `main`: `inspect_workspace` and `read_workspace_file` are registered and routed through trusted Local Agent handlers. New Task-level Computer Use Sessions bind the active Workspace identity outside the Request admission lock. The handlers enforce exact Session/Request/Provider/Model correlation, deadline/cancellation checks before and after observation, no-follow path containment, regular-file validation, strict UTF-8 and bounded outputs.

This is not CU-F completion. `propose_workspace_changes` is registered for proposal/approval only. `execute_workspace_action` and `run_workspace_tests` remain unregistered until the exact-digest claim is integrated with live Request/Session/deadline guards, cross-process exclusion, startup recovery and the existing ActionProtocol/ActionValidator/ActionExecutor/ProcessManager execution path. Tests and validation NOT RUN by explicit instruction; no PASS is claimed.


## 2026-12-02 — ADR-080 CU-F independent Workspace proposal/approval source slice

The production Provider Tool Registry now includes `propose_workspace_changes`. Its trusted handler canonicalizes bounded Workspace mutation Actions with ActionProtocol and persists a separate immutable Workspace Operation bound to Request/Session/Conversation/Provider/Model, Workspace identity, policy fingerprint, exact Action parameters, paths and deadline. A distinct authenticated Desktop decision endpoint records exact-digest approval/rejection; terminal Request cancellation invalidates pending/approved proposals.

This is a partial source implementation only. `execute_workspace_action` and `run_workspace_tests` remain unregistered; no Workspace mutation or process execution is enabled. Tests and validation NOT RUN by explicit instruction; no PASS is claimed.

## 2026-12-02 — ADR-080 CU-F Workspace Operation claim/recovery source slice

The Workspace Operation store now provides a durable exact-digest single-consumption claim bound to Request, Session, Conversation, Workspace and policy fingerprint. It records known terminal results with a restricted result-code set and converts interrupted executing claims to `outcome_unknown`, never replaying them. Regression source was added for duplicate claim, stale policy, interrupted recovery and digest-bound result recording.

No ActionExecutor/ProcessManager execution is wired. The current lock is process-local; multi-worker exclusion and startup recovery integration remain pending. `execute_workspace_action` and `run_workspace_tests` are still unavailable. Validation NOT RUN; no PASS claimed.

## 2026-12-02 — ADR-080 CU-F cross-process Workspace Operation ledger serialization

The Workspace Operation store now wraps ledger transactions in a persistent OS-level exclusive lock in addition to the in-process lock. POSIX flock and Windows byte-range locking are supported; unsupported platforms fail closed. The lock descriptor is checked as a regular file and opened without following symlinks where supported. Regression source covers two spawned processes racing to claim one approved Operation.

This is not a worker lease and does not make startup recovery safe while another process may own a live claim. No ActionExecutor/ProcessManager execution is connected; `execute_workspace_action` and `run_workspace_tests` remain unavailable. Validation NOT RUN; no PASS claimed.

## 2026-12-02 — ADR-080 CU-F approved Workspace Action dispatch source slice (VALIDATION NOT RUN)

Added identity-only execute_workspace_action Tool dispatch through the trusted Local Agent and canonical ActionExecutor. The approved immutable Operation is reloaded and digest/scope/policy checked; the complete Action set is prevalidated; the one-time claim is persisted under the Request cancellation fence; execution occurs outside the lock under the Worker Lease and rechecks Request/Session freshness and Workspace identity. Ambiguous outcomes are fenced and never replayed.

run_workspace_tests and Desktop approval UI integration remain pending. No tests, lint, compile or runtime validation were run. CU-F remains in progress; no PASS is claimed.

## 2026-12-02 — ADR-080 CU-F Workspace test ProcessManager source slice (VALIDATION NOT RUN)

Added the two-phase run_workspace_tests Tool, a digest-bound workspace_tests Operation, fixed Backend-owned Python/pytest argv, no-follow target validation and SHA-256 recheck, Request-scoped ProcessManager cancellation, bounded output and non-replay UNKNOWN handling. Worker Lease expiry is now bounded by the persisted Operation expiry. Regression source was added but no tests or static checks were executed. Desktop Workspace approval UI remains outstanding. See docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md and docs/roadmap/CURRENT_PHASE.md.

## 2026-12-02 — Diffusers managed CPython installer focused validation PASS (USER-RUN)

The developer reran compileall for the installer and focused test module, the unittest module passed 8/8, and targeted Ruff reported `All checks passed!` after the frozen `.app/Contents/Resources` fixture correction. Focused Python resolver/installer validation is closed. Native XPC Worker execution, macOS signing/effective sandbox, end-to-end wheel installation and Registry activation remain unvalidated; Batch 3 remains PARTIAL/BLOCKED and execution/publication gates remain closed.


## 2026-12-02 — Batch 3 local ad-hoc XPC development profile selected (DESIGN ONLY)

ADR-131 defines a development-only, non-executing macOS XPC profile for contributors without paid Apple Developer Team provisioning. The planned profile retains App Sandbox and inherited Worker sandbox, uses a private XPC-service container instead of the production App Group, and binds ad-hoc signed peers to exact identifiers. It does not authorize CPython/pip/wheel execution; execution_enabled=false remains mandatory. Production Team signing, App Group provisioning and confinement validation remain unchanged. Implementation and target-host macOS validation are pending.

Details: docs/03_ARCHITECTURE_DECISIONS.md (ADR-131), docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md, and the Diffusers offline-install implementation plan. Validation: docs/history/VALIDATION_LOG.md.


## 2026-12-02 — CU-F Desktop Workspace approval response binding

Latest source batch hardens the Desktop Workspace Operation service against malformed or cross-Conversation list/decision responses and adds focused regression coverage. Local Dart/Flutter validation is pending; CU-F remains in progress and Workspace production execution remains gated. See docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md, docs/roadmap/CURRENT_PHASE.md and docs/history/VALIDATION_LOG.md.

CU-F Desktop response validation now checks nested Request ID, Operation ID and Conversation ID against the top-level record/request context. A negative regression covers nested Request mismatch. Local Dart/Flutter validation remains pending.

## 2026-12-02 — CU-F Desktop response binding validation

Developer-reported local validation: WorkspaceOperationService Flutter tests passed 9/9 and targeted Flutter analyzer reported no issues. Dart format verification remains pending/not evidenced. No dependency upgrades were applied. CU-F is still in progress and production Workspace mutation/test execution remains gated. See docs/history/VALIDATION_LOG.md.

## 2026-12-03 — XPC capability diagnostic now runs in sandboxed Runner (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The direct Terminal launch of the sandbox-inheriting OfflineRuntimeClient failed at macOS sandbox initialization, before XPC. Added exact opt-in Runner argument `--offline-runtime-capabilities` to call the existing read-only `getCapabilities()` from the sandboxed app process; added argument-matching XCTest coverage. This does not relax helper entitlements or enable staging, package execution or Registry publication. The user's preceding XCTest PASS predates this increment; local validation of this source change is pending. Next: one Debug build/test, then run `"$APP/Contents/MacOS/desktop" --offline-runtime-capabilities`. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`.


## 2026-12-03 — XPC StageStore active-stage boundary correction (SOURCE + EXISTING REGRESSION; MACOS VALIDATION PENDING)

Corrected an off-by-one error in `ensureStageCapacity`: the previous `count < maximumActiveStages` check rejected creation when exactly the configured maximum number of existing stages was present, so the existing regression that creates all 8 allowed stages failed on stage 8. The guard now permits counts through the configured maximum and rejects the next stage. No stage limit, ownership, or cleanup policy was relaxed.

Existing RunnerTests regression: `testOfflineRuntimeStageStoreEnforcesMaximumActiveStages` creates exactly `maximumActiveStages` stages and then asserts the next creation fails. This source fix has not been run in macOS XCTest or an equivalent harness in this environment. StageStore/XPC behavior remains unvalidated on the target host; Worker execution and Registry publication remain disabled.


## 2026-12-03 — StageStore capacity review correction (SOURCE RESTORED; MACOS VALIDATION PENDING)

Correction to the preceding active-stage boundary entry: the original `count < maximumActiveStages` guard was correct because `count` is incremented while scanning already-existing stages, before the new stage is created. It allows creation when 7 stages exist (making 8) and rejects creation when 8 already exist (preventing a 9th). The prior commit changed this to `<=`, which would have allowed one stage beyond the configured limit. Restored the original guard. The existing `testOfflineRuntimeStageStoreEnforcesMaximumActiveStages` already verifies creation of exactly 8 stages followed by rejection of the 9th; no test change is needed. This correction was made after source-level control-flow review; XCTest has not been run here. The original StageStore limit behavior is preserved.


## 2026-12-03 — Diffusers offline installer cancellation checkpoints (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The offline managed Installer now checks its cancellation callback during each bounded 1 MiB archive-hash read and each bounded 1 MiB wheel-extraction read. The checkpoint does not emit progress events, so it avoids high-frequency UI/report callbacks while making large local I/O cancellable. Callback exceptions fail closed as `runtime_cancellation_check_failed`; a true result raises `runtime_install_cancelled`. Added focused tests for no callback, requested cancellation and callback failure. This does not change the sandbox boundary, execute package code, activate a Runtime or enable Registry publication.

**Validation:** source/test changes committed directly to `main`. Local compile, unittest and Ruff were not run in this environment; the macOS CPython 3.14 installer suite remains developer-local validation pending. No PASS is claimed. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and package execution/Registry publication gates remain closed.

## 2026-12-03 — ADR-080 CU-G Ruff findings corrected (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Corrected the two reported import-block (I001) findings and all six nested-context (SIM117) findings across the capability matrix, trusted Tool profile resolver, API Vision tests and Ollama inference tests. The changes are import ordering/spacing and equivalent combined `with` statements only; assertions, fixtures, runtime behavior and ADR-080 capability policy are unchanged.

The developer's pre-fix targeted Ruff run reported 8 findings (2 I001 and 6 SIM117); `compileall` completed successfully on that pre-fix tree. Post-fix Ruff, formatting, focused unit tests and compileall have not been run in the available environment. No post-fix PASS is claimed; local macOS revalidation is required.

## 2026-12-03 — COC-001 T2 custom Mapping admission correction (LOCAL REVALIDATION PENDING)

Developer-reported post-correction run: the focused 89-test unittest selection now has 2 failures (87 passed). Both expose custom `dict` subclasses crossing canonical snapshot boundaries. `TaskRunner.resume_computer_use_feedback` now requires the Request snapshot to be an exact built-in `dict` before field access, preserving `request_not_resumable` for non-canonical snapshots; durable feedback candidate selection likewise requires exact built-in feedback dictionaries, classifying custom feedback mappings as unavailable ledger entries before projection/validation. Source commit: `3fc4bdf78b3a0c6169a9d1349d5ed31a6331f318`. This was the pre-final correction state. The subsequent guarded-access correction and developer-reported successful rerun supersede this pending status; current T2 evidence is recorded in docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md.

## 2026-12-03 — COC-001 T2 custom accessor boundary refinement (LOCAL REVALIDATION PENDING)

The developer's latest macOS/Python 3.14 run on the prior main revision reported 89 focused unittest cases with 3 failures; targeted Ruff reported `All checks passed!`, and `python -m compileall -q agent api tests` completed without errors. The three failures exposed an over-broad exact-dict restriction: custom `dict` subclasses used to simulate accessor/serialization failures must reach their guarded read/projection stage, while malformed non-dictionary payload envelopes remain rejected. Request snapshots and feedback candidates now accept `dict` subclasses but catch accessor failures at the specific proof/projection boundary; a hostile Request status accessor remains rejected before Session reads. Regression coverage was updated to assert the validation-stage classification for hostile feedback accessors. Source commit: `2327c153dfacf85091e89c113b3a7b8a25f8dad6`; test commit: `5a4294105ecb49243de8fea751f0e5274cced6ba`. At the time of this historical entry, the latest correction had not yet been rerun. The later developer-reported 89-test, Ruff and compileall PASS validates the final correction; see docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md and docs/history/VALIDATION_LOG.md.
## 2026-12-03 — Batch 3 Worker Swift compiler correction committed; local rebuild pending

Developer-supplied Xcode diagnostics identified five compile errors in `OfflineRuntimeWorker.swift` (Security API type mismatch, Darwin spawn opaque-handle initialization, and unavailable wait-status macros). Source correction committed as `7ad8e8e62a41d0764cf95a6e678e9f26c4322d0e`: Team ID now comes from the Worker task entitlement, parent Service validation remains bound to the exact Team and designated identifier, spawn handles use the Darwin POSIX initialization lifecycle, and child exit status is decoded without unavailable macros. The developer must rerun the macOS Xcode build and Runner XCTest. No post-fix PASS is recorded. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry publication remain disabled.

## 2026-12-03 — Batch 3 Worker macOS rebuild and Runner XCTest PASS

Developer supplied the post-fix macOS Xcode test output for the Runner workspace/scheme, Debug, destination `platform=macOS`, DerivedData `build/macos`. Xcode reported `** TEST SUCCEEDED **`; every RunnerTests case shown passed, including Worker command-plan, signing metadata, bounded protocol/request, StageStore and XPC capability tests. Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-06-06--0800.xcresult`. The three recurring Run Script phase messages are informational and result from dependency analysis being unchecked.

Recorded in `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`. This is a local build/XCTest PASS only. XPC execution dispatch, App Group-to-private workspace transfer, command-sequence state enforcement, output transfer, effective sandbox/network confinement and real offline installation remain unvalidated/unimplemented. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; Worker package execution and Registry publication remain disabled.

## 2026-12-03 — Batch 3 verified Worker workspace staging macOS XCTest PASS

Developer supplied a fresh macOS Xcode run after the verified App Group StageStore → private Worker TMPDIR workspace source slice. The Debug Runner workspace/scheme test completed with `** TEST SUCCEEDED **`; every RunnerTests case shown passed, including exact wheel copying, private workspace permissions, symlink-root rejection, owner-marker mismatch retention, bounded cleanup and aggregate wheelhouse bounds. Xcode successfully signed the test bundle and app artifacts. Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-24-59--0800.xcresult`.

This closes only the local macOS build/XCTest gate for the workspace-staging slice. XPC Worker command dispatch, durable Create → Install → Validate sequencing, Runtime output transfer, effective sandbox/network confinement during package execution and real offline installation remain unimplemented or unvalidated. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; Worker package execution and Registry publication remain disabled.


## 2026-12-03 — Batch 3 Service-side Worker dispatch and durable sequence source update

Added a gated XPC `executeCommand` method and Runner client contract for the three fixed Worker commands. Service dispatch resolves only the signed Worker from its fixed bundle path, passes the bounded request over stdin, uses the private workspace as cwd and validates a bounded strict response bound to request ID/command. A descriptor-relative 0600 state file enforces Create → Install → Validate, rejects duplicates/out-of-order/failed/interrupted commands, and prevents discarding an active workspace. RunnerTests source covers sequence transitions, terminal failure, active-workspace retention and response binding.

**Validation:** macOS build/XCTest for this revision is pending. The previous staging-only macOS XCTest PASS does not cover these changes. **Execution remains disabled:** `workerExecutionEnabled=false`, `execution_enabled=false`; no package code is dispatched. Runtime output transfer, managed Installer integration, effective sandbox/network confinement and Registry lifecycle remain outstanding. Batch 3 remains PARTIAL/BLOCKED. See the Diffusers Offline Install plan, XPC contract, Runtime Package Installation contract and Validation Log.

## 2026-12-03 — Batch 3 Service dispatch/sequence XCTest PASS

Developer-reported macOS Runner XCTest passes **79/79 listed cases** for the Service-side fixed Worker dispatch and durable Create → Install → Validate sequence source revision. Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-46-59--0800.xcresult`. This closes only the local build/XCTest gate for that slice. Worker package execution remains disabled (`workerExecutionEnabled=false`, `execution_enabled=false`). Runtime output transfer, managed Installer integration, effective sandbox/network confinement, real offline installation and Registry lifecycle remain open; Batch 3 remains PARTIAL/BLOCKED. See `docs/history/VALIDATION_LOG.md` and `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`.

## 2026-12-03 — COC-001 T4 route correction (LOCAL VALIDATION PENDING)

Restored the malformed route patch from its compiling parent and reapplied strict conversation-path validation, gated by exact outbound prompt proof, same-origin POST, Request ID and generation. Added route-shape regression tests. Focused local Flutter validation is pending; live WebView acceptance remains OPEN.

## 2026-12-03 — T4 ChatGPT route proof correction

T4 route-proof correction is now on `main`: the initial ChatGPT fresh-thread proof remains bound to `/`; after a same-origin POST and exact prompt verification, a strictly validated `/c/{conversation-id}` route is accepted for the same Request ID and generation. Source correction commits: `6b51e2eb1196d2d9d93aadbc5313990eb04d3a96`, `01699fd703762a327885a1b226801ac0a588f635`, `4cf47beb4140c710755cf9b13acdaee2f80d80da`. Focused local Flutter validation remains pending; live WebView acceptance remains OPEN.


## 2026-12-03 — Batch 3 Runtime output transfer source slice

The Service/StageStore and Runner client now contain the first bounded output-manifest/chunk source slice for the completed Worker venv, with request identity binding, state V gating, no-follow inventory, ownership/link/type checks, digest and mutation checks, and output bounds. Runner regression source covers normal manifest/chunk reads and symlink/hardlink rejection. This source has not yet been locally validated; no helper-to-Backend transfer or Installer integration is complete. Keep workerExecutionEnabled=false and execution_enabled=false. Next: macOS build/XCTest, then cancellation-aware helper/Backend streaming into existing Installer staging.


## 2026-12-04 — ADR-080 CU-I.1 developer-local test evidence

The developer reported the focused Backend pytest command for `test_provider_tool_intent.py`, `test_provider_tool_contract.py`, `test_provider_tool_admission.py` and `test_provider_tool_interaction_lifecycle.py` passing: **39 passed, 1 AnyIO deprecation warning in 0.59s** on macOS/Python 3.14.6. This is a focused local regression PASS, not full CU-I acceptance. CU-I remains partially implemented; structured-output and mediator routing, complete ingress/continuation integration and live acceptance remain outstanding. Full evidence is recorded in `docs/history/VALIDATION_LOG.md`.


## 2026-12-04 — Batch 3 managed offline Worker orchestration validation

Developer reported post-lint-fix validation on local macOS: Ruff passed; focused Backend pytest **75 passed, 2 warnings, 4 subtests**; XPC stage adapter unittest **14 passed**; full RunnerTests **TEST SUCCEEDED** (result bundle: `/Users/milad/Library/Developer/Xcode/DerivedData/Runner-dpewnrgphvaeftflbpiwaflwrrcd/Logs/Test/Test-Runner-2026.12.04_09-09-37--0800.xcresult`). This confirms the focused Python and native test gates for fixed Worker orchestration, bounded output and Installer handoff. It does not demonstrate a real signed offline installation or OS-enforced network/sandbox denial, Registry recovery/activation, or MPS inference. Batch 3 remains PARTIAL/BLOCKED; `workerExecutionEnabled=false` and `execution_enabled=false` remain mandatory.


## 2026-12-04 — ADR-080 CU-I.1 native ingress integration

CU-I.1 now enforces provenance on the native Provider response path before Request-bound Tool admission. Trusted provenance is derived from the admitted Session task manifest, the exact outbound Provider prompt and the closed Tool schema registry. ProviderToolCall v1, Session event/replay schema and trusted execution/approval boundaries remain unchanged. Structured-output and mediator routes remain disabled. The latest source revision requires fresh developer-local validation; see docs/history/VALIDATION_LOG.md.


CU-I.1 native ingress hardening follow-up: the active Session task-manifest digest is rechecked by both ProviderToolTurnContext and ProviderToolIntent before admission; regression tests cover task digest drift. The current native ingress integration source revision has not yet been locally validated. The earlier 39-test result predates these changes.


CU-I.1 regression source now includes an ingress-level test for provenance verification before admission and zero admission on stale task digest. Source/test commit: 529e6dcb1a365613451f7bfa7375e8fb6c446fcb. Latest local revalidation remains pending.


CU-I.1 final ingress fence: the ingress itself now checks the trusted Session snapshot against the exact active capability lease and interaction slot before decoding/admission. Latest source and ingress regression fixture commits: dcdfeda4cdf3704978fb69ea9c2c61bf957933e2 and 1a94c0365ea3d4197e7f813ff38b7d0666c6b442. Local revalidation is pending.

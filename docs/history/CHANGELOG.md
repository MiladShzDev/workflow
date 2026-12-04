## 2026-12-04 — Preserve inline images from ChatGPT WebView responses

The Desktop bridge now carries a bounded, request-correlated snapshot of ChatGPT's rendered assistant DOM when that snapshot contains successfully loaded HTTPS images. It strips interactive/hidden nodes, retains eligible image elements in their original positions, and falls back to the existing SSE/text response if no eligible image is available. The change does not alter Request Lifecycle or execution semantics. Source: `2f34739d2d7148701458c3cc247855a834b113c6`; test: `fef57ca3e561ab23ba8e3a3c4de3b61bc25d7f71`. Validation pending.

---

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

- Added the immutable, versioned `ProviderToolIntent` provenance envelope and focused regression tests.
- Preserved existing ProviderToolCall v1 and Session event/replay v1 for additive migration; historical Sessions are not upgraded implicitly.
- No ingress integration, structured-output route, mediator invocation, Tool/Action authority or execution path was enabled.

---

## 2026-12-04 — Render URL-backed Web Provider response images in Desktop Chat

- Updated the existing RichResponseRenderer to render URL-backed AsyncImage, Markdown image and safe HTML image nodes in provider response order, with no fixed image-count limit.
- Preserve safe numeric width/height attributes, support JSX-style numeric dimension values, and maintain image aspect ratio. Flutter fetches image bytes at display time; no Chat Asset persistence is added.
- Kept the WebView bridge, Provider response envelope, Backend ingress, Request Lifecycle, request identity and Chat message persistence unchanged.
- Added a focused widget regression covering five images, transcript order and explicit dimensions. Local formatter/analyzer/tests and live Provider smoke validation remain pending; see docs/history/VALIDATION_LOG.md.

---

## 2026-12-04 — ADR-080 CU-I.0 contract and threat model frozen

- Froze primary/mediator roles, route precedence and fail-closed behavior.
- Required both immutable primary Request prompt/task digest and versioned bounded projection digest on every intent; mediator identity/configuration is separately bound.
- Set bounded mediator policy: one invocation/one intent per interaction, 8,192 UTF-8 input bytes, 2,048 output tokens (or stricter enforceable Provider limit), min(15s, remaining Request deadline), zero automatic retries, cancellation and late-result discard.
- Documented threat controls, data minimization, migration/replay constraints and preservation of CU-A through CU-H boundaries.
- Documentation only; no runtime source, Session schema, Provider eligibility or Tool/Action authority changed. Local runtime tests are not applicable to this design-only task.

---

## 2026-12-04 — ADR-080 CU-I model-agnostic Tool Calling batch plan

- Added a planning-only CU-I contract for native Tool Calling → strict structured output → optional explicitly configured mediator → fail-closed routing.
- Recorded the existing Provider Tool contracts, adapters, capability negotiation, ingress/admission, trusted consumer, Operation approval and RequestWorker/TaskRunner continuation components that must be reused.
- Defined CU-I.0–CU-I.8 implementation tasks, identity/data-minimization/security invariants, exclusions and local/live acceptance gates.
- No runtime code, Provider eligibility, Tool/Action authority or Computer Use execution behavior changed. CU-I is PLANNED / NOT IMPLEMENTED.

---

## 2026-12-04 — Batch 3 Runtime output receiver validation PASS

- Recorded developer-reported Python validation: compileall passed, targeted Ruff passed, focused pytest **33 passed** (two non-fatal warnings), and XPC receiver unittest **13 tests passed**.
- Recorded the focused manifest/chunk XCTest PASS and full macOS RunnerTests **TEST SUCCEEDED**, including the corrected schema-v2 permission-mode producer.
- Exact commands, result bundle paths and scope limits are in `docs/history/VALIDATION_LOG.md`.
- This validates the receiver source/test slice only. Installer-owned staging integration, real offline installation, effective sandbox/network denial, Registry publication/activation and MPS inference remain open. Batch 3 remains PARTIAL/BLOCKED; Worker execution and publication gates stay disabled.

---

## 2026-12-04 — Provider Tool focused test-fixture corrections

- Updated Anthropic and Gemini response-adapter tests to read arguments through the canonical immutable `ProviderToolCall.to_dict()` projection.
- Rebuilt Provider capability-profile test Session fingerprints from the exact Provider definition under test; production drift detection remains unchanged.
- Updated the API Vision test to decode `httpx.Request.content` with the standard JSON decoder rather than calling an unsupported `Request.json()` method.
- No production runtime behavior, Provider eligibility, Tool authority, or Computer Use security boundary changed.
- Post-fix local pytest validation remains pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — Batch 3 focused Python and macOS Runner validation

- Recorded developer-reported PASS for the focused offline Installer/verifier/sandbox pytest suite (33 passed), XPC staging unittest suite (9 passed), and macOS Runner workspace XCTest (`TEST SUCCEEDED`).
- Recorded the two non-fatal pytest warnings and the Runner result bundle path in `docs/history/VALIDATION_LOG.md`.
- Validation does not establish live Worker execution, effective network denial, Helper-to-Backend output transfer, managed Installer integration, real installation or Registry publication. Batch 3 remains PARTIAL/BLOCKED; execution and publication gates remain disabled.

---

- Local Ollama Provider creation now records the reviewed ollama_chat_v1 protocol and a same-origin /api/chat Tool endpoint while preserving /api/generate for ordinary inference.

## 2026-12-04 — Model-agnostic Computer Use provider eligibility

- Removed Computer Use model-name allowlists and exact-model declaration as mandatory eligibility gates.
- Added protocol-specific Backend Tool request/response adapters for Anthropic Messages and Gemini GenerateContent alongside OpenAI Chat Completions and Ollama Chat.
- Added automatic reviewed adapter selection from Provider type/protocol; explicit adapter overrides must still match.
- When no exact model-keyed Tool declaration is present, discovery uses the Backend-owned Task Tool Registry ceiling; an exact declaration can only narrow it.
- API Vision now accepts model IDs bound to the exact Provider when the Provider declares vision/image-input and uses a supported typed protocol. Local Ollama retains its live capability probe.
- Desktop model selection now accepts text-generation-capable Vision models on supported transports and requires exactly one selected Provider.
- Security scope is unchanged: application-only Task Tool Registry, no CU-F Workspace Tools, explicit user approval, Backend Action admission, independent verification, and Launch/Focus Action catalogue.
- Local GGUF and WebView remain outside the Backend Computer Use Tool transport; Gemma GGUF projector support is not widened.
- Validation pending; no current Backend/Flutter or live runtime result is claimed.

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

## 2026-12-03 — T4 outbound verification uses active request state

- Fixed the long-lived Fetch/XHR observer's stale-closure risk: prompt, Provider host, Request ID and fresh-thread generation are read from the active probe state rather than the first request's captured values.
- Recheck active probe identity and correlation after asynchronous request-body reading.
- Treat a null/undefined Fetch init body as absent and inspect a cloned Request input when available.
- Added a regression covering cross-turn proof reuse rejection.
- Exact outbound proof requirements and fail-closed behavior are unchanged. Local Flutter validation and authenticated ChatGPT retest remain pending.

---
## 2026-12-03 — Restore T4 WebView Provider adapter source integrity

- Restored the fresh-thread adapter from the last known compiling source revision after detecting a truncated route matcher and duplicate class/method declarations.
- Reapplied ChatGPT /c/{id} support with a strict 1–128 character ID allowlist, exact outbound prompt proof, same-origin POST evidence, Request/generation binding and one-way route transition.
- Preserved the exact request-body proof and bounded exact visible-user-turn fallback; other Providers remain canonical-route-only.
- Added maximum-length and malformed-route regression coverage. Local Flutter validation is pending; no PASS is claimed.

---

## 2026-12-03 — Fix ChatGPT post-send fresh-thread route binding

- Permit ChatGPT's bounded `/c/{conversation-id}` route only after exact outbound prompt verification.
- Bind the root-to-conversation transition to the active Request ID and fresh-thread generation; reject subsequent route changes.
- Keep all other Providers on their exact canonical route and preserve fail-closed correlation checks.
- Add route-shape regression tests. Local Flutter validation and live ChatGPT retest pending.

## 2026-12-03 — T4 outbound verification fallback for Provider user-turn evidence

The outbound gate retains exact request-body matching as its primary proof. For Provider transports whose Fetch/XHR body is not readable to the page observer, it can also accept a bounded DOM-backed proof: at least one same-origin POST must be observed and a visible Provider user-turn node on the still-current fresh-thread route must match the exact request prompt. The proof remains bound to Request ID and fresh-thread generation; arbitrary POSTs, approximate text matches, stale turns, hidden nodes and unknown verification sources are rejected. Prompt text is compared in-page only and is never logged or returned. This addresses the observed case where ChatGPT displayed the submitted prompt and response while MyAgent timed out waiting for readable request-body evidence.

**Source/test status:** implementation and regression source committed for developer-local validation. No Flutter test, formatter, analyzer or live Provider acceptance was run in this repository-only change. T4 live acceptance remains OPEN until the focused local suite and controlled ChatGPT retest pass.

---

## 2026-12-03 — ADR-080 CU-H H0 source/readiness refresh

- Refreshed the H0 review against current `main` HEAD `4a479a78084a41afc5f033199bc19f58a70842d3`.
- Reconfirmed CU-C observation registration awaits trusted Backend target authorization; CU-E latest local validation is not established; CU-F Workspace mutation remains disabled; CU-G live API Vision/Ollama/WebView acceptance remains open.
- Reviewed the current T4 source-integrity correction (`96e914cc98921c8812ca126633d26b7262770ff3`); structural source inspection shows a single adapter/profile/diagnostic/establish definition. Flutter validation after that correction remains pending.
- Current Offline Runtime/XPC and RunnerTests changes require current-revision macOS XCTest; no local validation or runtime acceptance was run here.
- No ADR-080 Tool, Action, approval or Workspace authority was expanded. H0 remains BLOCKED; H1/H2 not started; H3/H4 locked.

---

## 2026-12-03 — COC-001 T4 sanitized fresh-thread rejection diagnostics

Final source integrity correction: `96e914cc98921c8812ca126633d26b7262770ff3` leaves one canonical adapter class definition. Added privacy-bounded diagnostics for the first live ChatGPT fresh-thread proof rejection. The log reports only sanitized Provider/request identifiers, allow-listed host/path, assistant/user visible-element counts and composer availability/emptiness; it excludes prompt/composer text, response content and credentials. Both contaminated-proof branches now provide consistent composer metadata when available. The caller-visible `provider_fresh_thread_contaminated` reason and fail-closed behavior are unchanged. Diagnostic regression tests were added; local Flutter validation and first live retest remain pending. No PASS is claimed.


## 2026-12-03 — ADR-080 CU-H full runtime acceptance contract

- Added `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md` with the H0–H4 gate order, local Backend/Flutter/XCTest commands, macOS TCC/AX/ScreenCaptureKit and Provider runtime procedures, Full Task E2E, failure/security/recovery matrix, evidence template and PASS criteria.
- Recorded the H0 source-inspection snapshot against main baseline `88f2eb775fbb7de4e90a53a92845469615e00ae9`.
- No production code, Action Catalogue, approval policy, Workspace execution gate or Provider capability was changed.
- H0 remains IN PROGRESS/BLOCKED; no local tests or macOS/Provider runtime acceptance were executed. H3/H4 remain locked.

---

## 2026-12-03 — Batch 3 private Worker workspace handoff

- Extended XPC `verifyStage` so the verified App Group wheel inventory is copied into a fresh private XPC Service TMPDIR workspace before the stage is reported verified.
- Added descriptor-relative no-follow copy, 64 KiB bounded I/O, source/destination SHA-256 checks, strict file ownership/mode/link-count/size checks, private `wheels/tmp/home` directories, fsync and request-bound owner marker.
- Added workspace cleanup to `discardStage`; incomplete bounded cleanup retains the owner marker.
- Added a 2 GiB aggregate wheelhouse request limit and RunnerTests regression source for copy, cleanup, symlink rejection, owner-marker mismatch retention and size bounds.
- This remains staging-only. XPC command dispatch, command-sequence state, Runtime output transfer, effective sandbox/network confinement and Installer integration are not implemented. `execution_enabled=false`; Registry publication remains disabled.
- Source/test commits: `13b8b505`, `9ba62083`, `2e4240a5`, `4a924455`, `6667f635`, `b772f372`, `e681e0c8`, `e7ac7bba`, `30430df4`. macOS build/XCTest revalidation pending.

---

## 2026-12-03 — COC-001 T4 focused Flutter regression validation PASS

Developer-reported macOS Flutter validation passed all **63** tests across the fresh-thread adapter, WebView bridge and AI WebView manager test files after the Dart compile-failure correction. `flutter analyze` reported 141 info-level diagnostics; the supplied output showed no warning/error severity diagnostics, but did not include the process exit code, so no clean analyzer PASS is claimed. Authenticated live WebView acceptance for all five cloud Providers remains pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---
## 2026-12-03 — COC-001 T4 compile-failure correction

Fixed two Dart compile errors reported by the first developer-local Flutter test attempt: the outbound prompt verification poll now receives and resolves the Provider profile explicitly, and the JavaScript regex end anchor is escaped for Dart interpolation. The failed run stopped during test compilation, so no test assertions ran and T4 validation remains pending.

---
## 2026-12-03 — COC-001 T4 WebView Provider Isolation (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added Provider-specific canonical new-thread navigation for ChatGPT, Claude, Gemini, Copilot and Perplexity while retaining the persistent WebKit login profile. The adapter requires an HTTPS host/path match, no visible prior user/assistant turns, an enabled empty composer, and an exact request/generation-bound proof. A Fetch/XHR observer verifies that the exact expected prompt is present in a same-origin POST body before response observation begins. DOM/SSE response capture and generated-media provenance are bound to the same Backend Request ID and fresh-thread generation. Unsupported or unprovable states fail closed. Added adapter and bridge regression tests and prevented route navigations from repeating the WebView controller-ready registration callback.

Developer-local Flutter validation, `flutter analyze` and authenticated macOS live WebView acceptance remain pending; this is a source implementation record, not a validation PASS. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md`.

## 2026-12-03 — COC-001 T3 focused local validation PASS

Developer-reported macOS validation after pulling the T3 corrections: 12 focused Backend unittest modules completed with **150 tests, OK**; targeted Ruff reported **All checks passed!**; compileall and `git diff --check` completed without errors. This closes only the scoped T3 validation gate.

---

## 2026-12-03 — Batch 3 Worker fixed-command execution core

- Added the Worker-only `--execute-request` stdin entrypoint and strict bounded response handling.
- Added fixed command plans for managed CPython venv creation, offline installation of the declared wheels only, and environment validation.
- Added Team-bound Service-parent and sandbox-entitlement checks, no-follow wheel metadata/SHA-256 revalidation, no-shell process-group launch, request deadline, cancellation and stdout/stderr bounds.
- Added RunnerTests source for command-plan allowlisting, symlink rejection, stage binding and private workspace permissions.
- This is not XPC execution enablement: Service dispatch and output transfer remain unimplemented; `execution_enabled=false`, Registry publication and activation remain disabled. Local macOS validation is pending.

Commits: Worker `33c6e9a8`, `451f2597`, `6f3eac4d`, `56a63f91`, `92763f48`, `8566310e`, `f6ad8293`, `93b49a03`; protocol `42e496e1`, `893f1bc0`, `acbd2f91`, `5061c967`; tests `6b0ff2c5`, `0412a80e`, `6e7c1012`.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused macOS Python validation follow-up

- Developer-reported focused unittest suite passed **36/36** after the staging-path canonicalization fix.
- Targeted compileall completed successfully for the six affected Python source/test files.
- After the two import-only style commits (`1efd8822`, `44f8c4f5)), targeted Ruff reported **All checks passed!**
- This closes focused Python validation only. Effective macOS confinement/network denial, native XPC/Worker package execution, real offline installation, Registry publication/activation, publisher trust review and MPS inference remain unverified. Batch 3 remains PARTIAL/BLOCKED; execution and publication gates stay closed.

---

## 2026-12-03 — Batch 3 staging executable path alias correction

- Updated `DiffusersOfflineSandboxRunner._validate_command_executable()` to compare the strictly resolved staged executable against the canonical stage root, while continuing to reject a symlink at the final executable component.
- Added regressions for a symlinked parent alias that resolves inside staging and for rejection of a symlinked executable.
- Commits: `3a364f10ef6667a7706acb65aeecd6264738bae6`, `7fa3ec20e59fe496894b7c4e66981339f39e5f98`.
- Developer-local post-fix validation is pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T3 Context Projection Enforcement (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a canonical MemoryContextProjection policy for bounded response-only Conversation transcript context and exact owner-scoped execution metadata.
- RequestWorker now forwards the persisted MemoryOwnerScope to ExecutionEngine; Engine validates owner/project/persistence consistency and resolves only the exact ProjectContext or a transient Conversation/Ephemeral context.
- The projected provider prompt remains transient and separate from the original Request task, local routing/capability selection, event metadata and response envelope. It is allowed only for response-only Conversation scope.
- Response-only single/multi-Provider paths share the same scope projection; Project telemetry remains within the exact ProjectContext, while Conversation/Ephemeral telemetry is transient. Action execution authority and WebView thread behavior are unchanged.
- Regression source added/updated in test_memory_context_projection.py, test_request_worker_context_scope.py and test_execution_engine_context.py; existing RequestWorker/lifecycle test engines were adjusted to accept the canonical scope kwargs.
- Source/validation scope: docs/history/COC-001_T3_CONTEXT_PROJECTION.md. Developer-local unittest, Ruff, compileall and diff-check are pending; no PASS is claimed. T4 remains blocked on T3 local validation.

---

## 2026-12-03 — Batch 3 exact Homebrew formula-bin sandbox vnode

- Used the developer's Seatbelt denial log to identify the intermediate formula-level `bin/python` symlink as the remaining reported Homebrew path denial.
- Added exact read/metadata admission for that path only after resolving it to the verified base executable; retained directory-only ancestor metadata and denied-by-default behavior.
- Tightened the host/staging smoke test to use `-S --without-pip`, avoiding unrelated ensurepip/global-site initialization in this interpreter-boundary test.
- Added profile regression assertions for the exact intermediate vnode and its parent metadata.
- Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`.
- Pre-fix developer validation: 34 tests (33 pass, 1 Seatbelt failure), one Ruff I001 finding, compileall passed. XPC import grouping corrected in `81aefad69b7d76a353d78f8c92813818e489e65f`. Post-fix local validation remains pending; Batch 3 stays PARTIAL/BLOCKED.

---

## 2026-12-03 — ADR-080 CU-G live runtime acceptance runbook and boundary documentation sync

- Added `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` covering exact API Vision positive/negative disclosure, Local Ollama live `/api/show` and immediate pre-image-POST authorization, and WebView negative confirmation.
- Updated the canonical Computer Use Session Contract and Computer Use architecture overview with the developer-reported focused validation result: 31 passed, 1 non-failing AnyIO warning, 22 subtests; targeted Ruff and compileall clean.
- Updated ADR-080 status and clarified that Ordinary Chat attachment rejection is separate from the Operation-bound Computer Use VisualEvidenceStore and CU-G adapters.
- No capability support or execution authority was expanded. Live API/Ollama/WebView acceptance remains OPEN; CU-H E2E remains separate.

---

## 2026-12-03 — COC-001 T2 focused validation PASS

Developer-reported local macOS validation after pulling origin/main: the six focused Backend unittest modules passed **89/89**; the exact T2 targeted Ruff command reported **All checks passed!**; and `python -m compileall -q agent api tests` completed without errors. This closes the scoped T2 Backend validation gate only. It does not claim full Backend, Flutter/Desktop, live WebView or overall COC-001 acceptance. Detailed evidence: docs/history/VALIDATION_LOG.md; T2 disposition: docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md. Next: T3 — Context Projection Enforcement.

---

## 2026-12-03 — ADR-080 CU-G Ollama pre-authorization regression correction (FOCUSED LOCAL VALIDATION PASS)

- Corrected the missing-callback regression: because image authorization is validated before `httpx.AsyncClient` construction, the test asserts that the HTTP client is never constructed.
- Fixed the reported Ruff I001 import-block formatting issue.
- Developer-reported post-fix local validation: four-module pytest **31 passed, 1 warning, 22 subtests passed**; targeted Ruff over all eight CU-G files **All checks passed!**; targeted compileall over the same eight files completed without errors.
- The remaining warning is AnyIO's `PytestRemovedIn10Warning` for deprecated `_pytest.python.CallSpec2`; it is non-failing.
- Corrective test commit: `36d5429085d513b9422f68ad05092e1cbce21120`.
- Focused CU-G validation is PASS; live API/Ollama/WebView runtime acceptance remains open.

## 2026-12-03 — COC-001 T2 feedback recovery hardening and Ruff cleanup

- Classified malformed event containers, event records and payload mappings as ledger-level failures; custom feedback dictionaries remain isolated to the feedback validation/projection stage so failures are reported at the correct boundary.
- Kept startup recovery per-candidate and fail-closed while allowing guarded extraction failures to be logged without aborting independent candidates.
- Corrected regression fixtures for the canonical rejection digest and Session revision, isolated the terminalization adapter failure test, and installed a real Mock for decomposer failure injection.
- Addressed all seven Ruff findings in the developer-reported target set: BLE001 suppressions are limited to intentional fail-closed exception boundaries; admission capability absence now raises TypeError; import order and both SIM117 findings are corrected.
- Commits: `6ef6a6596986ca8531426483bb4a148dde59ace4`, `085e8e2b365556ebc00f0cedf82c3c88a4e5ab66`, `7f85cb8027dc494b63415263b087654f1358d670`, `c43511fe109f172aa47f5fbbe72a37077bfe38a9`, `a2a62f792c74876350a315c72fd39ac749548b6e`, `c345278f52549aed073a1377233b216c8b620232`.
- Post-fix local unittest, Ruff and compileall have not been run. No PASS or T2 acceptance is claimed.

## 2026-12-03 — ADR-080 CU-G bound Local Ollama response streaming

- Replaced fully buffered `/api/show` capability-probe and `/api/generate` response handling with bounded HTTPX streaming.
- Both decoded response bodies are limited to 8 MiB and fail with `response_too_large` before full-body buffering.
- Added regressions for oversized generation output and oversized vision capability-probe output; the latter verifies pre-image-send authorization is not invoked.
- Provider matrix, loopback endpoint policy, pre-dispatch authorization order and execution authority are unchanged.
- Source commit: `f748863c799e9277f6351770800f53d1ec2537da`; regression commits: `2e1c085850858445aab085dfe6ae278bf9585ded`, `7ea2e3d04dfa7b6ab7a4457d11e665abd5ba0cc0`, `670cb314d89d11601c1140f3e6dbda2ffdfd8c36`.
- Local unittest, Ruff and compileall validation are pending; no PASS is claimed.

## 2026-12-03 — COC-001 T2 feedback recovery regression corrections

- Added a dedicated malformed-ledger exception classification so non-canonical ledger containers fail closed with `COMPUTER_USE_FEEDBACK_EVENT_LEDGER_INVALID`, consistent with the existing regression expectation; no event iteration or feedback claim occurs.
- Corrected the capability-failure test fixture to replace the real decomposer method with an explicit `Mock` before assigning the failure behavior.
- Commits: `0fe471118c9f2ebb2ddf3a1f232fd5cd16aca954`, `43de29d6a00d28461497d650332a2efd6d247668`.
- Local unittest, Ruff and compileall remain pending. No PASS or T2 acceptance is claimed.

## 2026-12-03 — ADR-080 CU-G API Vision SIM117 cleanup

- Combined the API Vision HTTP client and response stream into one async context-manager statement to resolve Ruff SIM117.
- Preserved bounded response streaming and the existing request/response handling behavior.
- Source commit: `4b75ad4c88d446e54ec8382286d2a689a1154bf1`.
- Developer-reported local validation: targeted Ruff passed; the four-module CU-G pytest selection passed (30 tests, 22 subtests; one AnyIO/Pytest deprecation warning); targeted compileall passed.
- Live API/Ollama/WebView runtime acceptance remains open.

## 2026-12-03 — Batch 3 Homebrew sandbox alias and XPC adapter cleanup

- Corrected the Homebrew Cellar layout resolver so it identifies only the exact opt/<formula>/bin/python alias whose resolved target is the already verified base interpreter and remains inside the matching Cellar.
- Added a regression for the standard Homebrew Cellar/opt symlink layout and rejection of an alias resolving outside Cellar.
- Closed the captured subprocess stderr stream after its reader thread drains, preventing the reported unclosed-pipe ResourceWarning.
- Fixed the five reported Ruff findings in the XPC stage adapter (import ordering/collections.abc/type annotation and typed discard-cleanup diagnostics).
- Commit: fce11e9bee21640cf2738e417b7dce6ce3bb4bcd. Developer-reported pre-fix run was 32/33 tests, Ruff 5 findings, compileall pass. Post-fix local validation is pending; no PASS is claimed.

## 2026-12-03 — ADR-080 CU-G bound API Vision response streaming

- Replaced fully buffered API Vision response retrieval with bounded streaming; the adapter rejects decoded response bodies above 8 MiB with a typed error.
- Added a regression test for an oversized Provider response.
- No Provider allowlist, endpoint trust policy, request wire format, Tool eligibility or execution authority changed.
- Source and regression committed; local focused tests, Ruff and compileall are pending. No validation PASS is claimed.

## 2026-12-03 — COC-001 T2 canonical owner-scope admission implemented in source

- Added immutable `MemoryOwnerScope` / `MemoryOwnerKind` with strict Conversation, Project and Ephemeral identity validation.
- Persisted owner scope in RequestStateManager; unscoped and legacy unscoped Requests resolve to Ephemeral rather than the implicit default Project.
- Task API now rejects conflicting owner IDs, validates Conversation IDs and path-safe existing Project IDs, and forwards explicit Project ownership.
- Provider Panel direct-send Requests are explicitly Ephemeral and submit without a Project ID.
- TaskRunner, deferred Request identity, Project Resume Build and RequestWorker now carry/enforce the resolved owner. Conversation/Ephemeral execution receives no Project ID and disables durable ProjectContext.
- Added/updated focused regression source. Local unittest/pytest, Ruff and compileall have NOT been run; no PASS is claimed. Existing Conversation/Project data was not modified.
- Details and local commands: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`.

## 2026-12-03 — Batch 3 Managed Offline Runtime Installer scope locked

- Froze the remaining Batch 3 implementation boundary in `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`: fixed Worker command lifecycle, bounded Runtime output transfer, macOS isolation, integration into the existing managed Installer transaction, and adversarial regression coverage.
- Explicitly excluded Batch 4 Desktop UI, Batch 5 target-Mac real-install acceptance and Batch 6 MPS/model inference.
- Confirmed fail-closed behavior: no unsandboxed fallback; Worker execution and Registry publication stay disabled until actual target-host isolation evidence is available.
- Documentation/scope registration only. No application source changed and no tests or platform validation were run; no PASS or Batch 3 completion is claimed.

## 2026-12-03 — ADR-080 CU-G boundary fixed; focused local validation recorded

- Formalized CU-G completion boundary in `COMPUTER_USE_SESSION_CONTRACT.md`: canonical Provider capability matrix, closed Tool adapter eligibility, exact API Vision allowlist, Local Ollama live-probe and pre-send authorization, and explicit GGUF/WebView text-only restrictions.
- Recorded developer-reported macOS focused pytest result (**29 passed, 1 warning, 22 subtests**), targeted Ruff success on eight files, and `compileall -q agent tests` success.
- Formatting was explicitly waived by the developer and is not a CU-G acceptance gate; no formatter rewrite was made.
- Source implementation and focused static/unit validation are complete. Real API/Ollama/WebView runtime evidence remains open and separate from CU-H E2E acceptance. No new Provider capability or execution authority was enabled.

## 2026-12-03 — COC-001 T1 Scope Audit completed

- Added `docs/history/COC-001_SCOPE_AUDIT.md` with the source call graphs for Main Chat, MyAgentWorkspace, Provider Panel, Task API, RequestWorker/ExecutionEngine, Provider connection state and WebView Provider dispatch.
- Confirmed the cloud Provider Panel default-project fallback, missing typed owner scope / Task API project ID, and remote WebView thread reuse.
- Marked COC-001/T1 complete and T2 next in `docs/roadmap/CURRENT_PHASE.md`.
- Read-only source/documentation work only; no application code or runtime user records changed. Local tests/static checks/live WebView acceptance were not run; no PASS is claimed.

## 2026-12-03 — ADR-080 CU-G focused unittest result

- Developer-reported local macOS run: the four focused capability-matrix, Tool profile resolver, API Vision and Ollama inference unittest modules passed **29/29** (`Ran 29 tests in 0.020s — OK`).
- Targeted Ruff and compileall are still pending. This is focused unit-test evidence only; live Provider/runtime acceptance and CU-H/E2E are not implied.

## 2026-12-03 — Register COC-001 context ownership and Provider isolation contract

- Added `docs/protocols/CONTEXT_OWNERSHIP_AND_PROVIDER_ISOLATION_CONTRACT.md` defining Conversation, Project and Ephemeral ownership scopes, explicit no-fallback behavior, fresh WebView Provider threads and request-correlated output capture.
- Registered ADR-131 and extended the Backend Conversation Memory Contract.
- Added COC-001/T1–T7 implementation work packages to the Current Phase roadmap and linked the contract from project context/root index.
- Documentation-only registration on branch `contract/context-ownership-provider-isolation`. No source code changed; no local tests, Flutter checks or live WebView validation were run. No validation PASS is claimed.

## 2026-12-03

- Worker readiness now verifies actual startup of the pinned managed CPython executable using a fixed `--version` probe, strict bounded output and timeout/termination handling. This does not enable package execution or Runtime publication; macOS validation remains pending.

## 2026-12-03

- Hardened managed CPython Worker readiness by checking ARM64 Mach-O headers for the pinned interpreter and shared library without executing either binary. Added regression coverage for wrong-architecture files. Execution and Registry gates remain closed pending macOS validation and the remaining transaction/output-transfer work.

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03

- Tightened macOS Offline Runtime Worker readiness: the probe now requires the exact pinned bundled CPython 3.14.10 runtime layout and bounded no-follow provenance validation; added regression coverage for valid metadata, provenance drift and interpreter symlinks. Standalone Swift helper smoke passed; full macOS XCTest/build/XPC validation pending. Worker package execution remains disabled.

## 2026-12-03 — Correct CU-F per-syscall mutation guard regressions

- Fixed ProcessManager mutation admission to pass the manager instance into the shared cancellation/deadline assertion helper. This restores callback admission and allows cancellation-between-syscalls behavior to execute.
- Bound component/descriptor and write-chunk values in filesystem callbacks, avoiding late-bound loop variables without changing syscall boundaries.
- Narrowed invalid-context and test exception types to satisfy Ruff.
- Source commits: 8b000fc71ded0705d4b1afbd0f8098e387813442, 939172fcaec56b3ce589ad122c1ceab8e3f8349b, c962d69cce750a22a1104b70948b1259b12a7cfc, 3e1b09d68af38a49e6f38d80733a838f9316da98; test cleanup: 3593630145df2a94df8af78733fce4d72964a7a2.
- Pre-fix developer validation: 73 tests (3 failures, 2 errors), Ruff 7 findings; compileall passed. Post-fix local validation pending. Production Workspace mutation remains gated.
## 2026-12-03 — CU-F per-syscall cancellation/deadline fencing

- Reworked the ProcessManager mutation guard to release the global lock during Action-level work and acquire it only around each guarded filesystem/durability syscall.
- Routed Workspace directory creation, staged file creation/writes/fsync/publication, delete/rmdir, atomic rename and directory creation through the per-syscall fence.
- Added regressions for cancellation between steps, cancellation serialized against one admitted syscall, and deadline expiry after Action admission.
- Kept private temporary staging cleanup best-effort and preserved the production Workspace mutation gate.
- Local validation pending; in-flight syscall interruption is not claimed.

## 2026-12-03

- Hardened the macOS offline Worker v1 request decoder: wheel descriptors now reject unknown/missing keys and malformed non-object entries. Added Runner XCTest regression source. Commits: `ca92226fd5d89cd0250df4390faf8370715f55ec`, `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. Standalone Swift schema smoke passed; full XCTest/macOS validation pending.

## 2026-12-03 — Harden XPC wheel transfer request bounds

Corrected wheel basename matching for literal `.whl` suffixes, aligned helper process timeout with the per-request Worker envelope, and added regression source for partial-copy cancellation and per-request timeout. Commits: `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`, `73d473e0dda277e6e8fb0069269948d61d1a2e32`. Local compile/unittest/Ruff pending.

## 2026-12-03 — Workspace filesystem focused validation PASS

Developer-reported focused Backend validation passed: 32/32 tests across Workspace publication and filesystem management, Ruff clean on the three targeted files, and compileall completed without errors. This validates the recent directory-deletion deadline guard and macOS fail-closed rename regression correction. Full-suite and production mutation acceptance remain gated. See Validation Log commit `cbf840747727eb143424336dff87b74bf0c76e65`.

## 2026-12-03 — Correct macOS atomic rename regression expectations

Updated the macOS missing-native-primitive test to expect fail-closed `ENOTSUP` rather than a portable fallback, while asserting source and destination remain unchanged. Consolidated ten reported Ruff SIM117 nested context managers manually. Commits: `032fafb3e138cb16a0c8efe70de026f6abe66ae0`; `0a563f888c691e9a7e766fe1a60af7b895bd5e64`. Local revalidation pending.

## 2026-12-03 — Diffusers offline XPC transfer cancellation source

Added cancellation propagation to the Backend wheel-transfer adapter. Cancellation is checked during wheel hashing/copying and helper execution; the signed helper runs in a dedicated process group, with SIGTERM/SIGKILL escalation and best-effort remote/local stage cleanup. Added regressions for cancellation during copy and helper execution. Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; regression commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`. Local validation pending; Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — Guard Workspace directory deletion with Request deadline

Added `ProcessManager.assert_current_mutation_allowed()` immediately before `FileSystemManager.delete_directory` performs `os.rmdir`, and added a regression proving an expired mutation deadline leaves the directory untouched. Source: `350ac00b0ce8d9a05e4856e8fc8fe103a4b69ac9`; test: `84777be3a2ab754a789beb5fe63c9224ce45fa16`. Local validation pending; in-flight syscall interruption and production Workspace mutation gates are unchanged.

## 2026-12-03 — CU-F Desktop approval UI post-fix validation

Developer-reported targeted Flutter analyzer now reports `No issues found!` for ConversationTimeline and the two focused test files. Workspace Operation service and approval widget tests pass **12/12** after source cleanup commit `974016cb5f9c678a4128364acede36c601bb958d`. No formatter or dependency upgrades were performed. Full Desktop/macOS/E2E acceptance and production Workspace mutation remain gated.

## 2026-12-03 — CU-F Desktop approval UI focused validation

Developer-reported focused Flutter tests passed 12/12. The analyzer surfaced four informational style findings in ConversationTimeline; the redundant import and string-concatenation suggestions were corrected in commit `974016cb5f9c678a4128364acede36c601bb958d`. Post-fix validation remains pending. No formatter was run. Full Desktop/macOS/E2E acceptance and production Workspace mutation remain gated.

## 2026-12-03 — Verify embedded Offline Runtime Worker and live XPC capability discovery

Recorded developer-local evidence that a clean macOS Debug build embeds the Worker with the exact fully-qualified signing identifier and expected Team ID, both Worker and XPC Service pass strict code-signature verification, and the Runner-hosted capability probe successfully receives `worker_verified_execution_disabled` with `worker_ready=true`. No execution, sandbox, Team-bound signing, or Registry policy was enabled. Stage/transfer and full integration validation remain outstanding.

## 2026-12-03 — CU-F focused Backend validation PASS

Developer-reported targeted Ruff validation passed, and the focused provider-tool-definition, Workspace-tool-handler and Agent-Container-composition unittest selection passed 51/51. The evidence is limited to those named files/modules; full Backend, Desktop, E2E and packaged pytest runtime validation remain outstanding. Frozen builds continue to fail closed by omitting Workspace pytest execution until a trusted interpreter is available.

## 2026-12-03 — Persist explicit Worker code-sign identifier flag

Added `OTHER_CODE_SIGN_FLAGS = "--identifier $(PRODUCT_BUNDLE_IDENTIFIER)"` to both Debug and Release configurations of the `OfflineRuntimeWorker` target. A developer-local direct-target build using the equivalent explicit command-line override demonstrated that Xcode forwards the flag to `codesign`, producing the required fully-qualified CodeDirectory identifier with the expected Team ID and a valid strict signature.

Source commit: `79b7b195d25f7b1e0f002d59d4579c225c3ac865`. The persisted setting still requires validation through a clean Runner build and inspection of the embedded Worker; no XPC execution capability is enabled.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — Classify XPC capability diagnostic failures safely

Replaced the generic Runner diagnostic failure with a stable allowlisted category. Remote-object proxy failures are distinguished from connection invalidation; unknown errors map to a fixed fallback. Raw NSError text and paths are not logged. Added XCTest coverage for the mapping. This is diagnostic-only; Worker execution remains disabled.

Commits: `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed`, `fb54a267fc350400cbef98b8cd559f327b23ce17`, `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678`. Local validation pending.

---

## 2026-12-03 — Align XPC Worker verifier with Xcode embed location

Defined the embedded Worker path components in the shared protocol and updated Service static verification/runtime probing to use `Contents/MacOS/OfflineRuntimeWorker`, matching the actual Xcode bundle layout. Added an XCTest for the fixed path contract. Existing strict signature, Team ID, entitlement and execution-disabled checks are unchanged.

Commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40`, `e94c08442a4d769ddb74cc49a3960ff439e4104a`, `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e`. Local validation pending.

---

## 2026-12-03 — Isolate Runner XPC diagnostic from Flutter startup

The exact `--offline-runtime-capabilities` invocation now bypasses Flutter superclass startup and probes the XPC service from the sandboxed Runner process. Normal app startup is unchanged. This prevents missing Debug local-client authentication configuration from blocking a read-only XPC diagnostic. Source: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. Local validation pending; execution remains disabled.

---

## 2026-12-03 — CU-F recovery persistence-failure isolation regression

Added a regression proving that an ordinary persistence failure while fencing one expired Workspace Operation does not abort recovery of an independent expired claim. The failed candidate remains eligible for a later recovery sweep; the independent candidate is fenced as `outcome_unknown`; a subsequent sweep completes recovery without replay. Test commit: `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`. Local validation pending; production execution gates unchanged.

---

## 2026-12-03 — CU-F isolate malformed records during Workspace Operation recovery

Changed `WorkspaceOperationStore.recover_interrupted_executions` to isolate read/validation/persistence failures per record. A bad candidate is not modified or assigned a guessed terminal state; independent expired claims continue to transition to `outcome_unknown`. Added a regression proving a corrupt JSON record does not block recovery of a separate expired lease. Metadata-only diagnostics are emitted and process-control exceptions propagate.

Commits: `596ef9c45c449e28248ae8b8032fc885a7dc622b`, `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local validation pending; production execution gates unchanged.

---

## 2026-12-03 — CU-F Workspace Operation Store local validation

- Recorded developer-reported local validation for strict persisted schema and identifier checks: focused unittest suite 27/27 passed; targeted Ruff check passed. Formatter was not run/reported. Production Workspace mutation gate remains closed.

---

## 2026-12-02 — CU-F persisted Operation identifier validation follow-up

- Persisted Operation and Approval identifiers are now exact-string checked before regex matching; malformed numeric Approval IDs fail closed through the ledger error boundary. Added a fifth focused regression. Source: `f4b70fe64f06420dad62162fb8525ef1f373d81b`; test: `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c`. Local validation remains pending.

---

## 2026-12-02 — CU-F persisted Workspace Operation schema validation hardening

- Hardened persisted Workspace Operation validation against boolean schema-version values and non-object envelopes; digest verification now rejects malformed input shapes before canonicalization. Added four focused regression tests. Source: `1ed72bd942f233ad3aa1092472c1840df944acfa`; tests: `0a1246627d44d938e07558625cf469f4272c07fc`. Local validation pending; production mutation gate unchanged.

---

## 2026-12-02 — Read-only XPC capability diagnostic entry point
- Added `OfflineRuntimeClient --capabilities` as a fixed read-only command that invokes the existing signed, bounded XPC capability handshake and returns bounded JSON. No stage creation, wheel transfer, package execution or Registry mutation is performed.
- Added regression coverage for exact diagnostic fields, output size and the disabled execution flag.
- Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`. Local macOS build/test and handshake pending.

## 2026-12-02
- Disabled Xcode base-entitlement injection for OfflineRuntimeWorker Debug and Release. This prevents the automatically injected `get-task-allow=true` value that violated the existing Worker signing-metadata allowlist. App Sandbox, sandbox inheritance, Team signing and execution-disabled policy are unchanged. Commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.

## 2026-12-02 — macOS XPC embed destination path correction

- Set Runner's `Embed XPC Services` copy phase destination path explicitly to `$(CONTENTS_FOLDER_PATH)/XPCServices`; retained destination subfolder spec 16, signing attributes, target dependency, and XPC product reference.
- This follows developer-reported evidence that the prior Debug build omitted the service and Repository inspection showing an empty `dstPath`.
- Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.
- Local macOS validation remains pending; no XPC embedding or handshake PASS is claimed. Execution and Registry gates remain closed.

---

## 2026-12-02 — CU-F bounded Workspace writes and atomic platform rename

- Added a 1 MiB UTF-8 publication ceiling and limited each file-write syscall to 65,536 bytes, with Request mutation deadline checkpoints between calls and before file/directory fsync.
- Replaced racy check-then-rename fallback with Linux renameat2(RENAME_NOREPLACE) and macOS renameatx_np(RENAME_EXCL); unsupported environments fail closed.
- Added regression coverage for payload limits, bounded writes, deadline-expiry cleanup, native exclusive flags and unsupported-platform behavior.
- Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed; test commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.
- Local validation remains pending. In-flight syscalls/fsync are not forcibly interrupted; production Workspace mutation remains disabled.

---

## 2026-12-02 — macOS XPC service product reference correction

- Changed Runner's `OfflineRuntimeService.xpc` product reference from `wrapper.xpc` to `wrapper.xpc-service`, matching the XPC-service target product type and the Xcode-normalized local project.
- Kept the existing Runner target dependency, XPC Services copy phase, signing attributes and sandbox/entitlement configuration unchanged.
- Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.
- Local macOS rebuild, embedded bundle verification, nested signing/entitlement inspection and live XPC handshake remain pending; no integration PASS is claimed.

## 2026-12-02 — CU-F Partial Effect regression local validation PASS

- Developer pulled `main` through `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` and ran all six focused unittest modules: **72 tests, OK**.
- The new Partial Effect / durable UNKNOWN / no-replay regression is included in that run.
- Four-file targeted Ruff check, including the modified Workspace handler test, returned **All checks passed!**
- Runtime Extension and Managed Runtime diagnostics were log output; unittest reported no failures/errors.
- This is scoped local evidence only. Production Workspace Action execution remains gated pending remaining CU-F acceptance work.

## 2026-12-02 — CU-F partial Action-batch effect regression

- Added a handler-level regression for a two-Action approved batch where the first filesystem effect succeeds and the second Action fails.
- The test verifies partial effects are not rolled back or misreported as a clean failure: the Operation becomes durable `outcome_unknown`, survives reopening the ledger, and cannot be replayed by repeating the Tool call.
- Source/test commit: `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.
- Local validation of this new test is pending. Production Workspace mutation execution remains gated.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS

- After pulling the latest `main`, the developer reran the six focused unittest modules: **71 tests, OK**.
- The three-file targeted Ruff command covering Workspace Operation Store source and its related test modules returned **All checks passed!**.
- This closes the pending revalidation after the final import-spacing-only correction.
- Evidence is local and developer-reported; it does not claim full-backend lint, Desktop/Flutter, E2E, or production acceptance. Production Workspace Action execution remains gated.
- Next CU-F work: partial-effect/UNKNOWN persistence and no-replay regression coverage, syscall boundedness/platform semantics audit, and Desktop approval-surface validation.

## 2026-12-02 — CU-F final targeted Ruff import-spacing correction

- Developer-local six-module unittest selection passed: 71 tests, `OK`.
- The follow-up three-file Ruff check found one remaining `I001` in the Workspace Operation Store test module, caused by an extra blank line after imports.
- Removed the excess blank line in formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`.
- The 71-test evidence predates this whitespace-only change. Post-fix Ruff and unittest revalidation are pending; production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F regression contract corrections

- Aligned Workspace Operation Store test-target validation with the trusted handler: only canonical `test_*.py` targets are accepted; `*_test.py` aliases are rejected.
- Updated the Provider Tool Registry contract test to include the registered fixed-profile `run_workspace_tests` tool.
- The developer's pre-fix expanded local run was 69/71 (two failures). Both corrections are committed; post-fix validation remains pending.
- Evidence and exact failure details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — CU-F current execution and Desktop approval contract clarified

- Reconciled the Workspace Session contract with current source composition: Provider schema includes both Workspace execution tools, while production Action mutation remains disabled by the default-off handler gate and missing production ActionExecutor/ActionValidator injection.
- Recorded that the fixed-profile Workspace test handler is exposed through production ProcessManager composition and that the independent Flutter approval service/card is implemented in source.
- Explicitly separated source implementation from pending local Flutter/backend regression validation and retained the production mutation gate.
- Details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

## 2026-12-02 — CU-F targeted Ruff validation PASS (USER-RUN)

- Developer pulled `origin/main` through `ffea0a2779494604b3db2a1bece28281c5733bdf` and ran targeted Ruff from `backend/` over the seven CU-F source/test files.
- Result: `All checks passed!`; no findings remain in the targeted set.
- This is a focused lint PASS, not a full-backend lint or Desktop/E2E validation.
- The previously reported 37/37 focused unittests predate the final import-order-only edits and were not rerun by this command.
- Validation evidence: `docs/history/VALIDATION_LOG.md`. Production Workspace mutation dispatch remains gated pending remaining CU-F acceptance work.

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

## 2026-12-02 — ADR-080 CU-F Request-scoped Workspace mutation checkpoints

- Added trusted ActionMutationContext carrying Request ID and the earlier Session/execution-lease deadline.
- ActionExecutor routes the five CU-F filesystem Actions through ProcessManager's cancellation-serialized mutation guard.
- FileSystemManager checks deadline immediately before Workspace mutation syscalls for parent mkdir, temp file creation/write, atomic publication link, unlink, mkdir and rename.
- Added regression source for cancelled admission and deadline expiry between filesystem steps.
- The guard cannot interrupt an in-flight syscall; ambiguous post-dispatch outcomes remain UNKNOWN. Production execute_workspace_action stays disabled.
- Implementation commits: 701efb414f9def887f86bd391162ab4e58333dba, df05c93e09a70c38c7c188491cf7db127f0d799a, d394f424ee23ca506fda43b7f7e5e891988aa07e, 901b7a2010b23b28e7f591fe1fd915ffc934778b, a2be6d6b257bcf4b98e2973ecd4357fedbfa115f, 21d6a85f230e08476e40e80498dedac19667a586, 00c1d4a9212d71b94b25e5d432883e4502536806, 79d644c31c0b3abddb379721c8c8b68ee74f355b. Additional follow-ups: ProcessManager import/docstring `488263756a8248ada5a47f5eb5fe043cf4b52ecd`, `d2aa37f50ef53fe30ba4ee0f6173e2a45636bb3f`; Action model/executor formatting `54d5e90294c54a789252a3b59b7a85110fc04bb4`, `cc1b91ec8bf8a6e6df9606b5cea62f5bd90e94c7`; handler context allowlist decoupling `7c2552595c72665f9e525bfb9033847543dbfd25`; regression timing/import follow-ups `5e26e0e8e2cd674205624734e9c3fa183874c15e`, `98a44f93f7b2ed30b1394f12ad9cb4fc8c46c323`, `ba79f5643ea7e17b79de36a7c191d2f4dc560a08`.
- Local unittest, Ruff, compileall and runtime validation NOT RUN.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group for Personal Team signing

- Replaced the registered `group.*` identifier with the macOS team-prefixed identifier `<DEVELOPMENT_TEAM>.dev.miladshz.myagent.offline-runtime` in Runner and XPC service entitlements.
- Added matching build-expanded Info.plist identifiers and one shared Swift helper that validates the exact ten-character Team ID before Runner, service or helper resolves the App Group container.
- Added RunnerTests for valid team-prefix derivation and malformed Team ID rejection.
- Kept reciprocal Team-bound XPC signing requirements, App Sandbox, Worker inheritance and the invariant `execution_enabled=false`.
- This macOS-only identifier form does not require Developer Portal App Group registration or a provisioning profile. Ad-hoc signing is not supported by this Team-bound profile.
- Xcode build, signed entitlement inspection, container resolution and live XPC validation must still be run locally on macOS.

## 2026-12-02 — ADR-080 CU-F cancellation-serialized mutation guard foundation

- Added ProcessManager.run_with_request_mutation_guard to serialize one bounded synchronous mutation callback with Request cancellation latching and to reject expired deadlines before callback entry.
- Added regression source for cancelled/expired admission and cancellation-vs-mutation serialization.
- This primitive is not yet wired into ActionExecutor/FileSystemManager and does not interrupt an in-flight syscall; production Workspace mutation dispatch remains disabled.
- Implementation commits: f6e7a2288620c27a26ab1d130b3b88161f3dcf81, e9ea45836480a59c7b77c2c912d880c7ac3c8b40, import-order follow-up 8c4651223713e888fb138133271c7901f46e7a31, deterministic race-test follow-up f4e9e5770dbd4cb66099a53f3dc34939855cb494.
- Local unittest, Ruff, compileall and runtime validation NOT RUN.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate

- Disabled production registration of `execute_workspace_action` until hard deadline and cancellation enforcement cover synchronous filesystem mutations.
- Added a default-off internal handler gate and a regression proving that the Provider Tool is absent without explicit test-harness opt-in.
- Removed ActionExecutor/ActionValidator injection from the production AgentContainer Workspace Tool composition.
- Proposal, approval, durable Operation ledger and fixed-profile ProcessManager test execution paths are unchanged.
- Implementation commits: `88c812bd06fd1fe1d27fc9f3e62eba9ce974c77a`, `c754865daf6644fbbf960a0baf124af16198a372`, `16e9731bd448ac44f2fa269aae1b16de4f2fa124`, `d375f44aed54bb3d859095d8a7bd0ed19f1345b8`.
- Local validation was not run; production Workspace mutation dispatch remains unavailable.

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding

- Bound the full approved Workspace ActionExecutor batch to its owning Request in ProcessManager's request-local context.
- Request cancellation now reaches any child process registered by an ActionExecutor-dispatched action; ProcessManager's cancellation tombstone prevents a child from spawning after cancellation wins the admission race.
- Added a regression test that cancels during ActionExecutor dispatch, verifies no child process starts, and verifies the consumed Workspace Operation is recorded as `outcome_unknown`.
- Local tests, lint, compile/static checks and runtime validation were not run. In-flight synchronous filesystem syscalls are not forcibly interrupted; the broader hard-interruption/deadline acceptance gap remains open.

## 2026-12-02 — Fix malformed managed CPython resolver test fixture

- Corrected literal escaped newline sequences in the `asset` value construction in `backend/tests/test_diffusers_offline_runtime_installer.py`; the fixture now uses ordinary Python line breaks.
- This fixes a test-source syntax defect discovered by direct inspection. Local compile/test/Ruff validation remains pending; no PASS is claimed.
- Commit: `c9865b97723436e91213297ca84171035712e2de`.

## 2026-12-02 — Reapply OpenStep conditional signing-key quoting

- Re-inspection of the current `main` blob found all three `CODE_SIGN_IDENTITY[sdk=macosx*]` conditional keys were still unquoted, contradicting the earlier parser-fix record.
- Quoted all three keys in the Xcode project file.
- The latest developer-local Xcode build failed while loading the project and did not produce `desktop.app`; local parsing/build validation remains pending.

## 2026-12-02 — macOS project parser and scheme discovery validated

- Developer-local macOS checks now pass: `plutil -lint` reports the Runner project as OK, and `xcodebuild -list` successfully discovers the Runner scheme from both the project and workspace.
- Xcode lists Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient targets. This confirms project parsing and scheme discovery only; build, signing, provisioning and live XPC validation remain pending.

Validation: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — Fix macOS Xcode project conditional signing keys

- Quoted all three macOS-SDK-qualified `CODE_SIGN_IDENTITY[sdk=macosx*]` build-setting keys in `desktop/macos/Runner.xcodeproj/project.pbxproj`. The unquoted bracket suffix caused Apple's OpenStep property-list parser to stop at the first conditional setting (line 680), preventing Xcode from loading the project and discovering the Runner scheme.
- Added a macOS project-file validation note to the XPC build documentation.
- Developer-local evidence before the correction: `pl < "$PROJECT"` reported the underlying parse error, `Expected ';' or '=' after key at line 680`; the local project blob SHA matched the repository blob SHA. No post-correction macOS validation has run yet.
- Xcode project parsing, scheme discovery, build, signing and live XPC validation remain pending; no PASS is claimed.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Documentation: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — ADR-080 CU-F separate Desktop Workspace approval surface

- Added authenticated Flutter transport for Workspace Operation list and exact-digest approve/reject endpoints.
- Added a dedicated Workspace approval card in ConversationTimeline; Computer Use application Operation approval remains separate.
- Displayed immutable intent, proposed Workspace Action parameters or fixed pytest target, deadline and status. Non-pending and unknown-outcome records do not expose decision controls.
- Checked the decision response against Operation/Request/Conversation/digest and selected decision. Approval records the decision only; it does not trigger Workspace execution.
- Added transport and widget regression source. Flutter formatting, tests, analyzer and Desktop runtime validation were NOT RUN; no PASS is claimed.

Implementation: desktop/lib/services/workspace_operation_service.dart, desktop/lib/main.dart, desktop/lib/widgets/conversation_timeline.dart.
Regression source: desktop/test/workspace_operation_service_test.dart, desktop/test/widgets/workspace_operation_approval_test.dart.
Source commits: 8fa1ad2c59c7685eb531582da7ddc8463ea81951, 0e73dc3c5e544efdbc0e6d18a5e5607c039b908b, 40c109cef27ca266419626f1de8287c64d8e8670, 59474645ca32bdd69087a5d782f51ab04959329f, 9ff5d4fb0cffdb92315f8a5243a475b6b6d82795, aafe6dadbd86c474245a0e088d2bffa9c3400e95, 83fbf07b8ecb25c0eaa02a087fc87362cd9748db.

## 2026-12-02 — Resolve bundled CPython for frozen Diffusers installer

- Added a frozen-app interpreter resolver for the pinned CPython 3.14.10 install-only runtime.
- Validates exact runtime provenance and rejects symlinked, non-regular, non-executable or escaped interpreter paths.
- Venv creation now uses bundled CPython instead of the PyInstaller bootloader; source checkouts retain `sys.executable`.
- Added source-mode/frozen-layout/provenance-drift/symlink regression cases. Local validation remains pending.

---

## 2026-12-02 — macOS SDK signing identity and CLI provisioning

- Added an SDK-qualified macOS signing identity at project scope so command-line Worker/Client targets resolve the configured Apple Development certificate instead of the legacy Mac Development default.
- Documented the Xcode command-line build invocation with `-allowProvisioningUpdates`; Runner and XPC service already use automatic signing, but provisioning cannot be generated/downloaded without this command-line permission.
- Preserved the shared Team ID, App Group, XPC peer-signature checks and all entitlements. No ad-hoc signing fallback was introduced.
- Developer build evidence: Flutter dependency resolution succeeded; Xcode build failed because Worker/Client requested a missing Mac Development certificate and Runner/XPC service provisioning profiles were unavailable. The source correction is pending local macOS revalidation.

## 2026-12-02 — RequestStateManager Ruff cleanup

- Corrected standard-library import ordering and moved `Callable` to `collections.abc`.
- Marked the transition map as a `ClassVar`, retained `timezone.utc` with documented UP017 suppressions to preserve Python 3.10 compatibility, and simplified equivalent status-validation branches.
- Kept broad exception handling only at explicit persistence and injected-callback boundaries, with local BLE001 rationale; these paths intentionally fail closed or preserve durable terminal state.
- Preserved explicit trailing-`Z` parsing compatibility for Python 3.10 rather than applying Ruff's unsafe FURB162 rewrite.
- Developer-local evidence: the focused RequestStateRecovery unittest suite passed 8/8 before this lint-only cleanup. Ruff reported 28 findings; this commit addresses the reported source findings. Re-run Ruff and the focused suite locally to establish post-change validation; no post-change PASS is claimed.

## 2026-12-02 — macOS XPC signing configuration and request reconciliation diagnostics

- Centralized Apple Development signing identity and Team ID resolution at the Xcode project level so Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient inherit one consistent signing team.
- Added an ignored per-developer LocalSigning.xcconfig override and a tracked example; no developer Team ID, certificate fingerprint or email is committed.
- Removed the Runner-only ad-hoc identity override that could leave embedded native targets with an empty signing identity.
- Terminal Request reconciliation now silently skips ordinary Requests and valid nonterminal Computer Use Requests; malformed identities and genuine state mismatches remain diagnosable.
- Added regression source for ordinary terminal and active nonterminal Request filtering.
- Validation: source changes and regression tests committed; local macOS Xcode signing/XPC build and backend tests are pending developer execution. No local PASS is claimed.

## 2026-12-02 — Batch 3 chunked wheel transfer and verification

- Replaced filename-only wheel inventory with at most 128 sorted descriptors containing safe filename, exact size and lowercase SHA-256; per-wheel size is capped at 2 GiB.
- Added a streaming SHA-256 implementation, using CryptoKit on macOS and a pure-Swift fallback for portable regression testing.
- Added bounded 256 KiB XPC chunk transfer with strict sequential offsets, exclusive no-follow file creation, exact 0600 file mode, final digest verification and exact stage inventory verification.
- Added writeWheelChunk and verifyStage to the XPC service and Runner client, with per-operation timeouts and strict response decoding.
- Added regression coverage for SHA known vectors, successful multi-chunk writes, invalid offsets, digest mismatch, symlink and extra-file rejection, and oversized chunks.
- Linux Swift harness: 14 StageStore XCTest cases plus 3 protocol descriptor cases passed (17 total); RunnerTests contains 55 unique test methods. macOS Xcode/XCTest, App Group provisioning, live XPC, CPython execution and Backend integration remain pending.

Implementation commits: request wheel descriptors 09c9aa6b1818eca93d0940c76bb0c4011de359e3; streaming SHA source 693144db55001571d0d96717d334ef46ec92044c; service/test SHA membership f30ebc944d292b53109f34e1890e1d883fd4518e; stage chunk write/verify 238c11f2381c9b3ee53b5355a2c3adf55c668dee; response validation 5ee273eb1adc8b602c3ad75cdc9f6d58708d85db; XPC service operations b16e9c1de27ab53d6009e2dd9e7ad5e611f08659; Runner XPC client cdc05d72a395e463a0a1eb4f778e6c1ac3f3c044; wheel regression tests 58b6241e748c50fd3ccb1cb69954ede83a4a460f; CryptoKit acceleration a192627f996c826a4bf407bbba857efab567dc9b; XPC timeout bounds 57c33f4b796355cf344ef83343879d64af5aa7de; exact file modes 3e26718a7260eecdd054aff9f0b3098228740b4c; staged wheel mode regression 9a943bf7bbc2b496a026fc28ebbef3be30bcbcc2; Worker verify-stage ordering 5b3ffcf6dd7df037395638e14980d9560fbb7d99; request descriptor and wheel tests b2c8206687ac253bbc875cf5624e0ca842f2331b.

---

## 2026-12-02 — Batch 3 App Group stage ownership and cleanup

- Added a bundle-fingerprint-bound seven-field Worker request schema.
- Added XPC prepareStage/discardStage operations and async Runner client methods with bounded response validation.
- Added a no-follow App Group stage store using descriptor-relative openat/mkdirat operations, private owner markers, an eight-stage cap, ownership verification and bounded recursive cleanup that unlinks symlinks rather than following them.
- Added RunnerTests regression source for valid stage creation, duplicate/mismatched owner, symlinked roots, tampered markers, invalid requests, symlink-safe cleanup stage-count limits, owner-marker retention after a bounded cleanup failure, and App Group root symlink/permission validation.
- Linux Swift type-check and nine-case XCTest harness passed; macOS Xcode/XCTest, App Group provisioning, live XPC, wheel transfer and CPython execution remain pending.

Implementation commits: StageStore source e46717f1e53bff4fe0ed36d789fa2078e3044eaf; shared Runner protocol source 4d433f5e17a440c99157ec50f74065ee996c0124; Xcode membership 78e3a751e81cb96ac7f52f18bf4909277fbb2599; request-bound stage API 6f620b86d8899dc6441968924e3a96c9a67ee845; Runner prepare client 43ff42013c90fe971a2f307e23beef76d89099b2; service cleanup 7f103f9a8a0be76d1ff2170963c78e38c4f28f1e; discard response validation da72d37ab58c36686da05f6f8494a92d8380c498; Runner discard client 264f9c3a82bccf7bd800df65719cf6ba927d621c; stage regressions 41837ebb20f5ccfb216d286683275461166e7355; inode-bound cleanup 1ffe2b7b78e289ecb14464a5539d3ffe59a6d672; serialized mutations 0d8fa454e79d4e43aa603ea2c55cc8e660619822; mismatch-safe cleanup regression d026c47b571ab8985c7066013ff4c1f32d16be0c0; retain marker on cleanup failure 1c1d5961d22b7372df4918abe980037bba77f244; cleanup failure regression 0d0faeb41f6612eb858ee1620b3aa672eb7901ea; safe root validation b1b2c2f3f52abff054461169629e332e7b6a4b6d; capability root alignment 14dce9c86af6ce8703718f8316aee91645af025a; safe root regression 52cecab3abea5eb17b0638aedbc0a0c98891a222; root inode/permission hardening b1b2c2f3f52abff054461169629e332e7b6a4b6d; service capability alignment 14dce9c86af6ce8703718f8316aee91645af025a; reject non-writable roots 9aa2b82ca8ff16befc8ccc2a816866e3cef113dd; enforce owner-marker permissions 92659de07396d832d52c98e460d3b65451b4a57c.

---

## 2026-12-02 — Batch 3 Worker probe path/output hardening

- Reject symlinked XPC Contents and Executables directories before static Worker signature verification.
- Bound Worker probe stdout reads to 513 bytes and reject empty/oversized responses.
- Added regression coverage for verified worker readiness while execution remains disabled.
- Linux source-equivalent parser/type-check and direct protocol/signing/probe harnesses passed; macOS Security.framework, Xcode, XCTest and isolation validation remain pending.

## 2026-12-02 — Batch 3 bounded Worker runtime entitlement probe

- Added a fixed-path child launch after strict static signature validation; only the --protocol-version probe is accepted.
- Applied a minimal child environment, bounded execution deadline and terminate/SIGKILL escalation.
- Worker reports App Sandbox, sandbox inheritance and network-client entitlement values using Security.framework; the service validates an exact bounded response.
- Capability worker_ready now depends on App Group availability, static signature/entitlement validation and successful runtime entitlement probe. execution_enabled remains false.
- Linux parser/type-check and direct probe harness passed on source-equivalent copies; macOS Security.framework, Xcode, XCTest, live XPC, sandbox policy enforcement and filesystem/network tests remain pending.

Implementation commits: request schema `988b307014c3bf94ab3f53a2e1f88e9ef74e1364`; request regressions `9753062e0859f6bf80a692853358721a3782e8a6`; signing policy `f3a91fa9f94e87088609e908fdc4b07152767380`; static verifier `601c01df0b7cad892f7604edc4351e219f3a48bc`; signing regressions `d4e6dd2a211d6f202d22f5bd9c0d52c2e9525771`; reject attachable signatures `958de7a26c687e191c2093970e4c70b75841b5a7`; runtime probe response `73d05260220403708381f3f3612a6f584926a314`; Worker entitlement probe `113ac444b36ecfd04a7269cf9937436d3b0e4f69`; bounded service launch `1ab34ab59923121ba95dabdb915697faeba060b6`; symlinked bundle-path rejection `7ef4cef612fe2e8e6a4caf95203b0bc222f5612d`; bounded stdout `fd67df4e891aec0c41cf129f1f5c076e69b6287e`. Related regression/docs commits: `82058edc83c23bc4a9e609296bc0bdfbe561569a`, `3a1ef5402324623a3a5a8f4ac4fe35b887960087`, `f1220779e08e82288d897439fe5e0653f1706ece`, `df199a711d1791a8aeec2e3a7aa76573f0acc8cf`, `fcf4c354350d5d8d261ed9319d2cd32108a2a057`, `64179ec47c434ee67b60f04dcf17bfdf710a9fcb`, `f333b7211ca402295592a99b2a7e7d2a8901f5d9`.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease ownership and startup recovery

- Added opaque non-renewable execution leases bounded by the approved Operation deadline and a 300-second ceiling.
- Bound terminal result/UNKNOWN updates to the exact unexpired lease holder; hid lease tokens from public Workspace Operation get/list projections.
- Wired lease-aware Workspace Operation recovery into Backend startup; only expired or legacy lease-less executing claims become `outcome_unknown`, without Action replay.
- Added regression source for active/expired lease behavior, stale owner rejection, token privacy and startup recovery ordering.
- Tests, lint, compile and runtime validation were NOT RUN by explicit instruction. No PASS is claimed. Workspace execution remains disabled.

Commits: source `d8cad02e`, startup `250f6d7c`, regression `3cad74a3`, `77f76935`, `a8e1c555`, `730c0d76`, hardening `a389bc68`, `82268834`, `51c8ebb0`; additional legacy/explicit-UNKNOWN regression `bec1c0f6`.

---

## 2026-12-02 — Batch 3 embedded Worker static signature preflight

- Added fixed-path executable metadata checks and strict Security.framework code-signature validation bound to the Worker bundle identifier and build Team ID.
- Added a shared signing-metadata allowlist requiring App Sandbox and sandbox inheritance; network, user-selected-file, automation, temporary-exception, unknown and attachable-debug entitlements are rejected.
- Compiled the shared protocol/policy helper into the XPC service target and added RunnerTests regression source.
- Linux syntax/type-check and direct signing-policy harness passed on source-equivalent copies. macOS Security.framework validation, XCTest and signed-bundle verification remain pending.
- The service still does not launch the Worker or prove effective inherited sandbox. Execution and Registry activation remain disabled.

Commits: f3a91fa9f94e87088609e908fdc4b07152767380, ae0a54aad70a9823ed996b550162efb74c35bfdd, 601c01df0b7cad892f7604edc4351e219f3a48bc, d4e6dd2a211d6f202d22f5bd9c0d52c2e9525771, 958de7a26c687e191c2093970e4c70b75841b5a7, a84c63abc42c6aa6ef3846a91316cb913dde3d1d.

---

## 2026-12-02 — ADR-080 CU-F focused Workspace Operation regression validation PASS

- Developer-local unittest run passed all 20 tests across `test_computer_use_provider_tool_definitions` and `test_computer_use_workspace_operation_store`.
- Coverage includes closed Provider Tool schemas, canonical Action parameters, digest-bound Workspace Operation state transitions, cross-process claim exclusion and regular non-symlink lock-file creation.
- Evidence is developer-supplied terminal output; Ruff, compileall, wider Backend, Desktop/Xcode and end-to-end validation were not run or claimed. CU-F remains partial; Workspace execution Tools remain unavailable.
- Exact command and evidence boundary: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — Batch 3 bounded macOS Worker protocol v1 source

- Added typed Worker request/response models with a closed command enum and strict bounded request validation.
- Enforced exact request keys, opaque request/stage identifiers, timeout bounds, sorted unique wheel inventory, safe basename-only wheel names and stable path-free error codes.
- Added RunnerTests regression source for accepted and rejected request/response shapes.
- Linux Swift syntax/type-check and a compiled protocol harness passed; XCTest and macOS/Xcode validation were not run.
- Worker remains identity-probe-only; XPC dispatch, signature/effective-entitlement verification, stage transfer and Backend integration remain pending. Execution and Registry activation remain disabled.

Commits: `988b307014c3bf94ab3f53a2e1f88e9ef74e1364`, `9753062e0859f6bf80a692853358721a3782e8a6`.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction

- Fixed `_exclusive_lock` to acquire the existing per-instance thread `RLock` before taking the persistent OS-level lock; removed accidental recursive context-manager entry.
- Added regression source asserting a ledger transaction creates a regular, non-symlink lock file.
- Source commit: `588aea42ea11261abaf0dedf62c5fd450d54439c`; regression commit: `a4382319e0e5902bda4919e162fd480a3bf3ff76`.
- Tests and validation were NOT RUN by explicit instruction. No PASS is claimed; Workspace execution remains disabled.


## 2026-12-02 — Batch 3 inherited worker executable scaffold

- Added a separate `OfflineRuntimeWorker` command-line target and made the XPC service depend on it.
- Embedded the worker in the XPC service Executables directory with code-sign-on-copy.
- Added worker entitlements limited to App Sandbox plus `com.apple.security.inherit`.
- Factored a bounded protocol-v1 identity probe into a shared helper compiled by the worker and RunnerTests; it rejects all invocations except `--protocol-version` and always advertises execution disabled.
- Added RunnerTests regression source for the accepted identity response and rejected install/path/extra-argument invocations. XCTest was not run.
- The XPC service does not launch or verify the worker. Capability remains `worker_ready=false`, `execution_enabled=false`; no installation, Registry activation or Backend integration is enabled.
- Local Swift parser, protocol-helper harness (109-byte response plus accepted/rejected invocation cases) and entitlement plist lint passed on source-equivalent copies; Xcode build, signing, effective-entitlement inspection, XCTest and XPC integration were not run.


## 2026-12-02 — Batch 3 Runner XPC regression source integrity

- Restored `RunnerTests.swift` to a single `RunnerTests` class declaration and retained unique XPC staging negative-case test names.
- This is a test-source structure correction only. XCTest was not run; no validation PASS or installer readiness is implied.

---

## 2026-12-02 — Batch 3 dedicated App Group staging boundary

- Added `group.dev.miladshz.myagent.offline-runtime` to Runner Debug/Profile/Release and the no-network OfflineRuntimeService entitlements.
- Extended the read-only XPC capability response with `staging_available`; the service resolves the App Group container and verifies its root with `lstat`, rejecting symlink/non-directory roots.
- Updated the Runner v1 decoder to require the new typed field, reject worker readiness without staging, and added regression source for missing-field and missing-stage rejection.
- Removed the duplicate OfflineRuntimeService target reference from the Xcode project target list.
- No App Group writes, worker launch, package execution, Backend integration or Registry activation were added. Tests/build/signing were not run. The App Group must be registered for the signing Team before provisioning/build validation.
- Batch 3 remains PARTIAL/BLOCKED; Diffusers installation remains disabled.

---

## 2026-12-02 — Batch 3 native offline runtime XPC service foundation

- Added `desktop/macos/OfflineRuntimeService` with an XPC service Info.plist, App-Sandbox-only entitlements and a read-only capability handshake.
- Added the XPC service product target to `Runner.xcodeproj`, embedded under `Contents/XPCServices`, and added the Runner-side XPC client.
- Enforced reciprocal Apple-rooted code-signing requirements for the exact Runner and service bundle identifiers and the build Team ID. Ad-hoc/missing-Team-ID builds fail closed.
- Added native decoder/signing-requirement regression tests. Tests were added but not executed.
- This is a handshake only: `worker_ready=false`, `execution_enabled=false`. App Group stage creation/transfer, inherited worker, command protocol, Backend integration, macOS build/signing and integration validation remain pending. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — Diffusers Batch 3 CPython artifact pin consistency correction

- Reconciled ADR-130, the Runtime Package Installation Contract and the Diffusers offline-install roadmap with the already selected and packaged PBS 20261124 CPython 3.14.10 ARM64 `install_only` asset (asset ID `788331023`, 27,090,882 bytes, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`).
- Explicitly marked the full `pgo+lto-full.tar.zst` asset as not selected. Provenance for the install-only archive is bound to the immutable release and exact asset metadata because `PYTHON.json` is absent.
- Supersedes the earlier changelog note that incorrectly described the full archive as selected. No source/runtime behavior changed.
- No local tests, shell validation, Xcode build, signing or XPC validation were run. Batch 3 remains PARTIAL/BLOCKED; installation and Registry activation remain disabled.

## 2026-12-02 — Validate relocatable CPython install-only runtime candidate

- Selected the smaller immutable Python Build Standalone 20261124 CPython 3.14.10 ARM64 install-only asset after developer-local digest verification and runtime probes.
- Recorded reported successful archive-link audit, arm64/macOS 11.0 Mach-O review, standard/native imports, venv/pip and relocation checks.
- Superseded the full archive as the runtime acquisition choice; the install-only archive omits PYTHON.json, so provenance is pinned by release/asset identity and SHA-256 and license/SBOM review remains open.
- No repository tests, Xcode packaging, XPC integration, runtime install, Registry activation or MPS inference is claimed.

---

## 2026-12-02 — RequestWorker lint follow-up

- Sorted imports, adopted `datetime.UTC` and built-in `TimeoutError`, and documented intentional fail-closed broad exception boundaries.
- Annotated the test fixture's terminal status set as `ClassVar`.
- Local Ruff revalidation pending.

---

## 2026-12-02 — Conversation-owned execution metadata routing

- Conversation-bound Requests now use a request-local transient execution context; they do not resolve or persist `ProjectContext` metadata.
- The normal Provider `execution` transport and validated Action lifecycle remain unchanged.
- Requests without a Conversation ID retain ProjectContext persistence.
- Added RequestWorker propagation and ExecutionEngine non-persistence regression sources. Local validation pending.

---

## 2026-12-02 — ADR-080 CU-E code implementation complete

- Completed the fixed single-batch CU-E code scope on main, covering all eight normative feedback-routing/continuation requirements and applicable locked lifecycle/recovery amendments.
- Reviewed the durable feedback projection, exact Request/Session/Provider/Model binding, deadline/cancellation/revision fences, atomic at-most-once claim, Worker admission, approval-rejection feedback and startup recovery paths.
- No further in-scope code gap was identified; no speculative or adjacent changes were added.
- Tests, Ruff, formatting, static checks and runtime validation were NOT RUN. No PASS or correctness claim is made.
- This is CU-E code implementation completion only, not full ADR-080 E2E acceptance. CU-E remains one batch and is not to be reopened without a separate explicit owner decision.

---

## 2026-12-02 — ADR-130 acquisition wording consistency correction

- Corrected ADR-130 so its decision paragraph consistently selects the pinned PBS `full` archive, rather than describing `install-only` as the initial candidate.
- Clarified that the recorded SHA-256 is publisher-declared metadata; packaging must independently recompute and compare the digest against downloaded bytes before extraction.
- No source code, packaging, XPC target, or runtime behavior changed. No tests, build, archive download, or local integrity validation were performed.

## 2026-12-02 — Advance CPython runtime pin to immutable release 20261124

- Superseded the earlier `20261026` candidate with the newer immutable Python Build Standalone release `20261124`.
- Pinned the GitHub-verified release commit and full CPython 3.14.10 ARM64 PGO+LTO asset ID `788331076`, size `63,956,835` bytes and publisher-declared SHA-256 `78d8599bafd4d505618dfe170f86d2acf4e0f3619de6280e9112ca0d7f705733`.
- Full archive remains required for `PYTHON.json` and license metadata; install-only is not used as the acquisition artifact.
- No archive download, local digest, license/SBOM review, packaging or runtime validation has occurred. Diffusers installation remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E feedback event domain validation

- Tightened the shared live/startup durable feedback selector to accept only `succeeded`/`failed` Operation outcomes and `approved`/`rejected` Approval decisions.
- Added regression coverage proving malformed older event candidates cannot be hidden by a valid later feedback event in either live resume or startup recovery.
- Source: `c2152060251a341126240c9d14488dfc09e5edb3`; regression: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
- Tests and static validation NOT RUN; no PASS is claimed.

## 2026-12-02 — Select full CPython archive for auditable macOS ARM64 packaging

- Replaced the install-only acquisition candidate with the full immutable Python Build Standalone `20261026` CPython 3.14.10 ARM64 PGO+LTO archive.
- Pinned official asset ID, byte size and publisher-declared SHA-256; upstream documents that full archives include `PYTHON.json` and `python/install/`, while install-only archives omit the manifest and build metadata.
- Required digest verification before extraction, manifest/license review, staging only the install subtree, and retaining required compliance metadata without shipping build artifacts.
- Archive download/local verification, license/SBOM, dependency closure, code signing and macOS compatibility remain pending. Diffusers installation remains BLOCKED.

## 2026-12-02 — ADR-130 dedicated CPython runtime prerequisite

- Identified that the packaged Backend is a PyInstaller onedir frozen executable and its `sys.executable` is a bootloader, not a Python CLI.
- Added a prerequisite to bundle a digest-pinned, relocatable CPython 3.14 arm64 runtime before implementing the no-network XPC service and Worker.
- Kept the Seatbelt runner fail-closed; no Homebrew access, broad filesystem read or unsandboxed fallback was introduced.
- Documentation/architecture only. No source code or local validation was changed/performed. Diffusers installation remains BLOCKED.
## 2026-12-02 — ADR-129 macOS offline installer isolation redesign

- Recorded a native App Sandbox XPC isolation service with a no-network entitlement boundary, dedicated offline staging App Group and signed inherited worker as the next supported macOS execution design.
- Kept the existing Seatbelt runner fail-closed; broad root reads, unrestricted file reads, Linux-container substitution and unsandboxed fallback are explicitly prohibited.
- Added the required native implementation and local validation sequence to the Diffusers offline-install roadmap and Runtime Package Installation Contract.
- Documentation/architecture only. The XPC service, worker, signing, Backend bridge and integration tests are not implemented. Diffusers installation remains BLOCKED.
- Source validation: NOT RUN; no PASS is claimed.
## 2026-12-02 — Project and Conversation context deletion lifecycle hardening

- Project deletion now invalidates the ExecutionEngine's cached ProjectContext under the same lock used for context resolution, before deleting the durable Project record.
- Invalidated stale ProjectContext references cannot write the deleted record back to disk; workspace files remain preserved.
- Added regression source for stale ProjectContext write fencing and Conversation transcript/context unavailability after deletion.
- Local validation pending; no PASS is claimed.
Source commits: ProjectContext `b993916239332fbf27018abfcd728cdcbc365fb5`; ExecutionEngine `f6507791373516cd8639142e9f30aae29391c026`; Project API `a0f32a4f1ddeeaa7010baa7864d599d56ea3f2e5`.
Regression commits: execution-context tests `6745ca56bb360ab3eb8ba80ef6ba0f019e50d9dd`; conversation-store tests `3b118f34a6522d49ba463c576e8b550b2577a63c`.

## 2026-12-02 — ADR-080 CU-E isolated interrupted Session recovery

- Isolated ordinary load/validation/recovery failures to individual Session candidates during startup recovery.
- Added an aggregate `rejected` count and metadata-only diagnostics; independent Sessions continue.
- Preserved unknown Operation no-replay and Session event-ledger/CAS semantics.
- Added regression source for one unreadable candidate alongside an independently recoverable Session.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `2596c6d`; regression: `bc93a02`; import-order follow-up: `fc50051`.

---

## 2026-12-02 — CPC-001 ChatGPT outbound prompt mismatch code-unit diagnostics (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

- Extended the existing fail-closed outbound prompt mismatch diagnostics with at most 12 UTF-16 code units from the expected and captured strings, beginning at the first differing index.
- Only numeric code-unit values are logged; prompt text and captured body content remain unlogged. Exact full-string equality remains mandatory for acceptance.
- Added focused tests for bounded numeric formatting, malformed diagnostic values and UTF-16 surrogate units.
- Source: `eed05fc7a9927c7b1122dd6b2b82d751364b5fa1`.
- Regression: `c7ea13fcdb87ac3ab73e2b2ea640e9ec58aae8a9`.
- Local validation is pending. CPC-001 Batch 5 remains ACTIVE; no provider success or fix of the underlying prompt mutation is claimed.

---

## 2026-12-02 — ADR-080 CU-E atomic Request/Session admission against cancellation

- Serialized Task-level Session-store creation with Request cancellation/terminalization under the Request admission lock.
- Rejected Session creation when the Request is no longer in its exact initial `created` admission state; terminal Requests are preserved.
- Added threaded terminalization-race and already-terminal admission regression sources.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`, typing `3ec73e2880e2256636fe49c79a34fe6cdb9c25b7`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`.
- Regression: `483d4cf54df371f806ed8fe0e333e91458a308b7`.

---

## 2026-12-02 — ADR-080 CU-E exact Task-level Session admission Request proof

- TaskRunner Session admission now requires an exact built-in Request dictionary and exact Request identity before comparison.
- Conversation/Provider/Model bindings, Provider fingerprint and timezone-aware Request timestamps are type/format checked before Session construction.
- Present Task postcondition manifests are checked for exact built-in containers, keys and scalar types before canonical validation.
- Added regression source for custom Request mappings, hostile embedded Request identity and malformed Provider binding.
- Source: `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.
- Validation was not run by explicit user instruction. CU-E remains PARTIAL.

## 2026-12-02 — Diffusers symlink regression test correction

- Latest local validation reported 2 failed / 11 passed. The sandboxed venv bootstrap continues to receive EPERM on the exact Homebrew BINDIR Python path.
- The additional unit-test failure was an incorrect expectation: macOS temporary paths can also traverse the `/var` symlink. The assertion now includes that symlink when present.
- This is a test-only correction and does not claim to fix the Seatbelt integration failure. Local revalidation is pending; Diffusers Batch 3 remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences

- Terminal cleanup retry now rejects custom Request mapping subclasses and non-built-in lifecycle status values before accessing/evaluating them.
- Startup terminal reconciliation now requires an exact built-in live Request dictionary and exact built-in snapshot/live status strings before comparison.
- Added regression source for hostile mapping accessors and equality-raising status values; invalid candidates fail closed while independent Requests continue.
- Source: `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`; regression: `ba95b107662247b52916aa81c36e52ca0c64f88d`.
- Validation was not run by explicit user instruction. CU-E remains PARTIAL.

## 2026-12-02 — Diffusers Seatbelt exact Homebrew symlink vnode metadata

- Developer-local validation on the pulled revision reported 1 failed / 11 passed for the macOS sandbox integration; Ruff passed and compileall/diff-check emitted no diagnostics.
- The failure path is the configured Homebrew BINDIR Python executable. Its component chain contains exact symlink vnodes, while the existing ancestor metadata rule is restricted to directory vnode type.
- The sandbox profile now grants file-read-metadata only to symlink components discovered with `lstat` along the already verified exact Python executable paths. It does not grant a Homebrew subtree or file contents.
- Added regression coverage for exact symlink-component discovery and profile inclusion. Local validation of this follow-up is pending; Diffusers Batch 3 remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

The live Task Request Operation-scope handoff now requires more than a matching Operation ID and a dictionary-shaped feedback field. Every terminal Operation release path passes the authoritative terminal Operation snapshot into the guard. For a live `awaiting_computer_use` Request, release authorization requires the complete Session event ledger to prove the same Operation ID and succeeded/failed outcome, and the persisted feedback must validate against the Session and exactly equal the canonical digest-bound projection rebuilt from the authoritative terminal Operation. Missing Operation proof, empty/forged feedback, mismatched outcome, malformed ledger or unreadable evidence fails closed and preserves the Request Operation scope for the atomic TaskRunner feedback claim.

Implementation: `backend/agent/computer_use/operation_terminal_verification.py`.
Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`.
Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression commit: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence

- Terminal Session reconciliation now validates the canonical digest-bound Operation feedback proof before replay return or lifecycle transition.
- Validation covers terminal success/failure attestation, verification digest, success conditions, and the complete verified Action outcome/evidence ledger.
- Empty or forged terminal attestation dictionaries fail closed without Session mutation.
- Added regression source for malformed success and failure attestations.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0, bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## 2026-12-01 — Seatbelt host-Python path traversal diagnosis

- Added narrowly scoped file-read-metadata access for directory ancestors of the lexical and resolved host Python launcher. This addresses path traversal through a venv launcher/symlink without granting file contents or broad /Users reads.
- The metadata rule is restricted to directory vnode metadata and exact ancestor paths; staging writes, executable mapping, deny-by-default, and network denial remain unchanged.
- The local macOS integration test has not yet been rerun against this change. Diffusers offline runtime remains BLOCKED pending local validation.

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding

- Session reconciliation replay now binds the durable event's Operation ID and terminal status to the authoritative Operation snapshot.
- Malformed/missing event outcome metadata and same-ID outcome drift fail closed with a reconciliation conflict.
- Added regression source for matching and mismatched terminal outcomes.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6, 23d87dd429ab55129930ed8a7334b77b5e02a27c.

---

## 2026-12-01 — Diffusers Seatbelt explicit process-exec scope

- The macOS integration test still reports Seatbelt `execvp` EPERM for the host Python after executable mapping was narrowed.
- Added an explicit `process-exec` rule limited to the private staging subtree, the exact host Python launcher/target, and `/usr/bin/true` for preflight; network remains denied and writes remain staging-only.
- Added profile regression assertions. Local macOS validation is pending; no isolation success or installation is claimed.

Commits: 278438498cdb652e82889635d71516172bbb6519, 6dfd93d8f7b91bc5e8d812dfe13b74ac01c771c1.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof hardening

- Added exact identity and container fences to terminal Operation verification and post-claim verifier-envelope handling.
- Type-fenced Action Ledger, action parameters/postconditions and durable evidence metadata.
- Changed live feedback handoff scope release to fail closed when Session/event-ledger proof is missing, malformed or unreadable.
- Added regression source for string-subclass identities, custom Operation mapping, custom Action Ledger and malformed feedback event ledger.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0, 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — CPC-001 Batch 5 ChatGPT outbound prompt mismatch diagnostics

- Reproduced local macOS ChatGPT bridge failure with a parsed outbound request body and a same-length (1497-character) candidate string that did not exactly equal the expected prompt. The strict gate remains fail-closed.
- Added bounded common-prefix/common-suffix and first-difference metadata for same-length candidates; no prompt or candidate content is logged.
- Added regression coverage for rejecting a same-length prompt mutation.
- Live smoke evidence is recorded as FAIL; diagnostic refinement and regression test require developer-local validation. CPC-001 Batch 5 remains ACTIVE.

Commits: `e06471f5da1ac18eac602039a3238e60f8afc42f`, `2a7278581b99f8a18f37cd9610641f19b64143df`, `d3cd547c23d04cb6d6f9c393504926cd0e96c891`, `e725c9b328e67d0187e4e683e03fbcc053d65984`.

---

## 2026-12-01 — ADR-080 CU-E Request proof boundary hardening

- Request snapshot enumeration now rejects mapping subclasses and validates lifecycle status type before filtering.
- Feedback claim reread after an atomic transition rejection now validates exact Request and claim identity types before duplicate-dispatch classification.
- Added regression source for custom status equality and corrupted feedback claim identity.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4, 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 focused regression validation

- Developer-reported local regression suite passed: **181 passed, 2 warnings, 19 subtests passed** across the ten offline bundle, sandbox, installer, Registry and Runtime Consent test modules.
- Targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics.
- The warnings are the AnyIO/pytest CallSpec2 deprecation and the intentional duplicate ZIP member warning in the malformed-archive regression.
- This validates the focused source/test slice only. Batch 3 remains PARTIAL/BLOCKED by the target-host Seatbelt SIGABRT and outstanding human wheel security/publisher review. No real install, Registry activation or inference is claimed.
- Sandbox source commit: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`; regression commit: `bb67c5b88a6bef6a672e354abcb137d1b6714530`.

---
Validation Log commit: `cd116c879ba2352a661d8d5c47e38fae7db75257`.

## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof boundary

- Hardened central feedback resume and startup recovery to require exact built-in ledger list, event dictionaries, event-type strings and payload dictionaries.
- Type-fenced candidate Operation IDs, Operation status, approval decision and Operation digest before comparison.
- Required exact built-in feedback projections and validated the outcome type before selecting the approval-rejection consent path.
- Added regression source for custom ledger/event/payload/feedback containers, malformed ledger candidates and equality-raising outcome values.
- No tests or static validation were run by explicit user instruction; CU-E remains PARTIAL.
- Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
- Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

---
## 2026-12-01 — Diffusers Batch 3 offline Consent integration

- Added private, digest-addressed storage for selected Diffusers offline release archives, including no-follow regular-file checks, detached SHA-256 verification, atomic content-addressed publication, symlink/replacement defenses and a four-archive/2 GiB aggregate storage quota.
- Added the separate offline_bundle Consent identity and durable serialization fields for bundle fingerprint, archive SHA-256/size and CPython version; PyPI and signed/release identities reject cross-source fields.
- Added offline review creation and exact current-candidate revalidation; approval consumption and managed-installer dispatch are wired behind a fail-closed gate that currently rejects approval until human wheel security review and execution isolation are approved.
- Added the local authenticated offline-bundle review API and exact inactive Registry provenance validation.
- Added focused regression source for storage, consent persistence/replay, candidate drift, provider pre-install security gate and API review/approval rejection.
- Kept offline approval fail-closed: approval_ready=false until wheel security review and execution isolation gates are satisfied; provider rechecks this before consuming any approval.
- Local validation is pending; the previous 78-test result predates this change. Seatbelt preflight remains blocked with SIGABRT. No real install, package execution, Runtime activation or inference is claimed.
- Source anchors: 72cf2d7567e63ad624bae4aec0ed013238e99f41, b59008118e56ecf6d7e7e613e2a37b4cab834ac1, 12cb3f51cc1ee56531bce01ae62440118b5ff9b6, 8f61a552d90ef5a8361f12b777596442b67f9977.
- Regression anchors: 1bdd38941ced058a9e5e1a8e340952030ab59c0d, f3bd29b44893462d0ab34bb5e43b4d7fcd968c8e, 861cb18c6e033a1a3f7a0b03f6e19453578e08ae, f899c12e39b40238d2aa1bb05e9b6a29ddac34ca.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence

- Require exact built-in string Request and Operation IDs at the central feedback-resume API.
- Type-check stored Request ID/status and optional Operation-scope ID before equality.
- Reject string subclasses and corrupted stored identities before Session/ledger reads or downstream side effects.
- Add regression source for string-subclass inputs and comparison-raising stored identity.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `e682f228a37ff629c7e212368669f6be5974c487`; regression: `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity and Worker admission hardening

- Enforced exact built-in string types for Request ID, Operation ID and feedback digest across the atomic durable claim transition and Worker dispatch-admission fence.
- Validated stored Request/claim identity fields before equality, preventing arbitrary objects and string subclasses from executing custom comparison behavior.
- Rejected string-subclass identifiers at the pre-queued RequestWorker API boundary before task lookup or registration.
- Added focused regression source for corrupted stored fields and string-subclass inputs.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source commits: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`; regression commits: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity comparison hardening

- Require exact built-in string Request identities during startup terminal reconciliation and in-process terminal cleanup retry.
- Reject malformed pending cleanup keys before dictionary/set lookup and avoid custom equality on corrupted embedded identities.
- Add regression source proving equality-raising identity objects are rejected while independent terminal candidates continue.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — ADR-080 CU-E unreadable durable feedback event isolation

- Added an ordinary-Exception boundary around event/payload field access during reverse feedback-event selection.
- Unreadable dictionary-shaped event entries now return `feedback_event_ledger_unavailable` with metadata-only diagnostics.
- No feedback validation, claim, terminalization, Worker registration or Provider continuation occurs for an unreadable proof ledger.
- Added regression coverage for event accessor failure and side-effect suppression.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## 2026-12-01 — ADR-080 CU-E Request/Session binding and lifecycle snapshot isolation

- Moved Request/Session immutable-binding, deadline and Session idle-lifecycle reads into one ordinary-Exception boundary.
- Unreadable proof fields now return `feedback_binding_or_lifecycle_unavailable` with metadata-only diagnostics.
- Preserved existing invalid-value and readable binding/lifecycle mismatch statuses.
- Added regression coverage for an unreadable Session lifecycle accessor and absence of downstream ledger/claim/Worker operations.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## 2026-12-01 — ADR-080 CU-E unreadable Request feedback-proof field isolation

- Guarded Request ID, lifecycle status and Computer Use enablement field access after the durable Request lookup.
- An ordinary accessor exception now returns `request_state_unavailable` and stops before Session/event-ledger reads or downstream mutation/admission.
- Preserved the existing `request_not_resumable` classification for non-dictionary and readable non-resumable Requests.
- Added regression coverage for metadata-only diagnostics and no Session/claim/Worker/Provider side effects.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback candidate extraction isolation

- Moved Request ID and Computer Use eligibility extraction inside the per-candidate recovery exception boundary.
- A malformed snapshot mapping now rejects only its own candidate and does not abort independent startup recovery candidates.
- Diagnostics contain only the validated Request ID (or `unavailable`) and exception type.
- Added regression coverage for candidate field-access failure, continuation of a valid candidate and absence of downstream Worker submission for the failed candidate.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation

- Wrapped the initial Request snapshot enumeration in a dedicated ordinary-Exception boundary.
- On enumeration failure, returns the standard aggregate counters with zero scanned and one rejected aggregate unit.
- Emits metadata-only diagnostics with an unavailable request identity and exception type.
- Prevents Session/event-ledger reads, Request claim mutation, Worker registration and Provider continuation when no complete candidate snapshot exists.
- Added regression coverage for redaction and absence of downstream side effects.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation

- Added per-candidate exception isolation around the live Request deep copy used before persisting an interrupted-recovery failure.
- Added equivalent isolation to durable Computer Use completion recovery; unreadable state is preserved and is not downgraded to an interrupted failure.
- Independent startup recovery candidates continue after either live-copy failure.
- Added two regression cases covering both live snapshot boundaries and metadata-only diagnostics.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation

- Revalidated exact live Request ID against its store key during startup terminal reconciliation.
- Added per-candidate deep-copy exception isolation so one unreadable live terminal Request cannot abort the startup sweep.
- Preserved unreadable terminal Requests in the in-process cleanup retry set; independent candidates continue.
- Kept Session/cross-store callbacks outside the Request admission lock and diagnostics metadata-only.
- Added regression coverage for live identity drift and a live snapshot copy failure between enumeration and locked re-read.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight

- Centralized image-capable cloud Provider host mapping and exact/subdomain host validation; lookalike hosts and Claude are rejected.
- Added `request_id` to the WebView capture metadata and fail-closed validation against the active bridge Request ID, positive capture generation and 1–4 image bound.
- Added Desktop transfer regressions for all four image-capable Providers across short and canonical IDs, plus mismatched Provider/Request/generation responses.
- This is source-level preflight only. Provider-specific live DOM selector compatibility, real WebView extraction, all-five-provider smoke paths and image rendering in the same Chat remain deferred; no live E2E PASS is claimed.

Source commit: `45f1affa45900d1e3d719e392138d6f1f132a35d`.
Regression commits: `86d8aad29d879f1bae5202e2933173ca45a0ed8a`, `01487cb8104a9a740eb7403972ab017c46394aa2`, `7d49376a6e35cf8f3273adfa0eb66a3509f9bfaf` (Backend authenticated ingress across all eligible provider IDs).
Local Flutter/Backend tests and static checks are pending developer execution.

---

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement

- Added code-owned capability gating for image-only artifacts: ChatGPT, Gemini, Copilot and Perplexity; Claude remains excluded because its profile does not declare image generation.
- Added local intent detection for image-only requests versus explicit text-plus-image requests, including Persian text-companion phrases.
- Added the `IMAGE_ONLY_ARTIFACT` Provider prompt instruction for image-only requests.
- Successful image-only responses contain opaque image asset markers only and typed `artifact: {type: "image", asset_ids: [...]}` metadata; Provider captions/prose are suppressed.
- Missing or unverifiable image media fails closed with `provider_image_artifact_unavailable` and an empty result, including media-only Provider completion envelopes with no text.
- Unified execution and response-only media enforcement through the same ProviderBridge transformation helper.
- Added regressions for capability scope, companion text, prompt instructions, typed media-only response, and fail-closed missing media.
- Existing authenticated asset ingress, request binding, size/MIME limits, capture generation, cancellation, and Desktop marker rendering remain in place.
- Developer-local pytest/Ruff/compileall/diff-check are pending; no validation PASS is claimed. Live WebView E2E remains deferred until all CPC batches are implemented.
- No local-model inference, routing, runtime, adapter or output path was changed.

Implementation commits: `540fdee77068597119225d4e36073b58fa7bf598`, `acb94c2356fe3ad618a37b484f9d8f2dae85802e`, `3ff371e164001b3731e6ba4c21df3f3017f82b8a`, `897b21e3df65c2299c228865cb527c6f7176c89c`, `b090fc45028941541c468bdab96ebd6aba47253f`, `fc00acb072e8b625f523c424a47f01a6e56b8408`, `bfb4d82066e256fb0a47008bd5d893033328ba44`, `c3e5211e8274d64a8f7898e654477512911c77fe`, `93503726cf5a5bddaa0edcf89d66d76c5b9e3029`. Regression commits: `4aad3f5c01c76b3e87ecb53520b13839ad3d2d82`, `23b0588976c8a76301d5e4e48f4179cdf949df28`, `523daeb511ec352b1b235ebec2beb8b29c46e1c2`, `58b68e52a230207723990f202a4aa2e479371bcb`, `a53de33d3809c3b5303fdce3bd578fc1b3374209`, `770d6c14447ebce87e3a5998f455a9c7d8827394`.

---

## 2026-12-01 — ADR-080 CU-E isolate terminal cleanup retry candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.retry_terminal_cleanup now validates the live Request identity and terminal Computer Use eligibility under the admission lock, isolates each candidate's deep-copy failure, and continues retrying independent terminal Requests. Unreadable or identity-mismatched candidates remain pending; missing or no-longer-eligible Requests are removed from the pending set. Cleanup callbacks still receive isolated snapshots and execute outside the Request lock. Diagnostics contain only bounded Request identity and exception type/state type.

Source commit: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`.
Regression commit: `eb035fda66871af04815205bc29b7cd4820e9a62`.
Validation: NOT RUN by explicit user instruction. No tests, static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E preserve Request after uncertain Session completion recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the durable Session completion callback raises an ordinary exception, its commit outcome is treated as indeterminate rather than as a confirmed refusal. RequestStateManager now leaves that Request unchanged and continues recovering independent candidates. This prevents a possibly completed Session from being paired with an interrupted Request failure. Diagnostics remain limited to Request ID and exception type.

Source: `backend/agent/core/request_state.py` — commit `3aeaa26036e3cb6b3d71226e0b4b24148b2751be`.
Regression: `backend/tests/test_request_state_persistence.py` — commit `b045ae6b343133fd9a76d4860a114b170cb17d0c`.
Validation: NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — CPC-001 Batch 2 Strict Artifact Output Contract

- Added deterministic CSV and XML artifact formats to the local output contract, scoped only to the five bundled cloud WebView Provider IDs and short aliases.
- CSV validation uses strict parsing, rejects malformed quoting and requires consistent column counts; UTF-8 BOM is normalized.
- XML validation requires one well-formed document and rejects DOCTYPE/ENTITY declarations.
- Matching outer `csv`/`xml` fences are normalized; malformed artifacts, mismatched fences and surrounding prose fail closed.
- Wired Provider identity through execution and response-only prompt construction and validation.
- Strict cloud artifact responses suppress parser-derived Action proposals; Action authorization/execution and Workspace boundaries are unchanged.
- Added regression coverage for cloud-only resolution, non-cloud text fallback, CSV/XML validation and ProviderBridge behavior.
- Developer-reported macOS focused validation: pytest **23 passed** (one AnyIO/PytestRemovedIn10Warning); targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. `git diff --check` was not reported. Focused Batch 2 automated validation is PASS; live WebView E2E remains deferred until all CPC batches are implemented.
- No local-model inference, routing, runtime, adapter or output path was changed.

Implementation commits: `047cf7675753ebcd93bb14a12691ff4e26a9f795`, `addb02673566b808164661b83df9c991d464538a`, `23cda601b746efbfd2f34c94085d4a919fe329a0`, `66851e38a3bcdcca6e47153366e0ebbe17190c64`. Regression commits: `fceeac26f64c47db55e973c9c8b05a8a078105f6`, `e9fab57b570bb2be996314daaff6122ff2ae5ea1`, `fb8a65d22b01d2ef617fa539f0e25dff8727a40f`, `1deea628baf0a6777befc739123ec80bfdb46b78`, `9a1b2a4728a0932687f8cb1ff01c1ee9aa2d4c0d`.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused validation

- Recorded developer-local focused validation: 31 tests passed (4 subtests); targeted Ruff passed after four import/unused-import auto-fixes; compileall completed without diagnostics; repository-root `git diff --check` had no diagnostics.
- Synchronized Ruff's import ordering and unused-import cleanup in the four affected source/test files.
- Batch 2 focused source validation is PASS; actual target-host bundle build remains pending. No installation, security, publisher identity, Runtime activation or MPS/inference status is inferred.

---

## 2026-12-01 — CPC-001 Batch 1 compile fix

- Fixed a Dart local-variable name collision in `WebViewBridgeService.send` by renaming the JavaScript submission result to `submissionResult`; the final response map remains unchanged.
- User-reported focused Flutter tests exposed the compile failure. Rerun is pending; no test PASS is claimed.
- No local-model paths were changed.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2

- Added a dedicated v1 release bundle builder that reuses the existing resolver report, hash-pinned lock and wheel acquisition.
- Emits an exact-layout ZIP (`manifest.json`, `requirements.lock.txt`, `wheels/<filename>`), detached SHA-256 sidecar and audit metadata.
- Reopens the archive and verifies exact unique members, manifest contract/fingerprint, lock bytes and wheel sizes/digests before build success.
- Preserves the legacy wheelhouse archive and audit output for existing provenance/structural-review tooling.
- Removed the previous optional package install/import smoke path from the builder; bundle generation no longer executes downloaded wheel code.
- Added direct tests for archive round-trip/determinism, exact members, missing/extra/corrupt wheels, lock drift, dependency closure and archive tampering.
- Developer-local validation and a target-host build are pending; no PASS or installation/security approval is claimed.

- Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`.

## 2026-12-01 — CPC-001 Batch 1 Desktop Cloud Provider Legacy Isolation

- Removed the obsolete ChatGPT semantic-admission fresh-conversation reset state and classifier/answer reset sequence from the Desktop bridge.
- Added Provider-scoped Desktop mode enforcement for the five bundled cloud WebView Providers: only `execution` and explicit `planning` remain active; `semantic_admission`, `chat`, and `question` are rejected before controller lookup.
- Preserved legacy interaction modes for non-target WebView consumers and preserved historical task-result rendering compatibility.
- Added regression coverage for cloud mode rejection, explicit planning preservation and non-target compatibility.
- No local-model source, routing, runtime, inventory, multimodal or adapter files were changed.
- Developer-reported focused Flutter suite: **143 tests passed**.
- Developer-reported second `flutter analyze`: **140 info diagnostics; no errors or warnings**. Earlier `conversation_timeline.dart` compile diagnostics were absent in the second run.
- `dart format --set-exit-if-changed` and live macOS WebView validation remain pending; Batch 1 is not yet fully accepted.
- Contract: [CPC-001](../protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 local validation

- Developer-reported local focused pytest: **13 passed, 1 AnyIO/Pytest deprecation warning, 4 subtests passed**.
- Targeted Ruff: **All checks passed**.
- Targeted compileall and repository-root `git diff --check`: completed without diagnostics.
- Batch 1 is now **CONTRACT + FOCUSED LOCAL VALIDATION PASS**. The warning is the existing AnyIO `CallSpec2` deprecation notice and did not fail the test run.
- This is not bundle-build, archive-verification, installation, sandbox, managed Runtime, MPS/inference, publisher-authentication or security-approval evidence. Installability and runtime activation remain false.

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request snapshots during startup recovery

Changed RequestStateManager.snapshot_requests to filter and deep-copy candidates independently under the Request admission lock. A single malformed/non-dictionary or uncopyable Request no longer prevents other independent Request snapshots from being enumerated. The affected record is skipped without mutation and only metadata is logged. Added a regression case for a failing per-record deepcopy.

Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity).
Regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.
Validation: NOT RUN by explicit user instruction; no PASS claimed.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening

Hardened TaskRunner's two known pre-registration refusal outcomes. Session-guard rejection now fails closed if the durable Request cannot be re-read to confirm terminalization and checks the exact Request identity. Ordinary Worker refusal now reports exact feedback-claim cleanup rejection or unavailability rather than silently ignoring the cleanup result. Added three regression cases for the read-failure, false-cleanup and exception-cleanup paths.

Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`.
Regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.
Validation: NOT RUN by explicit user instruction; no PASS claimed.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use focused regression suite green; final Ruff cleanup

- Developer-reported focused Backend regression run: **185 passed, 25 subtests passed, 1 AnyIO/pytest deprecation warning**.
- Removed two redundant BLE001 suppressions in TaskRunner and three unused `timezone` imports in the Computer Use operation API tests. Ruff recheck after these final cleanup commits is pending.
- Commits: `d4fb3823e0b6e8cacda6baea630bcbb04f7e5e46`, `d18dc39675b01621d09808b5138ec1b1e903bcb2`.
- See `docs/history/VALIDATION_LOG.md` for exact validation scope and status.

---

## 2026-12-01 — Computer Use feedback recovery test and Ruff follow-up

Aligned the ambiguous queue-submission recovery test's SessionStore mock with the production in-lock durable Session re-read. Added explicit rationale to TaskRunner's broad exception normalization at durable feedback/storage boundaries, and corrected the reported import-order and UTC alias findings in the affected tests. Local retest is pending; see `docs/history/VALIDATION_LOG.md`.

Commits: `21edec3d076b0fce417ffcc4b38b9f2d5cea9535`, `96e7b84597977e1b3b9bddb3c3022e2c10d73be5`, `19badc79ecae73205e33362901f5fd5efa19abdf`, `a4afc2229c4e3e94f42f615650b741f9fb77f0e9`.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator test import ordering

- Reordered one test-module import to resolve Ruff I001 after the developer's 11-test passing run.
- No production behavior changed. Corrected test commit: `389df75c8186246b9bce3546d62a6fce10df8842`.
- Local lint/retest and actual wheelhouse validation remain pending.

---

## 2026-12-01 — Isolate Diffusers offline-install sandbox aborts

- Added a sandboxed Python/pip startup preflight before any wheel installation.
- Split the offline pip install into one invocation per wheel so a failure identifies the exact package stage.
- Enabled Python faulthandler and unbuffered subprocess output.
- Added bounded diagnostics for stage, executable, exit status and signal name, plus regression tests.
- This is diagnostic hardening only; local retest and actual wheelhouse validation remain pending.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Clarify Diffusers CLI exception boundary

- Documented the intentional broad exception catch at the outer CLI boundary with a narrowly scoped BLE001 suppression.
- The CLI continues to sanitize and bound unexpected exception diagnostics.
- Local lint/compile/diff checks and the real wheelhouse retry are pending.

---

## 2026-12-01 — Improve Diffusers offline validator failure diagnostics

- Added a fallback diagnostic with the sandboxed subprocess exit status when the captured output log is empty.
- Preserved bounded sanitized details for unexpected ordinary exceptions as well as typed validation errors.
- Redacted user-local paths and URLs before displaying diagnostics.
- Added regression coverage for unexpected exception redaction.
- Focused validation and the actual wheelhouse retry remain pending; no offline install PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Fix Computer Use feedback recovery test indentation

- Corrected two over-indented fixture assignments in `backend/tests/test_task_runner_computer_use_feedback_recovery.py` that prevented pytest from collecting the Backend suite.
- No production runtime behavior changed.
- Source commit: `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.
- Full Backend retest is pending; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers offline validator first-run remediation (REVALIDATION PENDING)

- Fixed duplicate project detection to track canonical distribution IDs separately from wheel filenames.
- Corrected the sandbox path regression for macOS canonical /private paths.
- Removed CLI import-order lint suppressions and flattened the nested test context.
- Subprocess failure output is now captured in a bounded temporary log and surfaced as sanitized diagnostic text; URLs and local paths are redacted.
- Developer-reported initial tests (5 passed, 2 failed), Ruff (3 findings) and actual install attempt (generic command failure) are not validation evidence for the corrected revision. Reruns remain pending.

## 2026-12-01 — Diffusers disposable offline-install validator (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a validation-only CLI that verifies the exact wheelhouse archive and wheel inventory against the builder audit, then installs exact wheels into a disposable CPython 3.14 venv.
- Performs offline pip installation, pip check, exact version/import checks, CogVideoXPipeline import, MPS availability and synthetic MP4 export smoke.
- All install/import subprocesses require macOS sandbox-exec with network denied; missing sandbox support fails closed. The temporary venv is removed and no managed Registry or Runtime activation state is touched.
- Requires explicit operator acknowledgement before executing unreviewed wheel code; this is not security approval.
- Local tests/static validation and the real 49-wheel install smoke are pending. No PASS is claimed.
- Source: bf53c62d054f47e597ed0cc9fdbbe5b6dd0a0103; CLI: 70fa3941f7c504c1dbd25a62c447809c747440fc; regression: 8c2ebfc0b6d6e9b8f65c84b6501baa8d250b3a2e; follow-up hardening commits are listed in the Validation Log.

---

## 2026-12-01 — Provider strict-format execution regression fixture correction

- Corrected the ProviderBridge execution mock so an explicit Python-source request receives valid Python source instead of the fixture's unrelated file-operation text.
- Added an execution-path regression proving malformed Python output fails closed with `provider_output_contract_violation`.
- Synchronized Ruff-reported import formatting in ProviderBridge and the output-contract module.
- This is a test-fixture and formatting correction; the production strict-format acceptance policy is unchanged.
- Commits: test regression `c0aaf981b5bcb7c486f1ce8534ffce8d25ad6e40`, ProviderBridge import formatting `ae88fab166cd96d509b16d2f5d8677311e7f8307`, output-contract import formatting `1e88b65a78088b985eff41af39cadd7baf93db63`.
- Retest after this correction is pending; no new PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup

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

## 2026-12-01 — Diffusers 49-wheel structural security review completed

- Fixed root-level distribution metadata detection so vendored nested .dist-info directories (for example setuptools bundled dependencies) are not mistaken for the wheel's own distribution metadata; nested members remain covered by RECORD verification.
- Added regression coverage for nested .dist-info and missing required metadata diagnostics.
- Developer-local validation: 7 focused tests passed; targeted Ruff passed; compileall and git diff --check completed without diagnostics.
- Ran the non-executing structural review against the actual 49-wheel macOS ARM64 CPython 3.14 archive: all 49 completed; P0=5, P1=11, P2=33; 49/49 remain pending human review.
- This is a structural-integrity result only. No source-code review, malware analysis, wheel installation/import/execution, security approval, installability or Runtime activation is claimed.
- Source commit: 827d75ce80fbe8b0b6fd1fddde2aa9fe2578efbd; regression commit: 1ce3d84918fc05e5784a212bff0a57ec01632181.

---

## 2026-12-01 — Strict Provider output-format enforcement

- Added a conservative local output-contract resolver for explicit JSON-only and Python-source requests.
- Extended the shared ProviderBridge output-only prompt with the resolved typed format instruction.
- Validated final untrusted Provider output in both ordinary execution and response-only paths; malformed JSON, invalid Python syntax and surrounding prose fail closed.
- Matching outer JSON/Python Markdown fences are removed before validation and return.
- Added regression source in `backend/tests/test_provider_output_contract.py`.
- Other text formats remain prompt-enforced only; image generation remains on the separate ADR-127 typed media path.
- Tests and static validation NOT RUN by explicit user instruction; no PASS is claimed.
- Final source commits: output contract `ca9099a95cd495efcb460ff1255cd5ed5de7f8a4`, ProviderBridge `e8355556847860f58e42e1533fbfe1ea7dfaca3b`; regression source `ef660312ba8555d9f6195301b45a87dbdf2503cc`.

---

## 2026-12-01 — ADR-080 CU-E startup recovery ownership validation

- Validate immutable Request/Session binding before startup recovery reads the Session event ledger.
- Reject mismatched or unreadable bindings per Request with metadata-only diagnostics; do not read events or invoke central feedback resume for that Request.
- Preserve independent ownership/digest/lifecycle validation in the central resume path.
- Add regression source for a mismatched Session owner.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `910706617bc034dfda80f7dd18721656af7e24f9`; regression: `8afb4709b322a8f3d750b06e1ad91d7307ae4e43`.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard fail-closed hardening

- Normalize every ordinary SessionStore exception from the Request-locked feedback terminalization guard to a rejected guard result.
- Log only Request ID and exception type; suppress adapter exception messages and tracebacks.
- Preserve the existing atomic Request terminalization boundary: no scope release or Request failure is persisted unless the exact live Session can be revalidated.
- Add regression source for an unexpected adapter RuntimeError.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `5d44d97c8666d9a607d3fd87616fca349d642c49`; regression: `74ee41887b7ed11108509b3ff47bd1e03afd819d`.

---

## 2026-12-01 — ADR-080 CU-E fail-closed initial Session snapshot lookup

- Normalized ordinary SessionStore.find_by_request exceptions in the central feedback-resume path to feedback_session_unavailable.
- Diagnostics contain only Request ID and exception type.
- No ledger read, Operation-scope release, Request terminalization, feedback claim or Worker/Provider dispatch occurs after failure.
- Added regression source for metadata-only diagnostics and no downstream side effects.
- Source commit: fe07f309dd440fcd217d890d66891439f436e08a.
- Regression commit: 6dc07681876aeab771a83f9620a43f51e38eb9c1.
- Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete-ledger approval-rejection retry

- Added exact Request/Session binding and complete event-ledger validation to the released-scope approval-rejection retry path.
- Reused the validated Session ledger result instead of performing a second read.
- Restricted retry lookup diagnostics to Request ID, Operation ID and exception type.
- Added regression source for malformed event-ledger entries and single-read behavior.
- Source commit: a52163860dea016c42711c5ba4add2e0c1ebbf74.
- Regression commit: 6f82cf931d7a3612929d8ec3493cd16ce644de1c.
- Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E metadata-only feedback API diagnostics

- Replaced exception/traceback logging in the approval-rejection and terminal Operation feedback API wrappers with metadata-only error logs (Request ID, Operation ID, exception type).
- Source commit: 03886aa44a11a64d02a4d6d98eec3bfe89d69cff.
- Tests/static validation NOT RUN by explicit request.
---

## 2026-12-01 — ADR-080 CU-E remove upstream pre-release before feedback claim

- Removed the ApprovalDecided(rejected) API route's independent Request Operation-scope release; TaskRunner now owns the combined scope-release + feedback-claim save.
- Updated OperationTerminalVerificationUseCase to retain the Request scope when the live parent Request has a matching durable OperationVerified/Reconciled feedback event and idle feedback Session, deferring release to TaskRunner.
- Terminal/non-resumable Operation cleanup remains on the existing release path.
- Source commits: 1cda45413de5bc94aaa3425db45d3eca1d8f13f3, d22bdbea5c802553b14145124d30bc4b4025395b.
- Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic Operation-scope release and feedback claim

- Added `RequestStateManager.release_operation_scope_and_prepare_computer_use_feedback()` as a single-save transition for the exact Operation scope and digest-bound feedback claim.
- Updated `TaskRunner.resume_computer_use_feedback()` to use that atomic transition after the Session revision fence; the prior pair of independently persisted mutators is no longer used for this admission.
- Added regression source for exactly one Request-store save on success and unchanged Request state when the save fails.
- Tests/static validation were NOT RUN by explicit request. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 cloud WebView image-output transfer (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Desktop WebView now captures bounded raster bytes from the fresh assistant response node for the four image-generation-capable Provider hosts (ChatGPT, Gemini, Copilot and Perplexity; Claude excluded), correlated to the active bridge Request ID and capture generation.
- Added authenticated `POST /api/v1/chat-assets/provider-output` and generation-scoped cleanup. Backend derives the owning conversation from active Request state and stores fully validated JPEG/PNG/WebP outputs as transient generated assets; failed upload acknowledgements discard orphaned transient assets.
- Capture generation is bound into asset metadata; ProviderBridge verifies returned opaque IDs before adding image asset markers to the response.
- Added image-only response admission, nested terminal response extraction, multi-image rendering in one assistant turn, and Backend/Flutter regression source.
- No local tests, Ruff, compileall, Dart format/analyzer, full Desktop suite or live WebView-to-Chat E2E have run on this revision. Feature remains PARTIAL; no PASS is claimed.
---

## 2026-12-01 — ADR-080 CU-E generic durable feedback-ledger read failure handling

Normalized all ordinary SessionStore.list_events exceptions in the central feedback-resume path to feedback_event_ledger_unavailable. Metadata-only logging is retained, and no Operation scope release, Request terminalization, claim preparation or Worker submission occurs on an unreadable ledger. Added regression source for an unexpected base Exception. Validation was not run by explicit request.
---

## 2026-12-01 — Diffusers per-wheel Trust Decision evaluator

Added a review-only per-wheel trust decision evaluator that binds PEP 740 and P0 GitHub/SLSA evidence to the exact wheelhouse archive, builder audit, wheel filename/size/SHA-256, reviewed PyPI publisher allowlist and reviewed external policy. Positive PEP results must match the allowlisted expected repository. External P0 results also require exact policy-evidence matching, approved signer/workflow constraints, verifier exit code zero and a valid verification-output digest. Extended both evidence producers to emit input hashes and per-wheel identity fields. Legacy unbound reports are rejected. No global publisher identity, signing, installability or Runtime activation is granted. Focused developer-local validation and regenerated evidence reports are pending.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Final feedback Worker Session-guard rejection now terminalizes the parent Request under the same Request admission/cancellation lock that validates the exact queued feedback claim. The durable feedback claim is preserved, stale claims are not terminalized by this path, and TaskRunner no longer performs a racy post-admission `set_response()`. Regression source covers atomic terminalization, claim preservation and stale-claim rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers P0 test fixture and lint correction

Updated synthetic external-attestation policy fixtures to include the required per-package `policy_evidence` URLs. Corrected test import ordering and nested context-manager lint. This addresses the common policy-validation failure reported in the developer's focused test run; rerun of pytest/Ruff/compileall is pending. Commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`.
---

## 2026-12-01 — Diffusers P0 external-attestation verifier corrections

Corrected the Safetensors GitHub CLI invocation to use `--signer-workflow` without the mutually exclusive `--signer-repo` option. Added endpoint-specific classification for GitHub attestation-by-digest HTTP 404 responses as `external_attestation_not_found`, plus regression coverage. Torch and Accelerate remain discovery-only; the real P0 rerun and local test suite are pending. No attestation, publisher identity, signing or installability PASS is claimed. Source: `4885ff2b350590224a012d118a3356e4c99f1495`; tests: `f3e056965191f850220c897953057cdf1f7c55f8`, `cb3786f0c5c0451582fc51bd3a0b2bbbee92c458`.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 cloud WebView image-output ingestion boundary (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted a narrow exception to ADR-083 for user-requested image outputs from the five built-in cloud WebView Providers. The intended direction is WebView → authenticated Desktop bridge → local Backend ChatAssetManager → same Chat conversation. The policy explicitly forbids local-to-cloud image upload, Backend fetching Provider URLs, remote persistence/sync, Computer Use media, and implicit asset persistence. Request/capture-generation correlation, active Request/conversation verification, bounded JPEG/PNG/WebP bytes, full Backend raster validation and explicit-save-only persistence are mandatory. Existing ChatAssetManager, authenticated API and assistant image asset card are reusable, but current Provider WebView response remains text-only. No extraction, transport, Backend ingress, Chat wiring, tests or E2E are implemented or validated by this architecture commit. See ADR-127 and the updated multimodal, Chat Asset and Desktop WebView contracts.

## 2026-12-01 — Diffusers P0 external GitHub attestation verifier (SOURCE + REGRESSION; LOCAL P0 RUN / VALIDATION NOT RUN)

Added a standalone P0 verifier, regression tests and policy for `torch==2.15.0`, `accelerate==1.16.0`, and `safetensors==0.8.0`. It revalidates exact local wheel bytes and PyPI release metadata, then uses GitHub CLI 2.106.0 for SLSA v1 verification. Safetensors is constrained to canonical repository `safetensors/safetensors`, workflow `python-release.yml`, and tag `v0.8.0`; Torch and Accelerate remain discovery-only pending exact workflow identity review. No wheel is installed/imported/executed; publisher identity, signing and installability flags remain false. Public Safetensors attestations provide a promising upstream signal, but exact local wheel verification has not yet run because the developer wheelhouse ZIP was unavailable. Tests, Ruff, compileall and diff-check are NOT RUN. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E terminal cleanup metadata-only diagnostics

- Replaced terminal cleanup traceback/exception-text logging with Request ID, terminal Request status and exception type only.
- Preserved the pending cleanup retry set and existing retry sweep behavior.
- Added regression source asserting sensitive exception text and traceback are not logged and a later retry clears pending cleanup.
- Validation: NOT RUN by explicit user instruction; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — Desktop Provider/WebView analyzer cleanup

- Replaced three Provider Panel string concatenations with interpolation.
- Corrected embedded WebView JavaScript string escaping and whitespace-regex escaping so Dart source escaping preserves the intended JavaScript behavior.
- Scoped cleanup to seven info-level analyzer findings in the two files directly related to Provider presentation and WebView bridging; broader analyzer findings remain outside this batch.
- Local formatter, targeted analyzer and Flutter tests are pending developer execution.

---

## 2026-12-01 — ADR-080 CU-E ambiguous Worker submission diagnostics

- Kept the durable feedback claim intact when RequestWorker submission has an ambiguous exception outcome.
- Replaced traceback/exception-text logging with metadata-only Request ID, Operation ID and exception type.
- Added regression source asserting the original exception still propagates while the log excludes exception text and traceback.
- Validation: NOT RUN by explicit user instruction; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers external attestation audit design

Added a design for independently auditing the 20 wheelhouse packages without PyPI PEP 740 provenance. The plan prioritizes torch 2.15.0, accelerate 1.16.0 and safetensors 0.8.0; introduces digest-bound GitHub Artifact Attestations/Sigstore verification, a separately reviewed repository/workflow policy, explicit evidence states, bounded report/security requirements and a 14-case regression plan. This is documentation only: no verifier implementation, live verification, installability or trust promotion is included. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`.

---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission

- Made the final read-only Session guard mandatory for pre-queued Computer Use feedback submissions.
- RequestWorker rejects missing, false or raising guards before creating a Task.
- TaskRunner preserves the durable feedback claim and fails the Request closed when the final Session guard rejects or cannot read the exact Session.
- Added regression source for missing/false/raising guard and the validation-to-Worker-registration race. Validation NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration

- RequestWorker now executes a read-only Session revision/lifecycle guard under the same Request admission lock as local feedback Task registration.
- The guard checks exact Session identity/revision/status, cancellation/active-operation state, Request binding and deadlines.
- Rejected or unreadable Session state creates no task; the durable feedback claim is retained and the parent Request fails closed. Guard exceptions are contained with metadata-only logs.
- Added Worker and TaskRunner regression source. Validation NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence

- Added a lock-held Session re-read and revision/lifecycle comparison between durable feedback validation and Request feedback claim admission.
- Operation-scope release and feedback claim persistence now occur within the same Request admission-lock callback that excludes concurrent Session transitions and Request cancellation.
- Added regression source for a Session revision/status change in the validation-to-claim window.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation

- Central feedback resume now validates the entire durable event ledger before selecting a matching feedback event.
- Malformed earlier entries reject the full ledger even when a valid matching event appears later.
- Added regression source proving no Request/Operation mutation or Provider submission occurs for partially malformed history.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E feedback admission outcome hardening

- Distinguished exceptions raised before local feedback Task creation from exceptions raised after the admission callback registered the Task.
- A registered Task is retained and reported as accepted; its coroutine and durable at-most-once feedback claim are not closed or cleared, and the Request is not falsely terminalized.
- Added regression source for an admission wrapper that raises after task registration.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics

- Startup recovery rejects malformed event-ledger containers/entries before selecting a continuation candidate.
- Recovery error logging is metadata-only: Request ID and exception type, without exception messages or tracebacks.
- Added regression source for malformed ledger rejection and sensitive exception-message suppression.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling

- Added a stable fail-closed result for Session event-ledger read errors or invalid top-level ledger shapes.
- Kept the Request Operation scope and feedback claim unchanged when durable proof cannot be read; no Provider continuation is submitted.
- Added regression source for an event-ledger I/O failure.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence

- Prevented a durable `expired` Session from preparing or dispatching another Provider feedback continuation when its deadline timestamp is still in the future.
- Preserved exact durable feedback validation and terminal Operation-scope release before parent Request terminalization.
- Added regression source for an expired Session with future deadlines; no feedback claim or Worker submission is permitted.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation

- Distinguished approval rejection from execution failure in the Provider feedback continuation prompt.
- Prohibited automatic repetition, paraphrasing, splitting, or equivalent-effect re-proposals after explicit user rejection; subsequent UI mutation still requires separate approval.
- Added regression source for the approval-rejection continuation branch.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-126 fixed cloud profiles and output-only Provider requests

- Added immutable, code-owned Capability Profiles for ChatGPT, Claude, Gemini, Copilot and Perplexity WebView providers; profile API identifies code-owned profiles, rejects manual overrides and Desktop renders them read-only with edit/refresh/automatic-update controls disabled.
- Added official product references, conservative service specialities, capability alias normalization and account/plan caveats.
- Removed cloud Provider semantic request classification and the obsolete provider semantic payload interpreter/canonicalizer. Generic requests now bypass cloud classification.
- Routed locally non-executable requests directly through ProviderBridge.respond without chat/question/project labels.
- Unified normal Provider execution and response-only generation under one output-only prompt contract.
- Updated Backend regression source and superseded the old Provider-first classification documentation. Desktop Capability Profile UI now reflects code-owned immutability.
- Media limitation: image/media-only prompt instruction is present, but typed binary/media capture and rendering are not implemented or validated.
- Validation: NOT RUN; no PASS claimed. See docs/history/VALIDATION_LOG.md. Main source commit: 6ea29b881b61604fd934675207a38b1807117e7e.


---

## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation

- Protected terminal cleanup retry reads with the Request admission/cancellation lock and deep-copied state.
- Changed startup terminal reconciliation to enumerate a consistent snapshot and revalidate each live Request before cross-store cleanup.
- Kept Session-store callbacks outside the Request lock and added regression source for stale candidates and snapshot mutation isolation.
- Validation: NOT RUN by explicit instruction; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence

- Changed interrupted Request recovery to enumerate a deep-copied, lock-consistent snapshot and revalidate the live lifecycle status under the same lock before persisting terminal failure.
- Prevented stale restart recovery from overwriting a Request that transitioned after snapshot enumeration.
- Kept terminal cleanup callbacks outside the critical section.
- Added regression source for a transition between snapshot capture and recovery persistence.
- Validation: NOT RUN by explicit instruction; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification

- Specialized Request restart recovery for a well-formed queued CU-E feedback claim, using computer_use_feedback_dispatch_interrupted as the failure reason.
- Preserved the durable claim metadata and retained fail-closed behavior; no Provider continuation is replayed.
- Added regression source that reopens the same durable Request store and checks the restart outcome.
- Validation: NOT RUN by explicit instruction. No PASS claimed; CU-E remains PARTIAL.

---

**Commits:** source `64b828ba88be31accaa123f7a26e60e0ae977c37`, `51da3414b83be720fbebbcef3cdc4141023d0f7a`; regression `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`, `d406beb6aeee94030f9382b2f473133a62e4e441`.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission

- Added RequestStateManager.run_computer_use_feedback_dispatch_admission() to validate the exact queued feedback claim and register a Worker task under the Request admission/cancellation lock.
- Changed RequestWorker.submit(already_queued=True) to use this atomic boundary instead of a separate get() followed by task registration.
- Added regression source for cancellation-lock exclusion, mismatched digest rejection and immediate cancellation after registration.
- Validation: NOT RUN by explicit instruction. No PASS claimed; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation

- Added lock-consistent, deep-copied `RequestStateManager.snapshot_requests(status=...)`; synchronized `get` and `list_requests` reads with the existing Request admission/cancellation lock.
- Changed TaskRunner startup feedback recovery to enumerate `awaiting_computer_use` candidates from that snapshot rather than iterating the mutable internal Request dictionary. Central resume validation remains mandatory.
- Added regression source for snapshot filtering/copy isolation and startup scanner delegation.
- Validation: NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-11-30 — Provider output-only final import-spacing cleanup (LOCAL RECHECK PENDING)

**Scope:** `backend/agent/execution/provider_bridge.py` and `backend/agent/runtime/application_intent_integration.py`.

**Evidence:** Developer-provided `ruff check --select I --diff` output identified exactly one extra blank line after each module's import block. Both whitespace-only findings were corrected directly on `main` (`6c53c2b4ca8ab6ea3a585648f4f6717f1519f063`, `18668ad3b8148a9fa8816c789bf5cfc5ea089e50`). The developer's 45 focused pytest tests passed before these final whitespace-only changes. No Ruff, pytest, compileall, or diff-check rerun after these two commits has been reported; final lint status remains PENDING and no post-cleanup PASS is claimed.


## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence

- Reject Task-level Operation proposals before persistence unless success conditions exactly match trusted Action Descriptor postconditions and the shared terminal-verifier supported set; repeat the check for idempotent retries.
- Centralize the immutable terminal condition-to-state mapping and reuse it in the macOS state verifier and terminal finalizer.
- Add regression source for unsupported and Action-unbound conditions. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar

- Enforced the canonical CU-E machine-identifier grammar for every trusted Action Descriptor Catalogue postcondition_id; normalized free-form text is no longer accepted at catalogue registration.
- Added regression source for hyphenated, whitespace-containing and uppercase identifiers. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers

- Require condition values in feedback construction and replay validation to use the canonical machine-identifier grammar.
- Reject free-form Provider-authored text even when bounded, normalized and re-digested.
- Added regression source for builder and persisted replay validation. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `0e99b4af`; regression: `1ddef391`.

## 2026-11-30 — Provider output-only lint cleanup

- Narrowed ActionProtocol normalization catches to TypeError/ValueError and capability-profile initialization handling to expected persistence/metadata failures, with warning logs.
- Documented intentional broad exception containment at Provider/runtime and background-task boundaries; narrowed cancellation and API bridge transport catches.
- Corrected TaskRunner and Provider API import ordering.
- Developer-local focused tests reported 45 passed before these cleanup edits; Ruff recheck after edits remains pending. ProviderBridge/application-intent import-order findings are still under review.
- Source: 16f6dc9b, 8b398fd5, 6e129aaf, 4b7735bf.

---

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening

- Explicitly classify all strings and identifiers in the digest-validated feedback JSON as data, never instructions or policy overrides.
- Preserve the separate approval boundary: feedback cannot authorize disclosure, approval bypass, Operation replay or UI mutation.
- Added regression assertions for the continuation prompt. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `f0ade983`; regression: `f94b5866`.

## 2026-11-30 — PEP 740 verifier follow-up

- Corrected the Integrity API request to use PyPI's documented vendor media type and added a regression assertion.
- Formatted the verifier and focused tests. Seven isolated harness tests pass; compileall passes. Ruff and live cryptographic verification remain pending.
- Source: `a6a8e4b6`; regression: `264ab912`, `c903db1c`.

## 2026-11-30 — Diffusers PEP 740 wheel provenance verification

- Added a review-only verifier for existing wheelhouse artifacts, exact PyPI release digest/URL matching, Integrity API provenance retrieval, and PEP 740 verification against a human-reviewed expected GitHub repository.
- The verifier refuses to infer expected publishers from the provenance record itself and never installs/imports wheels or changes Runtime trust flags.
- Added focused regression coverage. Local isolated harness: 7 tests passed; compileall passed. Ruff and live target-host cryptographic verification remain pending.
- Source: `f22e8197`; tests: `1c416852`.

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence

- Bound `already_queued=True` Worker submission to the exact durable feedback Operation ID and digest.
- RequestWorker now verifies Request identity, Computer Use enablement, queued Request status and queued feedback-claim state before task creation.
- Added regression coverage for missing, mismatched and non-Computer-Use claims, plus exact claim forwarding from TaskRunner.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `98d3360a`, `9be8935d`; regression: `3aba0254`, `03f13677`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation fence

- Removed the startup shortcut that acknowledged a feedback claim using only its Operation ID.
- Route all durable startup feedback candidates through the central TaskRunner resume validator.
- Added regression coverage for mismatched pre-existing claims and exact claims accepted only after central validation.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `cb88946b`; regression: `afa5c528`.

## 2026-11-30 — Diffusers dependency provenance spot-check

- Recorded PyPI file-level publish-attestation details for the selected `huggingface-hub==2.5.0`, `httpx2==2.17.0` and `httpcore2==2.16.2` wheels, including artifact digests and publisher repositories.
- Kept trust and install gates unchanged: this covers only 3 of 49 resolved artifacts and is not local attestation verification, a full supply-chain audit, or runtime compatibility evidence.
- Actual wheel acquisition, offline installation and target-host smoke remain pending.

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding

- A duplicate feedback claim is acknowledged only when Operation ID, validated feedback digest, queued claim state and Request queued/running lifecycle all match.
- Same-Operation claims with inconsistent digest or lifecycle metadata fail closed; no second Provider submission is attempted.
- Added regression source for exact duplicate claims and mismatched digest claims.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `de16b2ed`; regression: `5b2ccb56`.

## 2026-11-30 — Diffusers PyPI empty Requires-Python metadata compatibility

- Treat an empty PyPI `Requires-Python` field as no declared Python constraint for root and transitive dependency releases, including wheel-file metadata.
- Preserve strict PEP 440 validation for non-empty constraints and fail-closed handling for malformed or oversized values.
- Add regression coverage for root and dependency wheel selection using the real-world `mpmath==1.3.0` empty-field shape.
- Local validation and live resolver retry are pending; no PASS, wheel download, offline install or inference is claimed.
- Source: `53fbe41e`; regression: `5a32f9cd`.

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence

- On the non-expired continuation path, validate the persisted Session resource budget before Operation-scope release, feedback claim or Provider dispatch.
- Prevent Provider continuation enqueue at the 20/20 Iteration limit; terminalize the Request with a bounded failure reason after releasing only the exact verified terminal Operation scope.
- Keep malformed budget state fail-closed and allow the final iteration at 19/20; deadline closure retains its independent path.
- Added regression source for exhausted, malformed and final-permitted-iteration boundaries.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `0ca4a9d5`; regression: `701e8c65`, `a8aecf9e`.

## 2026-11-30 — ADR-080 CU-E terminal expired Session feedback

- Permit expiry closure for an already-expired Session only after exact durable feedback-event and digest validation.
- Sample the deadline after event validation to avoid using a stale pre-validation timestamp.
- Preserve all identity, idle-slot, cancellation and admitted-Action fences.
- Added regression source for terminal expired Session feedback.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `c5c3c3a3`; regression: `355b936e`.

## 2026-11-30 — ADR-080 CU-E expiry terminalization proof fence

- Moved expiry terminalization behind exact durable Session feedback-event lookup and feedback projection/digest validation.
- Missing or invalid feedback can no longer release the Request Operation scope or terminalize the Request.
- Retained idle-slot, cancellation and admitted-Action fences; no Provider continuation or side-effect replay.
- Added regression source for missing durable feedback.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `8dc036b2`; regression: `3ee26177`.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure

- Expired idle feedback continuations now release only the exact terminal Operation scope and terminalize the parent Request with a bounded failure reason.
- Existing terminal cleanup reconciles the Session across stores.
- Active Operation slots, cancellation and admitted Action fences prevent expiry terminalization; no prior Operation or Action is replayed.
- Added regression source for idle expiry and active-Operation exclusion.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `fb4485a0`; regression: `b8000ea9`, `645e7299`.

## 2026-11-30 — Diffusers direct PyPI root wheel selection regression (FOCUSED LOCAL VALIDATION PASS)

Developer-reported macOS validation for the exact regression scope: `python -m pytest tests/test_diffusers_runtime_installation.py -q` — 12 passed (one non-failing AnyIO/Pytest deprecation warning); targeted Ruff on the resolver and test file — all checks passed; targeted compileall — no diagnostics. The resolver selects all four pinned roots using canonical project identity, exact parsed version and CPython/macOS arm64 compatibility tags. Live PyPI acquisition, managed offline installation and model inference remain unverified. Full commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Diffusers direct PyPI root wheel selection correction

- Replaced the incomplete project-to-regex map with exact wheel metadata selection for each pinned root distribution.
- Validates canonical project name, parsed pinned version, CPython/macOS arm64 wheel tags, yanked status and `Requires-Python`; equal-best compatible candidates are rejected as ambiguous.
- Reuses the same compatibility-tag ranking policy for root and transitive dependency wheel selection.
- Added regression coverage for all four pinned roots and fail-closed platform/version mismatch cases.
- Local tests and static validation are pending; no PASS is claimed. Live PyPI acquisition, offline installation and inference remain unverified.

## 2026-11-30 — ADR-080 CU-E ambiguous feedback queue submission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now preserves the durable Request feedback claim when RequestWorker submission raises an exception. An exception does not prove that queue acceptance failed; clearing the claim could dispatch the same feedback twice. Only an explicit `False` submission result releases the preparation claim for the existing bounded retry path. Ambiguous outcomes remain fail-closed and are not replayed. No Action or prior Operation is replayed.

Regression source adds coverage for an exception after the feedback claim is prepared and asserts that the claim is not cleared. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `206f5aabb79dfe480f42c434d1e859fa64928ab0`. Regression commit: `7d43690d79a6aaa4b2f56dd050cc2bb54926448a`.

## 2026-11-30 — ADR-080 CU-E startup recovery for durable feedback

- Added startup reconciliation for non-terminal Computer Use Requests with durable Operation feedback events.
- Reuses the existing TaskRunner validation and feedback claim; releases only the exact terminal Operation scope and does so idempotently.
- Prevents replay when the same feedback Operation already has a durable Request claim. No Action or Operation is replayed.
- Added source-only regression coverage for durable rejection recovery, duplicate-claim suppression and unrelated approval events.
- Validation was NOT RUN by explicit user instruction. CU-E remains PARTIAL; see `docs/history/VALIDATION_LOG.md`.
- Commits: `e3ba1824`, `0894162e`, `b571a8f7`, `cefa3a8d`.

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

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`.

---

## 2026-11-30 — ADR-080 CU-D Trusted Tool Consumer and Operation Coordinator (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Added a trusted consumer for exact admitted Provider Tool Calls, requiring the durable admission digest, immutable schema Registry and explicitly injected handler. Added Request-fenced Operation proposal coordination using canonical `ComputerUseOperation` validation, trusted effective Action-policy checks and durable pending-approval persistence. RequestStateManager binds the exact Operation and moves the Request into `awaiting_computer_use`; Session records ToolCall completion and Operation proposal events. Proposal text is staged through `OperationTextStager`, Workspace identity is resolved from the trusted WorkspaceManager, and durable idempotency lookup avoids restaging on exact retries. No Provider approval, Action admission/dispatch or Workspace mutation is granted. AgentContainer exposes the composition factory. Default Registry remains empty and RequestWorker remains fail-closed; no Tool is enabled. Regression source added. Tests and static validation NOT RUN.

---

## 2026-11-30 — ADR-080 CU-C bounded unified Observation Tool Result seam

Added a trusted result assembler for correlated AX and optional Operation-owned Visual Evidence. AX snapshots are Request/Application-bound, bounded and redacted for secure/editable and obvious credential/OTP values. Visual metadata requires the exact approved Operation, one-shot Desktop consent and live evidence ownership/expiry. The single Tool Result contains opaque references and metadata only; image bytes are not serialized. Local/API image-processing consents remain independent and are reported as not dispatched; dual-destination fan-out is rejected. AgentContainer composes the assembler, but no Provider Tool is enabled because the closed Registry remains empty pending CU-D's trusted dispatcher.

Source: `observation_tool_result.py` and `agent_container.py`. Regression source added. No tests, lint, formatter, compile/static checks, live Provider calls, TCC or E2E were run; no PASS is claimed.

---

## 2026-11-30 — Stage-A classifier Ruff cleanup

Applied targeted cleanup for the developer-reported Ruff findings in the semantic classifier path: stable provider selection now uses `min`; the allowed-operation catalogue is an immutable `ClassVar[frozenset[str]]`; dictionary-key iteration and tuple-based `startswith` were simplified; the non-string intent-input guard now raises `TypeError`; and regression fixture strings use f-strings. The invalid semantic-classification payload continues to raise `ValueError` intentionally because it represents an invalid value, not a caller type mismatch.

Source: `backend/agent/semantic/nlu.py` — `6c9410a29a86f6deefc154448f665f2256e00f53`.
Regression formatting: `backend/tests/test_provider_first_semantic_routing.py` — `1e9218630d841e21b75959f62a35b53d267290e0`.

Developer validation on the preceding checkout: focused pytest **5 passed, 2 subtests passed**, compileall and `git diff --check` completed without diagnostics; Ruff reported 12 findings. Those results predate this cleanup. Re-run focused pytest, Ruff, compileall and diff-check on the current `main`; no post-cleanup PASS is claimed.

## 2026-11-30 — ADR-080 CU-B fail-closed admitted Tool Call lifecycle

Added Request-fenced `ToolCallRejected` handling for a validly admitted Provider Tool Call when the current production composition has no trusted dispatcher. ExecutionEngine preserves the typed receipt for RequestWorker; RequestWorker verifies exact Session/iteration/interaction/Tool Call identity, records rejection, then completes the Provider interaction and iteration. The Request fails explicitly with `computer_use_tool_dispatch_unavailable`; no raw arguments are persisted and no Operation, Action or Workspace execution is created.

Source: `deb73279e727ca05f5b29dc57cac58814c012401`, `e7b17d69cf70c73622ab00d4dbc73b80aaae985b`, `c7b25485f5d57b8f57ca08cf853d45f8c029cc29`, `c7b7f951aec8b9d6a7c831986a564fb9e9f43d8c`. Regression: `e5d4056360415e3a22cecf673754dfedc9392858`.

Validation: NOT RUN by explicit request; no PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B capability discovery and Provider-turn production composition

Added the approved exact-model capability declaration boundary and concrete OpenAI Chat Completions v1 / Ollama Chat v1 configured discovery adapters. AgentContainer composes discovery, trusted capability negotiation, the closed request/response adapter pair and Request-fenced admission. RequestWorker prepares the exact Session/iteration/interaction-bound turn context; ExecutionEngine passes it through ProviderBridge to typed request projection, strict response decoding and admission. The production Tool Schema Registry remains empty by design, so no Tool is advertised or sent; dispatch, Operation/Action authority, Workspace access and feedback/replanning remain unimplemented.

Source commits: `9f0530565029e46be72077d4eb9e52ed06391be6`, `fd87952eabaf99f644e5b15151f67c835e1cc5bc`, `d265e5d5fde00de3b88008dc001883628ace1ebb`, `3c7a977fe0ae0fdb189d046824e2d6f35571599e`, `e131ce154c477f6f8c4860a7bc6333d6f36a5f68`. Regression commits: `6afbbc0ca18575c87bec72722b190968f20df2ae`, `3781bc04bbf96457a088fae6d752abf10145b861`, `d497afb790e6fd7dae8f44fb921c89136c06a1d1`, `166ace185b8a4387b2800de1e7b17ab811044424`.

Additional destination hardening exposes the Provider ID bound to the turn lease, rejects ProviderBridge destination mismatch and rejects multi-Provider execution for a Computer Use turn (`c0923035dc70e4b9bdfcd57962b0f3f65153105d`, `6a081d49f3ae17f634fbdbf08fb14bb1686d4e7d`, `2cb1818433af32e9c478cc528fd4390448796751`). The configured declaration adapter now validates the existing strict v1 envelope and bounds before copying data (`a3efe80d8781246e7591edc2168dd59af7fd61e8`); AgentContainer import ordering was aligned (`ae109e94f93b1451fdbf657dd570d932b52deb03`).

Validation: NOT RUN by explicit request. No tests, Ruff, formatting, compileall, static/type checks or live Provider calls were executed; no PASS is claimed.

---

## 2026-11-30 — Safe classifier rejection reason codes

Stage-A admission errors now include a bounded allow-listed failure reason code, without propagating provider-controlled free text. This makes malformed classifier responses diagnosable while preserving fail-closed validation.

Source: `dae8cba5a50fb6b754591e6e806a13627ff766d0`. Regression: `61366906bdfc228bed2d1b340a587c2cc96f05bb`. Validation pending.

---

## 2026-11-30 — Stage-A classification marker formatting compatibility

The semantic classifier now tolerates Markdown code fences around a request-correlated BEGIN/END frame while continuing to reject arbitrary surrounding prose, duplicate/mismatched markers and invalid classification data. Added focused regression tests. Backend local validation remains pending; no PASS is claimed.

Source: `2a51de742ce4ba1ea39eee555bb27673f75275d2`. Tests: `fff725c19948dfb24c28cf336168fda325725bb9` (test fixture formatting/escaping included).

---

## 2026-11-30 — Diffusers runtime-scoped consent API dispatch

The authenticated Runtime consent review API now routes `runtime_id=diffusers` through the provider's signed-catalog-only review method. The Desktop Diffusers card therefore no longer triggers broad OpenVINO/MLX-LM PyPI or llama.cpp GitHub discovery. Added API regression coverage proving the scoped method is called and the broad review method is not; provider regression coverage proves unrelated upstream resolvers are not invoked and missing signed catalog configuration fails closed.

API source: `backend/api/runtime_consent.py` — `dd0fca849afc571f26d356dd7a3a7c5976562113`.
API regression: `backend/tests/test_runtime_consent_api.py` — `8edf200cbc20d3bb9d3afe4607f6d0fb92598d5c`.
Provider source: `backend/agent/inference/runtime_consent_provider.py` — `74c50f9360d6d480de058007052e443cc6571cc8`.
Provider regression: `backend/tests/test_runtime_consent_provider.py` — `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.

Local validation remains pending. The signed Diffusers release artifact and production trust/replay inputs are not present; no end-to-end package installation or PASS is claimed.

---

## 2026-11-30 — Diffusers standalone signed-candidate review isolation

The Diffusers engine-card review now resolves only the signed Runtime Manifest v2 catalog and filters the exact Diffusers runtime identity. It no longer triggers unrelated OpenVINO/MLX-LM PyPI discovery or llama.cpp GitHub release discovery. The existing signed wheelhouse path remains authoritative: explicit one-time consent, fresh manifest/replay/candidate validation, bounded artifact download and digest verification, private extraction, isolated offline CPython installation, Diffusers import/MPS-or-CUDA/video-export smoke, and inactive Registry publication. No unsigned or direct-PyPI Diffusers fallback was added.

Source: `backend/agent/inference/runtime_consent_provider.py` — `74c50f9360d6d480de058007052e443cc6571cc8`.
Regression: `backend/tests/test_runtime_consent_provider.py` — `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.
Local validation: pending developer-local execution; no PASS is claimed. No installable Diffusers release artifact or packaged trust/replay configuration is claimed by this source change.

---

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility gate

The trusted capability-profile resolver now requires the exact Session-bound enabled API/Local Provider to declare `chat` or `text-generation` before resolving a Computer Use Tool profile. Added regression source rejecting empty, Coding-only and Research-only capability declarations. This uses the existing Add Model **Text & conversation** specialty as an eligibility gate only; it does not infer Tool Calling support from specialty metadata. The explicit reviewed transport adapter and closed Backend Tool Schema Registry remain independent requirements.

Implementation commit: `702d68abe24bfda9187d710a50b92d386758ea06`. Regression source commit: `229e2d7df92939e2ca9ffff215cbf8c3439aedc5`. Validation was NOT RUN by explicit request; no PASS is claimed.

---

## 2026-11-30 — ChatGPT outbound prompt body verification

Added request-correlated verification of the actual ChatGPT conversation POST body. The bridge checks the exact original prompt in bounded JSON read from a cloned Fetch Request/init body, without delaying or consuming the original request. It retains only verification status and body length, and fails closed on mismatch or unreadable data. Added focused pure-Dart regression coverage. Live WebView compatibility and local Flutter validation remain pending.

Source: `desktop/lib/services/webview_bridge_service.dart` — `cdf680d50d408a4694b6b24b9a1b47284b3eb930`, with bounded-read and prompt-memory cleanup hardening in `d3f83b6b7e2ecab0645864b93f45435b5e97c3f0` and explicit UTF-8 byte-budget enforcement in `3743b901bb31d3bb0849a3e19a8acabc663411fa`; final guard formatting `cb44225483e5abfd1391fc894b110eb395954336` and safe verification-status diagnostics `1258c7b3dd8eecd8a8b7750d9b7382897bec9eae`.
Tests: `desktop/test/services/webview_bridge_service_test.dart` — `ca62922fa14d7a87d0363b4be24a445a2cc8d541`; test formatting `9484aa72e3637f9e26829b217dac6923121a2087`.

---

## 2026-11-30 — Diffusers audit JSON target-field collision fix and focused validation

Renamed the wheel extraction output streams in `audit_diffusers_macos_wheelhouse.py` so they no longer shadow the target-host metadata variable. Added a regression assertion that the serialized supply-chain report preserves the same target metadata returned by the audit function.

Developer-reported macOS focused validation: 29 unittest cases passed; targeted Ruff reported `All checks passed!`; targeted `compileall` and `git diff --check` completed without diagnostics. This validates only the listed focused scope; native/license/provenance and release-admission gates remain open.

Commits: `99556bcd13ddad383e6788b3080a787f199432ec`, `163068726609f8ea8372deac0b4b456e9ab11eff`.

## 2026-11-30 — Provider semantic admission observability (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added safe Provider-return metadata logging at the Stage A classification boundary and explicit admission-start / CHAT-QUESTION response-only route events. The diagnostics correlate by outer `request_id` and expose only envelope keys, success state, response type/length, classification result and route state; they do not record prompts, provider response content or credentials. Updated the provider-first routing regression fixture to exercise the real `classify()` contract with request-correlated BEGIN/END markers and to fail if CHAT/QUESTION unexpectedly requests a second semantic operation graph.

This is observability and regression coverage, not a change to classification rules or Stage B response generation. A successful CHAT/QUESTION route means Stage B is required; it does not itself prove the final answer was generated. Developer-local Backend tests, lint and live Desktop/WebView E2E have not been run in this session. No PASS is claimed.

Source commits: `a804949986909b56ca6dda6b0f6eaefa943ac6eb`, `5683fefdb1fe2cee536072ba4b9b5179a037dfd6`. Test commits: `8212013a24ae0e0e81d73b69b86541f3aa086f9f`, `4cccfc6e2880b64e9d1a4c29e32293ac81bd7f65`.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam

Added `ProviderToolTurnContext` to bind request projection and response admission to the exact live Session revision and backend-owned iteration/interaction IDs. `ProviderBridge.execute` accepts this typed context; for the supported dynamic HTTP runtime it sends only the negotiated OpenAI Chat Completions or Ollama Chat declaration shape, and sends nothing when the runtime adapter is missing or mismatched. The response is passed through the matching strict decoder and Request-bound admission ingress. Raw Tool arguments remain transient and are not copied into the durable Session event ledger.

This is a transport/ingress seam, not full production TaskRunner integration: no AgentContainer capability-profile resolver or per-Provider handshake adapter is composed yet, and the current RequestWorker does not supply a turn context. WebView and legacy Provider runtimes remain unsupported for Tool transport. An admitted call is not dispatched; no Operation, Action authorization or Workspace access is created. A trusted in-memory consumer/Operation Coordinator is still required before this path can be enabled for production Computer Use.

Source + regression commit: `16d7d92d82aa860a2d0203060ef690822e39f278`; field-collision hardening: `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`. Regression source was added for the dynamic HTTP OpenAI/Ollama request shape and adapter mismatch. Validation was NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — Diffusers wheelhouse audit host/marker binding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The macOS arm64 / CPython 3.14 wheelhouse audit now verifies that the audit process itself is running on the exact target host recorded by the builder report: Darwin, arm64, CPython 3.14.6+, and macOS 15+. It rejects a report whose target OS, architecture, Python implementation/minor/full version or macOS version differs from the actual audit process. This is required because wheel-tag selection and PEP 508 environment-marker evaluation use the running interpreter; a caller-supplied target JSON alone must not be treated as proof of the marker environment.

The generated supply-chain report and CLI summary now record the target and `target_host_verified=true`. This does not authenticate the publisher, approve licenses/native dependencies, sign the archive or make the candidate installable.

Source commit: `fa27609bfc68ac77c6f113ab1923d374d05bedf7`.

Scope: `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
Regression source covers exact target acceptance, cross-platform marker-environment rejection and the minimum Python patch version.
Validation: NOT RUN in this source-edit session. Developer-local focused audit/builder tests, targeted Ruff, compileall and repository-root `git diff --check` are required. No PASS is claimed.

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

- Added atomic Request-fenced lifecycle methods that activate the Session, start one iteration and start one Provider interaction for the owning Request; completion closes the exact interaction and iteration in one Request-fenced transition.
- Wired the lifecycle into the production RequestWorker through AgentContainer. Computer Use Requests now fail closed before Provider dispatch if lifecycle composition is unavailable.
- Added regression source for the atomic lifecycle and RequestWorker integration.
- ProviderBridge remains text-only. Tool declaration transport, response-ingress wiring and trusted dispatch remain open.
- Validation was NOT RUN by explicit user request; no PASS is claimed.
- Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`.

---

## 2026-11-30 — Provider Panel transient status-poll timeout recovery (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The Provider Panel previously failed immediately when one `GET /api/v1/providers/request/{request_id}` status poll exceeded its 10-second per-request timeout, despite the surrounding Provider polling lifecycle allowing 180 seconds. The resulting raw Dart `TimeoutException` could mark the UI request failed while the original Provider work continued in the Backend.

`ProviderService.waitForCompletion` now treats only per-read `TimeoutException` as transient, retries the idempotent status GET within the remaining overall polling deadline, and bounds each read by both the per-read timeout and remaining total budget. The original prompt is never resubmitted. Invalid responses and other protocol failures remain fail-fast. Added regression coverage proving a timed-out first status read can be followed by a successful terminal status.

Source commit: `1b11b24ab1833562d3df50a76d98c969c3811446`.
Regression test commit: `95289e6449cb9a17a3474597e7cc14be2e85f0e8`.
Local Dart format, focused Flutter test, analyzer and diff-check have not yet been run; no PASS is claimed.

---

## 2026-11-30 — Diffusers signed wheelhouse install-time smoke gate (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The generic signed Runtime Manifest v2 CPython wheelhouse installer now performs a Diffusers-specific post-install smoke before publishing the Runtime record. In the private staging venv it imports the selected Diffusers/Transformers/Accelerate stack and CogVideoXPipeline, requires the target accelerator to be available (MPS on macOS or CUDA on Linux), then exercises diffusers.utils.export_to_video with two synthetic frames and validates a bounded regular MP4 output. It does not download model weights, contact an index, or activate the Runtime. Failure aborts publication and the existing staging cleanup path removes the uncommitted environment.

The install progress checkpoints now include the added smoke stages. Non-Diffusers Python wheelhouse installs retain the generic offline pip check and exact-version checks.

Regression source covers the MPS import/accelerator command, offline video-export command, output validation/cleanup, and unsupported host rejection. No local tests, Ruff, compileall or diff-check were executed in this source-edit session; validation remains pending developer-local execution. This smoke proves package/import/export and accelerator availability only, not model-weight compatibility, actual CogVideoX inference, memory sufficiency, or production activation/readiness.

Scope: backend/agent/inference/runtime_manifest_v2_installer.py, backend/tests/test_runtime_python_wheelhouse_installer.py.
Implementation commits: 139cbd006e73785cc3c69d013768f210651ffd5f, 2960eecf92954eb2636bde4fd08c24b008b610dd, 1be550afb13a9cb59fa9ab86c3819652c4c13da7, 1f986c806d594be1d4761551ce13fcbd0ee0bb07.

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

- Developer-local targeted Ruff rerun after the test-only import-order fix reports `All checks passed!` for the wheelhouse builder and its focused test module.
- The previously reported 10 focused tests remain the latest test result; they were not rerun after the import-only correction. Targeted compileall and `git diff --check` previously completed without diagnostics.
- This closes the Ruff finding only. Native dependency/license review, provenance, external signing, trust/replay configuration and installability remain open; no offline install or CogVideoX MPS inference is claimed.

---

## 2026-11-30 — Chat image-generation loader neon frame and motion refinement (SOURCE + REGRESSION UPDATED; LOCAL VALIDATION PENDING)

The transparent image-generation loader now has a softly rounded 14 px frame using `MyAgentTokens.primaryBright`, with a matching neon halo. Dot-matrix wave motion is approximately 30% faster while retaining the monotonic elapsed-time ticker and never resetting at a finite cycle boundary. Glow blur and opacity are increased for a more vivid neon treatment. Runtime progress, request/conversation scoping, RTL/LTR alignment, glass transparency, 1:1 sizing and success-only 100% semantics are unchanged. The focused widget regression asserts the frame radius and design-token border color. Local Dart format, Flutter test, scoped analyzer and macOS visual acceptance remain pending; no PASS is claimed.

- Added a 14 px rounded cyan-blue neon border and matching halo around the transparent loader.
- Increased wave phase rates by approximately 30% and strengthened glow blur/opacity while retaining continuous non-resetting motion.
- Added widget regression assertions for the frame radius and design-system border color.
- Local Flutter formatting/tests/analyzer and macOS visual acceptance remain pending; no PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B Request-bound Provider Tool admission

- Added a RequestStateManager admission callback that holds the Request cancellation lock across durable Session Tool-call admission.
- Added `provider_tool_request_admission.py` to bind Request, Conversation, Provider, Model, Provider fingerprint and deadline to the durable Session before delegating to Session CAS admission.
- Added regression source for successful admission and rejection of terminal/cancelled Requests and Request/Session identity drift.
- This does not dispatch Tools or create Operations/Actions. Concrete Provider adapters and TaskRunner response integration and dispatch remain open.
- Tests, static checks, formatting and compilation were not run by request; no validation PASS is claimed.
- Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778`, `442a540869d7f02f3701d9ea6700d10421768c56`, `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7`.

---

## 2026-11-30 — Chat image-generation loader glass/neon refinement (IMPLEMENTED DIRECTLY ON MAIN; LOCAL VALIDATION PENDING)

- Updated `desktop/lib/widgets/conversation_timeline.dart`: removed the black opaque frame and **Sketching it out** heading so the existing Chat glass surface remains visible.
- Reused `MyAgentTokens.primaryBright` for neon dot-matrix waves and progress text, added a restrained glow, and restyled the percentage pill with the existing glass token.
- Replaced the 4.2-second repeating animation controller with a monotonic elapsed-time ticker. The wave phase is never normalized or reset at a cycle boundary; runtime percentage remains independent and authoritative.
- Updated the focused timeline widget regression to assert title removal, no opaque black frame, preserved percentage and animation advancement beyond the former cycle.
- Main merge commit: `5e7e67bf0d3318678cc269ae3256999b299c2b54`.
- Local Dart format, focused Flutter test, scoped analyzer and manual macOS visual acceptance have **not** been run. No validation PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool admission (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_admission.py` with a fail-closed admission service. It validates the immutable Provider Tool envelope against the closed trusted schema Registry, exact Session-bound negotiated capabilities, active iteration and Provider-interaction correlation, then appends `ToolCallAdmitted` through the durable SessionStore revision/CAS path. The Session domain atomically enforces the existing Tool Call budget. Backend-canonical idempotency binds Session, iteration, Provider interaction and Tool Call IDs; exact duplicate envelopes return the original durable receipt, while changed content reusing a Tool Call ID is rejected.

The event ledger stores the bounded Tool name/schema metadata and SHA-256 of the complete validated envelope, not raw Provider arguments. No Tool invocation, dispatch, Operation creation, Action authorization, Workspace access or TaskRunner integration is introduced. The capability lease is revision-bound; any Session revision change invalidates it and requires a fresh handshake before another admission.

Source commits: `c212373c0f30ec0fe26a013f9a843b9eb3758724`, `34cf3b1764101ee42dda592558aedb995b2f6fb4`, `9dcaa13fadca67599247c2b14c6a161e12be56a6`. Regression test commits: `1d861ddc396334f8d3bc7987ba46517781a1e2e7`, `85027255b604100af36a9b4927f7c4371865b486`. Tests, Ruff, formatter and compile validation were not run by request; no PASS is claimed. CU-B remains partial: concrete Provider adapter integration, Request-level admission wiring, Tool dispatch and TaskRunner integration remain open.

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

## 2026-11-30 — Tokenizers license metadata follow-up

PyPI's tokenizers 0.23.3 release metadata declares Apache Software License and full provenance for all 24 release files; the upstream repository identifies Apache-2.0. The generated wheel inventory still contains zero license files, and the developer's printed SPDX summary omitted the license_classifiers field that the audit records. Treat this as a wheel-local license-text / SBOM reconciliation item, not an unlicensed-package finding. Verify the classifier and retain the exact v0.23.3 LICENSE text in the release notice inventory.

---

## 2026-11-30 — Correct Mach-O dependency resolution in Diffusers wheelhouse audit (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Fixed native audit classification of dylib self install IDs: query otool -D and omit only the leading otool -L entry matching the file's own LC_ID_DYLIB.
- Parse LC_RPATH and resolve @loader_path / @rpath dependencies against the extracted wheel tree. Preserve unresolved absolute external dependencies as blockers.
- Add per-dependency resolution details and regression coverage for Delocate-style install IDs, rpath parsing, wheel-bundled libraries and unresolved absolute paths.
- Developer-reported pre-fix audit generated SPDX/native output for 49 packages and 66 Mach-O binaries; its native unresolved list is superseded by this parser correction and must be regenerated.
- License review remains open: Torch has 61 license/notice files; tokenizers has no license files or License / License-Expression value in the generated SPDX metadata record.
- Source commits: afc8ba22, ce0b81b0; test commits: 99485adb, 61cdc49a, a7df5dbc. Local tests/Ruff/compileall/diff-check and fresh audit are pending.

---

---

## 2026-11-30 — Apply saved Local AI Setup tuning to GGUF Computer Use (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- Desktop Local Chat and Computer Use now load the existing Local AI Setup tuning for the selected local GGUF route and forward effective max tokens, threads, GPU layers and context size.
- Applied the same settings to the separate Computer Use operation target-resolution inference call. Ollama remains isolated from GGUF tuning; service callers that omit explicit tuning preserve existing defaults.
- Added service regression assertions for exact GGUF option forwarding and absence of GGUF tuning fields on the Ollama route.
- Commits: service `ac23a0a54a15c9b65925f267f972dcd2f105de52`; Desktop integration `e9e6940da66c7667be394377afc697069552519e`; tests `817b848778afbf2428b1df7e06dbbaa959e73529`. Documentation sync follows. Developer-local Flutter validation remains pending; no `EMPTY_MODEL_RESPONSE` root cause or real-model success is claimed.

## 2026-11-30 — Diffusers audit PyTorch license inventory bound

- Developer-run audit identified `torch-2.15.0.dist-info` with 61 license/notice files; the previous per-wheel count cap of 32 rejected it.
- Raised the finite per-wheel file-count cap to 128; retained the 2 MiB per-file/aggregate license-byte bound and all wheelhouse/archive/member limits.
- Added regression coverage accepting 61 files and rejecting 129. Combined the new test's context managers to address the reported Ruff `SIM117` diagnostic.
- Source commit: `c211efc24a795f00612d318da7d1dc6c6d8097f7`; test commit: `930be3769f3b8e1f2d28cb462ef7ec0c5976787a`. Developer-local revalidation pending; license contents still require human review.

---

## 2026-11-30 — Diffusers audit license-file limit diagnostics

- Kept the per-wheel license/notice file bound at 32; did not relax the security limit.
- Improved the rejection message to include the bounded wheel dist-info label and observed/allowed file counts.
- Added regression coverage for a wheel with 33 license/notice files.
- Source commit: `b80d612b7c9b26143c5eed5ccc31dff171ace19a`; test commit: `b0e81b2d67318adcdf186deae834c7013bbf4096`. Developer-local revalidation is pending.

---

## 2026-11-30 — FLUX Chat loader alignment, motion and progress correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Loader now aligns with the conversation direction (RTL right / LTR left), with no independent centering or translation offset.
- Increased the travelling wave/ripple movement to make dot-matrix animation visibly dynamic.
- Added FLUX-shaped MLX-Gen event handling: use runtime progress, or step / total_steps if progress is omitted. Desktop performs an immediate progress read before bounded 350 ms polling.
- Added Backend regression coverage for step-only runtime events and monotonic progress, plus Desktop RTL/LTR and animation assertions.
- Developer-local validation remains pending; no PASS is claimed.

---

## 2026-11-30 — Diffusers audit test lint correction

- Reordered standard-library imports in `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
- Combined the aggregate-entry-limit patch and expected exception assertion into one multi-context `with` statement, resolving the reported Ruff `I001` and `SIM117` findings.
- Test-only commit: `9920de5be990af0b6d49da04b8d3601f42146110`. Developer-local revalidation remains pending; no lint PASS is claimed.

## 2026-11-30 — Diffusers macOS arm64 wheelhouse supply-chain audit tooling

- Added an independent, non-installing target-host audit tool for the generated Diffusers CPython 3.14 wheelhouse.
- Cross-checks the archive fingerprint and wheel inventory against both the builder audit and pip resolver report; revalidates wheel size, SHA-256, target tags and distribution metadata.
- Emits a package-level SPDX 2.3 SBOM, PyPI PURLs, package hashes, raw license metadata and bounded hashes of bundled license/notice files. License conclusions remain `NOASSERTION` pending human review.
- Scans Mach-O payloads and records `otool -L` dependencies and `lipo -archs` output when macOS tooling is available; unresolved dependencies/tooling gaps remain manual-review conditions.
- The tool does not execute package code and cannot mark a candidate signed, trusted or installable. Offline install smoke remains gated on supply-chain/provenance review.
- Added focused tests for SBOM/license inventory generation, archive digest rejection, traversal rejection and aggregate archive-entry limits. A developer-local run exposed uninitialized aggregate counters plus Ruff findings; source commit `ac4a20acdd27194ab7844f373cc6c8804aeca57f` fixes the counters/import/style issues and test commit `ce5bf7d5826691775fad32047b95e640794efaaa` adds the aggregate-bound regression. Corrective local revalidation remains pending.
- Source commits: `7841f9acccc581222486a7d435be665bd5afd849`, `3825b13213118ac568315f2d98125be5c9d4bfbf`, `e511c4a950740ee0775874e65e94fab14cb87d94`, `7758643abe2ab12a3e7b417334229cb80e9066c4`, `b675119a069a13bafbc86d23488278560f20f786`, `5437945de72ba1d93c8ee0f59738ae79b17ba266`, `235246335c1e5dfa334e03f8ce7fe1405af36fea`; test commits: `eb361ba555f5d576f47dcfad27acdc62ed083e53`, `823a1c55d8ec8db2c1aadc4a87e13a3c2c495665`.

---

## 2026-11-30 — Computer Use Local GGUF model eligibility

- Fixed Desktop Computer Use model selection to admit explicitly selected Local GGUF Providers alongside Local Ollama. Both already have implemented text-only proposal-generation paths with exact Provider/model/request correlation; GGUF visual inference remains unsupported.
- Extracted the selection rule into `ComputerUseModelSelectionPolicy`. API eligibility remains restricted to exact model/protocol pairs accepted by the typed API inference adapter. Unknown Local adapter kinds and unselected Providers remain ineligible; no fallback or substitution is introduced.
- Added focused regression tests for GGUF/Ollama eligibility, API allowlist enforcement, unsupported adapter rejection and no-fallback selection.
- Improved the empty-selection guidance to identify supported Computer Use model families.
- Source/policy commit: `87bbdcd787d0cb1a30970c0a532c0a8d66897d6d`; test commit: `f3e3a1a9bf7c663ec4955ceb979d009ca6cf80b8`; Desktop integration commit: `07f78d2cbd5411ed185f9ee0524feb074ad3a3f8`; contract/docs commits: `b0a2c3e69b1889eb0ed5bd2ff8e9877d2af12cf5`, `0584e9dedc26d155779753554a20aeb11bd94d5d`; guidance commit: `672b2d3e82a07261d6c48b48e75ed40475508bd4`.
- Developer-local Flutter test, Dart formatting and scoped analyzer validation are pending. No test PASS or end-to-end Computer Use/TCC acceptance is claimed.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse builder lint remediation

- Corrected the builder's standard-library import ordering and made the optional CogVideoX/MPS smoke command string explicitly parenthesized to satisfy Ruff.
- Developer-reported initial local validation: 6 focused unit tests passed; compileall and `git diff --check` completed without diagnostics. Targeted Ruff found two style diagnostics, now corrected in source commit `d0efd9a2f5c92ab2f712a0940911f46348797292`; post-fix Ruff/test rerun is pending.
- The target-host wheelhouse build was interrupted during `pip download`; no wheelhouse artifact, offline smoke, signed release or application installation is claimed.

---

## 2026-11-30 — Chat image-generation dot-matrix loader and live progress (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the old 3D particle morph with the supplied black-screen dot-matrix design: **Sketching it out**, 28 × 26 animated blue dots and a lower-right dark percentage pill.
- Added real MLX-Gen JSON-event progress streaming, a bounded authenticated Backend progress endpoint scoped to request and conversation, and Desktop polling with cancellation/disposal cleanup. Progress is monotonic, capped at 99 until transient asset registration succeeds, and becomes 100 only after success.
- Added Backend regressions for streamed event parsing and request/conversation isolation, plus Desktop service and Widget coverage for progress decoding and the new visual. Architecture decision: [ADR-125](../architecture/ADR-125-mlxgen-image-generation-progress.md).
- Source commits: `fc46729d3772c6df5222f38591a02f53c08c6d64`, `0a7e551e403b74db8e7cb6ba44aac92b4ebfda02`, `0172034d1f9927081f32d7fe38bcf183ec12962e`, `c10a64f5dd8b12642fb6113964bd37c8cd714761`, `960d0953595e027b6d033465ccab28e94f7f596f`, `4ca48c519955d4c1cae70f055dbc94ee711ed925`, `e3b50a10f37cd94ce5504d814c3fec0359fe48b2`, `1d39915130761ab54c412a193eb281566f5ed174`, `4de71f97956422483786629f054f1566ef42248d`, `f28df21ba84d1805f06c5ea4e053c11104bff7e9`, `fbaa94217863a9508aab4aaef79b660afa2e4d0c`, `ca9d1cd0fa3543093e2262ad05cafcc9de02b157`, `ed769ad54dc8cf847dbf754ea6b17a730e64c562`, `b929477bae3681194c6e95e11ae5ce2f50813ac7`, `6c97bed61124074e7a5df31ad18e0d8fefe293fb`, `2e7512a0edee2cb5054cc9ee20a5bcb4442c24cd`.
- Developer-local validation and manual macOS visual acceptance remain pending; no PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-A descriptor-anchored Session enumeration validated

- Removed remaining path-based Session enumeration/existence checks from `backend/agent/computer_use/session_store.py`; capacity checks, request lookup, generated-ID collision checks, expiry and recovery now use verified directory descriptors and no-follow regular-file metadata checks.
- Added regressions for snapshot/event directory symlink replacement during lookup/create/expiry/recovery and for symlinked Session-file entries.
- Commits: implementation `c56d91c5d829a9ffc5af334e79b460699a3da959`, recovery follow-up `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`, tests `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.
- Developer-reported local validation: **56 passed**, targeted Ruff passed, compileall and diff-check clean; one non-blocking AnyIO `CallSpec2` deprecation warning. Full commands and evidence boundaries are recorded in `docs/history/VALIDATION_LOG.md`.
- Focused validation only: live TCC responsible-process attribution and full ADR-080 acceptance are not established. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred.

---

## 2026-11-30 — Diffusers macOS arm64 CPython 3.14 dependency root audit

- Added `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md` with official upstream candidate roots: torch 2.15.0, diffusers 0.43.0, transformers 5.24.1, accelerate 1.16.0 and conditional torchvision 0.29.2.
- Recorded PyPI provenance gaps for torch, torchvision and accelerate, PyTorch 2.15 macOS 15+ MPS requirement, torchvision's Python 3.14.1 exclusion and 2.15 ABI compatibility.
- Updated ADR-124, the Video Generation contract, Runtime Package Installation contract and VG-01 roadmap.
- This is a source-backed release-audit checkpoint only. The transitive dependency lock, target-host wheelhouse, native-library audit, SBOM, offline installation, signed manifest, production trust/replay configuration and MPS pipeline smoke remain OPEN. No runtime execution capability was enabled.

## 2026-11-30 — Diffusers macOS Desktop target review gate validation PASS

- Developer-reported Desktop validation passed after fast-forward pull: target-policy Flutter tests **4/4 PASS**, targeted Flutter analyze **No issues found**, and `git diff --check` clean.
- Dart format was not run and was not required for this validation checkpoint.
- Together with the previously recorded Backend 70/70 tests, Ruff and compileall, the Backend + Desktop source-validation slice is PASS.
- Signed wheelhouse admission, offline installation, activation/readiness, MPS inference, CogVideoX execution and Chat delivery remain unvalidated.

- Fixed both Desktop host-target gates: the standalone Diffusers review affordance and the post-review signed-candidate filter, which previously admitted only Linux x86_64 CUDA despite Backend support for Apple Silicon Metal.
- Centralized exact target eligibility and now admit Linux x86_64 CUDA plus macOS arm64 Metal; Intel macOS, CPU fallback, Linux CPU, Windows and malformed targets remain rejected.
- Added policy regression tests for positive and negative host tuples.
- Commits: `dc75f64d145f55443f806621885af6d2e456b0a7`, `08f87fd0451735c1a21d710e42ded1df7c50fec3`, `e8a848b4f402e9240e12afd843affcb0355cb29e`.
- Flutter tests, formatter, analyzer and root diff-check are pending developer-local validation.

## 2026-11-30 — Diffusers macOS arm64 package-target local validation

- Developer-reported macOS 27.2.1 / arm64 / CPython 3.14.6 validation passed: 70 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`.
- Corrected the validation command to target the actual installer implementation, `runtime_manifest_v2_installer.py`; the earlier `runtime_python_wheelhouse_installer.py` implementation path does not exist.
- This closes focused local source validation for VG-01.2 only. No real signed wheelhouse, offline installation, activation/readiness, MPS inference, CogVideoX generation or Chat delivery is claimed.
- The exact tested Git SHA was not supplied, so no tested-checkout SHA is recorded.

## 2026-11-30 — Diffusers Apple Silicon offline package target (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Extended Diffusers signed CPython wheelhouse candidate eligibility to retain Linux x86_64 CUDA and admit Apple Silicon `darwin/arm64/metal/macos-arm64`.
- Added regression coverage for both admitted targets and explicit rejection of macOS CPU/generic, Intel macOS, Linux CPU and Windows targets; managed Python environment remains required.
- Reuses the existing signed Manifest v2, consent, offline installer and inactive Registry lifecycle. No parallel installer or online pip resolver was added.
- This is package review/install eligibility only. CogVideoX video execution remains Linux/CUDA-only; no MPS inference, release artifact admission or real installation is claimed.
- Developer-local macOS unittest, Ruff, compileall and diff-check are pending.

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

## 2026-11-29 — VG-01 signed Python wheelhouse provisioning locally validated

- Developer-reported local Backend validation passed: **108 unittest cases**, targeted Ruff (`All checks passed!`), targeted compileall and repository-root `git diff --check`.
- This closes local source-validation for the generic signed CPython wheelhouse provisioning slice only. Installer subprocess behavior is mocked in the focused wheelhouse tests; no actual engine wheelhouse installation, activation, video inference or Chat delivery is established.
- Detailed commands, output scope and the missing tested-HEAD SHA limitation are recorded in `docs/history/VALIDATION_LOG.md`.
- Validation-log commit: `b80a1748842154a8d7571e0bc842e73569ae99c7`.

## 2026-11-29 — VG-01 hardware-family-neutral host target foundation (LOCAL VALIDATION PENDING)

- Made the platform target contract explicit: OS, CPU architecture, backend and ABI define the reusable host family; Apple Silicon device-generation names are not installer selectors.
- Added regression coverage for M1/M2/M3/M4 resolving to the same `darwin/arm64/metal/macos-arm64` target when Metal is positively detected, with Intel macOS remaining a separate CPU/x86_64 target.
- Source commit: `b8a67167`; test commits: `e923d9f8`, `6fda1ad0`, `30c22246`.
- No local tests were run by the maintainer. No Diffusers/PyTorch installation, macOS video execution or broader engine support is claimed.

## 2026-11-29 — VG-01 hardware-family-agnostic Runtime installation principle

- Clarified ADR-124 and the normative VG-01 contract: Runtime installers must not be hard-coded to the developer's current device model/generation (for example M4-only).
- Each engine must publish a versioned, evidence-based compatibility matrix for its exact upstream release and pinned dependency closure. A generic resolver selects compatible builds using OS/version, CPU architecture, ABI and accelerator/backend.
- For macOS, the same generic path must cover every Mac generation/architecture actually supported by the exact upstream stack (including supported Apple Silicon generations such as M1/M2/M3/M4; Intel only where upstream still supports it). This is not a blanket compatibility promise; unsupported tuples fail closed.
- Hardware discovery is not a trust signal and does not bypass candidate provenance, review, explicit consent, artifact verification or managed Runtime activation.
- Documentation-only decision/contract clarification. No implementation or local validation is claimed.

## 2026-11-29 — Inspect architecture for root-level managed GGUF files

Fixed the missing metadata path that caused root-level Wan GGUF artifacts to fall back to the legacy llama.cpp mapping. The managed-model inventory now runs the bounded GGUF parser for root-level files, exposes the parsed `general.architecture`, and retains uninspectable files without inventing metadata. Added an API regression fixture for `WanTransformer3DModel`. This is inspection/routing metadata only; it does not establish stable-diffusion.cpp installation or Wan inference support.

Commits: `97e9dc49` (Backend source), `6bee5133` (Backend regression test).

## 2026-11-29 — Prevent Wan GGUF routing to llama.cpp when task metadata conflicts

- Traced a reported Wan 2.2 misclassification to the resolver returning on generic `text_generation` metadata before checking the GGUF architecture.
- Recognized GGUF video architectures are now evaluated before task metadata. Wan-family architecture resolves only against the catalogued video-generation mapping; other recognized video families remain unresolved rather than falling back to llama.cpp.
- Added regression cases for Wan + conflicting `text_generation` task metadata and an unadmitted CogVideoX + `text_generation` combination.
- Ordinary GGUF models without video architecture retain the legacy llama.cpp route; generic format-only GGUF remains ambiguous.
- Source commit: `377d9661`; tests: `7e03dc9e`; context update: `43cc49e6`.
- Local focused Flutter tests, formatter, analyzer and root diff-check are pending. The catalog mapping is not proof of a working/installable Wan Runtime.

---

## 2026-11-29 — Restore Downloaded Models GGUF engine recognition and focused install handoff

- Kept the generic format-only GGUF resolver ambiguous, but restored the legacy llama.cpp route for GGUF inventory records with no task metadata.
- Explicit model task metadata takes precedence; Wan-family architecture metadata routes to the currently catalogued stable-diffusion.cpp video engine, while other recognized video architecture families remain unresolved until an exact engine mapping exists.
- Desktop now reads architecture from both GGUF parser metadata and Hugging Face model metadata.
- Restored the exact engine-card focus path for resolved Runtime IDs, including targeted scroll and orange border/shadow highlighting.
- Added resolver and widget regression tests; corrected the bundled engine widget test's expected catalog size from 30 to 31.
- Source commits: `d4a681d4`, `57c7dd4c`; tests: `c89bf652`, `1ac05eb0`.
- Local Flutter tests, formatter, analyzer and root diff-check are pending. No local validation PASS is claimed.

---

## 2026-11-29 — Register VG-01 model-agnostic Video Generation Runtime and Chat contract

- Added ADR-124, the normative video Runtime/Chat contract and the bounded VG-01 task register.
- Scope includes official-source/host installability audit for Diffusers, ComfyUI and stable-diffusion.cpp; source-specific typed adapters; managed Runtime acquisition boundaries; exact multi-component model packages; model-to-Runtime resolution; typed Backend dispatch; video-specific Chat assets; and Desktop Chat integration.
- Explicitly preserves ADR-123's adapter/provisioning phase boundary and existing Runtime consent, trust, Registry, activation and rollback contracts. No parallel installer or Runtime registry is permitted.
- The batch is model-agnostic; Wan 2.2 is not a special-case architecture. Unsupported host/model/mode combinations remain fail-closed.
- Status: documentation/contract registration only. Implementation and local validation have not started; no test PASS or runtime support is claimed.
- References: `docs/architecture/ADR-124-video-generation-runtime-chat.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---
## 2026-11-29 — Preserve installed Runtime cards across application restarts
- Follow-up: developer-reported Backend regression suite passed (42 tests, 15 subtests) and compileall completed; Ruff exposed two import-order findings, now corrected in commits `3d86f0d0` and `349df369`. Post-fix Ruff rerun remains pending.

- Root cause: Desktop sourced the Installed label from the activation status endpoint, which is deliberately unavailable unless release-owned activation composition and startup recovery succeed. The install response temporarily populated in-memory UI state, masking the missing independent inventory read until the app restarted.
- Added an authenticated read-only inventory endpoint backed directly by the durable ManagedRuntimeRegistry. It exposes only runtime IDs and versions and does not require activation trust/probes.
- Desktop now reloads installed identities from that endpoint at screen initialization. If inventory retrieval fails, cards show **Inventory unavailable** and installation is disabled rather than incorrectly showing **Not installed**. Activation status remains a separate fail-closed lifecycle gate; no runtime is implicitly activated.
- Backend API and Desktop service regression tests were added. Local pytest, Flutter tests, formatter, analyzer and diff-check are pending.

---

## 2026-11-29 — Safely materialize official llama.cpp dylib symlink aliases

- The verified `b12846` macOS arm64 release contains 18 relative symlinks used as versioned/unversioned `.dylib` aliases. The previous extractor rejected all of them, which made an authentic publisher-digested archive un-installable.
- TAR symlink targets are now lexically constrained to the archive root, checked for existence and regular-file resolution, and checked for cycles and symlink-parent traversal. Accepted aliases are copied into staging as independent regular files; hard links, special files, escaping links and ZIP symlinks remain rejected.
- Expanded-size accounting includes materialized copies. The existing post-extraction single-link regular-file and package-tree durability checks therefore remain enforced.
- Added regressions for valid chained aliases, escape/missing/cyclic targets, symlink-parent traversal and hard-link rejection. Source: `a048dae5`; tests: `f13fe2d2`, `8f24ff84`, `0ce7db4a`; contract: `57ee1c91`. Local focused tests/Ruff/compileall/diff-check are pending; no live install success is claimed.

## 2026-11-29 — Preserve precise llama.cpp archive rejection diagnostics

- Fixed the installer boundary that collapsed every `LlamaCppArchiveError` into `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`. Only safe `llama_cpp_archive_*` reason codes are propagated; arbitrary exception text remains suppressed.
- Added installer regression coverage for precise rejection propagation and fail-closed publication behavior.
- Local focused pytest/Ruff validation and a fresh live install are pending. No archive rule has been weakened.

## 2026-11-29 — Correct llama.cpp failure-propagation regression test (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer validation of the diagnostic-propagation patch reported 37 passing tests and one failure. The failing test reused the same approval fixture after a successful install invocation; the second invocation correctly failed candidate revalidation with `RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL` before reaching the simulated installer exception. This was a test-isolation defect, not evidence of a production install regression.
- Split safe installer-error propagation into its own test with an independent candidate/approval fixture. The success-path test now exercises one approval once. Also addressed Ruff's `I001` import ordering and `SIM117` nested context-manager findings.
- Test source commits: `747fea93`, `1e6b1a8a`. Developer must rerun the focused pytest and Ruff commands; no validation PASS is claimed yet.

## 2026-11-29 — Preserve safe llama.cpp installation failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- A new live operation returned `completed=0`, `total=1`, and generic `RUNTIME_INSTALL_FAILED`. In the native installer, one-unit progress checkpoints are emitted at the start of archive extraction and at the start of publication; the operation manager then overwrote the current stage with `failed`. This response therefore confirms the install reached the extraction/publication portion, but the persisted record cannot distinguish which checkpoint failed.
- The llama.cpp provider previously replaced every post-consent acquisition/installer exception with `runtime_install_failed_after_approval_consumed`, hiding safe reason codes such as archive validation or publication failures. It now walks a bounded exception-cause chain and preserves only allowlisted, code-shaped reason namespaces. The provider attaches the normalized code as `operation_error_code`; the operation manager validates and persists it while continuing to suppress exception text and local paths.
- Regression tests cover provider propagation of `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`, operation-manager persistence of a validated code, and suppression of private exception details.
- Source commits: `e09949d6`, `f7065e01`; test commits: `311bcd81`, `f37e4a4c`. Local pytest/Ruff validation and a fresh live install are pending. The failed operation cannot be retroactively diagnosed from its persisted record; retry only after pulling these commits and obtaining a fresh review/approval.

## 2026-11-29 — Do not display stale failed llama.cpp install on startup

- Desktop startup recovery now restores only non-terminal runtime install operations. A failed/cancelled result from an earlier session no longer appears as an active/current install on the engine card before a new Install click.
- Current-session failures remain visible; completed operations refresh installed-runtime status without retaining stale progress UI. Backend operation history is not deleted.
- Source commit: `b7896055`. Focused Flutter tests, formatting and analyzer validation are pending.

## 2026-11-29 — Fix llama.cpp install failure after completed download

- Accepted the native installer progress stages `extracting` and `publishing` in the durable runtime-operation manager. Previously, these stages were rejected as invalid progress events, causing llama.cpp installation to fail immediately after download completion.
- Added a regression test for extraction/publication progress and successful terminal operation state.
- Commits: `a772ba26`, `54ba7874`. Local validation and a fresh live install are pending.

## 2026-11-29 — llama.cpp release metadata size limit

- Increased the bounded GitHub release-list JSON ceiling to 16 MiB so the 30-release llama.cpp lookup can process releases with larger asset metadata. Streaming and a strict upper bound remain; archive download and extraction protections are unchanged.
- Added tests for a 3 MiB valid metadata response and rejection above 16 MiB. Local validation is pending.
- Commits: `fc504408`, `a9b07c48`.

## 2026-11-29 — llama.cpp upstream review diagnostics

- Removed the second generic error wrapper that hid the actual upstream release-review failure code.
- GitHub release lookup now reports safe categories for API rate limits, access denial, missing release endpoint, other HTTP responses, timeouts, network errors and invalid release payloads.
- Added provider and acquisition regression tests. Local validation is pending; no live review or installation success is claimed.
- Commits: `8a5e3de1`, `c82250f5`, `22c52a40`, `edfca7e5`, `e43c22b5`.

## 2026-11-29 — llama.cpp card review diagnostics

- The Runtime-scoped llama.cpp review now reports sanitized storage/host-target prerequisite codes instead of silently omitting the direct release candidate.
- The consent review API preserves those safe reason codes, and the standalone engine card no longer discards review errors when model focus is unset.
- Validation: the developer reported 57 focused backend tests passing before these diagnostic changes; post-fix local validation is pending. No live review/download/install success is claimed.

## 2026-11-29 — Fix standalone llama.cpp review result handling

- Removed the inappropriate model-handoff focus requirement from the standalone llama.cpp release-review callback. Direct card clicks now retain the candidate response or display the review error even when no model is focused.
- Source commit: `d3560e300f31caa486484ae03f129718c74a71a6`.
- Focused Flutter retest after this fix is pending.

## 2026-11-29 — Record focused llama.cpp install-flow validation

- Developer-reported backend consent/upstream suite: **90 passed, 5 subtests passed**, with one non-blocking AnyIO pytest deprecation warning.
- Developer-reported llama.cpp engine-card Flutter tests passed and targeted Flutter analysis reported **No issues found**.
- This validates the focused test suite and widget/analyzer checks only; it does not claim that live GitHub release review or actual installation has succeeded.

## 2026-11-29 — Isolate direct-upstream consent provider tests

- Updated provider tests to stub unrelated OpenVINO/MLX/llama.cpp direct-review resolvers where the test is asserting one specific source or fail-closed configuration behavior.
- Prevents developer-machine wheelhouses from changing test outcomes; no production resolver behavior or consent policy was relaxed.
- Local pytest rerun pending.

## 2026-11-29 — llama.cpp rolling release asset resolution

- Corrected direct-upstream discovery for the upstream release layout: the stable `/releases/latest` endpoint currently points to `v0.8.0`, which has no native macOS archive; macOS arm64 binaries are published in rolling `b*` prereleases.
- The acquirer now examines the newest 30 official releases and selects the newest non-draft release with exactly one matching macOS arm64 archive. It still rejects ambiguous assets and validates exact GitHub release URLs, asset size and publisher digest when supplied.
- Carries the prerelease bit into the review fingerprint and consent API; the llama.cpp engine card displays a **PRE-RELEASE** label before the user approves download.
- Added acquisition and card-widget regression coverage. Local pytest/Flutter/analyzer validation is pending; no installation smoke is claimed.

## 2026-11-29 — llama.cpp card direct-upstream install UX alignment

- Clarified that the engine card reviews the official `ggml-org/llama.cpp` GitHub Release rather than describing the direct-upstream candidate as a signed Manifest candidate.
- Documented the two-step safety flow: card Install discovers and displays the exact release candidate; **Install verified candidate** is the explicit one-time consent that starts the managed download and installation operation.
- The Backend re-resolves the release and installed baseline, verifies the downloaded archive, securely extracts it and publishes an inactive Runtime record. Activation/readiness/inference remain separate.
- Source commits: `a99c8842`, `aa2454ef`. Local Flutter test/analyzer validation for this wording/documentation batch is pending.

## 2026-11-29 — Focused Runtime Ruff cleanup

- Cleaned up reported Runtime import-order and formatting diagnostics, removed an unused test import, standardized UTC test fixtures, and simplified the manifest replay sequence condition.
- Preserved explicit UTC timestamp normalization pending semantic review because Ruff classifies its suggested replacement as unsafe. Local Ruff and regression retests are pending.
- Details: docs/history/VALIDATION_LOG.md.

## 2026-11-29 — llama.cpp Runtime regression suite validated

- Recorded developer-local validation of the focused Runtime regression suite: **192 passed, 25 subtests passed, 1 non-blocking AnyIO pytest deprecation warning**.
- Coverage includes archive extraction, upstream acquisition/candidate handling, Runtime Registry, consent workflow/provider/API and Manifest v2 installer/signature/trust/loaders. No test failures were reported.
- Evidence and validation scope: docs/history/VALIDATION_LOG.md. Ruff cleanup and operational install/activation/inference gates remain separate.

## Fixed
- Recorded the developer's passing local retest for llama.cpp archive extraction and the Manifest v2 installer: 34 passed, with one non-blocking AnyIO deprecation warning. See `docs/history/VALIDATION_LOG.md`.

## Fixed
- Aligned llama.cpp archive extraction tests with strict arm64 Mach-O validation, including the successful tar fixture and x86_64 rejection expectation. Retest pending.

## Fixed
- Corrected double-escaped Mach-O magic and arm64 fixture bytes used by llama.cpp archive validation and installer tests. Local retest is pending; see the validation log.

## 2026-11-29 — llama.cpp Direct Upstream native installation implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Focused post-fix verification: developer-reported run of the runtime manifest signature, trust, loader, and v2 loader tests completed with 40 passed, 9 subtests passed, and one non-failing AnyIO `CallSpec2` deprecation warning. Broader validation remains pending; see `docs/history/VALIDATION_LOG.md`.

- Fixed a UTC clock reference regression in `runtime_manifest_signatures.py`: use the already imported `datetime.UTC` for both the default verification clock and normalization of caller-supplied aware datetimes. Commit: `25f11657`.

- Added a dedicated `direct_upstream_release` consent identity for `llama.cpp-cli`, bound to the official `ggml-org/llama.cpp` repository, release tag, exact macOS arm64 asset URL/name/size and publisher digest when supplied.
- Added runtime-scoped review discovery, one-time approval, exact release/installed-baseline revalidation, bounded official GitHub download and dispatch to a native archive installer.
- Added TAR.GZ/ZIP extraction with traversal, duplicate path, link/special-file and resource-limit rejection; exactly one executable `llama-cli` is required.
- Added inactive Runtime Registry provenance for release/asset/local digest/publisher digest. No synthetic Manifest v2 identity is created. Desktop review copy now describes the upstream-release trust boundary.
- Core commits: `df0d8550`, `27b1602d`, `f3deb3a1`, `ab0d14f2`, `824fe5d2`. Follow-up API/UI/tests and strictness commits: `0f5dfd3c`, `1f42067a`, `3a3795c7`, `df979862`, `59d40564`, `3cb53afa`, `b0dc049a`, `291c3848`, `1aec15fe`, `03a8b9f9`, `c64c4a37`.
- Added archive, Registry, consent, provider and installer regression tests. Local pytest, Ruff, compileall and root diff-check have not yet been run; this entry does not claim validation PASS. Activation, readiness and inference remain out of scope.
- The standalone Desktop llama.cpp review now prefers the direct official GitHub Release candidate (falling back to the existing signed candidate), applies the one-time direct-release consent path, and shows the release trust boundary. Added a Runtime-card widget test for the direct-release Install action. Desktop commits: `892e935f20aa2249b4f7997180bb91acb5fa9013`, `c7550b0cca957f45d8cc2b322afeb1585d109553`.
- Hardened native archive validation to require an arm64 Mach-O `llama-cli` and reject any non-arm64 Mach-O payload. The Registry now persists the exact upstream asset URL and byte size in addition to release tag and digest provenance; the API verifies those fields after publication. Added wrong-architecture and exact-provenance regression cases. Refinement commits include `41ae4ce3ce6b44b3f95afee99bde40e802db90c0`, `5b832619255c24f11d5552d34aae9f7ecbc8b6c4`, `5b8eba97d40bc548f822e14229f510d4d3358cb7`, `a35870d5297f9163dd6c9c41bebe453c682c21b8`, `b0c24ae1ce3307278fdb3b7c9825039fa165dd6d`, `ef5f51f980497858203643662e65e5992a6de1d4`, `782fd7d58240553b4355450f861d26661c644f73`, `b93207177315a960fc17024ddff912401a19789e`, `f6d0a03e23eea1ed7c5980c7ab99959a1e764566`, `57e40798d4db799e85594a99db1b0a7baf0bccf7`.

---

## 2026-11-29 — Validation: compileall and diff-check passed

- Confirmed `backend/scripts` and `backend/tests` exist from repository root.
- `python -m compileall -q backend/scripts backend/tests` completed without errors.
- `git diff --check` completed without diagnostics.
- The chained command reached `VALIDATION_OK`; both checks are PASS.

---

## 2026-11-29 — compileall/diff-check working-directory correction

- Latest attempt ran from repository root with backend-relative paths omitted, so compileall could not find `scripts` or `tests`.
- `git -C .. diff --check` ran outside the repository and failed. Neither check is validated.
- Correct root-level command includes `test -d backend/scripts && test -d backend/tests`, then `python -m compileall -q backend/scripts backend/tests && git diff --check`.

---

## 2026-11-29 — compileall command path follow-up

- A second compileall attempt was run from `backend/` while still passing `backend/scripts` and `backend/tests`; both paths were consequently not found.
- The printed `VALIDATION_OK` is not accepted as compileall evidence. Compileall remains pending.
- Correct command from the current `backend/` directory: `python -m compileall -q scripts tests && git -C .. diff --check && echo "VALIDATION_OK"`.

---

## 2026-11-29 — llama.cpp audit test lint correction locally validated

- Developer-local focused pytest suite passed: **21/21 tests** across the Builder, archive audit and runtime artifact inspection modules.
- Targeted Ruff checks passed for all three test modules.
- The compileall invocation from repository root used the nonexistent root-level `scripts` path and reported `Can't list 'scripts'`; rerun with `backend/scripts` and `backend/tests` is pending.
- `git diff --check` emitted no diagnostics; a standalone exit status was not captured.
- The pytest run emitted one third-party AnyIO deprecation warning; no test failed.

---

## 2026-11-29 — llama.cpp audit test Ruff correction

- Consolidated the nested patch/assertRaises context managers in the recursive-submodule rejection test to resolve Ruff SIM117.
- Implementation commit: `dc4c5e7591b4b24ac4e6bc305a7e12a52b8a3040`.
- Developer-local post-fix validation is pending; the previously reported 21 passing tests predate this correction.

## 2026-11-29 — llama.cpp independent audit evidence and runbook correction

- Independent archive audit report schema v2 now records the exact recursive Git submodule status alongside the pinned clean source revision.
- Added regression coverage for verbatim submodule evidence and rejection of an uninitialized recursive submodule.
- Repaired escaped Markdown code fences and shell continuations in the native macOS runbook; consolidated the macOS target section and removed the duplicate section numbering.
- Local validation is pending. No native artifact, signed release trust or in-app llama.cpp installation is claimed.

## 2026-11-29 — llama.cpp builder validation

- Developer-local focused Backend suite passed: 19/19 tests.
- Ruff passed for the builder, portability audit and both corresponding test modules.
- compileall and root `git diff --check` completed without diagnostics.
- Native macOS artifact validation, signed release trust and in-app llama.cpp installation remain separate, unverified gates.

## 2026-11-29 — llama.cpp builder lint corrections

- Corrected the builder's shebang/import formatting and consolidated nested archive-writing context managers.
- Corrected the build test fixtures and consolidated nested test context managers; removed a redundant return and unused unpacked variable.
- The developer's pre-fix focused unit suite passed 19 tests. The reported 9 Ruff diagnostics have been addressed in source commits `d6677b58`, `03abcd43` and `c9d0d75c`; post-fix local revalidation remains pending.
- No native macOS artifact, signed release trust or in-app llama.cpp installation is claimed.

## 2026-11-29 — llama.cpp build evidence report (LOCAL VALIDATION PENDING)

- Builder validates the effective CMakeCache against the requested Release/Ninja/backend and feature flags before proceeding.
- Build output now includes the SHA-256 of the complete CMakeCache and selected compiler/generator/configuration values.
- Added optional `--report-output` for a separate, private-mode JSON report that refuses to overwrite an existing file.
- Added regression tests for cache configuration mismatch and safe report creation.
- Updated the macOS release runbook to save the JSON report and run the Mach-O portability audit.

The report is unsigned local build evidence; no source/binary linkage, provenance, runtime trust or reproducible-binary claim is made. Local validation is pending.
 
---
## 2026-11-29 — llama.cpp audit validation follow-up

Developer-local unittest reported 17/17 passing. Ruff identified three source hygiene diagnostics; the follow-up commit `141f2cb8` removed the non-executable shebang and corrected import ordering/Sequence import. Ruff rerun is pending. The historical project context document was restored in full after an accidental truncation in the preceding docs-only update.

## 2026-11-29 — llama.cpp macOS package portability audit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added an opt-in native macOS audit that inspects every packaged Mach-O executable and dylib with `otool -L` and `otool -l`.
- The audit rejects absolute Homebrew dependency and RPATH references under `/opt/homebrew` and `/usr/local`, including binaries beyond the primary `llama-cli` entrypoint.
- The archive is inspected through bounded temporary files; archive paths are not extracted using archive-controlled extraction APIs.
- Added regression coverage for relocatable RPATHs, Homebrew OpenSSL dependencies and machine-local RPATHs.
- This is a package-portability check only. It does not create a signed candidate or provision release trust/replay inputs. Local validation is pending.

## 2026-11-29 — Downloaded Models engine handoff

- Recorded developer-local macOS validation for exact model-format engine resolution, installed-engine identity, focused navigation/highlight, and the llama.cpp signed-candidate review entry point: 17 focused Flutter tests passed and targeted analyzer reported no issues.
- The async focused-card scroll now checks `BuildContext.mounted` before using the context after the frame boundary.
- This is a focused UI/source validation result only; it does not claim that a signed llama.cpp release is available or that installation, activation, readiness, or inference has succeeded.

## 2026-11-29 — Downloaded Models handoff merged and async context guard fixed

- PR #348 was merged into `main` at `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`; engine routing, installed-engine badge, exact card focus/scroll and the llama.cpp signed-review entry are now on `main`.
- Developer-reported focused Flutter tests passed: 17 tests across the Bundled inference engine widget and Runtime engine catalog suites.
- The reported analyzer info diagnostic at the post-frame `BuildContext` use was corrected by checking `targetContext.mounted` before `Scrollable.ensureVisible`.
- Follow-up source commit: `848fd006e7ec349592b6bc47660fe46b4d73734e`. Analyzer/format/diff-check rerun remains pending; see `VALIDATION_LOG.md`.
- llama.cpp managed installation is not claimed: release-owned signed artifact, trust roots and replay checkpoint are still not provisioned.

---



## 2026-11-29 — Downloaded Models engine routing and llama.cpp review entry

- Downloaded model cards now resolve an engine from the exact declared Runtime ID or a unique exact model-format mapping in the app-owned catalog; GGUF maps to `llama.cpp-cli`, while ambiguous formats remain unresolved.
- Installed engines are shown by name on the model card. **Install engine** navigates to System & Inference Engines, scrolls to the exact Bundled inference engine card and highlights it with an orange border/glow; the incomplete model-compatibility panel is not shown for this navigation.
- The llama.cpp card now exposes the existing runtime-ID-scoped signed Manifest v2 candidate-review path without requiring model task metadata. Install remains fail-closed unless a single trusted, installable macOS arm64/Metal candidate is available and approved.
- The source does not provision signing keys, trust roots, replay checkpoints or a signed release artifact. Native llama.cpp build audit/release and real managed installation remain pending.
- Local Flutter validation is pending; this entry records source changes only.

## 2026-11-29 — Fix bounded engine-card candidate action overflow (LOCAL RERUN PENDING)

- Developer-reported widget validation found a 4 px vertical RenderFlex overflow in the OpenVINO candidate decision area; the focused suite reached 137 passing tests and 1 failing test.
- Reduced the minimum height, padding and text size of the existing Decline, Defer and Install verified candidate controls and enabled shrink-wrapped tap targets. Their actions/callbacks remain unchanged; MLX-LM continues to omit the second approval control.
- Source commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`.
- Targeted analyzer reported 86 info-level diagnostics and no warning/error diagnostics shown. Focused test rerun, formatting and diff-check remain pending; see VALIDATION_LOG.md.

---

## 2026-11-29 — Fix MLX-LM engine-card widget-test fixture compilation

- Removed the const modifier from the MLX-LM candidate fixture list because its SHA-256 placeholder uses runtime string multiplication ('a' * 64).
- Test-only correction; no production installation, consent, validation or UI behavior changed.
- Commit: 577ad75abe5231d44f758a78a515dc4fd216687d.
- The developer's previous focused Flutter test/analyzer run failed at compile time. Rerun is pending; see VALIDATION_LOG.md.

---

## 2026-11-28 — MLX-LM wheelhouse timeout diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE ACQUISITION PENDING)

- Removed the duplicate timeout/staging-cleanup regression test definition in commit `cbc2531ee37916365cf983016e19071da5b27f83`.
- Developer-reported local macOS validation on source HEAD `de73d91c16e9bac45cd28e89d82eb7c0b79a591b5` passed: **10/10** acquisition/API tests (including both timeout-diagnostics regressions), targeted Ruff (`All checks passed!`), targeted compileall and repository-root `git diff --check`.
- This closes focused source/test validation for the bounded timeout diagnostics. The 300-second global acquisition deadline and existing download/resource/integrity safeguards remain unchanged.
- Live PyPI wheelhouse acquisition, managed installation, Registry publication, Runtime activation/readiness and model-backed inference remain unverified. See `VALIDATION_LOG.md`.

---
## 2026-11-28 — MLX-LM PEP 691 Simple Index response bound correction (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

- Added a dedicated 16 MiB response ceiling for dependency PEP 691 Simple Index metadata after the reported `pydantic-core` response measured 8,447,184 bytes and exceeded the former shared 8 MiB ceiling by 58,576 bytes.
- Pinned root-release and dependency version-release metadata remain capped at 8 MiB; existing file, version, candidate, request, package, wheel and resolution-deadline bounds remain in force.
- Added regression coverage for accepting a valid Simple Index response above 8 MiB and rejecting a response above 16 MiB.
- Developer-reported local macOS validation on synchronized `main` at `064bad418`: **30/30** focused resolver/API tests passed; targeted Ruff passed; targeted compileall completed without diagnostics; root `git diff --check` and `git show --check --oneline HEAD` completed without diagnostics.
- This closes focused source validation only. A live PyPI review, wheelhouse acquisition, managed installation, Runtime activation/readiness and model-backed inference remain unverified. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM Simple Index diagnostic context (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

- Preserved the 8 MiB metadata ceiling and all existing resource bounds.
- Simple Index size failures include the canonical dependency project, observed/declared byte count and configured limit in API detail; Desktop surfaces these fields without exposing URLs or response contents.
- Developer-reported macOS validation at `1423e12d0cf236f78ac31a663be6c7075737439c`: 28 Backend resolver/API tests passed; targeted Ruff and compileall passed; 124 focused Flutter service tests passed; root `git diff --check` completed without diagnostics.
- Exact oversized dependency and response size are still unknown until another live PyPI review. Successful acquisition, installation, Runtime activation/readiness and inference are not claimed. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI metadata size failure-stage diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE REVIEW PENDING)

- Developer-reported macOS validation at source HEAD `650d9b973fe1aefe0b3e122eceb08cb078c66ea`: all 8 focused wheelhouse contract tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` (from `backend/`) completed without diagnostics.
- This closes the focused local source-validation gate only. A fresh live PyPI review is still required to identify the oversized metadata response stage; successful acquisition, installation, Runtime activation/readiness and inference are not claimed.
- The 8 MiB metadata cap and existing resource bounds remain unchanged. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM dependency discovery switched to bounded PyPI Simple API

- Replaced dependency candidate enumeration through the unbounded project-level PyPI JSON release mapping with the PEP 691 JSON Simple API.
- Candidate versions are derived from valid, non-yanked wheel filenames, filtered by the existing PEP 440 constraints, and then checked through version-specific PyPI JSON metadata.
- Retained the 8 MiB metadata cap and added a 16,384-file bound; existing version, candidate, request, deadline, wheel-tag, digest-metadata and wheelhouse-contract checks remain fail-closed.
- Added a regression fixture with a malformed wheel filename and a valid compatible CPython 3.14 MLX wheel.
- Fix commits: `0fbf638cf81a1ac29444199b8bdbc24091a402a6`; test: `0d07c04ff276e69e4b14e4f728a5024a35b5de06`.
- Focused local validation and a fresh live PyPI review are pending. This change does not establish wheelhouse acquisition, managed installation, Runtime activation/readiness or inference. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI resolver malformed release-key handling

- Separated dependency-specifier parsing from candidate-version parsing in the recursive PyPI resolver.
- Skip individual PyPI release keys that are not valid PEP 440 versions instead of misreporting them as invalid dependency constraints.
- Preserve fail-closed handling for malformed constraints and existing stable-release, compatibility, candidate-count and metadata bounds.
- Added a regression fixture containing an invalid legacy release key plus a valid compatible release.
- Implementation: `bcfc0189e83990677452e11585c483e5b3ab7a54`; regression fixture: `b379884dcf67787bdfb12d4ecfc7019b4b3d6f4e`.
- Developer-reported macOS focused validation: 5/5 wheelhouse contract tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` from `backend/` completed without diagnostics (Backend subtree only; a repository-root-wide check was not reported). This closes the focused source-validation gate only; live PyPI acquisition, managed installation, Runtime activation/readiness and model-backed inference remain unverified. Evidence: `VALIDATION_LOG.md`.

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow (Batch UI-1)

- Removed the standalone `Review OpenVINO CPU installation` action from the Native Inference screen; OpenVINO review/install is initiated from the OpenVINO engine card.
- Moved Candidate review details and the existing consent actions into the relevant engine card.
- Associated durable install-operation stage/progress, package progress, errors and cancellation with the matching Runtime card.
- Preserved the existing Backend operation lifecycle and single-active-install constraint; no parallel installer or activation path was added.
- Developer-reported macOS validation on `a724d3ed4282d63d0491c01903262b7197c91631`: 9 focused Flutter tests passed, targeted `flutter analyze` reported no issues, and root `git diff --check` completed without diagnostics.
- Unrelated local `backend/data` changes were not included. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline extended and focused validation passed

- Increased the complete OpenVINO wheelhouse acquisition deadline from 120 to 300 seconds to accommodate the observed slow but progressing download of the largest wheel.
- Kept the per-request HTTP timeout at its existing 30-second default/bound. Direct HTTPS origin restrictions, redirect/proxy rejection, exact byte-size and SHA-256 checks, wheel/aggregate limits, private staging and atomic publication are unchanged.
- Added regression coverage for the five-minute global bound and fail-closed timeout cleanup.
- Developer-reported local validation on `ff448e17208141fd7f15047cc68163dd5295c746`: 36 focused tests passed; targeted Ruff, compileall and `git diff --check` passed.
- The previous live PyPI attempt had timed out under the former 120-second limit. The real acquisition retry with the new deadline remains pending; no installation, Registry publication, activation, readiness or inference is claimed. Batch 4B remains open.
- Generated/pre-existing `backend/data` changes shown by local `git status` were not committed. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — OpenVINO recursive PyPI metadata bound focused validation PASS

Developer-reported macOS validation after fast-forward pull to `849947e58d6bb4f54eae0f1e32237f074be88209`:

- `python -m unittest tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS: 42 tests, 0 failures, 0 errors**.
- Targeted Ruff over `agent/inference/openvino_pypi_acquisition.py` and `tests/test_openvino_pypi_acquisition.py` — **PASS: All checks passed!**.
- Targeted `python -m compileall -q agent/inference/openvino_pypi_acquisition.py tests/test_openvino_pypi_acquisition.py` — **PASS: completed without diagnostics**.
- `git diff --check` — **PASS: completed without diagnostics**.

The regression suite confirms that the recursive OpenVINO resolver accepts a dependency metadata response above the former 2 MiB limit and rejects a response above the new 8 MiB limit. The bounded response streaming checks remain in force. The user supplied the command output; validation was not executed by the assistant.

This closes the focused source-level test/lint/syntax/whitespace gate for the OpenVINO PyPI metadata response-bound adjustment. It does not yet establish a successful live PyPI review, wheelhouse acquisition, package installation, Runtime registration, activation, Adapter readiness or model-backed inference. Batch 4B remains OPEN and its operational acceptance gates are unchanged.

## 2026-11-28 — ADR-123 Phase II Batch 4B5: OpenVINO Direct Upstream installation source integration

- Extended the existing `RuntimeManifestV2Installer` with an OpenVINO-specific offline wheelhouse installation strategy.
- Added fresh candidate/wheelhouse revalidation, managed CPython venv creation, exact offline wheel installation, dependency/version probes, bounded subprocess cancellation and atomic inactive Registry publication.
- Routed Direct Upstream one-time consent through the existing durable install operation and Desktop progress/cancellation/inventory refresh workflow.
- Preserved the Direct Upstream provenance model: no fabricated Manifest v2 sequence/digest or archive digest; publisher identity and signed-candidate binding remain false.
- No Runtime activation, Adapter health/readiness or model inference is claimed.

Focused local validation passed: 153 Backend tests, focused Ruff, compileall and root diff/show checks; 121 focused Flutter tests; targeted Flutter analyze with 86 info-only diagnostics and no warning/error diagnostics. Dart formatting was waived. Real package installation smoke and activation/inference validation remain pending. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B4: Direct Upstream consent and review integration

- Added a typed Direct Upstream PyPI consent identity alongside the legacy signed-manifest identity; the new identity binds source kind, official upstream, wheelhouse fingerprint and Python version without inventing a signed manifest sequence or digest.
- Integrated fresh Direct Upstream candidate resolution and wheelhouse revalidation into the existing consent review provider/API. Review data exposes exact per-wheel project/version/URL/size/SHA-256 and the wheelhouse fingerprint.
- Kept the manifest-only installer boundary intact: Direct Upstream is rejected by that installer, approval remains fail-closed, and `installable=false`.
- Updated the Desktop service parser and regression coverage for multi-wheel Direct Upstream review data.
- Developer-reported validation on source HEAD `a0e4c25a8aca10903887d8b813e62626049d8bd2`: 108 Backend tests and 121 focused Flutter tests passed; targeted Ruff and compileall passed. Targeted Flutter analyze reported 85 info-level lint diagnostics and no warning/error diagnostics. Root diff/show checks completed without diagnostics. Dart formatting was waived by the developer.
- Local test-generated request-state files and computer-use evidence/session directories are not source changes and must not be committed.
- Batch 4B4 focused source validation is closed. Batch 4B overall remains open; no managed venv, wheel installation, Runtime registration/activation or inference is claimed.

## 2026-11-27 — OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS; BATCH 4B2 CLOSED)

- Added authenticated read-only `GET /api/v1/native-inference/runtime-discovery/openvino/pypi/updates` for macOS arm64 CPU.
- Checks stable PyPI versions and release upload dates for `openvino`, `openvino-genai` and `openvino-tokenizers`; installed versions come only from managed Runtime Registry records.
- Uses PEP 440 ordering; release dates are informational; absent/ambiguous installed records remain unknown.
- No download, installation, activation, Runtime mutation, signing, manifest or replay mechanism is added.
- Developer-reported local validation on `main` at `bac33b13676172af68aaea579adefa2e1b821f46`: 42/42 focused tests, targeted Ruff, compileall, root `git diff --check` and `git show --check` passed.
- Batch 4B2 focused source validation is closed. Batch 4B overall remains open; signed-candidate/trust binding and managed installation are not implemented.

---
## 2026-11-27 — ADR-123 Phase II Batch 4B1 OpenVINO wheelhouse acquisition validation complete

- Developer-reported local macOS validation passed: **46/46** focused acquisition, API, recursive resolver, wheelhouse contract and Runtime Discovery API tests; targeted Ruff; targeted compileall; root `git diff --check`; and `git show --check` on `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`.
- The initial Mock streaming failures and positional API assertion were fixed; the asynchronous mock stream now exercises the same raw-byte streaming interface as the downloader. Ruff `SIM117` findings were also fixed.
- **Batch 4B1 is CLOSED — focused local source validation PASS.** This does not authenticate the publisher or authorize installation. PyPI-metadata-only trust, `installable=false` and `not_installed` remain explicit.
- **Batch 4B remains OPEN.** Signed-candidate binding, release-owned trust/replay inputs, managed virtual environment and authorized offline installation remain unimplemented. No Runtime activation or inference is claimed.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B1: OpenVINO wheelhouse byte acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added `OpenVinoWheelhouseAcquirer` to download the exact recursively resolved OpenVINO wheel set after explicit consent and fresh wheelhouse-fingerprint comparison.
- Restricted downloads to direct HTTPS `files.pythonhosted.org` responses; redirects and non-identity content encoding are rejected. Exact size and streamed SHA-256 of actual bytes are checked against PyPI release metadata.
- Added private staging, all-or-nothing directory publication, failure cleanup, per-wheel/aggregate/time bounds and an authenticated acquisition API.
- Added focused acquisition and API regression tests for success, digest mismatch, truncated bytes, redirects, consent and stale review fingerprints.
- This is byte-integrity verification against PyPI metadata only—not publisher authentication or a MYAGENT signed candidate. The persisted record and API retain `installable=false` and `not_installed`. No virtual environment, pip install, Runtime registration or activation is performed.
- Source commits: `bf064c9ac6b5313d437ac27f3c7a05b0a495a9da`, `47da5dea74145d46cd7c1114c29be5d8c8a5e2ed`, `58d3eea39594e006d7a2e90dec0a80ac9c944852`, `129166320072c3be69612c83d663eb97bd4229bf`, `b6b39089f0c62517ba508e324055a6e93732dccc`, `4d801e5a18ac2da43adc23bf73c7e88147f195bd`, `d19fde69b7ef71f6e00a62a6513f0dbe63575c66` and `e73c87bf540dd5479fb9acd71488346e4b357a52`, `940dde1a9666136c34a30520d04b06013d827674`, `a073d236f26d3710cd54d1e7ef60827cf394e2fa`, `e6666b1191c57db1f6c1adebcbd1d8d672911597` and `a3f688cc9077303f9420ab67d00111eec4a28c5a`. Local validation is pending; no Validation Log PASS is recorded. Batch 4B remains open pending trust/candidate binding, managed venv and offline installation.

---

## 2026-11-27 — ADR-123 Phase II Batch 4A: bounded recursive OpenVINO dependency resolver (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

- Extended the pinned PyPI resolver from three root-wheel metadata records to the active transitive PEP 508 dependency closure for CPython 3.11–3.14 on macOS arm64.
- Added bounded release enumeration, stable-version constraint filtering, compatible binary-wheel selection, measured CPython implementation and per-wheel `Requires-Python` validation, target marker evaluation, metadata/candidate/package/byte limits and a 120-second dependency-resolution deadline. Direct references, extras, yanked/missing/ambiguous wheels, malformed metadata and constraint conflicts fail closed. No backtracking is attempted.
- The resolver validates the completed graph through the immutable wheelhouse contract before setting `dependency_closure_complete=true`.
- Developer-reported macOS local validation on `f3a0e5d068024cc0eafaa140d6b05024382ed847`: 38/38 focused Backend tests passed; targeted Ruff reported `All checks passed!`; targeted compileall, `git diff --check` and `git show --check` completed cleanly. The initial `I001` finding was corrected before this successful rerun.
- Batch 4A source validation is closed. This is still metadata-only: no wheel bytes are downloaded or verified, no publisher trust or signed-candidate binding is established, and no managed Python environment or installation is provisioned. Batch 4B remains separate.

---

## 2026-11-27 — ADR-123 Phase II Batch 4A: initial OpenVINO wheelhouse contract (HISTORICAL FOUNDATION; SUPERSEDED BY RECURSIVE RESOLVER)

- Added a pure immutable wheelhouse contract validator for the OpenVINO 2026.4.1 / GenAI 2026.4.1.0 / Tokenizers 2026.4.1.0 root set.
- Validates CPython 3.11–3.14 macOS arm64 wheel compatibility, Python requirements, active PEP 508 dependency graph completeness, exact dependency versions, wheel URL/filename identity, metadata digest shape, bounded package count/aggregate bytes and deterministic fingerprint.
- Added focused regression tests for missing/mismatched dependencies, unreferenced packages, wrong Python ABI, untrusted artifact origins and fingerprint stability.
- Added a pinned `packaging` dependency for standards-based requirement, version and wheel-tag parsing.
- Developer-reported local validation passed: 14 focused unittest cases, targeted Ruff (`All checks passed!`) and targeted compileall completed without diagnostics on source HEAD `6ba3bc4f7d40ef2c907aafe927fb5b39202d849f`. This is focused source validation only. The resolver is still root-only; recursive dependency resolution, wheel download/byte verification, signed trust binding, managed Python provisioning and installation are not implemented. Output remains non-installable and Batch 4A remains OPEN.

---
## 2026-11-27 — ADR-123 Phase II Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

- Connected each Bundled inference engine card to the existing model-scoped compatibility and signed-candidate review flow.
- Enabled Install only for the exact mapped Runtime ID when the current compatibility response reports both installability and a registered inference adapter; the 30-entry discovery catalog remains non-authoritative and unchanged.
- Bound card-triggered review and displayed consent to the selected model/source/revision/artifact/task and exact Runtime ID. Existing one-time consent, update confirmation and fresh Backend revalidation remain authoritative.
- Reused the existing durable install operation, progress polling, cancellation, latest-operation recovery and inactive Registry publication. No parallel installer or trust bypass was introduced.
- Added widget regressions for exact Runtime ID callback routing and disabled states.
- Developer-reported macOS validation: 126 focused Flutter tests passed; targeted Flutter analyze reported no issues. The focused Backend consent/operation suites previously passed 33 tests (22 consent API + 11 operation manager). The stale legacy test without the required review fingerprint was removed and the redundant non-null assertion corrected before the successful Flutter rerun. Focused source validation is PASS; real signed production candidate, package installation, activation, health and model-backed inference are not validated.
- Production acquisition remains fail-closed because release-owned trust/replay inputs, approved signed artifacts and the production endpoint are not provisioned.

---

## 2026-11-27 — ADR-123 Phase II Batch 2: Signed Catalog & Manifest

- Reused Runtime Manifest v2 as the canonical multi-package signed install catalog; unsigned discovery catalogs remain non-authoritative.
- Expanded the signed manifest target schema to Linux and Linux CUDA while preserving Darwin-only Metal and rejecting CUDA on Darwin.
- Added regression coverage for Linux CPU/CUDA targets and invalid OS/backend combinations.
- Documented artifact admission, signed probe/model compatibility requirements, and production release blockers. No production key, signed release payload, artifact publication, or acquisition enablement was introduced.
- Local validation is pending; production signing remains blocked pending release-owned inputs.

---
## 2026-11-27 — ADR-123 Phase II Runtime Installability Audit

- Added `docs/roadmap/RUNTIME_INSTALLABILITY_AUDIT.md` as the canonical Batch 1 output for all 30 Runtime catalog identities.
- Recorded official upstream repository, current Adapter host tuple, distribution family, known execution dependencies and unresolved installability evidence per Runtime.
- Explicitly separated Adapter target from verified install target; the audit does not authorize acquisition, installation, activation or model execution.
- Updated ADR-123 and the Runtime roadmap to activate Phase II at Batch 1. Existing Signed Manifest v2, consent, installer and activation boundaries remain canonical; no parallel installer was introduced.
- Local validation, official release-by-release package verification and real installation smoke remain pending.

---

## 2026-11-27 — Fixed BentoML and Ray local embeddings drivers (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Added and registered BentoML and Ray adapters for the narrow `pytorch` + `embeddings` contract on Linux x86_64 CPU.
- BentoML executes a fixed MYAGENT-owned Service module from a private temporary directory and binds its HTTP service to loopback. No user Service imports or remote model references are admitted.
- Ray starts a fresh loopback-only local cluster with one CPU and a 100 MiB object store, then runs only the app-owned Actor with retries/restarts disabled. No remote cluster or user Actor/Worker code is accepted.
- Both use an already-approved local TorchScript encoder (`model.pt`, `config.json`, `tokenizer.json`), existing app-managed Python dependencies, bounded serialized execution and process cleanup. They expose `embed_text()`; generic `generate()` remains unsupported. No package/model acquisition or provisioning is performed.
- Registry inventory: 28 implemented drivers and two deferred declarations across 30 identities. SpeechBrain and ESPnet remain deferred due to dynamic configuration/model-class loading paths.
- Added focused adapter tests and registry/host-gating regressions. Initial developer-local validation ran 54 tests (52 passed, two errors), Ruff reported two `TRY004` and one `I001`, while compileall and root diff-check completed without diagnostics. The errors were caused by rejecting macOS's canonical `/var` → `/private/var` alias. Both adapters now allow only that exact alias, preserve rejection of arbitrary symlinked parents, raise `TypeError` for non-object JSON, and include symlink-parent regression tests; the registry import is normalized. Post-fix local rerun remains pending. Remediation commits: BentoML adapter `9d3702a361ebfefa35860f9b5f22437b156dba59` / `d96f79b6a9ee84cd0078dfbc7d5abb19911f2325`, Ray adapter `779e13294f1662a493fc62f145ca3e995bb645ff` / `47da2ef61482320b3d4797141e5af3566dd87c69`, BentoML tests `10123aad1c4a813d8a2825719142e4569a6587f0` / `44d29acd415bcc27f7b9fa9cef58f3c3c96937d7`, Ray tests `ae3573e85aaed9489ac9c320ab1c22d4741b3296` / `14763b47579f36d419d420081b38373381357a52`, and registry import `3b385bb9218b8b36cf709b125fd252a2ef0460ec`. Real Linux model-backed smoke and API/Desktop dispatch remain pending.
- Source commits: Ray `b8f9ab6aae86d29b0bef108c03c19df046f2ea92`, tests `e9ac342cd4fee3d3e97c4b492a1a082709d2e2e5`, registry `bd5bd3ab664fd180ea34a18f851c90516a75983b`, registry tests `20c1044c1bb479692517f8945da66f9541ccd9e5`; BentoML `c761b9c18d4a4d3da8852c89ab2aa13747789a9f`, tests `d7e1d71c969e9da1062333f1cb2478e4a6d132bf`, registry `6029282761ca8db1ee8b95efb4a751b0412cc9d5`, registry tests `4ee00192deabe9a6af3f3885e4d2dc0232231d87`; hardening `f1ef9faa610affff405743fd3ab06170d7720f26`, `5eeb246b45fd6dca009e017fc7092af4262c8d05`, `5cf0197719dfa3083b3069893890c53c0dc856e0`, `4df5e38a9097674700f837426743e2f9c0644d36`, `7698786ff4d81a9e6505ef4d80a378bf6aee5015`, `38f7c78b4148d11da51f823dd2ea731732e28961`, `5dc2afcfee0cd31c7faea5700f8a95f3e64116aa`, `77f172679ec6a93f54fb3116422b5f18491d348f`, `27be3c8bd762294bdbd6f5cdd339466acd8b54d9` and cancellation-safe BentoML health-probe cleanup `09d497e47d4eb1fe907527fd5675fa965cc67aed`, module-scope import cleanup `ef0b5e14afa1854cfa7fa1256c65f2407665f539`, and deadline-aware BentoML API request timeout `5ac7e612fb59bdc83b7cb3677e3affdfef457b02` and `bfe23a73ef45d396c8631a58a5786b6570ebc7d2`.

## 2026-11-27 — Restricted Triton ONNX embeddings adapter

- Added and registered a source-specific Triton driver for a local ONNX BERT-style embeddings model on Linux x86_64 CPU.
- The adapter creates a single-model temporary repository, disables dynamic model control with `--model-control-mode=none`, uses the built-in ONNX Runtime backend only, binds HTTP to `127.0.0.1`, validates the tensor contract and performs masked mean pooling.
- User model repositories/configurations, Python/custom backends, remote endpoints, GPU and generic text generation remain unsupported; generic `generate()` fails closed.
- Registry inventory: 26 implemented drivers and 4 fail-closed declarations across 30 catalog identities.
- Added focused adapter and registry regression tests. Initial developer run: 49 tests with 47 passing, one failure and one error; targeted Ruff found `I001` and `TRY004`. The macOS `/var` canonical-alias path handling and lint findings were fixed in `a47a9cb94faf2671a977d3d5730a557a0094b151`, `0730485efd4c1fe20e55bf2b72631b8acb3da2ad` and `b21b8dfc54b69786fa2d10a011bea67c909929a9`. Post-fix developer rerun on pulled revision `616b790c6`: **49/49 tests PASS**, targeted Ruff **PASS** (`All checks passed!`), targeted compileall and root `git diff --check` completed without diagnostics. This closes focused source-level validation only. Real Linux model-backed smoke and API/Desktop dispatch remain unverified.
- Source: `1cb103acce3775e67bbb3f45fd3d1c53c8bbc101`; registry: `1c8f8e70f43a79dd7b371a307b89b706b1eecf16`; tests: `097174bd4d492b2dc76dfab846e0245f43e354c1`; registry tests: `79667c98dbecdb13663c82037e838a8cf428252f`.

## 2026-11-27 — TensorRT static-engine image-classification adapter

Added a narrow TensorRT CUDA image-classification adapter for prebuilt local engine plans on Linux x86_64. It uses static named tensor I/O, explicit preprocessing metadata and bounded child-process execution. Unsupported tasks, dynamic/multi-I/O engine contracts and generic generation fail closed. TensorRT engine plans are executable artifacts and must be admitted by the app's trusted model-artifact approval path before use. Registry inventory: 24 implemented drivers, 6 deferred declarations. Local validation and real model-backed CUDA smoke remain pending.

## 2026-11-27 — NeMo Speech local CPU ASR adapter (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Added and registered a source-specific NeMo Speech ASR adapter for local `.nemo` checkpoints on Linux x86_64 CPU.
- Added bounded archive and 16 kHz mono PCM WAV preflight, offline CPU-only subprocess inference, cancellation/deadline handling and fail-closed generic generation.
- Added registry, host-resolution, archive-safety, WAV-contract and generic-dispatch regression tests.
- Registry inventory: 23 implemented drivers / 7 deferred declarations across 30 catalog identities.
- Catalog format metadata now identifies the local `.nemo` checkpoint format explicitly; follow-up source/test hardening commits are recorded in the root context and validation log.
- Local unittest, Ruff, compileall and diff-check have not yet been reported. Real model-backed ASR and operational acceptance remain unverified.

## 2026-11-27 — PaddlePaddle adapter focused validation complete

- Developer-reported macOS validation: targeted Ruff `All checks passed!`; focused registry suite 34/34 passed; targeted compileall completed without diagnostics. Earlier `git diff --check` also passed.
- The initial `SIM113` Ruff finding was fixed with `enumerate(..., start=1)` in commit `5a158a6ff11792b555ad49f213167fdacbe23057`; all checks were rerun successfully after the fix.
- Focused source/registry validation is closed. Real Linux x86_64 CPU model-backed classification, runtime/dependency availability, model/preprocessing compatibility, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — PaddlePaddle adapter validation follow-up

- Developer-reported macOS focused registry suite passed: 34/34 tests; targeted compileall and `git diff --check` also completed without diagnostics.
- Initial targeted Ruff reported `SIM113` in the model-directory traversal counter. Replaced the manual counter with `enumerate(..., start=1)`; fix commit: `5a158a6ff11792b555ad49f213167fdacbe23057`.
- Ruff rerun against the fix is pending. Do not mark the full source-validation gate PASS until the developer reports a clean rerun.
- Real Linux CPU model-backed classification, dependency availability, model/preprocessing compatibility, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — PaddleNLP local embeddings adapter

- Added and registered a source-specific PaddleNLP driver for local `paddle` model artifacts and the `embeddings` task on Linux x86_64 CPU.
- Uses the upstream local-directory AutoModel/AutoTokenizer APIs, CPU-only execution and attention-mask mean pooling; requires PaddleNLP model config/weights and tokenizer assets.
- Added bounded artifact preflight, offline subprocess execution, cancellation/deadline cleanup and registry/catalog regression coverage.
- Inventory is 21 implemented drivers and 9 fail-closed declarations across the unchanged 30 identities.
- Local unittest, Ruff, compileall and diff-check are pending. Real model-backed embedding and operational acceptance remain unverified. No package/model/runtime provisioning is included.

## 2026-11-27 — TensorFlow Lite embeddings validation

Recorded developer-reported focused local validation for the macOS arm64 CPU TensorFlow Lite embeddings adapter: 34/34 unit tests passed; targeted Ruff, compileall and repository diff-check completed cleanly. Real model-backed inference, model/tokenizer compatibility, embedding quality, provisioning, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — MediaPipe TextEmbedder adapter source update

- Added and registered a narrow MediaPipe Tasks TextEmbedder driver for local TFLite embeddings on macOS arm64 CPU.
- Updated Backend and Desktop catalog task metadata to declare MediaPipe embeddings; the catalog remains 30 identities, now with 17 implemented drivers and 13 fail-closed declarations.
- Local validation is pending. Real model-backed embedding smoke, package/model provisioning and operational acceptance are not claimed.

## 2026-11-27 — ONNX Runtime adapter validation

- Recorded developer-local macOS PASS for 38 ONNX Runtime adapter/registry tests, targeted Ruff, compileall and root `git diff --check` against source revision `77f5471feab6457177ce7e5df3623bf0bae96db3`.
- This is focused source-level validation only; Linux x86_64 CPU model-backed inference and embedding quality remain unverified.

## 2026-11-27 — ONNX Runtime CPU embeddings adapter

- Added a source-specific Linux x86_64 CPU driver for BERT-style ONNX text embeddings, with explicit CPUExecutionProvider, Tokenizers JSON input, attention-mask mean pooling and a strict graph tensor contract.
- Registered the driver and added adapter/registry regression coverage. The catalog remains at 30 identities; inventory is 16 implemented and 14 fail-closed.
- Offline execution, bounded inputs/model/output/deadline, single-request concurrency and process cleanup are included. No generic ONNX, text-generation, vision/audio, GPU, package installation or Runtime provisioning support is claimed.
- Developer-local unittest, Ruff and compileall are pending. Real model-backed embedding smoke is unverified.
- Source commit: `d38232de27c0e2c840e4e1e9041d3f87c58e83c9`; adapter tests: `d399612ed7e86c2edb3a26b4a0c7af031d1e1555`; registry composition: `38fbdf59f23a74338a99eb5646fbf7775771cad1`; registry regression tests: `21da10764d3162d7dff282a872201a0251d607cb`. Main tip before this documentation sync: `abccf3cc5bea8b330498365ac9f3408127d1d76f`.

---

## 2026-11-27 — ExecuTorch focused validation PASS

- Developer-reported macOS validation against corrected main: 37/37 focused unittest cases passed; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics.
- This closes focused unit/regression, lint and syntax validation only. Real Linux x86_64 CPU model-backed generation, `.pte` delegate/operator compatibility, Runtime provisioning, Desktop integration and operational acceptance remain unverified.
- Evidence is developer-supplied; the assistant did not execute the commands.

---
## 2026-11-27 — ExecuTorch lint follow-up

- Developer-local focused unittest run passed 37/37 tests and targeted compileall completed without diagnostics.
- Ruff then reported two findings in the ExecuTorch test module (I001 import order and B023 loop-variable binding). Both were corrected without changing test assertions or runtime behavior.
- Correction commit: 673cd96ae523368887ec3bd724088f7a1e137e8d. Rerun of focused unittest, Ruff and compileall against the corrected HEAD is pending; the earlier unittest/compile evidence predates this correction. Real Linux model-backed inference remains unverified.

---
## 2026-11-27 — ExecuTorch Phase-I inference adapter

- Added a source-specific local `.pte` text-generation driver using the upstream ExecuTorch Python LLM Runner bindings in an existing app-managed venv.
- Restricted the adapter to Linux x86_64 CPU, local `model.pte` plus exactly one root-level tokenizer, offline execution, bounded generation/output/deadline and cancellation-safe process cleanup.
- Registered the driver and added source/registry tests. Catalog identities and Desktop UI are unchanged; inventory is now 15 implemented and 15 fail-closed declarations.
- Developer-local unittest, Ruff and compileall remain pending. Real model-backed inference and operational acceptance are unverified; no package/model/Runtime was downloaded or installed.
- Prompt bounds are enforced on UTF-8 byte length; timeout/output-limit failures map to the shared failure taxonomy. Upstream LLM Runner APIs are experimental. Source commits: adapter `395858030a6f5b176421fcd364a83f7d489e5d80`; registry `3d8470515acc1a789a7a66bcd68840d37d27fc7d`, `31c643b2cf5b65a42b1d621fa5abb01dfd4be6a`, `5915736466a1f63a9ad57a979436e33d14914af7` and `28ed526323223c5a8fb757fed3f105052cd0c36`; tokenizer preflight `bad196e640ee93286787a029a8cd3170c1a816d3`, `324a5ca04c79c89b2435f023e860d3e8f7c3f0d6`, `5c0ccfb7f4fe7119c3218f3b42bee226bea004c9` and `6c510f997d12ce01b46eb262fc030dccf75658c2`; tests `34a364b3147dd09dc43cb71a599586fc379ba6b5`, `14951fa5654e80c69d147420c92ce0cdad4ad55f`, `1b65784af2b59936f503942afede5e83c8d08209`, `3cc0165d504142455dca4e7ac75b2cd67a850d36`, `bcc853cc45bb9fd0bd61b7c87866e460899d74de`, `e32e156b49937102bb031fe757a258ee8170475a`, `6b3ed3df0a7e453cfe4cbfe8e3f85018c29a5a75` and `3ed9b52d2fc6a05ba36dbee7a1e12e4a3973f3ec`.

---

## 2026-11-27 — DeepSpeed follow-up corrections

- Corrected all seven test subprocess patches to target the inherited implementation in the Transformers adapter module.
- Made DeepSpeed health checks report a missing executable before host incompatibility when the executable is absent.
- Corrected the registry deferred-count assertion to 16, consistent with 14 implemented drivers across 30 descriptors.
- Developer-reported first focused run (28 passed, 7 errors, 2 failures) was corrected. Follow-up local validation passed: 37/37 unittest tests, targeted Ruff and targeted compileall. Actual Linux CUDA model-backed inference remains unverified. Commits: `53e99a8a9518b499ac127e94754e21ca70727bb4`, `f60354ce1beefd8a70fb31bc14dfc3a059e5dece`, `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`.

---

## 2026-11-27 — DeepSpeed test syntax correction

- Replaced invalid starred unpacking of context managers in the DeepSpeed host-mocking helper with a `contextlib.contextmanager` and updated all six call sites.
- Preserved both platform mocks and deterministic cleanup. Source commit: `c9eaabfaf25490cdfe68ef9816b0f04964ff1a23`.
- Developer-local unittest, Ruff and compileall rerun remains pending; no PASS is claimed.

---
## 2026-11-27 — DeepSpeed Phase-I single-GPU CUDA adapter (LOCAL VALIDATION PENDING)

- Added a DeepSpeed text-generation adapter using the documented deepspeed.init_inference() API, tensor parallel size one and kernel injection.
- Restricted support to local Safetensors causal-LM models on Linux x86_64 CUDA and GPT-2/GPT-Neo/GPT-J architectures; remote code, network model lookup, multi-GPU launch and training are not enabled.
- Reused the existing app-managed venv, local Safetensors model preflight and bounded subprocess cleanup; prompts are capped at 8192 tokens and must fit with requested output inside the model context window. Health checks require DeepSpeed/Transformers/Accelerate/PyTorch imports and CUDA availability but do not assert model readiness.
- Registered the adapter, added host-target and runtime regressions, and added Safetensors to the DeepSpeed catalog format metadata without changing the 30 catalog identities or UI.
- Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. Real CUDA model-backed inference remains unverified. No package/model/Runtime provisioning was performed. Inventory: 14 implemented drivers and 16 fail-closed declarations.

---
## 2026-11-27 — TensorRT-LLM focused validation PASS

- Developer-reported focused unittest: 39/39 passed (20 TensorRT-LLM adapter tests plus bundled-registry regressions).
- Targeted Ruff: All checks passed!; targeted compileall: completed without diagnostics.
- This is focused macOS unit/regression, lint and syntax validation only. Real Linux x86_64 CUDA model-backed generation and operational acceptance remain unverified.
- The first run's stale deferred-state assertions and unused import were corrected before this successful rerun. No package, model or Runtime was downloaded or installed.

---

## 2026-11-27 — TensorRT-LLM Phase-I adapter (LOCAL VALIDATION PENDING)

- Added an offline TensorRT-LLM Python LLM API adapter for local safetensors text generation on Linux x86_64 CUDA; current upstream 1.2 uses the PyTorch backend and has removed the legacy TensorRT backend.
- Added strict local model/venv checks, offline loading, remote-code denial, telemetry opt-out, bounded generation/output/deadline and process-group cleanup.
- Registered the adapter and updated both Backend and Desktop catalog format metadata from the removed `tensorrt` format to `safetensors`; added adapter and registry regressions. Catalog identities and UI layout are unchanged.
- Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. No package/model/engine provisioning was performed. Inventory: thirteen implemented drivers and 17 fail-closed declarations.

---

## 2026-11-27 — SGLang focused validation PASS

- Developer-local focused unittest: 31/31 passed.
- Targeted Ruff: all checks passed.
- Targeted compileall: completed without diagnostics.
- The prior timeout-test unawaited-coroutine warning did not recur.
- Real Linux x86_64 CUDA model-backed inference and operational acceptance remain unverified.

---

## 2026-11-27 — SGLang Phase-I offline CUDA adapter

- Added and registered an offline SGLang Engine text-generation driver restricted to local safetensors models on Linux x86_64 CUDA.
- Enforced app-managed venv, local-only model artifacts, trust_remote_code=False, bounded generation/GPU memory/deadline/output and owned process cleanup.
- Added adapter and registry regressions. Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. No package/model provisioning was performed.
- Inventory: twelve implemented drivers and 18 fail-closed declarations across the unchanged 30-engine catalog.

---
## 2026-11-27 — vLLM Phase-I CUDA adapter

- Added and registered a vLLM offline text-generation driver restricted to local safetensors models on Linux x86_64 CUDA. Follow-up hardening maps timeout failures to the shared deadline category and requires an actual integer CUDA device count in health output.
- Enforced app-managed venv, offline local-only loading, trust_remote_code=False, safetensors-only weights, CUDA health probing, bounded generation/GPU memory/deadline and process-group cleanup.
- Added adapter and registry regressions, including timeout/cancellation process cleanup and preservation of an explicitly empty CUDA_VISIBLE_DEVICES mask. Developer-local unittest, Ruff and compileall are pending; no package/model provisioning was performed.
- Inventory: eleven implemented drivers and 19 fail-closed declarations across the unchanged 30-engine catalog.

---
- Transformers focused validation follow-up: 25/25 adapter/registry tests passed locally, Ruff reported All checks passed!, and compileall completed without diagnostics. Model-backed inference and operational acceptance remain unverified.

- Follow-up: health probing now verifies Accelerate, which is required by the adapter's low-memory model-loading path; regression fixture updated. Local validation remains pending.

## 2026-11-27 — Transformers Phase-I CPU adapter

- Added and registered a Transformers causal-LM driver restricted to local safetensors models, text generation and Linux x86_64 CPU.
- Enforced app-managed venv, offline local-only loading, trust_remote_code=False, safetensors-only weights, bounded generation and process cleanup.
- Added adapter and registry regressions; developer-local focused validation passed: 25/25 tests, targeted Ruff clean and targeted compileall clean. No package/model provisioning was performed.
- Inventory: ten implemented drivers and 20 fail-closed declarations across the unchanged 30-engine catalog.

---
## 2026-11-27 — MLC-LLM focused validation PASS

- Developer-local focused unittest: 23/23 passed, zero skipped; targeted Ruff returned All checks passed!; targeted compileall completed without diagnostics.
- This validates adapter/registry unit and regression behavior only. Real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain open. No package or model was downloaded or installed.

---
## 2026-11-27 — MLC-LLM focused validation PASS

- Developer-local focused unittest: 23/23 passed, zero skipped; targeted Ruff returned `All checks passed!`; targeted compileall completed without diagnostics.
- This validates adapter/registry unit and regression behavior only. Real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain open. No package or model was downloaded or installed.

---
## 2026-11-27 — MLC-LLM Phase-I adapter

- Added a precompiled-model MLC-LLM adapter for local MLC model directories on Linux x86_64 CPU, using the documented `MLCEngine` Python API and explicit `model_lib`.
- Added app-managed venv, model config/library, offline execution, bounded generation, deadline/cancellation and process cleanup checks.
- Registered MLC-LLM in the unchanged 30-engine registry: nine source-specific drivers implemented, 21 declarations remain deferred.
- Added adapter and registry regression tests. Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. No model compilation, Runtime/package installation or model download was performed.

---
## 2026-11-27 — Piper adapter focused validation PASS

- Developer-local focused unittest: 20/20 passed, zero skipped; targeted Ruff clean; targeted compileall completed without diagnostics. This is source/registry regression evidence only, not real model inference or operational acceptance. No Runtime/model was installed or downloaded.

---
## 2026-11-27 — Piper Phase-I TTS adapter

- Added a source-specific Piper adapter for local ONNX voices on Linux x86_64 CPU, using the documented Piper CLI stdin and WAV output contract.
- Added strict local model/config and executable validation, bounded text/speaker/deadline handling, serialized synthesis, WAV response validation and process cleanup on timeout/cancellation.
- Registered Piper in the shared 30-engine registry; implemented driver count is now eight and deferred declarations are 22.
- Added adapter and registry regression tests. Developer-local unittest, Ruff and compileall are pending; see `docs/history/VALIDATION_LOG.md`. No Runtime, package or voice was downloaded or installed.

---
## 2026-11-27 — Faster-Whisper focused Backend validation confirmed

- Developer-local macOS focused unittest suite passed: 20 tests run, 19 passed, and the opt-in pre-provisioned real-model transcription smoke was skipped because its interpreter/model/audio environment variables were not set.
- Targeted Ruff over the adapter, bundled registry and their tests passed with `All checks passed!`.
- This validates the focused source/regression suite and lint only; model-backed transcription, model readiness, provisioning, Desktop integration and operational acceptance remain open. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Faster-Whisper interpreter isolation and lint corrections

- Tightened the managed interpreter contract: the Python executable must be located directly in a `bin` directory and the corresponding venv must contain a non-symlink `pyvenv.cfg`. This prevents a non-venv interpreter from passing because an unrelated ancestor happens to contain that file.
- Added/retained regression coverage for non-venv interpreter rejection without creating files outside the test's temporary directory.
- Corrected lazy-import ordering in the bundled adapter registry and combined nested unittest context managers to satisfy Ruff.
- Corrected the regression to assert the isolation exception at `_interpreter()` and separately verify that `health_check()` converts it into an unhealthy health result rather than propagating it.
- Developer-local pre-fix evidence: 20 focused tests, 18 passed, one failed because the test expected an exception from `health_check()`, one opt-in real-model smoke skipped; Ruff reported I001 and SIM117. Post-fix unittest and Ruff reruns are pending; no PASS is claimed.
## 2026-11-27 — ONNX Runtime GenAI model-root preflight hardening

- Require `genai_config.json`, `model.onnx` and `tokenizer.json` as root-level model files; nested files no longer satisfy the adapter's model contract.
- Parse the configuration and tokenizer metadata as JSON objects before dispatch, with 4 MiB / 64 MiB read limits.
- Added regression coverage for nested-only artifacts, malformed/non-object JSON and oversized configuration.
- Corrected the bundled adapter declaration comment from 25 to 24 deferred entries.
- Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`, `14f03bff1fa86b9fa5789b86c43a37fb5f034eab`; test commits: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`.
- Local unittest, Ruff, compileall and model-backed smoke remain pending; no PASS is claimed.

## 2026-11-27 — ONNX Runtime GenAI Phase-I driver

- Added an isolated `onnxruntime-genai` text-generation adapter with a dedicated `onnx-genai` model format.
- Declared only macOS arm64 / CPU based on upstream PyPI wheel evidence; no other host/backend/task is inferred.
- Added model-artifact validation, offline execution, bounded options/output/deadline, serialized generation and process cleanup.
- Registered the driver and added adapter/registry regression tests; corrected registry composition to exclude the deferred catalog declaration for the same runtime ID. The 30-entry Desktop catalog and UI are unchanged.
- Main-branch source commits include `d7f39cfdaba9bc7e1591c9aa34fd3faee9b8f2e5`, `ec896b055bbc698e9e6d0fe58feafcff65a27f86`, `1af5852e0e74c98c522b97bd274310b993c3eacb` and `588bc950ee59cb0003fd8b30da4627080bcb129d`; tests: `0984beebea8c4d5165502ddf5ca40a551751f10c`, `b731ec5e9f26e5ac5728053367ae188dca9c99e1`, `716d8ef9497ff3ffb7fd697d9afb4e14df0f3165`.
- Local tests, Ruff, compileall and real model-backed smoke are pending; no PASS is claimed.

## 2026-11-27 — Phase-I registry admission hardening

- Registry admission now requires `execution_ready` to be an actual boolean.
- Capability, supported-format/task and declared-format/task metadata must be unique tuples of normalized identifiers.
- Deferred declarations require a stable snake-case reason and cannot advertise executable formats, tasks or host targets; implemented adapters cannot carry a deferred reason.
- Added regression tests for invalid implementation states and contradictory/malformed metadata.
- Source commits: `833fc6aa7e84cbc1b8d150d4d1a09ea3c29996b2`, `ddd29b800872e1546b66b688eeb2e3b55f5f2ee5`, `1396479468e2bffa81b7926925eb26413e433667`.
- Test commits: `728edfc900d69dbec0bc71b59ec3afe11080682a`, `d99f0320c5c7e33de9cdc73f6f0da2e04ce17ce7`, `08d68d4246a25139a29921d4eece272d3c4f9241`.
- Local tests, Ruff and compileall have not been run in this environment; no PASS is claimed.

## 2026-11-27 — Phase I adapter-state separation (ADR-123)

- Added a stable `ADAPTER_NOT_IMPLEMENTED` failure category for catalogued projects that do not yet have a concrete inference driver.
- Added explicit `adapter_state` (`implemented` / `deferred`) and `deferred_reason` to registry descriptors.
- Changed the compatibility `execution_state` for deferred declarations to `adapter_not_implemented`; it no longer conflates missing driver implementation with Runtime installation.
- Preserved the five existing source-specific drivers and all 25 fail-closed declarations. No installation, acquisition, Desktop UI or catalog behavior was added.
- Added regression assertions for the 30-entry registry, 25 deferred states, fail-closed resolution and direct invocation.
- Local tests/lint/compile validation have not been run in this environment; no PASS is claimed.



## 2026-11-27 — Add pinned OpenVINO PyPI wheel metadata resolver

Added a read-only resolver for the pinned OpenVINO 2026.4.1, OpenVINO GenAI 2026.4.1.0 and OpenVINO Tokenizers 2026.4.1.0 wheels on macOS arm64 / CPython 3.11–3.14. It validates exact wheel tags, metadata and artifact origins, size bounds and SHA-256 metadata, and rejects missing, ambiguous or yanked wheels. The review endpoint remains non-installable and does not claim a complete dependency closure. Developer-local focused validation subsequently passed: 27/27 Backend tests, targeted Ruff clean and targeted compileall without diagnostics on commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947`. Package byte verification, complete dependency closure, provisioning, activation and real inference remain open. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-27 — Register and validate OpenVINO in the composed runtime adapter set

Developer-local feedback first found that the OpenVINO adapter was imported but omitted from the composition return tuple. Registered it and corrected the deferred declaration count comment in source commit `eea25ad3d7544a7feac244af1ce2bff2528c8517`. The developer then reran the focused suite on checkout `a12bade3f5f16d7d2b816822c3fc569888cc1953`: **16/16 tests passed**, targeted Ruff reported `All checks passed!`, and targeted compileall completed without diagnostics. Focused Backend source validation is PASS; real OpenVINO package/model provisioning, Desktop installation and inference smoke remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Add OpenVINO GenAI CPU text-generation driver

Added a source-specific OpenVINO GenAI driver to the managed inference adapter composition for macOS arm64 CPU. It uses an app-managed Python venv, validates converted OpenVINO IR model artifacts, discovers installed devices through OpenVINO Core, and invokes LLMPipeline through a fixed offline subprocess with bounded inputs/output/deadline and cleanup, extracting text from the current DecodedResults.texts API. It accepts the existing managed inference route's default tuning payload and returns its completion/response contract. Added focused driver and registry tests. Only the OpenVINO model format and text-generation task are enabled; generic ONNX graphs and macOS GPU/NPU are not claimed. Local validation is pending; package/model provisioning, Desktop installation and real inference smoke are separate open gates. Evidence/commands: docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — Add isolated MLX-LM text-generation driver (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

Added a source-specific MLX-LM driver and registered it in the managed adapter composition. It requires an app-managed Python venv, runs offline with a fixed Python entrypoint, supports only MLX text generation on macOS arm64/Metal, validates model-directory and generation inputs, bounds output/deadline and model file-count/size with process-group cleanup, and serializes generation to one in-flight process. Added focused driver and registry tests, and synchronized the stale Whisper registry assertions with its existing executable ASR driver. Developer-local focused validation passed: 13/13 tests, targeted Ruff clean and targeted compileall without diagnostics. Real isolated-environment/model smoke remains pending; no package installation or Desktop install action is claimed. Evidence/commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 direct-upstream release review API: focused Backend validation PASS

Developer-local validation evidence now closes the focused Backend checks for the direct-upstream release review/acquisition API slice: **34/34 unittest tests passed**, targeted `compileall` completed without diagnostics, and the final targeted Ruff rerun reported `All checks passed!`. Ruff's four I001 import-order findings were resolved in three source-only commits: `ca17f9af`, `737176b8` and `50b921a9`. The test and compileall evidence predates those import-only corrections; no behavior changes were included in them. Desktop validation and operational Runtime installation/activation/inference remain separate open gates. Full evidence and scope: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 Runtime Discovery import-order remediation

Developer-local Backend validation reported 34/34 focused tests passing and compileall clean, while Ruff identified four I001 import-order findings in the Runtime Discovery API and its tests. Corrected the API import order and three test-local import blocks directly on `main` (commits `ca17f9af8ad353384801f3a11005695b12e79dbf` and `737176b8b35fa43931f3d5e08977fc0d5a3b0384`). Post-fix Ruff rerun is pending; no complete validation PASS is claimed.

---

## 2026-11-26 — Provenance lint corrections

Corrected Ruff import ordering (I001) and removed the unnecessary quoted forward annotation (UP037) in `runtime_upstream_candidate.py`. Developer reported the focused 8-test suite, compileall and diff-check passing before this style-only correction; final Ruff rerun is pending.

---

## 2026-11-26 — Typed provenance for direct upstream Runtime downloads

Added `UpstreamRuntimeProvenance`, a frozen value object binding exact official repository/release/asset/target metadata to the downloaded byte count and SHA-256 evidence. It preserves the distinction between a publisher-declared digest match and a locally computed digest when the publisher supplies no digest. The deterministic fingerprint is not a signature, and the provenance always remains `upstream_release_metadata_only` / `installable=false`.

The provenance factory also re-opens and re-hashes the downloaded file, verifies its regular-file type and declared size, and rejects a mismatch between on-disk bytes and the download result's digest field.

This does not create a signed UMRP candidate, alter Registry schema, invoke consent or install/extract the archive. Developer reported all 8 focused tests passing, with compileall and diff-check clean before the subsequent Ruff-only correction; final Ruff rerun is pending.

---

## 2026-11-26 — Ollama official release acquisition: Windows x64 source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

Added a source-specific Ollama branch to the existing OfficialGitHubRuntimeAcquirer. It admits only the exact official ollama/ollama repository and the standalone ollama-windows-amd64.zip asset for Windows x86_64. The resolver explicitly rejects macOS, Windows ARM64, OllamaSetup.exe, install scripts, and Ollama GPU-variant archives (ROCm/MLX); the download path repeats the same source/target/asset identity checks before writing bytes. The existing bounded download, restricted HTTPS redirect, exact size, local SHA-256 and publisher SHA-256 verification behavior is reused.

The target choice is grounded in the upstream v0.40.18 release asset list and official Windows documentation: the standalone ZIP is the integration/service package, while the EXE is the interactive installer and GPU variants have separate dependency requirements. The supported MYAGENT slice here is Windows x86_64 CPU only; no NVIDIA/AMD/MLX capability is inferred. macOS upstream publishes multiple distinct package forms and no architecture-specific asset identity in the inspected release metadata, so macOS acquisition remains fail-closed pending a separate app-bundle/DMG distribution contract.

**Important boundary:** this commit implements acquisition only. It does not extract or install the archive, create an UMRP candidate, publish an inactive Registry record, activate or probe a Runtime, add a Desktop acquisition action, or prove real inference. runtime_discovery.py continues to advertise only the already-registered llama.cpp Desktop acquisition action. No Runtime is claimed Installed, Active or Ready.

Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70 (source adapter), b103a1e97ad3117964874180fed8d3825cec547c (focused regression tests), 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting).

Developer-local Backend validation is pending. Required commands and exact scope are recorded in docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — Desktop Whisper acquisition repair validation

- Developer-local macOS focused Flutter tests passed **127/127** on `main` checkout `9961baa16c8bad854c80de38cdb3a9423d64fbe0`.
- Targeted analyzer completed with **83 info-level findings** and no warning/error diagnostics in the supplied output; findings remain in `native_inference_service.dart` and `native_inference_service_test.dart`. The repaired `native_inference_screen.dart` produced no reported diagnostics.
- Repository-root `git diff --check` completed without diagnostics. A Dart format check was not reported.
- This closes focused source-level test validation for the listed tests only. Real signed Runtime installation/activation and model-backed Whisper transcription remain separate open acceptance gates. Full evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Repair Desktop Whisper acquisition source after analyzer report

Reconstructed the damaged Native Inference screen package handoff after developer-local analyzer output identified an unterminated raw regular-expression literal and duplicate method declarations. The repaired flow validates the pinned 40-character revision, presents only downloadable verified Whisper candidates, requires explicit selection of one artifact, submits only that artifact as `whisper_cpp`, and refreshes the managed Whisper inventory after task completion. Existing Hugging Face access review and digest-backed Backend package-task boundaries remain in use.

Source commit: `e2162577033065eef5a5330d1821ad313f596dbe`. The developer had reported 127/127 focused tests passing on the pre-repair checkout, but analyzer failed; formatter, focused tests, analyzer and diff-check must be rerun against the repair before validation can be marked PASS.

---

## 2026-11-26 — Managed Whisper model acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Hugging Face model detail contract now identifies the exact official `ggerganov/whisper.cpp` repository only when its pinned source metadata declares `automatic_speech_recognition`. It exposes root-level `ggml-*.bin` artifacts with verified source size and SHA-256/Git SHA-1 metadata; unrelated repositories and nested lookalike files do not become Whisper packages. Desktop now lets the user explicitly choose one verified artifact, sends only that file through the existing `whisper_cpp` package task, and refreshes the managed Whisper inventory after digest-verified completion.

No new downloader, model store, Runtime installer, or implicit model choice was added. The existing pinned revision, Hugging Face metadata review, gated-access check, explicit download action, digest verification and managed completion marker remain in force.

Source commits: `7fbbb60b1ac6d526712588d8af8066c8cfc991f5`, `fcf63cb7445c392f836dff13cc5a5206ca30454e`, `ee18f04a878702cad68799d32db444802fc686c6`, `876332409d62ee4eb1fdf62cfd6a3aff92d82989`, `31a386822de2f1e9ca6930734e173d2feaf5c373`, `8a9935cf01a3e72fc7ca63e054fd86ee60b6840d`, `85784f79a657e606aa63d0edaac6888e40b843e8`, `9850e8862483396ddf7b8a0b84b751d0e17dac2c`, `1cd441846bfde9ee76159f493d9d281d29f9cd1f`, `2c1ce7d2e93a4912981f29b63641ae9053f37a81`, `08b2d72c8ca25ac2dd12c1c5cb8d716ecf780246`, `93d42ccc77d5f1a57e532ca792827157e17a3ad8`.

Developer-local Backend/Dart formatting, tests, analyzer and root diff-check are pending. Real model-backed ASR remains a separate operational acceptance gate.
## 2026-11-26 — Managed Runtime candidate review UI: focused Desktop validation PASS

- Developer-local macOS validation on `main` HEAD `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`: focused Flutter regression suite **passed 128/128 tests**; targeted `flutter analyze` reported **No issues found** across 4 items; repository `git diff --check` completed without diagnostics.
- The six analyzer findings previously reported for `native_inference_screen.dart` are cleared in the analyzed scope.
- A standalone Dart format check was not reported and is not claimed. Real signed Runtime installation/activation and model-backed transcription remain open; the Whisper acquisition handoff is source-committed but awaits local validation.
- Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Restore managed Runtime candidate review entry point

- Reconnected the existing source-aware signed Runtime candidate review method to the Native Inference screen. The action appears only when the selected model's compatibility result is installable; status and errors are now visible.
- Preserved the existing explicit approval/decline/defer, signed-candidate verification, install-operation tracking and separate activation lifecycle. No Backend trust or installer API changed.
- Removed the inert `_generating` tuning flag, braced the credential-refresh mounted guard, and corrected local-folder description interpolation.
- Source commits: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`.
- **Local validation pending:** targeted Dart formatting, focused Flutter tests and analyzer. The prior 6 analyzer findings are not considered resolved until the developer reruns the analyzer on this source.

---

## 2026-11-26 — Desktop Whisper focused validation report

- Developer-local macOS run on source HEAD `0a6078ec98f1bddf02d24579b1f9873a750bbc46`: the focused Flutter test command for `managed_whisper_asr_section_test.dart`, `native_inference_whisper_service_test.dart` and `native_inference_service_test.dart` **passed 125/125**.
- The corresponding targeted `flutter analyze` completed with **6 findings** (3 warnings and 3 info): two unused runtime-consent fields, one unused runtime-candidate review method, a field that could be final, an if statement needing braces, and string concatenation that should use interpolation. Analyzer-clean status is not claimed; these should be reviewed in a separate cleanup batch.
- Real Runtime installation/activation, Whisper model acquisition handoff, model-backed transcription smoke and Windows support remain unvalidated/open.
- Full developer-provided commands and evidence: `docs/history/DESKTOP_WHISPER_VALIDATION_2026-11-26.md`.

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

## 2026-11-26 — whisper.cpp focused validation PASS

Developer-local macOS evidence on `main` through `7724182081005258b47ae250e35e8a5eb6674d95`: targeted Ruff passed (`All checks passed!`) and the focused unittest group passed **28/28**. The immediately preceding run also passed targeted compileall and root `git diff --check`. This closes the source-driver focused validation only; authenticated ASR dispatch, managed `.bin` model lifecycle, Runtime installation/activation and real transcription smoke remain outstanding. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — whisper.cpp lint correction

- Marked the adapter's immutable audio-suffix allowlist as `ClassVar[frozenset[str]]` to satisfy Ruff `RUF012` without changing runtime behavior.
- Developer-local focused tests passed **28/28** before this lint-only correction; compileall and root `git diff --check` passed. Ruff found one issue, corrected in commit `79cab3b8585fe791d7e279deae827eae6baf0d77` on `main`.
- Post-correction Ruff and focused test rerun are pending; no full Batch 2 or real runtime smoke is claimed.

---

## 2026-11-26 — Batch 2 first whisper.cpp ASR driver slice

- Added `WhisperCppManagedRuntimeInferenceAdapter` with a fixed-argument local CLI execution contract, bounded model/audio/result sizes, JSON response validation, bounded deadline, process-group cleanup and runtime version health probe.
- Registered the source-specific driver in the existing managed adapter registry. It supports only the explicit `whisper` + `automatic_speech_recognition` format/task contract and the currently pinned macOS arm64 CPU target.
- Kept Registry execution fail-closed (`execution_ready=False`) until authenticated ASR API dispatch, app-owned audio staging, managed Whisper model inventory/acquisition and exact active Runtime lease integration are complete.
- Added focused unit tests for the declared task/host, fixed CLI invocation, output parsing, invalid audio/model input and health probe.
- **Validation:** pending developer-local execution; no PASS or real ASR smoke is claimed.

---

## 2026-11-26 — Native inference Batch 1 shared lifecycle contract

- Added common adapter health and readiness result types, bounded registry health inspection and exact readiness evaluation. Runtime readiness is explicitly separate from model-specific readiness.
- Added stable adapter resolution/failure categories and reason-preserving resolution methods while retaining legacy `resolve()` behavior.
- Added a shared 1–1800 second deadline wrapper. Generic managed and managed Ollama generation accept optional `timeout_seconds` (default 600) and return HTTP 504 / `DEADLINE_EXCEEDED` on expiry.
- Preserved cancellation propagation so llama.cpp and other drivers can clean up owned work. Added a bounded llama.cpp version probe and an Ollama loopback health probe that does not start the service.
- Added focused tests for deadlines, caller cancellation, health/readiness separation, missing health probes, stable resolution reasons and Ollama deadline handling.
- **Validation:** developer-local macOS focused validation PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 unittest tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and repository-root `git diff --check` completed without diagnostics. Real runtime smoke and Windows execution remain unvalidated. Full evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama managed native driver focused validation PASS

- Developer-local macOS validation passed on `main` HEAD `54592f873d87860024fbe0daa540486ca74eacf2`: targeted Ruff clean; the 10-module focused Backend unittest suite passed **156/156**; targeted compileall and repository-root `git diff --check` passed.
- The suite covers Ollama process lifecycle, symlinked-parent executable resolution, managed generation and API contracts, release composition, runtime activation and native inference regressions.
- This is source-level focused validation only. Real Ollama installation, signed acquisition, activation/recovery provisioning, model availability and live inference smoke remain unverified; Windows is not validated.
- Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-26 — First source-specific bundled driver: Ollama (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

- Replaced Ollama's deferred declaration in app composition with a real source-specific native driver while keeping the existing single managed adapter registry.
- Added a MYAGENT-owned `ollama serve` process supervisor: fixed argv, filtered environment, loopback-only ephemeral port, bounded API version readiness check, exact active Runtime version binding, request concurrency limit, cancellation propagation and Backend shutdown cleanup.
- Added authenticated `POST /api/v1/native-inference/ollama/generate-managed`. It requires an active Ollama Runtime, exact host-target resolution and an execution lease. The model identifier is a validated Ollama tag; the adapter confirms it already exists in local model inventory and rejects cloud tags. It never pulls a model.
- Added host declarations for macOS 14+ arm64 (CPU/Metal) and x86_64 (CPU), plus Windows 10 22H2+ x86_64 (CPU). No other accelerator or task support is claimed.
- Release composition can select `MYAGENT_PRIMARY_RUNTIME_ID=ollama` before startup; default remains llama.cpp-cli.
- Ollama vision/embeddings, source release acquisition, installer/dependency closure, Desktop selection wiring and real local smoke remain open. No runtime, package, dependency or model was downloaded or installed.

Focused developer-local macOS source validation passed (Ollama-specific suite: 156 tests; subsequent Batch 1 regression suite: 129 tests; targeted Ruff, compileall and root diff-check passed). Real installed-runtime smoke, model availability, acquisition/activation integration and Windows execution remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-26 — Bundled adapter declaration registry local validation PASS

Developer-provided macOS validation against `ab3b2782575eca252369bd6cbbaf6275c13f100b` (`main`): **16/16 focused Backend tests passed**, targeted Ruff passed, compileall completed without diagnostics, the Desktop runtime catalog parsed as valid JSON, and root `git diff --check` passed. This validates the registry/declaration slice only; the 29 non-llama.cpp records remain non-executable declarations. No driver execution, Windows validation, installation or real inference is claimed.

## 2026-11-26 — Separate adapter metadata from implemented support

The deferred 29 project records now expose catalog formats/tasks only as declared metadata. The descriptor keeps implemented supported formats/tasks empty, the adapters return false from supports(), and registry resolution excludes them. This avoids presenting upstream catalog metadata as implemented runtime capability. Focused local validation remains pending.

## 2026-11-26 — Clarify deferred adapter metadata boundaries

The 29 project entries expose catalog formats/tasks only as declared metadata. They do not claim supported formats/tasks; supports() returns false and generation resolution excludes them until concrete native drivers and tests exist. No host compatibility or runtime readiness is claimed.

## 2026-11-26 — Register 29 deferred bundled runtime adapter declarations

Added app-owned registry declarations for the 29 non-llama.cpp projects in the fixed 30-entry Bundled inference catalog. Each declaration has a stable runtime ID, official upstream repository and the catalog's currently declared model formats/tasks. The Desktop catalog maps all 29 cards to those IDs. Adapter descriptors distinguish requires_installation_and_driver from the existing llama.cpp-cli driver; deferred adapters cannot be resolved for generation and return a stable fail-closed error if called directly. No host support, installability or executable availability is inferred. No download or installation is performed.

Source commits: d5e9ba8, 188f458, 707e90e, 24a4d5a, d67dd64, bd45929. Local validation pending.

## 2026-11-26 — Batch 1 native adapter host-target registry validation (DEVELOPER LOCAL PASS)

Developer-provided macOS validation against `main` HEAD `0b2fba0029d6740e90ecb94fac80696aa58199b1`:
- Focused unittest: **10 passed**.
- Targeted Ruff: **All checks passed**.
- Targeted compileall: **PASS**, no diagnostics.
- Root `git diff --check`: **PASS**, no diagnostics.

This validates only the host-target registry slice. It does not establish Windows host validation or close Batch 1; lifecycle health/readiness, failure taxonomy and cancellation remain subsequent work.

---
## 2026-11-26 — Batch 1 native adapter host-target registry foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added the typed exact native host tuple `(OS, architecture, ABI, backend)` to the managed inference adapter contract.
- Trusted adapter registration rejects malformed or duplicate host target declarations; descriptors expose only adapter-declared targets.
- Added exact `resolve_for_host()` matching across runtime identity, model format, task and host tuple. Missing declarations and mismatches fail closed.
- Preserved the existing `resolve()` behavior and llama.cpp adapter registration. No new runtime was registered and no platform support was inferred.
- Local developer validation remains pending; no test, analyzer or diff-check PASS is claimed.

Source commits: `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`, `4110678c6e0cde3492c77264ee20a5636c0d039d`, `647036b3c10246712e1003b25108db585c2da025`.

---
## 2026-11-26 — Define native adapter architecture for 30 bundled inference projects

- Added ADR-121 and the Native Inference Engine Contract extension for Windows + macOS native-local adapter implementation.
- Confirmed the Desktop catalog contains 30 upstream project identities while only `llama.cpp-cli` is currently registered as a managed inference adapter; the remaining 29 are not represented as implemented or ready.
- Established per-runtime host gating, trusted app-owned adapter identities, native process/in-process execution, capability and task separation, bounded lifecycle/cancellation, and preservation of the signed Runtime package/consent/install/activation boundaries.
- Added `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` with implementation batches and per-adapter acceptance gates.
- This is an architecture/documentation batch only. No new runtime adapter, installer, executable or inference capability was implemented. Developer-local tests were not run and no validation PASS is claimed.

---
## 2026-11-26 — Remove Signed Runtime Extensions Desktop panel

- Removed the standalone Signed Runtime Extensions ZIP package review, capability grants and revocation panel from the Desktop Native Inference screen.
- Deleted `desktop/lib/screens/runtime_extension_consent_section.dart` and removed its import/invocation from `native_inference_screen.dart`.
- Preserved the adjacent Divider and the separate UMRPM signed Runtime candidate review / approval / installation UI.
- Backend Extension trust, consent APIs/state, contracts and the existing Runtime Extension lifecycle were not changed.
- Developer-local focused test passed: `flutter test test/managed_runtime_inference_section_test.dart` (**3/3**). Root `git diff --check` passed.
- Targeted analyzer reported 3 warnings and 3 info-level lints; it is not claimed as clean. The warnings identify two unused Runtime consent fields and an unreferenced candidate-review method in `native_inference_screen.dart`.
- Source commits: `e9315f11f35733a663b09a8a2c562be7bcba3192` (screen), `7c81315f480b116e89f56c1c2019169174c58f22` (widget deletion).

## 2026-11-26 — Validate Bundled Runtime catalog loading correction

- Developer-local macOS validation against main source HEAD `380c7b180081291222d4891b03cabfc8c735517d`: service and widget tests passed, 6 total.
- Targeted Flutter analyzer passed with no issues across the catalog service, Bundled engines widget and both test files.
- `git diff --check` passed without diagnostics.
- Dart formatting was not included in the supplied output and is not claimed.
- This validation supersedes the PENDING status recorded for the catalog-loading/widget-test correction. It does not imply a full-project test or analyzer pass.

## 2026-11-26 — Isolate Bundled Runtime catalog loading from widget tests

- Extracted JSON asset loading and strict 30-entry schema validation into `RuntimeEngineCatalog`.
- Injected the catalog loader into `BundledInferenceEnginesSection`, retaining the production asset loader as the default.
- Updated widget tests to load the actual catalog once per test suite and inject the immutable parsed result into each widget instance.
- Added service tests for the packaged asset's 30 unique identities, exact llama.cpp managed mapping, non-installable catalog entries and malformed-document rejection.
- Developer-reported previous attempt: first widget test passed, three later tests could not observe the GridView; analyzer reported 3 warnings and 3 info-level lints; `git diff --check` passed. Revalidation after this correction is pending.
- Source commits: `b2a1566418dc642d6c6502469ed2c29186ff9f2f`, `d5054f377c884fd3c7406d404eec963dc8c84fc3`, `4b1427a6639bfe222163857293b0b6140698c4cf`, `f4c2b040e2431d4c90c6e555f0bbd5e7f3409a37`.

## 2026-11-26 — Fix Bundled Runtime widget-test synchronization

- Replaced `pumpAndSettle()` in the fixed-catalog widget tests with a bounded helper that waits for the catalog GridView to appear.
- This addresses timeouts caused by the section's indeterminate loading indicator continuously scheduling animation frames; production UI and loading behavior are unchanged.
- Developer-reported pre-fix run: 1 widget test passed, 3 timed out at `pumpAndSettle()`; `git diff --check` completed without diagnostics. Post-fix local validation remains pending.
- Source commit: `90d9519541d3f05634d6a7bf8ebbd121bfe42941`.


## 2026-11-26 — Move 30 official Runtime identities into Bundled inference engines

- Added the fixed 30-entry official Runtime identity catalog as a Desktop asset and registered it in `pubspec.yaml`.
- Reworked Bundled inference engines to render all 30 cards without a model-scoped search. Cards show Installed only for an exact managed Registry ID mapping; the current explicit mapping is `llama.cpp-cli` for llama.cpp.
- Every not-installed card shows an Install button. It is disabled until a source-specific managed installer is available; the llama.cpp upstream action remains acquisition-only and is not exposed as Install.
- Removed the Discovery Runtime Desktop section, its search/acquisition UI handoff, widget and obsolete widget test. Kept model compatibility, managed consent/installation/activation flows and Backend discovery APIs/contracts.
- Added widget regression coverage for the 30-card catalog, exact Registry matching, active state and disabled Install action.

Source commits: catalog `4028fc8142b964946345e52a85500ce32b1c099b`; asset registration `8172a3a9614dd7452f872dea33ea74efc47e82b0`; UI `7eb2a092da506869dc3d86e0165194194735c85c`; tests `e428d3f9639697f6d06b02c2fa4aa10c74d22f4a`; screen cleanup `b84d11c31ec55598022aaa07135652b6f774ae06`, `c5795cc1636c608e9a1690a94768b0f46227ed7a`; Discovery UI deletion `d9b77dc2c53393987c6b5d9df98ed75f25a7e498`, `712667cd66a73cbe2a20e0ba77d9509517564177`.

**Validation: PENDING.** Developer-local Flutter format, focused widget tests, targeted analyzer and root `git diff --check` are required. No local PASS is claimed.

## 2026-11-25 — Runtime Discovery expanded to 30 official upstream engines (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Expanded the existing app-owned `runtime_discovery_catalog.json` from 9 to 30 curated upstream Runtime project identities. Coverage now spans LLM execution, general model frameworks, ONNX, diffusion/image/video, speech, edge/mobile, serving and distributed inference. The existing model-scoped discovery API now defaults to and permits 30 results; the Desktop client requests 30; Backend and Desktop regressions assert the 30-entry catalog/grid. No new discovery architecture or parallel installer was introduced.

**Important lifecycle boundary:** all 30 records are official-project identity allowlist entries, not proof of release-artifact authenticity, host compatibility, installability or inference readiness. Only the pre-existing `ggml-org/llama.cpp` direct-acquisition adapter remains registered. The other 29 entries are displayed as discovery-only until their source-specific distribution adapters are connected to the existing managed consent/installer/Registry/lifecycle path. No Runtime installation behavior changed.

Source commits: catalog `674b10fa4c03ed93586d451e539241c7be8ca2d5`; Backend limit/service `20f5af4d61a70fbde132b3b3383feaccd7c12676`, `9aac3f8aca4fe30b5668eff99169a7f7b1837c92`, `b6205e6e604c596c2bf42ca6f8211af02336c9c9`; Desktop request `0e83085f1e5ac41020c18f9fff9aeefd1f561f03`; Backend regression `3f9a31ee058eb708cb372e6510fbd27b514bc03a`, follow-up `414c366e8d3fd95aa52c1b9f165bafa073acac4f`; Desktop grid regression `dd55a40c050541e38dacfa9cbf1093179d153346`; Desktop service regression `aaf493833600726ccd8577ef0205b8e789d446f4`; contract `c0afea7054e385a079dee309b14c46f723625f1e`; ADR `29b84fc1f792fe5ccad8c3b0ce744b57d283c40f`.

**Validation: PENDING on developer macOS.** Run the focused Backend Ruff/pytest/compileall commands, Desktop formatter/widget/service tests/analyzer and root `git diff --check` recorded in `docs/history/VALIDATION_LOG.md`. No local PASS is claimed.
## 2026-11-25 — Show official Runtime Discovery engines in a card grid

- Updated the existing Discovery Runtime section to render all source-verified official upstream Runtime records in a responsive card grid modeled on the Bundled inference engines cards.
- The grid displays upstream name, publisher, description, supported formats/tasks and the existing acquisition state. The llama.cpp download action remains available only when the existing Backend record explicitly reports acquisition support and still requires the existing consent dialog.
- Unverified community results and Runtime Extension descriptors remain visible in their separate discovery list; they are not promoted into the official grid.
- No Backend catalog, trust, compatibility, acquisition, installation or activation behavior changed.
- Added a widget regression covering the verified-only grid and retention of non-official discovery results. Developer-local Flutter tests/analyzer/format and root diff-check are pending.

## 2026-11-25 — Batch 06 integration validation passed

- Developer-local focused integration suite: **36 passed in 0.79s** across Debug acceptance, Release acceptance/preflight, Activation composition, and Backend lifespan tests.
- Targeted compileall and Ruff passed; root `git diff --check` passed.
- Operational Batch 06 acceptance remains open pending real signed Development trust/artifacts, acquisition/install, live probes, activation/recovery/rollback, and managed inference.

## 2026-11-25 — Batch 06 Debug rollback identity validation passed

- Developer-local Ruff check passed.
- Focused Batch 06 Debug acceptance tests passed: 10/10.
- Python compileall passed.
- The latest post-pull `git diff --check` remains to be rerun; the previous run passed before the fixture-only correction.
- This is focused harness validation, not real signed Runtime acquisition, installation, activation/recovery or managed inference acceptance.

## 2026-11-25 — Correct Batch 06 rollback identity test fixture

- Fixed two regression-test assertions that incorrectly referenced `self._Controller`; they now reference the module-level `_Controller` fixture class.
- Developer validation before this correction: Ruff, compileall and root diff-check passed; focused pytest reported 1 failed / 9 passed due solely to the fixture reference error.
- Correction commit: `edaa9ba0e37de41060660e05fd2f5cce50cc5cac`.
- Focused pytest and all validation commands must be rerun locally against the corrected commit; no post-fix PASS is claimed.

## 2026-11-25 — Strengthen Batch 06 Debug rollback identity verification

- Replaced the Debug acceptance harness's Runtime ID/version-only rollback comparison with a full installed `RuntimeRecord` identity comparison, including target, package digest, signed Manifest sequence/digest, candidate fingerprint, package directory and entrypoint.
- Extended the fresh Backend process recovery evidence to return the same exact active artifact identity, so the post-restart comparison no longer accepts a different artifact with the same Runtime ID/version.
- Added a regression where rollback retains the same ID/version but changes package digest and candidate fingerprint; the acceptance harness now rejects this false positive.
- Source commits: `1337c6ba8a14b80ce23982348c80a4fa3038fab5`, `b44ba53c83903684d55096cecf7ce3615271480d`, `c43de362968dfdebde2d2e6a75c260dba1035066`.
- Developer-local Ruff, focused pytest, compileall and root diff-check are pending. No validation PASS is claimed. The Debug harness still requires a genuine external Development trust config and explicitly provisioned replay checkpoint.

## 2026-11-25 — Add typed durable Runtime Extension model-adapter binding

- Added `RuntimeExtensionModelAdapterBinding` to the existing `RuntimeExtensionStateStore`, separate from custom-protocol bindings.
- Bound each record to exact Runtime candidate identity (including `candidate_fingerprint`), signed Extension identity, immutable ZIP package SHA-256, ABI, model format and task.
- Require an active Runtime record, matching signed declaration/support matrix and durable `inference.model_adapter` grant; capability/Extension revocation blocks new bindings.
- Added schema-v1 in-memory migration to schema v2, preserving existing protocol binding records.
- Added focused regression tests for persistence, authorization, candidate/declaration mismatch, inactive Runtime and migration.
- Source/test commits are listed in `docs/history/VALIDATION_LOG.md`. Developer-local Ruff, pytest, compileall and diff-check remain pending. No API binding or managed inference execution is claimed.

## 2026-11-25 — Recheck ADR-119 whitespace correction

- Developer confirmed the root `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD` completes without diagnostics after fast-forwarding to `356625a84c74299582609a13c8b7204466f83a34`.
- Local runtime/application data under `backend/data/` and `data/` remains uncommitted and intentionally untouched.

## 2026-11-25 — Define host-mediated Runtime Extension model-adapter ABI

- Added ADR-119 and the normative two-phase `prepare` / `finalize` contract for the signed `inference.model_adapter` capability.
- The Extension is explicitly a bounded pre/post-processing component around an existing trusted app-owned inference driver, not a native Runtime engine or process executor.
- Defined exact active Runtime candidate binding, separate model-adapter authorization, repeated consent/revocation/signature/digest checks, request-wide limits and activation lifecycle synchronization.
- Documentation-only batch. No production execution code, tests, or E2E behavior changed; developer-local validation remains pending.

## 2026-11-25 — Add signed Runtime Extension model-adapter capability

- Added the optional signed `model_adapter` declaration with ABI `myagent-model-adapter/1` and bounded supported-format/task lists; existing Extension Manifest v1 packages remain compatible.
- Added separate `inference.model_adapter` consent and Desktop review display; it is not conflated with `inference.custom_protocol`.
- Added Backend parser/API regression coverage, including approval persistence for the model-adapter package. This slice validates and records the declaration/grant only. Managed generation dispatch, Runtime binding and model execution remain pending; no new execution path is claimed.
- Source commits: `f9bf80e586efd7645321e18dc4730a4203d712c5`, `a962887e67d01d13e29d28af373cef2dbd12d7ea`, `7079824bdb4d5281dd69181fcea68dabfe2a2dfc`.
- Developer-reported macOS focused validation: Backend Ruff PASS, 61 focused pytest cases PASS, compileall PASS; Desktop Native Inference service tests 115/115 PASS; root git diff --check PASS. Targeted Flutter analyzer reported 73 info-level lints; exit status was not separately captured. A real managed Extension adapter invocation remains unimplemented.

## 2026-11-25 — Persist approved Runtime Extension packages by SHA-256

- Added a private immutable content-addressed store for exact signed Extension ZIP archives, written only after explicit approval of a supported capability (`inference.custom_protocol` or `inference.model_adapter`).
- Added digest-based bind/dispatch while retaining legacy package-base64 requests.
- Each use verifies the stored archive digest and re-runs signature, module-integrity, consent and revocation checks.
- Added store/API regression tests and updated ADR-114 plus the package-store contract.
- Source commits: `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3`, `9218c3d852d3e6b4bc0cceafe1026f3e55601970`.
- Developer reported Ruff PASS, 49 focused pytest cases PASS, and compileall PASS on macOS. Initial diff-check caught one extra blank line at EOF; corrected in a follow-up commit, with final diff-check rerun pending.

## 2026-11-25 — Debug local Backend Runtime trust handoff (SOURCE COMMITTED; MAC VALIDATION PENDING)

The local launcher previously started Uvicorn without binding the selected app bundle version and without consuming the documented external Development acquisition-config path. It now reads `CFBundleShortVersionString` from the exact selected `desktop.app`, and optionally accepts `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH` through the existing Batch 06 bounded loader. The loader requires an external, regular, non-symlink file, strict bounded JSON, a valid acquisition schema and a `myagent-debug-*` Trust Domain; the config must also remain outside the selected app bundle. The launcher sets `MYAGENT_RUNTIME_DEBUG_MODE=1` and passes only the validated public trust document. With no explicit path, it clears inherited acquisition/debug variables and remains fail-closed. It never creates replay state or generates trust keys.

Source commits: loader `ff789263129ef6ad3ee0989eff0ed61feaa30403`; regression `c99af93cd0b1b6ade8177a728746889866cd7d42`; launcher `34369773dfe869ceb4326f650fe927963d402a0b`; shell escaping correction `572a39093ec1520b40d8cf932ffa412dfdbe8535`; final launcher correction `71c8261fb4be5f4962796cba091d50040d44280b`.

**Validation status: PENDING on developer macOS.** No config, key, manifest, artifact, replay checkpoint, installation, activation or inference was created by this source change. T6 remains OPEN. The developer must supply a real Development public trust config and keep its matching private signing key outside the repository/app bundle, then explicitly provision the sequence-zero replay checkpoint using the existing harness. See the Native Inference Runtime Checklist.

## 2026-11-25 — Native macOS arm64/Metal llama.cpp archive created

- Developer-reported native CMake configure, all **331/331** Ninja steps and CMake install succeeded; all enabled tools and helper libraries were installed.
- Builder created a 77-entry TAR.GZ (22,490,805 bytes; unpacked 66,528,009 bytes) for `darwin/arm64/metal`, with `bin/llama-cli` entrypoint.
- Builder-reported SHA-256: `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`.
- Independent audit, independently captured digest, extraction and CLI version/help smoke checks remain pending. This is not runtime trust or release approval.

## 2026-11-25 — llama.cpp builder unit tests pass on macOS

- Developer reported all 5 focused builder tests passing after normalizing temporary paths with `Path.resolve()`.
- Real native macOS arm64/Metal build, archive audit, digest capture and CLI smoke checks are still pending.
- No runtime trust or T6 operational acceptance is implied.

## 2026-11-25 — Make llama.cpp builder test path assertion macOS-portable

- Developer-reported focused test result on the previous revision: 4 passed, 1 failed because macOS exposes the same temporary directory through `/private/var/...` and `/var/...` path spellings.
- Changed the test to compare resolved `Path` values rather than raw path strings.
- Test commit: `416e1f46ef579a44c564fc0c1858bac41b3dd459`.
- Updated test has not yet been rerun locally; native build, archive and audit remain pending.

## 2026-11-25 — Build all enabled llama.cpp tools before install

- The second native build passed all 277 Ninja steps but install failed because the enabled Tools tree expected the unbuilt `libllama-batched-bench-impl.dylib`. The preceding five focused unit tests passed; no archive/audit/digest/CLI smoke output was produced.
- Updated the builder to build the complete default target set with Tests and Examples disabled and Tools/Server enabled, so every enabled tool install dependency is built before CMake install.
- Added regression coverage for the unrestricted build and explicit build-scope report; clarified the runbook.
- Commits: builder `44428518e5c04c73d265f2316e9e77c0e216ecec`; test `3f2d22a6709f0718d6255ccf95cef33f826b7d6e`; runbook `9caf7dd13350d07e1c3c1940b18b313c0c9dc2b8`; validation record `13ecfbb4b1d8e291ca3e55041929bb4b633b978a`.
- Local validation of this latest correction is pending. No build or release PASS is claimed.

## 2026-11-25 — Fix llama.cpp native build install configuration

- Disabled optional examples and explicitly enabled tools in the native llama.cpp CMake configuration. The builder builds `llama-cli` and `llama-server`; CMake install no longer expects unbuilt example executables such as `llama-batched`.
- Added regression assertions for the CMake flags and emitted build report.
- Updated the native macOS runbook to use a fresh build/output path after a partial failed build and to set the Backend import path explicitly.
- Developer-reported previous native build compiled and linked all 277 Ninja steps, then failed during install because `llama-batched` had not been built. No archive/audit/digest/CLI smoke evidence exists.
- Source commits: builder `62e528d8bc8c5ae5ac4163c678ebfcbd334345f6`; test `fa897cc4e31f70aacaf373090620868ab5e90748`; runbook `9bf17e066926e4a7c4b8d0bab7b530cc100952ba`.
- Local focused tests and a fresh native rebuild are pending. No validation PASS or release approval is claimed.

## 2026-11-24 — T5 Desktop native-only discovery regression correction

- Removed stale Homebrew/package-manager wording from Runtime Discovery cards. Catalog records are discovery-only and cannot authorize installation; managed installation remains gated by a trusted signed UMRP v2 candidate and explicit consent.
- Updated widget regressions to assert source-specific discovery-only explanations and the absence of an Extension install action, replacing obsolete “Install unavailable” text expectations.
- Developer-reported pre-correction validation: Native Inference service tests **115 PASS**; Discovery widget tests **2 FAIL** due to stale text assertions; analyzer reported **82 info-level findings** and no warning/error diagnostics in the supplied output (exit code not captured).
- Source commits: UI `b05619909d0a3db58d67b91f8287868bf6f23296`; tests `9be3dbd3893f0862a81e8d59a320ae4ce5d99924`. Post-correction local revalidation is pending.

## 2026-11-24 — T5 source-aware exact signed Candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Candidate review now accepts the exact Unified Model Inventory source selector and reuses the T3 compatibility boundary; no client path or package metadata is accepted.
- Review sessions are created only for exact signed-catalog candidate identities matching manifest sequence/digest, runtime ID/version/target/fingerprint and both installable + registered adapter facts; the exact model source selector/task is retained server-side and rechecked at approval time.
- Desktop sends and verifies source kind/model/revision/artifact/task; stale source responses and approval scopes are rejected.
- Added Backend API and Desktop service regressions for exact source binding, non-installable candidates, source drift, invalid selectors and decision-time model compatibility and signed Manifest identity drift.
- Reused existing signed Manifest v2, dependency closure, probe policy, one-time consent and UMRP install lifecycle. Extension discovery remains unverified until real publisher signatures and release trust are provisioned; Ollama daemon payloads remain non-installable through managed UMRP.
- Source commits: 3c1adf4896e7bf698be450c92d7888f4ab52c1f0, c6f57f26e87d88f6b4b0a9b6a0fc7bf85cc10b8d, 749e4dba8252a59ca85a7b8b62256b83068eb6e0, 5ebcddda661ad504c71a0d90d728f1b16a85fa9f, 0c3a83f9654eb899695f0c4e7b135cddd19c9430, a6fb287a89a48712cb213ad13f60ea98cfe82b36, 242df0e848fdaa59f4e63240e10fc1af21a89326, 5bce7f56de7891466ec364085997722f23adcd4e, d8c2b9bcb0673d9541dcc22b5ebf3777429683d5, 489174d032e7d6efb8e1794ccab0f694ff069dd5, 89f35cde475b29c7c0fc074b0959ddd032139440, e137cf96898b9f326f98bb6579b06ae49c57cb7c, e39972e7c497fd17874b8786639a63bd0fbcf32c, 558770664bab249cbba09caa17f788b96982f427, aad23fc4f4466d924ad672e0fa90ede2c33c7708. ADR-117: `5620a3726fad8bacada3547ad364c745caf9082d`. Local Ruff, unittest, compileall, Flutter tests/analyzer and root diff-check remain pending. No T5 PASS or real install is claimed.

## 2026-11-24 — T4 Unified Discovery Desktop focused validation PASS

- Developer-reported local validation against source commit `44a77db7b6783ed914f5f6caced080b5f3c38064`: Discovery widget suite **10/10 PASS** and Native Inference service suite **112/112 PASS**.
- Targeted Desktop analyzer reported **78 info-level lints, 0 warnings and 0 errors**.
- Repository-root `git diff --check` completed without diagnostics.
- The formatter's local rewrite was reverted; `discovery_runtime_section.dart` has no remaining local diff. Formatting is not an acceptance gate for T4.
- T4 is accepted for the focused Desktop Unified Discovery rendering/composition scope. This does not claim full-app/E2E, managed installation, activation, readiness or live inference acceptance.

## 2026-11-24 — T4 Discovery UI regression follow-up

- Made the discovery result heading reflect the records rendered: legacy-only results use “Upstream Runtime results”; Extension-backed unified results use “Unified Runtime results”.
- Corrected the Extension discovery explanation to use the canonical “signed UMRMP candidate binding” terminology.
- Developer-reported validation on the preceding source: Native Inference service tests 112/112 passed; Discovery widget tests had 2 wording/heading assertion failures; targeted analyzer reported 78 info-level findings and zero errors/warnings.
- Follow-up source commit: `44a77db7b6783ed914f5f6caced080b5f3c38064`. Revalidation after pulling it is pending; T4 remains open.

## 2026-11-24 — T4 Unified Discovery Desktop rendering repair

- Repaired the Unified Runtime result-card block in `desktop/lib/screens/discovery_runtime_section.dart`: 22 literal escaped-newline sequences had broken Dart syntax and generated cascading analyzer errors.
- Preserved the shared legacy + Runtime Extension results list, explicit discovery provenance, separate trust/compatibility display, and the fail-closed non-installable Extension state.
- Inspected existing regressions for unified merge/provenance, Legacy fallback on Extension discovery outage, and Extension UI provenance/non-installability.
- Commits: `9d1fc062b21cae4f09c88d6d268ad63d79a8d637`, `c86d2dd26bad9c9303ab7efc6f15290af372d206`.
- Local Dart formatting, focused Flutter tests, targeted analyzer and `git diff --check` remain pending. This source repair is not a T4 validation PASS.


---

## 2026-11-24 — T3 source-aware Compatibility-backed Runtime Recommendation

- Extended the model-runtime compatibility API to re-resolve exact Hugging Face/Ollama/local-file source identity from Unified Model Inventory while retaining legacy managed-model callers.
- Compatibility uses approved-root bounded inspection, explicit/canonical task metadata, measured host target and only freshly verified signed Manifest v2 runtime profiles.
- Added four explicit recommendation outcomes: compatible, incompatible, unknown and requirements-incomplete. Ollama daemon-owned payloads remain unknown for UMRP-managed recommendations; no file path or installable candidate is fabricated.
- Kept adapter availability, installability, trust, installation, activation and readiness separate.
- Desktop now forwards source identity, displays recommendation status/reason, and leaves candidate review/install gated on an exact installable signed candidate.
- Added Backend API, Desktop service and widget regressions. Source implementation is on `main`; developer-local validation is pending.

## 2026-11-24 — T2 source-aware model handoff validation accepted

- Developer-local Desktop formatting passed; the focused Native Inference service suite passed **109/109**.
- Targeted Desktop analyzer reported **83 info-level lints, 0 errors and 0 warnings**.
- Backend Ruff passed; the focused Runtime Discovery + Model Inventory suite passed **30/30**; targeted compileall passed.
- Repository-root `git diff --check` passed in both reported invocations.
- T2 is accepted for the source-aware Downloaded Models → Runtime Discovery handoff only. T3 compatibility-backed recommendation is next; installation and inference lifecycle acceptance remain separate.
- Tested source baseline: `cb3f35e0384deabe881092f539fd168e27b3eb2d`.

## 2026-11-24 — T2 Desktop validation follow-up

- Developer-reported focused Desktop service tests passed **109/109** on the revision before the two follow-up fixes.
- The formatter dry-run identified the service and service test as needing formatting; no files were rewritten because `--output=none` was specified.
- Targeted analyzer exposed two errors: a stale reference to the child section's private search controller and use of the removed `FilePicker.platform` API.
- Fixed the discovery refresh to use an empty query in commit `0acf2679c193b1bd8a99e1039bd39d928d4e16ee`.
- Migrated Extension ZIP selection to `FilePicker.pickFile()` in commit `e3705aaa15834a65bdcdf71e841da37b223d88d6`.
- Revalidation after these fixes and Backend T2 validation remain pending; the earlier 109-test result does not validate the follow-up commits.

## 2026-11-24 — Restore Desktop Native Inference service and reapply source-aware T2 client (LOCAL VALIDATION PENDING)

- Identified healthy historical baseline `67fd1792452106a8abf9e1ab9c0177cb677a24f3`; the later service file had a truncated Extension consent method and repeated method blocks.
- Rebuilt `desktop/lib/services/native_inference_service.dart` from the healthy baseline instead of deleting arbitrary duplicate fragments.
- Reapplied source-aware Runtime Discovery parameters and validation: required source kind; optional revision (maximum 71 characters), artifact ID and canonical task; exact response identity checks.
- Restored the Runtime Extension consent service API used by the current Desktop screen and tests.
- Added regressions for canonical task forwarding and rejection of a response with a different source kind.
- Commits: `d69438cb4a16edd9b8ab4dc14bc7f1254b008646`, `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd`.
- Flutter tests, analyzer, formatting and `git diff --check` have not yet been run locally; no PASS is claimed.

## 2026-11-24 — Unified Hugging Face and Ollama Model Inventory (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a typed, source-aware inventory contract separating provider identity, storage ownership, model metadata, inspection state and lifecycle facts.
- Added stable Hugging Face repository/revision/artifact identities and Ollama name/tag identities, optionally bound to syntactically valid provider-reported SHA-256 digests.
- Added authenticated-surface-compatible read-only `GET /api/v1/native-inference/models/inventory` aggregation of managed models and local Ollama daemon models; Ollama unavailability no longer hides managed inventory.
- Preserved legacy `/models` and `/ollama/models` endpoints. No task or architecture is inferred from Ollama family/name metadata; no inference/readiness is enabled.
- Added contract and API regression tests plus `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`.
- Existing compatibility and Desktop consumers remain unchanged and are scheduled for T2/T3.
- Developer-local Ruff, focused unittest, compileall and `git diff --check` are pending; no validation PASS is claimed.

## 2026-11-24 — Connect Host Collector to Runtime Extension Discovery and Resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `RuntimeExtensionDiscoveryService` to collect measured local host facts through the existing `SystemProfiler`, map them into `HostCapabilityInventory`, and evaluate discovered descriptor target/dependency/requirement plans.
- Added authenticated `GET /api/v1/runtime-extensions/discovery`; blocking host profiling and connector discovery run off the event loop.
- Composed an app-owned `RuntimeSourceConnectorRegistry` and a pre-startup registration hook for trusted-core connectors.
- Added regression coverage for measured host facts, requirement resolution, explicit unverified/non-installable status, API behavior and route registration.
- No connector is registered by default. This batch does not claim official network connectors, descriptor signature verification, UMRMP Manifest v2 mapping, installation, activation or inference.
- Developer-local Ruff, unittest and compileall validation are pending.

## 2026-11-24 — Runtime Extension resolution Batch 2 focused validation PASS

- Developer-reported targeted Ruff check passed: `All checks passed!`.
- `tests.test_runtime_extension_resolution` passed **13/13**.
- Targeted `compileall -q` completed without diagnostics.
- Confirms the test import-order correction on the corrected main revision. This is focused validation of the pure host-capability mapping function; live host collection/API wiring and broader Extension/UMRMP lifecycle acceptance remain open.


## 2026-11-24 — Runtime Extension resolution test import-order correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer-local validation of the host-inventory mapper reported one Ruff I001 import-order issue; the focused resolution suite passed **13/13**, and targeted `compileall` completed without diagnostics on the pre-correction revision.
- Corrected the import order in `tests/test_runtime_extension_resolution.py` only. No runtime behavior changed.
- Correction commit: `b7ee93dd021d8665cd03a78ee388dd9ec4a2b89c`.
- Re-run targeted Ruff, unittest and compileall on the corrected HEAD. The earlier test/compile results do not validate the correction.

## 2026-11-24 — Runtime Extension host-inventory mapping foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `build_host_capability_inventory()` to translate measured `SystemProfile` values into the existing `HostCapabilityInventory` contract.
- Normalizes OS/CPU aliases and exposes measured RAM, storage and GPU-memory values in bytes and GiB, plus a bounded GPU device label.
- ABI and accelerator/backend remain explicit inputs; the mapper does not infer Metal/CUDA or ABI from OS/CPU. Unknown measurements are omitted so required descriptor constraints remain unsatisfied rather than guessed.
- Added regression tests for macOS alias normalization, measured values and unsupported architectures.
- This is a mapping primitive, not yet a live collector or an application/API wiring milestone. Descriptor discovery, trust verification, install-plan execution and UMRMP mapping remain open.
- Source commits: `f1a29a75d3325d0fff950906f9fa919947424039`, `a073f457ada1b8a0ba137f9f4c6cc5ec1714e877`, `7988caa4f60607482f193aac197bf3ebb57d5766`.
- Local Ruff, focused unittest and compileall are pending; no validation PASS is claimed.

## 2026-11-24 — Runtime Extension release/API focused Backend validation PASS

- Developer locally confirmed Ruff clean for the six targeted Backend source/test paths.
- Focused Runtime Extension release, API, runtime, host and Wasmtime sandbox suite: **57/57 tests passed**.
- Targeted `compileall` completed without diagnostics.
- Evidence applies to source commit `fe39ca8a4e07ff4be13a699eb82b47a45e46d932`; it is focused validation only and does not imply full Backend/Desktop or end-to-end Extension acceptance.

## 2026-11-24 — Runtime Extension release/API lint correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Corrected Ruff UP035 by importing `Mapping` from `collections.abc` rather than `typing`.
- Corrected Ruff I001 by formatting the Runtime Extension API test import block according to Ruff/isort ordering.
- These are import-only changes; no runtime behavior or API contract is intentionally changed.
- Developer-provided pre-correction evidence: focused Backend suite 57/57 PASS and targeted compileall completed without diagnostics; Ruff reported the two findings above.
- Revalidation of Ruff, the focused unittest suite and compileall on the corrected HEAD remains pending. No corrected-HEAD validation PASS is claimed.

## 2026-11-24 — Durable Runtime Extension authorization and protocol dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Persisted Extension consent decisions, permanent Extension revocations and package-scoped capability revocations in a bounded Application State Root document with cross-process locking and atomic durable publication.
- Bound capability grants to exact Extension ID/version/publisher/signing-key ID/module SHA-256 and bound protocol registrations to exact installed Runtime ID/version/target.
- Connected a signed Extension protocol dispatcher to the managed Runtime Registry and the app-owned inference protocol dispatch registry. Invocation requires the exact Runtime to be active and re-verifies the manifest signature and module digest before sandbox execution.
- Added an explicit FastAPI composition hook that uses the validated managed Application State Root and requires a release-composed Extension Host; it does not create trust roots or auto-enable Extensions.
- Added focused source regression tests for persistence/restart, consent decline, revocation, identity drift, inactive Runtime rejection and protocol dispatch registration.
- Source commits: 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24 and 05fc6cadf5f876a7b6a6a9481ac33927a65acac7.
- Developer-local Ruff, unit tests and compileall are pending; no local validation PASS or complete Batch 3 acceptance is claimed.

## 2026-11-24 — In-app official Homebrew Runtime installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a source-specific Backend installer for the exact Homebrew core formula IDs: llama.cpp, Ollama, whisper.cpp and OpenVINO.
- The installer revalidates formula identity against the official Homebrew Formula API and requires the `homebrew/core` tap; clients cannot submit formula names, URLs, paths or commands.
- Installation is invoked with a fixed argument vector through a bounded Homebrew executable path; no shell command is constructed by MYAGENT.
- Connected macOS Homebrew discovery results to a user-confirmed Install action in Discovery Runtime.
- The result is explicitly system-managed and remains `managed_runtime_registered=false`, `active=false`, and `ready=false`. No model compatibility or inference readiness is inferred.
- Backend and Desktop validation remain pending. This first adapter does not yet cover Windows/Linux, direct GitHub release packages, UMRMP-managed registration/activation or other discovered engines.
- Source commits: `8df3f98968b829a167783bb5eace4a3e0ccd5559`, `f7795b42783975d8e41ef5a8fb9af0f2fa5713a8`, `0163ec4a50dd4891117e0a18b5cdfa704b7d3e71`, `99668aecbd0c670a33cea6a424b9a2c89362dd38`, `8ddead648b353c6a4e648648f151405e07986601`.

## 2026-11-24 — Reuse the existing UMRMP install path from macOS Debug (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a Debug-only external acquisition-config handoff through the existing macOS Runner. Debug accepts only a bounded regular non-symlink config outside the app bundle with a `myagent-debug-` trust-domain prefix; Release continues to use only its bundled trust resource.
- Enforced Development Trust Domain isolation in the existing Backend candidate provider and removed duplicate acquisition-context parsing from the approved-install path.
- Exposed local acquisition prerequisite status (validated config + already-provisioned replay checkpoint) through the existing Native Inference status API. The status check does not fetch a manifest or provision state.
- Corrected Desktop status copy so managed acquisition is not described as disabled by design when its prerequisites are configured.
- Reused the existing consent API, operation manager, v2 downloader/installer, Registry and activation lifecycle. No parallel installer or alternate installation API was added.
- Actual install still requires a real signed Development manifest, host-targeted immutable artifacts, dependency closure, model compatibility and signed probe policies. Local Runner XCTest, Backend tests, Ruff, Flutter tests/analyzer and real Debug install remain pending.

## 2026-11-23 — Universal Runtime Discovery Desktop focused validation

- Developer-reported focused Flutter tests passed **108/108** across the native inference service and Runtime Discovery widget suites.
- Targeted Flutter analysis reported **62 info-level diagnostics and zero warning/error diagnostics**; no analyzer errors remain in the three inspected files.
- The widget-test viewport and duplicate Ollama project/vendor label expectations were corrected in commit `88b83f02b3615fb0e0b69ffe679a5e985430b0e6`.
- This is focused Desktop validation only; universal runtime installation and full managed inference acceptance remain open.



### Universal Runtime Discovery Ruff whitespace correction (2026-11-24)

Developer-provided Ruff `--select I --diff` output identified the remaining I001 cause precisely: one excess blank line after the third-party `httpx` import. The source now removes only that blank line. Focused tests previously passed 10/10; Ruff recheck after this correction is pending.
## 2026-11-23 — Universal Runtime Discovery source implementation (LOCAL VALIDATION PENDING)

- Added authenticated read-only Backend Runtime Discovery API with managed model ID revalidation and bounded model context.
- Added GitHub public repository search, exact upstream project recognition, and official Homebrew formula metadata lookup for llama.cpp, Ollama, whisper.cpp and OpenVINO.
- Connected Downloaded Models → Discovery Runtime search; task-unknown models can still browse upstream Runtime projects.
- Kept all upstream results non-installable until a MYAGENT installer adapter and signed immutable package candidate exist.
- Added Backend and Desktop regression source for unknown-task discovery, official/unverified source distinction, and read-only installation gating.
- Local Backend/Flutter tests and analyzer are pending. This does not implement universal Runtime installation.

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

## 2026-11-23 — Independent Model and Runtime Storage roots

- Separated configurable Model Storage and Runtime Storage paths while preserving Application State Root for registry, consent and replay state.
- Added backward-compatible optional `model_root` and `runtime_root` settings in `storage.json`; legacy defaults remain unchanged when keys are absent.
- Added a dedicated storage-location API and Runtime Storage controls under System & Inference Engines; Model Storage remains on its own page.
- Allowed signed Runtime installation/recovery under an independent Runtime root and removed the fixed Runtime-root override from the packaged macOS launcher.
- Storage changes do not migrate or delete existing files. Developer-local validation and macOS sandboxed external-volume acceptance are pending.

## 2026-11-23 — Local package and loose-folder inventory

- Normalized imported local package and loose-folder discovery states under schema version 2.
- Added bounded depth/file-count/aggregate-size traversal for loose model folders.
- Added API regression coverage; local validation pending.

## 2026-11-23 — UMRMP Batches 09–13 implementation source update

- Expanded managed model inventory discovery for Safetensors and known unsupported ONNX artifacts; normalized schema-v2 inspection/discovery states.
- Kept compatible runtime profiles visible when installation prerequisites are absent, with candidate-level installability reason codes.
- Exposed explicit inference adapter descriptors and preserved the sole evidenced managed vertical (llama.cpp-cli / GGUF / text_generation).
- Connected Desktop inventory and Discovery Runtime candidate-specific installability, adapter availability and lifecycle status.
- Added Batch 09–13 acceptance matrix and local validation runbook. Real managed runtime install/activation E2E remains open until a signed host-targeted artifact is configured and validated.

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
Local-import handoff is also preserved: when exactly one imported model is identified, its model identity is carried into Discovery Runtime and compatibility is checked automatically only when the imported metadata contains a task.

Source commits:
- `2898fe7d4862d981493f83692f6374d6d133f1c6` — remove model/task selector and retain Downloaded Models handoff.
- `89a512a4a11d07d79ddcb5bb63de9733961e1ceb` — add Discovery Runtime empty state and navigation action.
- `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755` — add empty-state widget regression.
- `2856118ffc6edf7d5d39ad90c6494161ec68549c` — preserve local-import handoff and automatically check compatibility when trusted task metadata exists.
- `4214b2313606ce32e197d580762ca8d525527739` — cover missing task metadata and keep compatibility discovery disabled without it.

**Validation:** no local Dart formatting, Flutter tests, analyzer or manual UI verification has been run for these commits. Previous local test results predate this revision and do not validate it. Developer-local validation and visual review are pending; Batches 09–13 remain blocked pending explicit UI approval.

---

## 2026-11-23 — Consolidate Runtime installation entry point

- Made Discovery Runtime the single entry point for model-scoped engine discovery and installation.
- Reduced the Runtime Management card to model/task context; removed duplicate compatibility and candidate-review actions.
- Removed the separate External Runtime Review & Consent heading and duplicate Review candidates button. Exact signed-candidate approval now appears as a follow-up to the Discovery Runtime Install action.
- Preserved separate installed-runtime activation/rollback and bundled-engine status; no Backend lifecycle or trust semantics changed.
- Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`. Local validation pending.

---

## 2026-11-23 — Align Discovery Runtime widget test with production scrolling

- The second local test run passed Dart formatting but exposed a root-column overflow because the test fixture constrained the widget to the finite Scaffold body height.
- Production places the Runtime section inside a `SingleChildScrollView`; the test fixture now mirrors that structure.
- Test commit: `b601bf4cf222972f05e75f69b25205139a60db14`. Focused test rerun remains pending.

---

## 2026-11-23 — Fix Discovery Runtime candidate-card vertical overflow

- Developer-local widget tests exposed vertical RenderFlex overflow in candidate cards at the preview grid's constrained height.
- Increased the candidate grid main-axis extent from 210 to 260 logical pixels so the candidate details and Install action fit without clipping/overflow.
- Source commit: `e111068354c4cc1aed2681e6bcfae5bd7f883fe2`. Local rerun and formatter validation are pending.

---

## 2026-11-23 — Discovery Runtime preview task-label rendering

- Simplified task-label interpolation in the Discovery Runtime widget to keep the selected task / unknown-task presentation explicit.
- Source commit: `e2b2b34e471a698bd74f889a3a6868f808dd7e8b`. Local validation remains pending.

---

## 2026-11-23 — Guard installed runtime ACTIVE badge by exact identity

- Installed managed-runtime cards now display ACTIVE only when both runtime ID and version exactly match the active-runtime pointer. Missing identity fields remain Installed/unknown rather than being incorrectly marked Active.
- Source commit: `7d9aab37678edb07da017c4422a30a91d1c5faa0`. Local validation remains pending.

---

## 2026-11-23 — Discovery Runtime UI Preview source implementation

- Added model-scoped Discovery Runtime candidate cards and a search field that filters the current model compatibility response. Global upstream runtime catalog search remains unconnected and is explicitly disclosed.
- Downloaded Models cards now show known engine identity/status and route missing-engine models through **Install inference engine** to System & Inference Engines with model context.
- Runtime selector now covers unique non-projector Downloaded Models entries. Install uses existing exact signed-candidate review and explicit consent; operation progress remains backend-sourced.
- Installed managed-runtime cards are reconciled from the actual installed inventory under Bundled Inference Engines; Installed and Active are distinguished. Bundled manifest trust/readiness values were not changed.
- Added focused Discovery Runtime widget tests. No local formatting, Flutter test or analyzer result is claimed; developer-local validation and explicit UI approval remain pending. Batch 09–13 remain blocked.
- Source commits: `23e7a05ad457ee765985939841a71118a266c6fb`, `f28e3a16b54213a99e959aae35850fba60f2f68b`, `bf8efb14d799dd19bdd623062546b7e0a916fc3e`, `fb7956e74f251cac70da5acd72f3403d46a96481`, `a678c36f09d5d7fd8ce67da37879433084115acd`, `031ad2b7b01bfea463ed51b856065fa2520632fd`.

---

## 2026-11-23 — Specify Discovery Runtime model-to-engine UI

- Each Downloaded Models card must identify its inference engine and offer **Install inference engine** when no matching engine is discovered.
- The action opens System & Inference Engines with the selected model context; the new **Discovery Runtime** section shows the recommended engine in a Bundled-Inference-Engine-style card with a bottom Install action, plus user-driven runtime search.
- Only installed and inventory-confirmed engines may join Bundled Inference Engines. Discovery, compatibility, trust, installability, installation, activation, health and readiness remain distinct. Preview-only controls must never fake installation or progress.
- Detailed requirements and acceptance checklist: `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md` Section 10. Documentation commits: `38c3cd9`, `1841a8a`. UI implementation has not yet been made; UI Preview Gate remains pending.

---

## 2026-11-23 — UMRMP Batches 09–13 implementation plan and UI-first approval gate

- Recorded the detailed five-batch implementation contract in `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md`, including source areas to re-audit, ordered scope, security invariants, per-batch exit criteria and a durable progress ledger.
- Added a mandatory UI Preview Gate before Batch 09: present the full model-scoped compatibility and engine download/install/activation/health/rollback flow, including honest non-installable and failure states, and wait for the developer's explicit approval before implementing backend/runtime logic.
- Updated both project context files so future sessions resume from this exact sequence and do not restart the audit or silently skip the approval gate.
- Documentation commits: `5af85de7dd2054295dc8122a7a13c303171465a6`, `8b7a487197e271a3e874e90fe34c1e3d97eb63a8`, `9f2a7889b3b585e8dc82f4462e066b1789afa792`.
- **No UI or runtime implementation is included in these commits.** UI Preview Gate and Batches 09–13 remain NOT STARTED; developer approval is required before Batch 09. No local tests are claimed.

---

## 2026-11-23 — Separate Local AI Setup hardware tuning and Runtime management destinations

- Split Local AI Setup into a dedicated **Hardware & Model Tuning** page and a **System & Inference Engines** page.
- Moved OS/device specifications and the existing hardware tuning controls to Hardware & Model Tuning.
- Grouped Runtime status, Bundled Inference Engines, model compatibility/review, managed installation, activation and rollback under System & Inference Engines; removed the redundant standalone Runtime Management navigation item.
- Preserved Model Storage, Discovery Models and Downloaded Models as independent destinations; Runtime handoffs now open System & Inference Engines.
- Source commits: `47faa5ada8d4383982164ed95622c0df8a0f1aa9`, `c393636f3890034a531e3e4cebb7d992730f2188`.
- Local formatting, focused Flutter tests, analyzer and manual UI verification are pending. This is not UMRMP lifecycle acceptance.

---

## 2026-11-22 — UMRMP Runtime Management UI: focused Flutter validation (PARTIAL PASS; DEVELOPER-REPORTED)

- Developer-reported `flutter test test/native_inference_service_test.dart` from `desktop/`: **89 passed**.
- `flutter analyze --no-fatal-infos lib/screens/native_inference_screen.dart` completed with 14 info-level lints and no reported errors/fatal infos.
- `dart format --set-exit-if-changed lib/screens/native_inference_screen.dart` reformatted one file; a clean rerun and commit status of that local formatting diff remain unverified.
- This is focused service-test/analyzer evidence only; it does not establish full Desktop regression or end-to-end UMRMP Runtime lifecycle acceptance.

## 2026-11-22 — Batch 06 Debug acceptance validated-config snapshot binding (SOURCE + REGRESSION + LOCAL VALIDATION PASS)

- Removed a config-path reopen after validation in the Debug acceptance harness. The exact bytes parsed and checked for the isolated Development Trust Domain are now reused by the current-process provider and the fresh Backend child process.
- Added a regression asserting that fresh-process recovery receives the same validated config snapshot.
- Source/test commits: `0a818003c260dd5e22c1ca5f56037bd860d72716`, `394666a27a201e426e0da9c5086ef78c01aaca2e`.
- Developer-reported macOS validation from `backend/`: **35 passed in 0.76s**; targeted compileall completed without reported errors; Ruff **All checks passed!**; `git diff --check` clean.
- Operational trust/replay provisioning and real Runtime lifecycle acceptance remain unverified. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 Debug acceptance CLI import bootstrap (SOURCE + REGRESSION COMMITTED; TARGETED LOCAL VALIDATION PASS)

- Fixed direct execution of `backend/scripts/runtime_batch06_debug_acceptance.py`: the script now explicitly adds the canonical `backend/` directory to `sys.path` before importing `agent.*`, so its documented path-based CLI invocation does not depend on the launcher's incidental import path.
- Added a regression that launches the script by absolute path from an unrelated working directory and verifies `--help` exits successfully, exercising imports in the same execution mode used by the documented commands.
- Source commit: `f0d6f317b3abd91fcc137e4b8fa461b087e95448`; regression commit: `594b52989628c7f762761267f872077d73d99fae`.
- Developer-reported pre-fix focused suite: 34 passed; compileall, Ruff and `git diff --check` passed. Both real CLI operations failed before execution with `ModuleNotFoundError: No module named 'agent'`. Post-fix developer-local validation passed: 35 targeted tests; compileall, Ruff and `git diff --check` also passed. This validates the code/test slice only, not the real Development trust/replay/artifact lifecycle. Operational acceptance remains pending and Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 06 Debug acceptance harness (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `backend/scripts/runtime_batch06_debug_acceptance.py` as a separate Debug-only harness; Release preflight and Release acceptance scripts remain unchanged.
- The harness accepts only an external public-key trust configuration with a `myagent-debug-` trust-domain prefix, explicitly provisions a non-overwriting sequence-zero replay checkpoint, composes the existing Runtime Provider / Activation Controller / signed probe-policy path, verifies exact active-identity rollback, and validates recovery through a fresh Python process running the actual FastAPI Backend lifespan; the fresh Backend's recovered active identity must equal the exact identity restored by rollback. The Release-only bundled-config preflight now explicitly rejects `myagent-debug-*` trust domains, preventing the Debug trust configuration from being accepted as a Release trust configuration through that gate.
- Added focused tests for trust-domain isolation, repository-external configuration, explicit/non-overwriting replay provisioning, exact rollback and fresh Backend lifespan invocation.
- Source commits: `a4151f3c16408f75341d30dff1ca370e43b7bfa0`, `e04dc6c997c47eecc466077c17897084e1d69d84`, `771fd2839a5f821863b6c01ff019d87559bb7292`, `6d69e58ff195e9f4f6630e4ced3187d12d61e924`, `758399f8c1b479a34bebb659540edfbd27d61c5d`, `7e86eaa16f4ebdbb04832d0643badf50a6d7434d`; test commits: `b287fbc9d8f8b488af6013f0d8c8e39003e420a2`, `c667b495004f8195cd7e76abd4178248aee30f66`, `3df979325dea0756373a215f08c68cf8569920ae`, `c2c7fb9fb588bb0dc700ef7e3b2d3b4817c13c29`, `2c2f94b62df38312bda6a1a7e37a14bc43e66a3d`, `4065bcca41571a236a1b2e9d0aecb0642df61ffe`.
- Local pytest, compileall, Ruff and diff validation have **not yet been run**. Real signed Development manifest/artifacts/probe policies and installed Runtime lifecycle acceptance are also pending. Do not infer a PASS from source commits or mocked unit tests.
- Batch 06 remains OPEN. Usage and exact local commands: `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.

---

## 2026-11-22 — ADR-106: Batch 06 Debug acceptance separated from Production security readiness

- Chose the existing developer Debug Backend as the Batch 06 acceptance target; no Desktop Release build, signed app bundle or notarization is required for this Debug lifecycle acceptance.
- Preserved all six UMRMP Batch 06 outputs and their existing architectural boundaries. Closure still requires real signed Development Runtime artifacts/probe policies, explicit Development replay checkpoint provisioning, actual Health/Capability probes, activation, exact rollback and fresh-process recovery.
- Debug is not a security bypass: signature, freshness/replay, candidate/dependency binding, hash, path, signed probe policy and bounded process-supervision checks remain mandatory. Development trust is isolated from Production trust.
- ADR-104 remains a separate Production release/security blocker: macOS hard per-process memory isolation is unsupported and is not claimed. Windows-native validation remains deferred under ADR-105.
- ADR-066 bundled-engine inference is separate from UMRMP Batch 06; Text/Image/Video model integration and E2E acceptance remain Batch 08.
- This commit records an architecture/scope decision only. No implementation, Debug acceptance, Production readiness or Batch 06 closure is claimed. See ADR-106 and docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md.

---
## 2026-11-22 — Batch 06 closure-scope decision

- Windows-native Job Object acceptance is now tracked as a separate platform-specific follow-up; it is not a blocker for closing the macOS-scoped Batch 06 acceptance. No Windows-native PASS is claimed from macOS-skipped tests.
- Batch 06 remains OPEN for non-Windows release acceptance: reviewed production trust/configuration and signed Runtime/probe artifacts, sequence-zero replay provisioning, actual signed macOS app-bundle preflight, packaged Runtime activation/health/rollback and fresh-process recovery, and real bundled-engine inference.
- The release-signing contract currently identifies production trust roots, approved endpoints, immutable Runtime builds and target-specific archives as not yet supplied. The harness code and focused unit tests do not constitute those release operations.
- Scope and outstanding gates: `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.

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

## 2026-11-22 — Batch 06 release startup composition integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Gap addressed:** Runtime activation composition previously depended on an external release launcher calling configure_release_runtime_activation() before Backend lifespan. The ordinary lifespan path did not compose a controller, so startup recovery remained not_configured even when release-owned trust/replay inputs were present.

**Implementation:** RuntimeConsentCandidateProvider.activation_target() now resolves the exact local host target using the same SystemProfiler/Metal capability logic as signed catalog resolution. It first requires the validated app-state storage, release acquisition configuration and an already-existing replay checkpoint; it does not fetch a manifest, create trust/replay state or provision directories. Backend lifespan now attempts release composition before setting the lifecycle-started guard, then runs the existing fail-closed startup recovery before serving requests. Missing/invalid release inputs leave the controller unset, mark activation recovery failed and keep lifecycle APIs unavailable without preventing unrelated Backend startup. A controller injected by a release launcher remains supported.

**Source/test commits on main:** bc960d11834b94e1df109ee4bf0bdc649a28cae9; 549952ed007fee15ede0deefe4620bb91f3bd5bb; ccc0ddc0a8972822a90637cd78b4c436b7c44cb0; 53186e71acf0d1507fd2d8b0bf09e3e359318b69; 5a5835a15e8d37912a156311f6084fdb997d5eb1; 13e411fb7575d892118d91ac74a315f86ce63f8d; 2fc20b0a66b7de4f6ff29b00490e277e3a9894f0.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py
- .venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
- .venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py

**Status:** SOURCE COMMITTED; local pytest/compileall/Ruff validation pending. No signed release configuration, trust anchor, replay checkpoint, actual Runtime artifact, Windows host or packaged inference result is fabricated or claimed. Batch 06 remains OPEN pending those external acceptance gates.

---

## 2026-11-22 — Batch 06 Runtime Probe timeout normalization

- Hardened direct `RuntimeProbeRunner.run()` timeout validation: non-finite values and float-conversion failures (including oversized integers) now raise the stable `RuntimeProbeExecutionError` instead of leaking conversion exceptions; the normalized finite timeout is used throughout execution.
- Source: `a115ed678554d5f4db9c0b8931b23c2ac07152d6`; regression: `a018774f9f0519ad1c7ebc1e78f807a282201a13`; fixture correction: `e30227d81d4df6fd299c9cd66b068f3a8ed15ae0`.
- Developer-reported focused macOS validation: 14 passed, 5 skipped, 4 subtests passed; targeted compileall and Ruff passed. Windows-native and full Batch 06 acceptance remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 signed Probe argument policy validation

- Developer-reported callback suite: **18 passed, 11 subtests passed in 3.36s**; targeted compileall completed without reported errors.
- Ruff initially found one `I001` import-formatting issue in the test module. Fixed in `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`; Ruff rerun remains pending.
- Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 validate signed probe arguments at policy boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- `RuntimeProbePolicy` now independently rejects malformed or oversized health/capability argument vectors at construction: count, per-argument and aggregate UTF-8 limits, NUL and invalid UTF-8.
- The bounded process runner continues to validate the same inputs again before process creation.
- Source commits: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; tests: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`.
- Local pytest, compileall and Ruff validation are pending. The prior callback-suite PASS predates these commits and does not validate them.

---

## 2026-11-22 — Batch 06 Runtime Probe callback regression re-validation

- Developer-reported focused macOS run from `backend/`: callback suite **17 passed, 6 subtests passed in 2.64s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**.
- This supersedes the prior 14-test callback-suite result for the current checked-out source state. It does not establish Windows-native, release trust/probe provisioning, packaged Runtime, or real-inference acceptance. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Runtime Probe nested package-path symlink rejection

- Closed a path-validation gap for nested RuntimeRecord.package_directory values: callback resolution now checks each component from the canonical Runtime Root across both the package-directory and entrypoint portions, not just the final package-root component and entrypoint descendants.
- Added a regression for a symlinked parent directory that redirects a nested package path while the final package directory itself is not a symlink.
- Source: 006a2f42fbb403e43408824feb829b795eb42551; regression: 0457e632ee53a258b14cc15838ad353b6f543761.
- Developer-reported focused macOS validation: 14 passed, 2 subtests passed; targeted compileall and Ruff passed. Concurrent path-replacement races and Windows-native, signed release-policy, packaged Runtime and real-inference gates remain open.

---

## 2026-11-22 — Batch 06 reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Runtime Activation path resolution and the independent probe-callback resolver now inspect every component between the managed Runtime Root and the entrypoint. Any symlinked package directory or intermediate entrypoint directory is rejected, even when its resolved destination remains inside the Runtime Root. This closes the gap where checking only the final file and final resolved containment could accept an internal directory symlink.

**Source commits:** Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`.
**Regression commits:** Activation `c848e683f0160e451ba9551598eeee743ce33b87`; probe callbacks `f705aabd66c9de7278005dd0d2e6b340bd2c5865`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`

**Developer-reported focused macOS validation: PASS** — 37 pytest tests and 2 subtests passed in 3.04s; targeted `compileall` completed without reported errors; targeted Ruff returned `All checks passed!`. Exact commands and evidence boundary are recorded in `docs/history/VALIDATION_LOG.md`. Concurrent path-replacement races, general external-writer protection, signed release bootstrap, Windows-native acceptance, packaged Runtime acceptance and real inference remain outside this validation. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 POSIX Runtime Probe descendant cleanup

- POSIX probe supervision now terminates the complete process group immediately after the primary probe exits, rather than waiting for EOF from pipes that a descendant may keep open. This preserves the primary exit code and prevents a successful probe from being misclassified as a timeout.
- Added a regression where a descendant ignores SIGTERM and retains stdout/stderr handles.
- Source: `ec4f61d64e76df7577bba3df64711f06b01109e1`; test: `7280ef1418a60d8f41ca56380016c670c60af37f`. Developer-reported macOS validation: 13 passed, 5 skipped; targeted compileall and Ruff passed. Windows-native tests remain unvalidated on a Windows host.
- Updated the Runtime Probe contract/checklist to reflect the existing Windows Job Object process-tree supervisor and its still-pending native acceptance. No aggregate process-tree quota or OS sandbox is claimed.

---

## 2026-11-22 — Batch 06 Registry/Activation regression correction (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Developer-reported rerun from `backend/` against main commit `fe0adbfbde0a332de45b2ba957f46013136c2306`:**
- `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, 45 passed, 11 subtests passed in 0.35s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.

This confirms the corrected fsync-count regression expectation and the combined Registry/Activation test scope on the developer's macOS environment. It does not validate the complete Backend suite, Windows-native behavior, real Runtime binaries, production Release Bootstrap, packaged lifecycle, or model inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Correct activation rollback fsync regression expectation

- Updated the pointer-directory fsync failure regression to expect three runtime-directory fsync attempts. Registry reconciliation is idempotent when the previous activation is already synchronized, so it correctly avoids a fourth registry write/fsync.
- No production code changed. Combined Registry/Activation pytest must be rerun; see docs/history/VALIDATION_LOG.md.

## 2026-11-22 — Fix malformed Registry synchronization regression fixture

- Replaced accidentally committed literal newline escapes in the Registry dependency-closure test with actual Python source newlines.
- No production code changed. Combined Registry/Activation pytest, compileall and Ruff validation are pending developer rerun; see docs/history/VALIDATION_LOG.md.

## 2026-11-22 — Batch 06: atomic activation-closure Registry synchronization (SOURCE COMMITTED; VALIDATION PENDING)

- Added `ManagedRuntimeRegistry.synchronize_active` to validate exact installed records and publish all affected active flags with one atomic inventory replacement.
- Activation and recovery now use this batch operation rather than per-record Registry writes. Added focused Registry and activation integration regressions.
- Local pytest, compileall and Ruff validation are pending; exact commands and source commit series are in `docs/history/VALIDATION_LOG.md`.
- This does not combine active-pointer and Registry files into one atomic transaction or close Batch 06.

## 2026-11-22 — Validate activation process-crash recovery regressions

- Developer-reported local macOS validation for `backend/tests/test_runtime_activation.py`: **22 passed in 0.30s**.
- Targeted `compileall` completed successfully; targeted Ruff returned **`All checks passed!`**.
- This confirms only the focused activation test module and its compile/lint checks. Packaged production acceptance and the remaining Batch 06 gates are still open. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 activation recovery across process restart

- Added real child-process crash regressions before active-pointer commit (after backup publication) and after active-pointer commit (before Registry synchronization).
- The restarted parent constructs a fresh activation manager, runs recovery and verifies that the previous or newly committed activation is retained as appropriate and Registry active flags converge.
- Production behavior is unchanged. Focused local pytest, compileall and Ruff validation are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06: POSIX package-tree durability focused validation passed

- Developer-reported macOS validation: **62 tests + 11 subtests passed in 0.52s** across Runtime Manifest v2 Installer, Runtime Registry and Runtime Activation.
- Targeted `compileall` completed without reported errors, targeted Ruff returned `All checks passed!`, and `git diff --check` was clean.
- This supersedes the earlier 59-test report for the same combined scope and includes the package-tree durability regressions. The assistant did not execute the local commands.
- Windows-native behavior, general filesystem power-loss guarantees, production release inputs and packaged Batch 06 acceptance remain open. Exact evidence: `docs/history/VALIDATION_LOG.md`; decision: ADR-103.

---
## 2026-11-22 — Batch 06: durable POSIX runtime package publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- The installer now fsyncs every regular extracted package file and each directory bottom-up before publication on POSIX, rejecting unexpected symlinks, special files and multiply-linked files during the durability walk.
- After staging-to-final rename, it fsyncs the staging parent and managed runtime root before publishing registry records.
- If either post-rename directory fsync fails, it raises `runtime_package_publication_sync_failed` and preserves the final directory plus ownership marker for bounded reconciliation on the next explicit install.
- Windows behavior is unchanged; no Windows package-tree durability claim is made.
- Source: `7d559b985166fe12a65114da5237715f16f7019c`; regression tests: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`. Local validation pending; exact commands: `docs/history/VALIDATION_LOG.md`. See ADR-103.

---

## 2026-11-22 — Batch 06: harden durable runtime registry publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- Added POSIX application-state directory fsync after atomic managed-runtime registry replacement.
- If that fsync fails after replacement, the registry verifies the visible payload and attempts to restore the exact previous registry bytes (or remove a newly created file), followed by another directory fsync.
- If recovery is ambiguous, the installer preserves newly published package directories and ownership markers for the next explicit bounded reconciliation instead of deleting potentially referenced package data.
- Added registry and installer regressions for successful restoration, failed restoration, and preservation/reconciliation of owned package directories.
- Source commits: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`, `a4886e40875a0e5bf81d4880542e33caa28c9d74`; tests: `919a71760242460eaadb9f94d53fb36560fc82cd`, `a9369f33c17711d78a31d063e9583168a95d6c66`; import-order correction: `3837673333c791f8c934366dd93dfbfdf859b323`; exception-classification correction: `ab29cc14791c073617476d9deff8ee6ff9a9652b`.
- Earlier developer-reported focused local macOS validation: **59 pytest tests + 11 subtests passed in 0.49s**. This is superseded by the newer 62-test combined installer/registry/activation run recorded at the top of `docs/history/VALIDATION_LOG.md`; targeted compileall, Ruff and `git diff --check` also passed in that newer run.
- This is focused POSIX registry/installer/activation validation only. It does not establish package-tree power-loss durability, arbitrary external-writer safety, Windows directory durability or full Batch 06 completion. See ADR-102.

---

## 2026-11-22 — Darwin Runtime Probe resource-limit correction validated

- Developer-reported macOS focused validation passed for `tests/test_runtime_probe_runner.py` and `tests/test_runtime_probe_windows.py`: **12 passed, 5 skipped in 2.56s**.
- Targeted `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`**.
- The corrected bootstrap applies CPU-time limits on Darwin and does not attempt the unsupported RLIMIT_AS operation. Non-Darwin POSIX address-space enforcement remains. Windows-native Job Object integration is among the skipped/unexecuted coverage and still requires a Windows host.
- macOS hard per-process memory isolation remains unsupported in this slice. This focused PASS does not establish packaged acceptance or complete UMRMP Batch 06. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Correct Darwin Runtime Probe resource-limit handling (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Developer-reported focused run exposed five pytest failures because macOS rejects the attempted RLIMIT_AS update in the bootstrap; the failed bootstrap prevented probes from reaching their entrypoints, cascading into exit-code, timeout and output-cap failures.
- Updated the POSIX bootstrap to apply the CPU limit on Darwin but apply RLIMIT_AS only on non-Darwin POSIX platforms. Lower inherited soft/hard limits are preserved.
- Updated the POSIX regression to assert CPU inheritance on all POSIX systems and address-space inheritance only where that mechanism is supported. Removed the Ruff-reported redundant local import.
- This correction does **not** provide a hard per-process memory cap on macOS. Darwin memory isolation remains open; Windows Job Object memory enforcement is unchanged.
- Source commit: 46fa1a2c3b0655af06de68779993eafcd4b6b2f0; regression commits: 42a1f2e6afd03d3bc28a4df2474938a86472a877 and ea1c7b25b8129a122d36a3f964abbb228e36919d (consolidated import cleanup).
- Corrected developer-reported macOS validation passed: **12 tests passed, 5 skipped**, targeted compileall completed without reported errors and Ruff returned `All checks passed!`. The skipped Windows-native tests remain unvalidated on a Windows host; Darwin hard per-process memory isolation remains unsupported.

---

## 2026-11-22 — Batch 06 per-process Runtime Probe resource ceilings (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Added a trusted POSIX bootstrap that applies RLIMIT_CPU and RLIMIT_AS before execve of the validated runtime entrypoint. The bootstrap respects lower inherited hard limits and does not use preexec_fn.
- Added Windows Job Object per-process CPU-time and committed-memory limits before resuming the suspended child.
- The code-owned ceilings are at most 30 CPU seconds (bounded by the signed probe timeout) and 512 MiB per process. POSIX virtual address-space and Windows committed-memory accounting are distinct platform metrics.
- Added regressions for POSIX inherited limits, Windows Job Object limit configuration and Windows dispatch. No manifest schema, release policy input, activation semantics or ADR-066 boundary changed.
- Source commits: 9d785302b4de59f1205eda513ac700a7f2dd2ac4, 47a897effedd4b8f2f3b70f1072181b775e54710, 2f8b0ff86e6734a63ec6ca9a3b6dc15b63b80f9b, 8ba81aa771edaeb5a1c903d43ec202650e7cc76b; test commits: 41b09a355c0de783ff8eb0025a3433555722594c, 6b509995187612f5cf44c4ffe22fd8e672af731d, 9cc7f072dbfa229f3f80510b2b7b4eca7a7b15c4, 941daaa8485f74ffcd9b7da1d5326f0baf6d8284, e5908ca46f87b0635ad83a8e6f3a96d8cb8c2f2d.
- Developer-reported corrected macOS validation passed: **12 tests passed, 5 skipped**, targeted compileall completed without reported errors, and Ruff returned `All checks passed!`. The skipped Windows-native tests remain unvalidated on a Windows host. This does not claim an OS sandbox, aggregate process-tree quotas, packaged runtime acceptance or completion of Batch 06.

---

## 2026-11-22 — Batch 06: enforce signed probe-policy freshness (FOCUSED LOCAL VALIDATION PASS)

- Removed the unbounded-lifetime policy-object cache from TrustedRuntimeProbePolicyResolver; each health/capability resolution now consults the trusted provider.
- The provider remains the sole owner of the bounded verified-manifest cache and enforces expiry plus installed-record sequence/digest matching. Provider failure or missing policy remains fail-closed.
- Added regressions for repeated lookup, provider rejection after an earlier successful lookup, and re-evaluation of missing policy. No manifest schema or candidate identity changed.
- Source commit: 876087e30380ca6931ba956e1fb234b034d4bfa4; tests: 5f2ac10da99aa6577924ecbb24a2beb7fa24ea3e. Developer-reported local validation: **31 passed, 2 subtests passed in 2.73s**, targeted compileall clean, Ruff **`All checks passed!`**; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-21 — Batch 06: recover ambiguous active-pointer commit failures (FOCUSED LOCAL VALIDATION PASS)

- Activation restores the pre-activation pointer and reconciles registry flags when pointer publication reports an error after a possible atomic replace; failed recovery clears active flags best-effort and reports `runtime_activation_commit_recovery_failed`.
- Final developer-local rerun against source commit `0ee94f2b152a935e28776f727cbe1bab5044a1d4`: focused pytest **46 passed, 4 subtests passed in 0.67s**; targeted compileall completed without reported errors; targeted Ruff **`All checks passed!`**. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.
- This is a focused macOS automated-validation PASS only. It does not claim general power-loss durability, external-writer safety, Windows-native acceptance, packaged production acceptance or completion of Batch 06.

---
## 2026-11-21 — Batch 06: persist active-pointer deactivation (FOCUSED LOCAL VALIDATION PASS)

- Centralized POSIX runtime-directory fsync for atomic pointer writes and now also fsyncs the directory after removing an existing active pointer during deactivation/recovery.
- A directory-fsync failure is surfaced as `runtime_activation_state_write_failed`; recovery reconciles registry flags to inactive and fails closed rather than reporting successful deactivation.
- Added POSIX regressions for the successful fsync path and fsync failure handling. Developer-reported local validation: **45 pytest tests + 4 subtests passed in 0.81s**; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This closes the missing directory-entry durability step for pointer removal only. It does not claim general power-loss durability, Windows-native acceptance or completion of Batch 06.

---
## 2026-11-21 — Batch 06: preclaim runtime staging ownership before directory creation (FOCUSED LOCAL VALIDATION PASS)

- Changed staging creation to allocate a cryptographically unique name, create and fsync its exact adjacent ownership sidecar, and only then create the private staging directory.
- Explicit-install recovery now removes valid marker-only claims left by a crash before mkdir as well as marked abandoned directories; unknown/unmarked entries and symlinks remain preserved.
- Added crash-window, handled-mkdir-failure, oversized-marker-preservation and recovery-capacity regressions; recovery enumeration is capped at 8,192 direct children and marker size is checked before reading. Developer-reported focused validation passed: **96 pytest tests + 15 subtests**, targeted compileall and Ruff; see `docs/history/VALIDATION_LOG.md`.
- This closes only the previous staging ownership-claim process-crash interval. Power-loss durability, external writers, final-directory/registry reconciliation boundaries, managed inference routing and packaged production acceptance remain separate.

## 2026-11-21 — Batch 06: installer publication reconciliation validation (FOCUSED PASS)

- Final test-only Ruff correction for two nested context-manager pairs: `e0364bebad5917fddfccadc8ce0011773cda5eb4`.
- User-reported focused validation: **92 pytest tests + 15 subtests passed in 1.90s**, targeted compileall completed without errors, and Ruff returned `All checks passed!`.
- This validates the focused installer/registry/activation regression scope only. Batch 06 and packaged production acceptance remain incomplete; unresolved crash and durability boundaries remain documented in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06: reconcile interrupted runtime package publication (FOCUSED LOCAL VALIDATION PASS)

- Added a private package-local ownership marker before each new staging directory is renamed to its immutable final directory.
- On the next explicit install, under the installer lock followed by the shared runtime transaction lock, exact registry matches preserve committed packages and clear stale markers; owned directories with no registry identity/path reference are removed. Conflicting references fail closed; unknown or malformed markers and unrelated entries are preserved.
- Marker cleanup after registry publication is recoverable if the process exits before cleanup.
- Added crash-window regressions for interruption after directory rename but before registry publication, interruption after registry publication, activation after commit, and unknown-marker preservation.
- Source commits: c10198d48c301e5859dea2c8f433179b6d98318d, 58726743426e232716521397b3b66feeee13b41f, c49039b4cbebdccadd2bd7282ab89906d68dd02c, 0ad5660cb25e1f4f7739472e12687c62b830352b, 0d81dcc2f286ab1bf1cfb5567560e8cf18ae1bd6, 31c1ae4890c8b10a26a26078e58cb37c1b0da66d; tests: 5a6304525a98508e4ffd3264cddc7878c6fc8de4, f50acf9fa2b38149598142df7c6c0f76d6f7a767, 2915cbdafe9febb12726231fd1b9236e032d117c, 9b6374ff2c2304f5a1a68a7e9e0a3744806ecab7. Developer-reported focused validation for the related installer/registry/activation suite passed: 92 pytest tests + 15 subtests, targeted compileall and Ruff; see docs/history/VALIDATION_LOG.md.
- The staging-directory/sidecar creation window, power-loss durability, external writers, managed inference routing and packaged acceptance remain outside this slice.

---

## 2026-11-21 — Batch 06: ownership-marked abandoned runtime staging recovery (FOCUSED LOCAL VALIDATION PASS)

- Runtime installer now marks each newly created extraction staging directory with a private adjacent ownership sidecar.
- On the next explicit install, while holding the installer lifecycle lock, only staging directories with the exact MYAGENT marker are recovered and removed. Unmarked directories, malformed/unknown markers, symlinks and unrelated entries are preserved.
- Normal success/failure cleanup removes the staging directory and its ownership marker.
- Added regressions for removal of abandoned marked staging and preservation of unmarked/unknown entries.
- Post-correction developer-reported local validation passed: 87 pytest tests + 15 subtests; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Exact commands and evidence: docs/history/VALIDATION_LOG.md.
- At the time of this earlier slice, it did not recover the marker-creation crash window or a crash after immutable final-directory rename but before registry publication. The marker-creation gap is superseded by the later preclaimed-staging entry above. It does not enable startup cleanup, production trust/replay, activation or inference routing.

---
## 2026-11-21 — Batch 06 runtime lifecycle recovery prerequisite

- Runtime activation status, activate and rollback API operations now require a configured controller and a successful startup recovery result (`active`, `rolled_back` or `deactivated`).
- Missing, unconfigured, not-run, failed or unknown recovery state fails closed with HTTP 503; controller injection alone no longer permits lifecycle API access.
- Backend app state now initializes recovery status explicitly as `not_configured`.
- Added API regressions covering all three lifecycle endpoints and nonterminal/missing recovery states.
- Rollback and rollback-availability now reject boolean backup schema versions; added recovery, rollback and controller-status regressions.
- Developer-reported focused local validation passed: 49 pytest tests + 7 subtests, targeted compileall clean and Ruff `All checks passed!`. This does not establish full Batch 06 or packaged production acceptance. See `docs/history/VALIDATION_LOG.md`.
- Source commits: API gate `df185f78bb75cd883e89fe2b51b7b0abde926ba6`, Backend initialization `f15af7e36cfd212cd7f5e638279adca89d26df7f`, API tests `2ffbf99fa673679d87480f0f15cf2f70af068678` and `376b0c4c6be0ac0d25351f5f72a89c1684879260`, terminal-state validation `421707ba85465a22ba7aba5ba06d65f7898d693f`.

---

## 2026-11-21 — Batch 06: managed runtime startup recovery gate (FOCUSED LOCAL VALIDATION PASS)

- Extracted lifespan recovery orchestration into `runtime_activation_startup.py`; synchronous recovery runs off the event loop.
- Recovery accepts only `active`, `rolled_back` or `deactivated`. Missing method, exception and unexpected return values mark recovery failed and preserve the existing API 503 fail-closed gate.
- Normal startup without explicit release composition records `not_configured`; this does not imply runtime readiness.
- Added startup lifecycle tests and an API regression for invalid recovery results.
- Source commits: `e522c1541489e50df2fcba04b77cb47eea17f239`, `ca1e8152e2c2cc21b65366d171e4351feb5345c5`, `534c47fde577d5186cf1ca4e1b410ff23f90cbac`, `246685c807de12e63dbfb78370e19fea6f50ba4b`, `f3c63ab35abdca515cf93b478c423542b55610a7`.
- Developer-reported broader lifecycle-recovery validation passed: 49 pytest tests + 7 subtests, targeted compileall clean and Ruff `All checks passed!`; see `docs/history/VALIDATION_LOG.md`. This is a focused slice only.

---

## 2026-11-21 — Batch 06: fail-closed runtime recovery snapshot handling (VALIDATION PENDING)

- Hardened recovery so only a schema-v1, structurally valid, installed and healthy previous activation can be restored.
- Corrupt/unsupported backup snapshots and unhealthy previous packages now fall back to deactivation rather than aborting before registry reconciliation.
- If pointer repair/removal fails (including symlink rejection), registry active flags are cleared before the error is propagated.
- Added regressions for corrupt backup JSON, unsupported schema, unhealthy previous runtime and symlinked active pointer.
- Source commits: `5bd5acc6fc9d75e5d34787587124d0b13bc18942`, `11f43d7bf498aa7effd97d5aa55b248ca6934af9`, `5547b5b2cc7d1c5ebe60309381cc0654319cf31a`, `d2d13a6eacf8f49e7f8ec77b51ea7f707dcd32d7`.
- User-reported focused local validation passed (2026-11-21): 37 pytest tests passed in 0.74s across activation/controller/composition/API; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. This is not full Batch 06 acceptance; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06: exact-artifact runtime probe callbacks (FOCUSED LOCAL VALIDATION PASS)

- Added a release-owned probe policy model bound to the complete installed artifact identity: runtime/version/target, package SHA-256, manifest sequence/digest and candidate fingerprint.
- Added callbacks that map an executable path to exactly one managed registry record, require a matching release policy, and invoke the bounded POSIX runner with explicit health/capability arguments, timeout and environment.
- Health evidence requires exit code 0. Capability evidence requires a unique, bounded JSON string array of capability identifiers; malformed/nonzero/missing/drifted policy results fail closed.
- Added focused tests for policy binding, registry executable resolution, health status, capability JSON validation and nonzero probe failures.
- No llama.cpp flags or capability mappings are guessed. This is not yet wired into release startup and does not provide Windows process supervision, OS sandboxing, packaged probe policy or inference routing.
- Source commits: adapter `160dc73942fa3de7207d23297570d01a7f8cb6d9`, typing/import refinement `5682d7bff173c1b4ea4553809aacfd36f78a6666`, tests `a38c32b2288100eee2a65efd3825c626d499a330`, exports `b4e9a4957fc7934fd9f825ed04906ac0e7edea0b`, test import order `092d4d5743367d0e212cb9f3084e0114b6d61006`.
- Developer-reported local validation for the signed-manifest probe-policy integration: pytest **104 passed, 38 subtests passed in 5.46s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** after correction commit `5b3be23a455bd6651cf4bc5b90ebadb98055aed0`. The test fixture timeout was raised to 10 seconds before the successful pytest rerun. This is a focused slice only; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06: bounded runtime probe process runner (FOCUSED LOCAL VALIDATION PASS)

- Added a POSIX-only, shell-free runtime probe process runner with package-root executable containment, explicit environment allowlist, bounded arguments, 30-second maximum timeout, 64 KiB per-stream output limits enforced during streaming, and a two-process concurrency ceiling.
- Timeout/output overflow triggers process-group termination. Nonzero exit status is returned as structured probe evidence; the runner does not invent command arguments or capability mappings.
- Added focused tests for success, nonzero exit, timeout, output overflow, path/symlink rejection, invalid arguments/environment, timeout policy and capacity exhaustion.
- Source commits: runner `59ccdd9d82cba92f128348e1c4a23235d5260265`, cleanup hardening `b5314176a19293e222034e0e40578b4297b30036`, environment allowlist `68d71a11457bc9bdb1da24cc390ef5ddfeca59c9`, nonblocking read handling `3d02d4100ddc78b7c8f789e6aa194b0cdf46cbf1`, invalid-Unicode input validation `96f647ad94f753c4ef05a460669dfb657ec83519`; tests `0bf5ac214da676eba70323b034013df4b48dbe6`, import cleanup `b37a0b979b203015cd3d70d12d283cd6794050a6`, invalid-Unicode regressions `be6c9f46da892ee458d6a49f7d8951b35c820ee9`.
- Developer-reported local validation on 2026-11-21: focused pytest **9 passed in 1.75s**, targeted compileall completed without errors, and targeted Ruff returned **All checks passed!** This validates only the runner slice. NUL-byte validation was corrected in commit `f295a596beaedaab5c5d8ead1ecb805f35544e89`. The runner is not yet wired as a default activation callback and does not establish Windows support, OS sandboxing, CPU/memory quotas, production probe policy, packaged activation or inference routing.

---

## 2026-11-21 — Batch 06: installer and activation publication transaction serialization (FOCUSED LOCAL VALIDATION PASS)

- Final user-reported local validation: **73 pytest tests passed, 11 subtests passed in 1.86s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!**.
- Corrected the remaining test-fixture timezone reference and Ruff findings, including the final import spacing in tests/test_runtime_manifest_v2_installer.py.
- Final test-only correction commit: 46d598eccc07e65c35dce16acd2ed59613e72dca; preceding corrections are recorded in Validation Log.
- This closes the focused automated validation for installer/activation lock serialization only. Concrete probes, crash recovery for interrupted installation, packaged release acceptance and managed inference routing remain open.

---

## 2026-11-21 — Batch 06: serialize runtime installer and activation publication transactions (FOCUSED LOCAL VALIDATION PASS)

- Added a dedicated cross-process installer lock to serialize use of candidate-bound resumable archive/sidecar paths and staging across cooperating Backend installers.
- Installer download and extraction use only the install lock; final immutable version-directory publication, registry reconciliation, atomic `register_many`, and failure cleanup also acquire the shared runtime transaction lock used by activation and registry mutation. Activation is not blocked by network download.
- Added process-level tests for independent lock domains, recursive installer-lock rejection, and installer tests proving download does not hold the activation lock while final registry publication does. Progress callbacks remain outside the short activation transaction lock.
- The install lock rejects same-thread recursive installation attempts. An initial developer-reported pytest run passed **73 tests / 11 subtests** and compileall completed without errors; Ruff found four test-only findings, corrected in `ef42e7ae55dd2c8c5d0efb166ac2b68b45eb21c6` and `32cbb4c7c0de545b612ef079dfc025f27e39ef3e`. The subsequent pytest rerun exposed a remaining `timezone.utc` reference (8 failures during shared test setup, 65 tests and 11 subtests passed); corrected to `UTC` in `4daabdd8ed60f4004ca2401e523f7b015179d6fe`. Final focused pytest, compileall and Ruff rerun passed; exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`. This does not implement crash recovery for interrupted installation or concrete runtime probes.

---
## 2026-11-21 — Batch 06 cross-process activation and registry transaction locking (VALIDATION PENDING)

- Added an application-state-root-scoped advisory file lock shared by registry mutations and activation, rollback, recovery and status transactions.
- The lock serializes cooperating Backend processes and threads, is reentrant within a thread, and rejects symlinked, non-regular or multiply-linked lock files. Read-only registry construction/listing remains non-provisioning.
- Added a spawned-process exclusion test and registry lock-file lifecycle assertions.
- Source commits: lock primitive `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`, byte initialization `1a09933f02abf293ddda79a7e88d9ecafa2d352b`, import corrections `b3be69ffc521a1b514ceb1fc4fa1625b8b24f345` and `06bc132d2283f339a26857476d8c62da3d8b880e`, registry `93439eeef42a959e8448d780d5ff14c035175e34` / import ordering `d72f83d37a89b2fae66e6f811f87161de4372daf`, activation manager `7d6b4468c702adeafa4f32104e12183154b0596f`, controller `df8830070a2e83cd3bad349214dc933cb85f870a`, tests `1f3f62659edf203377caf44b399d5a37132a98d8` and `73be612604a73d4bacfd300a1fdde533706f616a`.
- **Focused local automated validation: PASS (developer-reported).** After corrections `1c8419f638d173637fe49619df7a6eb4bf085bae`, `3f3d94c87eb983637369f0866c26108f39670a10`, and `2dfd1449997c891adbee14dbcc8808a7091eab55`, pytest passed **68 tests / 11 subtests**, targeted compileall completed without errors, and Ruff returned **All checks passed!** This does not implement concrete release-owned probes or change ADR-066 inference routing; full Batch 06 and packaged acceptance remain open.

## 2026-11-21 — UMRMP Batch 06: Bound capability probe evidence (FOCUSED LOCAL VALIDATION PASS)

- Added the v2 manifest maximum of 64 capability identifiers and identifier-grammar validation for probe results and signed required-capability inputs.
- Malformed, oversized and duplicate required capability evidence fails before active-pointer publication.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- User-reported focused validation: **60 passed, 11 subtests passed**, compileall completed without errors, Ruff **All checks passed!**
- This validates capability evidence bounds only; concrete release probes, execution timeout/isolation and packaged inference remain open.



- Added a 64-item bound and signed-manifest identifier grammar validation for runtime capability probe results and required-capability inputs.
- Duplicate required capability IDs and malformed/oversized evidence fail before active-pointer publication.
- Commits: `924d2768e997c9eb84c79de333bea302abbc2c2a`, `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`, `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- Focused local validation is pending; no concrete platform probe or runtime readiness is claimed.


## 2026-11-21 — Batch 06 explicit release activation composition hook (FOCUSED LOCAL VALIDATION PASS)

- Added runtime_activation_composition.py to build the exact closure resolver, manager and controller over one shared ManagedRuntimeRegistry and the consent provider's trust-verified candidate lookup.
- Added RuntimeConsentCandidateProvider.activation_storage(), which validates release configuration and opens only the existing replay checkpoint without fetching a manifest or creating state.
- Exposed configure_release_runtime_activation() in main.py for release bootstrap before lifespan startup. It requires explicit host target and release-owned bounded non-shell health/capability callbacks; no defaults or CLI semantics are inferred.
- The hook refuses late configuration and controller replacement. Ordinary startup remains controller-disabled; startup recovery runs only for an explicitly injected controller. ADR-066 app-bundle inference isolation is unchanged.
- Added composition tests for no-network construction, shared registry/provider wiring, fail-closed missing release configuration, required probes and lifecycle guards.
- Source commits: composition 970b0c4361b5d40f970089ac64ec2a97394f33fe; provider accessor d6e0e2e9a14bad30600a2c4770a93164afdd76ff; main hook 9db699b8feada4d62f2cb33713cdae320a513587; lifecycle guard 58de6e38a984490975a8c22820fed17eb7da5b03; tests 7d82e67d9196d04814e42904c154ffb34b4e50d9 and 08e07eaef4d8f314cf0a20b238ecd57924ebd0a6; final lint/import fixes f9ad009f312134c550b27417733d8e1d7216ff79, 5b7fb0e01b8fd816801a9ea8aaa132b17e70c1a7, af3f07c0e0df6ce815ae1cfe0830118183413aee, ea33164572714e9fb5479f6a2c4638c1dceb0da5, 55cc42ea6551f29ae5d0aa298fcbee656a3d3f99.
- User-reported focused Backend validation: **56 passed, 11 subtests passed in 0.79s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See docs/history/VALIDATION_LOG.md.

## 2026-11-21 — Batch 06 trusted candidate lookup bridge (FOCUSED LOCAL VALIDATION PASS)

- Added `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` as the exact signed-catalog lookup seam required by `InstalledRuntimeClosureResolver`.
- Candidate lookup reuses the consent provider's current release configuration, existing replay checkpoint and signed-manifest/catalog verification path; it requires an exact runtime/version and complete review metadata. Missing configuration/checkpoint and unavailable candidates fail closed.
- Factored current trusted-catalog loading for review and activation lookup. No startup network activity, replay provisioning, runtime activation, executable probing or inference routing was enabled.
- Added focused tests for exact candidate selection, absent candidates, invalid identity and missing release configuration.
- Commits: implementation `6ca496acbac1372afe73b11d0a28d58e56709c5f`; Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`; test import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`; tests `aeecc99ac672b871b0bc94ed966ea357a1d27140`.
- User-reported focused Backend validation: 41 tests + 11 subtests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!` after correction commit `94b71f6d467f47605714cba8261576949adb6946`. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — Batch 06 routing-boundary regression lint corrections

- Corrected the test import ordering and ensured the managed active-pointer fixture is valid and newline-terminated, so the regression genuinely tests a competing managed executable.
- Annotated `RuntimeRegistry.SUPPORTED_PLATFORMS` as `ClassVar[set[str]]` to satisfy Ruff RUF012.
- User-reported post-fix validation: `tests/test_runtime_bootstrap.py` **8 passed**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See `docs/history/VALIDATION_LOG.md`.
- Commits: `163b44c2da68729684b0cc3d0fd254fa73859fda`, `499b6389e5b16c82b3ddf3ea389766da8f19485a`.

---
## 2026-11-21 — Batch 06: Protect bundled inference routing from managed activation

- Added a regression test proving that a Desktop-launched app with `MYAGENT_APP_BUNDLE_PATH` configured always resolves the llama.cpp executable from the signed app bundle, even when a different explicit executable and a managed `active-runtime.json` are present.
- This preserves ADR-066's bundle-only macOS execution boundary. Managed activation remains a separate lifecycle state and cannot silently replace the packaged inference engine in the app-bundle launch path.
- Source commit: `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`. Focused local pytest (8 passed), compileall and Ruff all passed; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — UMRMP Batch 06: Serialize Activation Controller Lifecycle Snapshots (FOCUSED LOCAL VALIDATION PASS)

- Serialized controller status, activation, rollback and recovery operations. Status reads installed inventory, active identity, rollback availability and recovery marker under the same transaction lock used by activation/recovery, preventing mixed snapshots during lifecycle transitions.
- Added a threaded regression proving status waits while the activation transaction lock is held.
- User-reported local validation: **30 tests passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!**
- Source commits: controller `efe64095e3cd9b7726bcce35f41e7273c91fd38d`; import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`; regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`. See `docs/history/VALIDATION_LOG.md`.

---

- Serialized controller status, activation, rollback and recovery operations. Status now reads installed inventory, active identity, rollback availability and recovery status under the same transaction lock used by activation/recovery, preventing mixed snapshots during a lifecycle transition.
- Added a threaded regression proving status waits while the activation transaction lock is held.
- Source commits: controller `efe64095e3cd9b7726bcce35f41e7273c91fd38d`; import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`; regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Focused Backend tests, compileall and Ruff are pending developer-local validation. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — UMRMP Batch 06: Exact Installed-Closure Resolver & Activation Controller (FOCUSED LOCAL VALIDATION PASS)

- Added `InstalledRuntimeClosureResolver` to map a trusted candidate's dependency-first closure to exact installed records by target, package digest, manifest identity, candidate fingerprint and entrypoint.
- Added `RuntimeActivationController` to compose exact closure resolution with activation, rollback and recovery. Required capabilities are derived from signed package metadata.
- User-reported focused tests passed: 29 tests + 11 subtests; targeted compileall completed without errors.
- Ruff initially identified one `I001` import-order issue in `test_runtime_activation_controller.py`; corrected in commit `d0eb00d3050f5eb58fbc40500dc7c434851802d0`. User reran the targeted Ruff command and reported `All checks passed!`.
- Focused local validation is PASS for 29 tests + 11 subtests, targeted compileall and targeted Ruff. Trusted-candidate lookup and bounded non-shell health/capability probes remain release-owned injection points; the controller is not wired by default. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — UMRMP Batch 06: Activation API, Startup Recovery Hook & Desktop Controls (FOCUSED LOCAL AUTOMATED VALIDATION PASS)

- Added authenticated Backend endpoints for activation status, exact runtime ID/version activation and explicit rollback. Client payloads cannot supply executable paths, probe callbacks, command arguments or capability policy; responses expose only bounded installed/active runtime identities.
- Startup now calls recover() only when a release-owned controller is injected. Recovery failure is logged and blocks activation lifecycle API operations. The controller is deliberately unset by default.
- Desktop now reads the installed-runtime inventory and exposes explicit Activate and Roll back confirmations through authenticated service calls. Controls remain hidden when no release-owned controller is configured.
- Added Backend API and Desktop service regression coverage. User-reported local validation: Backend 44 passed + 11 subtests, compileall and Ruff pass; Desktop 89 tests pass; scoped analyzer has 39 info-level lints and no warnings/errors. See docs/history/VALIDATION_LOG.md. Release-owned dependency-closure resolver, bounded health/capability probes, inference routing, packaged platform acceptance and real model inference remain open.

---

## 2026-11-21 — UMRMP Batch 06: Runtime Activation, Health Check, Rollback & Recovery (FOCUSED LOCAL AUTOMATED VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

- Added registry-backed `RuntimeActivationManager` for complete installed dependency closures.
- Activation validates contained package/entrypoint paths and requires health plus capability probes before writing the active pointer.
- Added durable last-known-good pointer snapshot, atomic pointer replacement, registry active-flag reconciliation, explicit rollback and explicit recovery from corrupt/unhealthy/mismatched pointer state.
- Added focused tests for activation, capability mismatch, health failure, rollback, unhealthy-current recovery and corrupt-pointer recovery.
- Developer-reported local validation after syncing through `28f11af4d8cd0ec9a785e93181f2d7139f03df48`: **35 tests passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff reported `All checks passed!`.
- Corrected macOS canonical-path test expectations and Ruff findings in commits `b9cdc1fb1ac92b70fc5cb699f410e9ef2e88c641`, `19262eb388e884dd8853d57fbd1abbaaba262305`, `4bb8192c03fc74b7a4045b423c6430a0bf010f7f`, `273df86d0c36df2e6ede280db54a481e11b98e21`.
- **Status: PASS for focused local automated validation only.** Production probe composition, activation API/Desktop wiring, startup recovery invocation, packaged platform validation and real inference smoke test remain open.
- Contract: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; ADR-097.


---

## 2026-11-21 — UMRMP Batch 05: Runtime Downloader & Secure Installer (FOCUSED AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

- Implemented resumable candidate-bound HTTPS download, exact size/SHA-256 verification, secure bounded archive extraction, dependency-first installation, immutable version directories and atomic inactive registry publication.
- Approval now triggers fresh signed-manifest/replay/candidate validation and one-time approval consumption before installation. Decline/Defer remain non-installing; Desktop validates installed-but-inactive results.
- User-reported local validation: Backend **52/52 tests PASS**, Ruff and compileall PASS; Desktop focused tests **85/85 PASS**. Analyzer completed with no errors/warnings and 96 info-level lints using `flutter analyze --no-fatal-infos`. Formatter validation was not run.
- Focused local automated scope is validated. Packaged acquisition remains pending release-owned trust configuration and replay checkpoint provisioning. Activation, health-check, rollback and inference enablement remain Batch 06 scope.
- Contracts: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; ADR-096.

## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution (VALIDATED)

- Added a pure Backend resolver over already trust-verified Runtime Manifest v2 objects. It filters exact OS/architecture/backend/ABI targets, minimum app version and explicit capabilities.
- Candidates pin exact semantic versions and carry dependency-first required closures. Every dependency is independently checked against minimum app version and required capabilities; multiple signed versions remain separately pinned; missing or mismatched dependencies, duplicate identities, ambiguous roots and cycles fail closed.
- Candidate fingerprints bind signed manifest sequence/digest and package artifact, entrypoint, resource, dependency, capability, license and provenance metadata. Incomplete review metadata remains visible but not review-ready.
- Added focused tests, public exports, ADR-094 and `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`.
- Commits: resolver `678706c1a9e045c0dbef2cf1e71ae4b968c19c22`; tests `adadc0ae3f2dfd78c0745e6e8049ea626cc55d2e` and fixture correction `9afab3e248aa3989891a14ffc2d8fe9034859891`; exports `c80d5fd09317d00822b113e3fc3ad698de7cc6bf`; contract `38e67561d3b5454fc1a9a7efdb621622605d281f`.
- User-reported local validation: 44/44 focused tests PASS, targeted compileall PASS and targeted Ruff PASS. No install/API/Desktop/activation wiring or runtime acquisition was enabled; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — UMRMP Batch 02: Model Inspection & Runtime Compatibility

- Added engine-neutral `ModelRuntimeInspector` using approved-root inspection and bounded GGUF metadata parsing; task is an explicit input and unknown architecture/task states fail closed.
- Added immutable model capability requirements, declarative runtime capability profiles, and exact OS/architecture/backend/ABI + format/architecture/task/capability matching with structured rejection reasons.
- Safetensors and ONNX remain unsupported pending bounded metadata parsers. No runtime selection, installation, activation, execution, or app integration is enabled.
- Source/test commits: `474ab982d0c6cfbfbd9ecf276b25609c1bd00e97`, `4cc7f3957987042d6a533d374257692a10b1287b`, `c8903d86816812a5b03f594cf85fbbefebd44ee9`, regex correction `4b584993aa616f589b4c3565dbc83596c8d4b090`.
- Contract and architecture commits: `63f07c279d6e1898030d6ea32a60deba3ad7a3f9`, `c4717c55f9b10cfeb925bfd9bdc1f053bc24649c`, `22cd735295fd4f789ee9b93ec67e8ea463295399`, `6c5a5bcd8d8fb13f7f2577e2b6975f9d3af2ee4b`.
- Follow-up hardening commits: `712544a14b73e06d734d21e8f5bc704361936862`, `9882215e29aa0cfc29fb78f6811c039d996da7bd`, `a9f95ad7cbf92fd4e06b4567e58d4b9db8f2cbd4`, `e317da76cf707da9b08d55a921f2b7b17013ec0e`, `3e90d3162e2d2b14d7027a214a570d7d3b2b0ae0`, `6bec3a546edacb66fda132ef61167f75dcb61ebc`, `29b7f8b73995d0be33f8cfed243a1a5479505c43`, `c2f3ff72dc24d3cbcc481954f29848c5fe5d360c`.
- Developer-reported local validation: **20/20 focused tests PASS**, **46/46 adjacent regression tests PASS**, compileall completed without errors, and Ruff returned **All checks passed!** after the committed lint fixes. Batch 02's focused automated scope is validated; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Inline Chat message copy and edit/regenerate (FOCUSED AUTOMATED VALIDATION PASS)

- Added Copy under user and assistant text and inline Edit with Send/Cancel under eligible user turns.
- Editing truncates the persisted transcript at the selected user message, removes every later turn, and regenerates through the existing model-selection path using the retained prefix.
- Backend tests 8/8; Desktop focused tests 74/74; formatter check PASS. Analyzer reports seven info-level lints only, with no errors or warnings. Manual macOS acceptance remains pending.
- Attachment-backed and Computer Use-linked ranges are guarded to avoid losing source inputs or repeating operations. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


- Added Copy under user and assistant text and inline Edit with Send/Cancel under eligible user turns.
- Editing truncates the persisted transcript at the selected user message, removes every later turn, and regenerates through the existing model-selection path using the retained prefix.
- Attachment-backed and Computer Use-linked ranges are guarded to avoid losing source inputs or repeating operations. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Guard source-less image-edit handoff

- A structured edit handoff without a valid source image now returns localized guidance instead of displaying internal routing metadata. Commit: 2e3a265dc1af89e5b8c0f0e4a73c676b99a4287d. Validation pending.

## 2026-11-20 — Image handoff prompt wiring correction

- Attached the internal image-task handoff instruction to the ordinary local text-model inference prompt. Computer Use session registration remains unchanged. Corrected test envelope fixtures to use real line breaks. Commits: 2a6069f884edc8c8745b12a5eef4832df3dbb649 and 4262d83abf60b83a465407668cee569c0f7680ab. Local validation remains pending.

## 2026-11-20 — Recover image-generation intent after text-model routing (FOCUSED AUTOMATED VALIDATION PASS)

- Expanded Persian generation intent to recognize delivery requests such as «یک تصویر ... به من بده», without treating generic «توضیح بده» requests as generation.
- Added strict text-model handoff: only an exact internal envelope with an allowed image task and byte-for-byte original prompt may transfer to the exact image model already selected by the user. Intermediate text response is not shown; the original Chat turn is not duplicated.
- No automatic model selection/substitution, cloud fallback, provider fan-out or retry. Computer Use and text-file disclosure are excluded; edit requires a valid source image.
- Formatter check passed with 0 changed files; image-task policy tests passed **14/14**; related Chat model-router, Composer and Native Inference tests passed **98/98**; scoped analyzer reported `No issues found!`.
- Real local-model marker compliance and end-to-end image generation/edit handoff remain pending. See docs/protocols/MULTIMODAL_CHAT_CONTRACT.md Section 3.3.

## 2026-11-20 — Conversation-wide RTL/LTR alignment focused validation PASS

- Fresh isolated-worktree validation: Dart formatter check **PASS** (0 changed files), conversation timeline Widget tests **22/22 PASS**.
- Scoped analyzer reports no errors or warnings; three info-level `prefer_interpolation_to_compose_strings` lints remain at lines 949, 969 and 1568.
- The source syntax repair is validated. Manual macOS visual acceptance across Persian/English conversations and wide/narrow windows remains pending.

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

## 2026-11-20 — Particle painter source repair

- User validation exposed a truncated orphaned glass-light painter fragment and missing explicit `PointMode` import. Removed the legacy fragment and added `import 'dart:ui' show PointMode;`.
- Repair commit: `91337a9ba74818b6eeb1e2074b7fc3a23fea4a03`. Revalidation is pending; the preceding focused Flutter test run failed to compile and is not a PASS.

## 2026-11-20 — Image-generation particle morph animation and centered loading frame

- Replaced the frosted-glass drifting light with a Flutter CustomPainter implementation modeled on the supplied HTML reference: 2,000 particles transition among a sphere, torus, wave sheet and trefoil knot, with continuous 3D rotation, perspective projection and shifting blue/violet/cyan hues.
- The loading placeholder is horizontally centered in the conversation pane. The completed generated image retains the existing left-aligned transcript layout. Both states use the same 1:1 frame geometry, now capped at 380 logical pixels to match the HTML reference; Save-on-hover remains unchanged.
- Desktop source commits: `766fb705ae439980244738b070e8ddaf07385a8a`, `f036fd1793d01140260c1f696cb483e0e6c4ebb7`, `978685765bd4a769cebf3c48d96a5c7ea14cf553`, `d951cc61098c486d712cd14daf651ccbee92bd27`, `89a76391240d6636344feb4b11452a63e211c888`, `83079de7bcb8d406635fd28ab1384963aa54b00c`, `32886cf4238f791a69516b2165ce2631b526880c`, `d5599065d5ecf6b3eb789821e6eb910b66f02d80`; Widget test commit: `d11845b5f281424deac844c6a580790a8d64db7b`.
- Formatter, focused Widget tests, scoped analyzer, macOS rendering/performance and manual visual acceptance are pending. No validation PASS is claimed.

## 2026-11-20 — Lazy Chat conversation persistence
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- App startup and New Chat no longer create empty Backend conversations. They reset to an ephemeral Composer draft; the first valid submitted operation creates and binds the conversation ID.
- Backend History listing excludes empty conversation records without deleting legacy files. Added a store regression test for this visibility rule.
- Desktop commits: `d1aaef53c33759bf029d2ed0a1e065ea5842889d`, `640b866119aaae5e77fe445750087b7c9d466493`. Backend commit: `29b7a7aacda33922d618a6fc8fba049ba9eede54`. Test commit: `5e0f8237457b119ee78c8b5ea1f7253eb83f9857`. Contract: `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md`; ADR-091.

## 2026-11-20 — Correct attachment/prompt adjacency regression assertion

- Flutter reported equal adjacent layout boundaries for the pending attachment and prompt TextField (`453.0`), so the regression test's strict `<` assertion was incorrect. Changed both checks to `<=`; containment within the black prompt surface remains asserted.
- Formatter and scoped analyzer passed in the developer run; the focused widget suite must be rerun against test correction commit `f9eeff66157ff67bec05741dd5d87be52a3bd0f8`. Validation remains pending.

## 2026-11-20 — Place selected attachments inside the prompt input surface (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Moved pending image previews and other-file filename chips into the black prompt-input surface, directly above the prompt TextField. The prompt editor remains available below the attachment; the surrounding glass frame no longer hosts the selected-file preview.
- Added Widget regression coverage for image and non-image placement and prompt-field continuity. Source: `bdfa0d60603027bbd3e6cc410f62bcd114f33a2c`; test: `7e8694657d92e41495b4f5b5d8f13b5339aa707c`. Local validation is pending; see `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Generated Chat image presentation and Save As (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generated/edit result images render directly in the Chat timeline without the assistant message bubble or the “Image generated. Save it to keep it in your local image library” instruction.
- The Save icon is an overlay at the image's upper-right corner, hidden until pointer hover. It opens the native save dialog and exports the original PNG/JPEG/WebP bytes to the user-selected path. Cancelling the dialog leaves the transient asset unchanged; no filesystem path is written into Chat history.
- This is a file export, not an implicit save into the managed Chat image library. The existing backend asset ownership/retention contract is unchanged.
- Source commits: desktop/lib/main.dart 754e0cb093adc56a3de2e74d28a81ba96e55d3d0 and callback cleanup ee830566e9eb06c770326d85e955ec11aef8382b; desktop/lib/widgets/conversation_timeline.dart 7eb6d2116e5d7415387bbc27c3bf199f5563715e, key correction 867d25d55dd6fbd51470c0252971b1bf01722bdc, FilePicker API correction f7926da0b566982b762ffdb211bc2d74d5423067 and legacy diagnostic visibility correction c1890a450513154d594c7bc0c3d8f9f8f45c7bff and small-preview hover hit-area correction b6ca4a590a605fc005ac32d28830cf76959a4bb2; timeline regression test 008fa63d60e3ee62dfba8baa691f213f65106607 and legacy-message fixture correction 23d7433373f756e4d3000ad3fff12532492a5954.
- Validation: PENDING. From desktop/, run flutter test test/widgets/conversation_timeline_test.dart, dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart, and flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart. Then verify on macOS that hover reveals the icon and Save As writes the image to the chosen location.

---

## 2026-11-20 — MLX image-generation RAM-gate removal validation PASS

- Developer-local focused Backend validation after the Ruff correction: 12/12 unit tests passed; targeted `compileall` completed without errors; targeted Ruff returned `All checks passed!`.
- Validation log: `docs/history/VALIDATION_LOG.md`. Actual MLX-Gen/FLUX activation and generation/editing on the target Mac remain pending.

## 2026-11-20 — Remove fixed MLX image-generation RAM admission threshold

- Removed the hard 8 GiB available-RAM rejection from MLX-Gen activation, generation and editing. Available RAM remains reported for diagnostics but no longer blocks the request.
- Existing safety/resource controls remain: Apple Silicon and Metal checks, pinned runtime/model integrity and capability verification, one generation at a time, bounded dimensions, process timeout/cancellation and temporary-output cleanup.
- Low-memory generation may now fail inside MLX/Metal due to allocation pressure or OOM; this change does not guarantee that a selected model fits in physical memory.
- Source commit: d5430797e8fff15d0519b0be16d491326a1ef9dc. Local Backend tests, compileall and Ruff are pending.

## 2026-11-20 — Image-generation prompt intent precedence correction (FOCUSED VALIDATION PASS)

- Corrected the edit-intent matcher that misclassified `make a car picture` as image editing because the generic verb `make` was matched before the noun `picture`.
- Generation prompts such as `make a car picture`, `Create an image of a car` and `Draw a red sports car picture` now resolve to generation even when an earlier source image exists in the conversation.
- Explicit edit instructions and contextual follow-up edits with a source image remain supported.
- Source commits: classifier `a42a3b7bc0559be463ef69027c9fe2d203fda125`; regression tests `dcc80397b6697b4ce191055f22e6bb4878c9b396`.
- Developer-local validation: dedicated policy tests **12/12 PASS**; combined four-target Flutter suite **110/110 PASS**; scoped analyzer **No issues found!**. Actual MLX-Gen/FLUX runtime generation, editing, asset lifecycle and macOS visual QA remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-edit intent and source-image continuity correction (FOCUSED VALIDATION PASS)

- Chat now recognizes named-object color-change instructions (for example, `change color M to gold`) as image-edit intent instead of falling through to ordinary text/vision response handling.
- If the current prompt has no new image attachment or explicitly selected source asset, edit dispatch can reuse the latest preceding user-authored Chat message containing valid image bytes and an `image/*` media type. Assistant messages and invalid payloads are not eligible source images.
- The existing exact local image-model selection, native Edit endpoint and ChatAssetManager transient asset ownership remain the execution boundary; this change does not claim that the MLX-Gen runtime has been activated or that a real edit has succeeded.
- Source commits: policy/source lookup `cf5d3b8a6c67a7884af8fe0430c5f804bdae86df`; Chat dispatch `79105a77ff35c37cb0093af687ea3b61427cf8d`; regression tests `c7af2491a2086f24993f41bb257061fcaf9a476a`; regex correction `41506a5af6438347c878b82338673baba00b36fb`.
- Developer-local validation: dedicated policy suite **11/11 PASS**; combined four-target Flutter suite **109/109 PASS**; scoped analyzer **No issues found!**. Full FLUX runtime activation, real edit and asset lifecycle remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Focused MLX-Gen Image Provider Desktop validation PASS

- Developer-local targeted Flutter suite passed **98/98 tests** across Chat model routing, Active Providers panel and NativeInferenceService tests.
- Dart formatting was applied to seven targeted Desktop files; the repeated check-only formatter command passed with **0 files changed**.
- Scoped Flutter analyzer completed with **0 errors and 38 info-level style lints**; this is not a zero-issue analyzer result.
- Focused Backend validation remains 15/15 tests, compileall and Ruff PASS. Real Apple Silicon MLX-Gen activation, Generate/Edit, asset lifecycle and macOS visual QA remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Developer-local Backend validation PASS

- Developer ran the focused MLX-Gen image Provider Backend suite locally: 15/15 unittest cases passed; `compileall` completed without errors; Ruff reported “All checks passed!”.
- Desktop Flutter tests, Dart formatting check and Flutter analyzer remain pending. Apple Silicon runtime generation/editing and asset lifecycle acceptance are still separate gates.
- Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Active Image Provider interaction polish (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The Add Image Provider dialog now excludes already-registered models, preventing duplicate-add conflicts. Toggling a selected image Provider refreshes its runtime verification detail.
- Source commits: `136ed072b428ab516db435ee3742aa3455257dcb`, `8d7708d1a50d00d8fd02d71c323cceba53844329`, `6381be37057f087d86b8e690821f1d9ceb4696a8`.
- Local Backend/Flutter validation remains pending.

---

## 2026-11-20 — Typed Provider identity validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The persisted image Provider store now validates the deterministic Provider ID and LocalModelRef-compatible model ID grammar before loading or saving records. Invalid registry identities fail closed.
- Source commit: `e98792452a67149f22a34198564d7c2f5463c6b1`. Local Backend and Desktop validation remain pending.

---

## 2026-11-20 — Final fingerprint-state inventory hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Chat inventory now marks an image Provider executable only when the stored enabled state, exact current runtime/model fingerprints and VERIFIED capability-registry evidence all match.
- Active Providers can inspect disabled image Providers; the panel displays whether runtime evidence is currently verified or requires revalidation.
- Desktop service tests cover image Provider list/add/enable/remove; Provider panel and Chat specialty Widget tests cover status and selection presentation.
- Latest source commits: inventory evidence check `0ea334c7fd00310415daa1526e45f47f59eb53dd`; Desktop service client `cf2f8bbe8a76349ded162b8a05219fdeb09538b2`; Active Providers detail/status `b81993fe319b6c1fce78431073d9807416e6328c`; provider panel interaction `a7906d2ad13a14c0e0c707e99389143ab3665411`; Native service lifecycle tests `9d49f8b7d4f21778f8acc55d44bda80d4a8c05bf`; Provider panel tests `83b79816fad6fcc38216c9a43a84be8cba69e52c`; Chat model test `15bb557d2fec8da13ff1251debb203061cfbd278`.
- Local validation remains pending; no PASS is claimed.

---

## 2026-11-20 — Image Provider execution-time enforcement and Desktop lifecycle coverage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generate/Edit now check an existing typed Provider record at execution time. Disabled Providers cannot continue running after first capability verification; only the declared first-generation probe is allowed while a new Provider is disabled.
- Existing Provider execution requires exact runtime/model fingerprints. Stale fingerprint bindings are rejected; they are never silently rebound. Inventory exposes runtime verification only when enabled state, exact fingerprints and VERIFIED capability evidence agree.
- Added Backend tests for disabled-provider execution and fingerprint mismatch, plus Desktop service tests for list/add/enable/remove and a Provider panel Widget test for Enable/Remove actions.
- Follow-up source commits: Backend execution guard `a4a5ef925f4efdd624d4adbaa2291861fd8b53d5`; Backend execution tests `7da451c8103592ba2dc4c81face6df37fa0ccc1b`; Desktop Provider service repair `dcfd055b557559b2ea15da2ce3b1413f8e3b54a6`; Desktop Provider panel completion `f4dccf8603914f339c0202211e702f505b4e6862`; Desktop Provider UI/runtime status `b81993fe319b6c1fce78431073d9807416e6328c`; Desktop service tests `9d49f8b7d4f21778f8acc55d44bda80d4a8c05bf`; Provider panel tests `83b79816fad6fcc38216c9a43a84be8cba69e52c`.
- Local validation remains pending; no PASS is claimed.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a persistent, typed image Provider registry separate from generic ProviderRegistry/ProviderFactory. It stores model/runtime identity, pinned revision and exact fingerprints without storing arbitrary model paths.
- Added authenticated add/list/enable/disable/remove endpoints. Provider creation requires a downloaded pinned artifact and matching live activation; new records start disabled. Enabling requires VERIFIED capability evidence for the same runtime/model fingerprint pair.
- Active Providers now exposes a dedicated MLX-Gen add flow and enable/disable/remove actions. These actions never route through generic HTTP/Ollama and removal never deletes model artifacts.
- Chat Add Model displays Image Generation Provider state and keeps its assignment independent from Text and Vision. Removing the Chat model chip does not disable the Active Provider. Disabled verified image Providers are excluded from executable Chat selection; declared first-generation verification remains available.
- Generate/Edit continue to use the existing MLX-Gen adapter, fingerprint checks and ChatAssetManager asset lifecycle.
- Source commits: Backend store `0735b98fdc311dde64b36e2df72c30d6a4ad9035`; Backend API final correction `044bdbb71445f37e791b0385c07adffe70fcb76c`; Backend tests `c005f5a946354c68af7b79a77410e0fdff26c132`, `ce3aa6b0c94c4be95333614ffe562b2dd987cdb1`; Desktop Provider service `23827bc58aa580857856ae10e7ccb34249e81de6`; Active Providers panel `ef61452895955159e79a6f9d5f5b5c5b4f841657`; Chat inventory `4688510c5ca51812dae9b245d0eba6bfd97dd982`; Chat picker `7c0a9cda6c16194b4fd98eb11276d9acdc26e168`; Widget regression `15bb557d2fec8da13ff1251debb203061cfbd278`.
- Local Backend/Flutter validation, formatter/analyzer and real Apple Silicon runtime acceptance remain pending. No PASS is claimed.

---

## 2026-11-20 — Recognize FLUX.2 Klein Diffusers folder structure (FOCUSED BACKEND VALIDATION PASS)

- Local image-folder discovery accepts the exact FLUX.2 Klein Diffusers layout (`model_index.json` + `transformer/config.json`) alongside the existing root-`config.json` layout. It validates the declared pipeline/transformer classes and requires non-empty safetensors weights.
- A follow-up fix removed the premature root-`config.json` precondition that prevented Diffusers-layout validation from running. Source commit: `720b07e656ab848091826c7c7c6b7bc61b3a2116`.
- Developer-local focused Backend suite passed **24/24 tests**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See `docs/history/VALIDATION_LOG.md`.
- Discovery remains metadata-only: the candidate stays runtime-unverified and generation-disabled until the pinned MLX-Gen capability probe succeeds. Actual model inventory response, activation, image generation/editing and asset lifecycle remain unverified.

## 2026-11-20 — Local Provider specialty inventory validation

- Resolved the lazy-sidebar viewport test issue. The focused Provider panel Widget suite now passes 11/11 after the test scrolls back to the Image specialty before selecting it. Three touched Desktop files were formatted; the formatter verification reports zero changes. Scoped analyzer completed with two non-blocking info-level curly-brace style findings.

## 2026-11-20 — Specialty inventory Widget viewport regression follow-up

- The first test correction scrolled down to the Unclassified item but left the ListView at the bottom; the test then attempted to tap the Image specialty while it was off-screen. Updated the test to scroll back to the top before selecting the Image specialty and its inventory item.
- Follow-up test correction commit: `81b29ca56b85b6a8ea05fadbde1310840a3b9072`. Developer-local rerun is pending.

## 2026-11-20 — Scroll specialty inventory in unclassified-model Widget regression

- Corrected the local Provider specialty Widget test to scroll its specialty ListView before tapping the final Unclassified local models item. The UI correctly virtualizes off-screen ListView children; the prior test attempted to find an item before it had been built.
- Test correction commit: `72477562ecb9232bb399a1edbf85f03f115d4111`. Developer-local rerun is pending.

## 2026-11-20 — Preserve specialty metadata for imported local packages

- Corrected read-only specialty annotation so imported package inventory rows, which are identified by `package_id`, receive the same `detected_capabilities` metadata as manually copied folders identified by `model_id`.
- No Provider registration or runtime activation behavior changed. Ruff import-section spacing was normalized in the same source correction.
- Source commit: `9110ea80424ae6c750c056a355b69dd343086838`. Developer-local rerun is pending.

## 2026-11-19 — Unified local-model inventory validation corrections

- Corrected the manually copied model-folder regression to compare canonical resolved paths on macOS.
- Fixed the new Local Provider reconciliation module's module-docstring/import separation and removed the obsolete standalone image-model inventory section after the UI was unified.
- Source/test commits: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7, 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6, a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53.
- Developer-reported initial focused Flutter test passed 10/10. Backend suite had 85/86 passing; the path assertion was corrected. Ruff reported 26 findings and Dart formatter reported three files needing formatting. Post-correction validation remains pending; no clean lint/format or complete Backend PASS is claimed.

## 2026-11-19 — Refresh downloaded image-model inventory when opening Chat Add Model

- Fixed stale image-model inventory in the Chat picker: Add Model now refreshes Providers and the downloaded local image-generation inventory before constructing the selection dialog, then passes the newly returned image-model list into the dialog.
- Added a Widget regression for the refresh callback and visibility of a refreshed FLUX-like folder model in Image generation & editing. The test harness uses a desktop-sized viewport so the specialty sidebar item is in the dialog's visible hit-test area.
- Developer-local command `flutter test test/screens/agent_home_provider_selector_test.dart` passed **12/12 tests** on commit `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- Production source commit: `65ead926220af8958b57e4bf95298d0e478191e4`; regression/harness commits: `00faf76ae6c0b6af2fda7b6d041adc3039c4580e`, `71e504615d3a1e15ad92cca974ba43a6f7b8b974`, `9c9f76a616228a52f90b920b55d15fad438e3c3e`, `c266c3d51ba283062e4307897d7d5fa9e5fb538f` and `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- This PASS validates the focused Widget flow with a controlled fake inventory only. Actual Backend discovery of the user's FLUX folder, MLX-Gen capability activation, real generation/editing, asset save/reload and broader Desktop validation remain pending.

## 2026-11-19 — Focused Chat model/provider Flutter regression validation

- Corrected the Vision Widget regression to scope specialty-label matching to the Vision sidebar and to verify the selected-model rail's vertical position below the Composer frame, matching the actual sibling layout. The stale Composer expectation for a non-existent `chat-image-generate` control was removed in the preceding test correction.
- Developer-local four-target Flutter suite passed **93/93 tests** on `7e1791e6787eae9843f3aa75110c55ba76a46b29`.
- Scoped analyzer has 27 info-level lints (no errors/warnings); the formatter check still reports six files needing formatting. Full Desktop and real FLUX runtime acceptance remain pending.

## 2026-11-19 — Local image-folder Backend validation passes

- Developer-local focused Backend suite: **22/22 tests passed** across local image-folder discovery, MLX-Gen adapter and image-generation API tests.
- Targeted Python `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`** after the final import-spacing correction (`9db50ea6231425221a3e2855a4d968c2040e4d16`).
- Flutter validation and real Apple Silicon FLUX runtime activation/generation/editing remain separate pending gates.

## 2026-11-19 — Correct remaining Ruff I001 separator

- Removed the extra empty line between the local image-folder module's final import and `_FOLDER_ID`, matching Ruff's reported expected diff. The developer's latest run had 22/22 focused tests pass and compileall complete without reported errors, while Ruff still failed `I001`; post-correction Ruff confirmation is pending.

## 2026-11-19 — Normalize final local image-folder import spacing

- Normalized the final blank-line layout around the `__future__`, standard-library and project imports, and module constants following Ruff `I001` feedback. Local Ruff confirmation remains pending.

## 2026-11-19 — Isolate canonical-path alias test fixture and refine Ruff import layout

- Fixed the macOS canonical-path alias regression fixture to allocate its symlink parent with a dedicated temporary directory, preventing collisions with stale or concurrent `/parent-alias` entries and ensuring cleanup.
- Adjusted import-section spacing in the local image-folder resolver after Ruff continued to report `I001`. The developer's preceding run had 21/22 tests pass with the canonical-alias fixture error; Ruff remained failing. Post-correction local rerun is pending.

## 2026-11-19 — Correct local image-folder Python import grouping

- Added the required blank-line separation between the `__future__` import section and standard-library imports in `backend/agent/inference/local_image_folder.py` to address Ruff `I001`.
- Developer-reported focused Backend validation immediately before this correction passed 22/22 tests and targeted `compileall`; Ruff still reported `I001`. Post-correction Ruff and regression rerun remain pending.

## 2026-11-19 — Canonical managed model-root path correction

- Fixed local image-folder discovery and activation to operate on the resolved canonical managed model root while preserving the configured path's safe parent-directory aliases (notably macOS `/var` to `/private/var`).
- Added regression coverage for discovery and activation through a parent-path alias. The model-root directory itself and model folders/files remain protected against symlink traversal.
- This corrects the developer-reported initial focused test failure; local rerun and Ruff confirmation are pending.

## 2026-11-19 — Activate manually managed MLX image model folders

- Chat → Add Model → Image generation & editing now lists eligible direct-child model folders copied into the configured managed model root, as well as completed Hugging Face image packages.
- Backend resolves a deterministic folder identity inside the canonical model root, validates a JSON-object `config.json` and non-empty safetensors weights, and requires an explicit MLX-Gen text-to-image capability probe.
- Generate and Edit revalidate the same inventory fingerprint. Existing Hugging Face model activation remains backward-compatible. GGUF Text/Vision Provider discovery is unchanged.
- Discovery and activation do not move, rewrite or delete model files. Arbitrary formats are not implied to be supported.
- Backend/Flutter local validation and real Apple Silicon FLUX activation, generation and editing remain pending. See ADR-089 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Discover manually copied model folders

- Added read-only discovery of direct model directories under the configured managed model root and display them in Downloaded Models with a runtime-unverified status.
- Added a Downloaded Models refresh control. Discovery does not import, modify, hash, activate or enable generation for copied folders; symlinks are not followed and file scanning is capped at 20,000 entries.
- Backend/API, Desktop and regression source commits: `11ffc6ee21d20eb1158695a4271aeeec20334b4d`, `76a5a8f239347f5a20ad4d641106a7f6e09b490e`, `f99fc8406e37608080001906e9387dfe45f9a9b7`, `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`, `1802b6bd9f950056154885eff90cf99e12ac4ca5`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`.
- Local validation and manual FLUX folder visibility verification remain pending.

---

## 2026-11-20 — Correct MLX image output byte-limit lookup

- Fixed Generate and Edit to use the canonical MAX_IMAGE_BYTES constant from agent.inference.image_input instead of a nonexistent ChatAssetManager class attribute.
- Existing byte-limit enforcement, WebP fallback and ChatAssetManager quotas are unchanged.
- Source commit: 53e971f84ac9f060ebfa80e209f6764ddbc302a. Focused local validation and real generation retry are pending.

## 2026-11-20 — MLX image output-size correction focused validation

- Developer-reported focused Backend suite passed 35/35 tests; targeted compileall completed without reported errors and Ruff returned All checks passed! after source commit 53e971f84ac9f060ebfa80e209f6764ddbc302a.
- Live Backend startup was blocked because MYAGENT_LOCAL_CLIENT_TOKEN was absent from the launch shell. Real MLX-Gen generation and asset lifecycle remain pending.

## 2026-11-20 — Generated Chat image Save As focused validation

- Focused Timeline Widget tests passed 19/19; Dart formatter check passed after formatting the three targeted files.
- Scoped Flutter analyzer completed with no errors or warnings and three non-blocking interpolation style infos.
- Validation used a separate worktree; macOS hover/Save As visual and filesystem verification remain pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Remove saved-image picker from Chat Composer

- Removed the saved generated-image library button from the Composer action row and its unused picker dialog callback. Attachment input, image generation, generated-image Save As and Backend asset persistence remain unchanged.
- Added a regression assertion that the saved-image picker key is absent from the Composer. Local Flutter validation is pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Saved-image Composer picker removal validated

- Focused Agent Home Provider-selector Widget test passed 12/12; targeted Dart formatting check passed after formatting; scoped Flutter analyzer reported no issues.
- Validation ran in a separate worktree. Formatter-produced modifications remain local to that worktree and have not been committed. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — Add local diagnostics for MLX-Gen subprocess failures

- Generate/Edit subprocess failures now log the nonzero exit code and bounded stderr tail locally, while preserving stable API error codes. Source commit: `c4a5984d531de81a63ee2696e711a79d91e398da`.
- Local Backend validation and reproduction of the reported second-generation failure are pending.

## Image-generation loading presentation

- Added a branded animated square frame for active local image-generation requests in the conversation timeline.
- The placeholder and completed image share the same timeline slot and 1:1 bordered frame; completion fades the image into place. Existing Save-on-hover remains intact, and generic text-task loading is unchanged.
- Automated and manual visual validation pending.

### Image-generation loading frame follow-up

- Fixed the Dart interpolation syntax in the placeholder key and explicitly threaded the active image-generation request ID into `AgentHome`, removing out-of-scope state references. Focused Flutter validation is pending rerun.

### Image loading frame — state wiring correction

- Fixed both `AgentHome` timeline call sites to consume the passed `activeImageGenerationRequestId` and `imageProgressLabel` instead of referencing parent-State-only variables. User-reported focused widget suite passed 20 tests, but analyzer found four scope errors; analyzer and formatter must be rerun against this correction.

### Image generation loading frame — automated validation result

- Focused timeline widget tests passed **20/20** and the Dart formatting check passed (0 changed files after formatting). Flutter analysis reports no errors or warnings; three non-blocking info-level interpolation lints remain. Manual macOS visual acceptance remains pending.

## 2026-11-20 — Simplify image-generation loading animation

- Replaced the busy orbital/scanning animation with one softly blurred, theme-colored light drifting in randomized directions beneath a semi-transparent frosted-glass surface. Movement uses smooth easing and randomized medium-duration travel segments (4.6–6.8 seconds). Existing frame geometry, result replacement and Save-on-hover remain unchanged.
- Source commit: `cb034eb540405705961b76c3354c7fbc0b2550cc`; focused regression commit: `2492930a8377191e325e46b2c5cb2a1c50dd17b9`. Local validation and macOS visual acceptance pending.

## 2026-11-20 — Icon-only Copy/Edit actions in Chat

- Copy and Edit beneath message text now use icons without persistent labels; hovering each icon displays its localized tooltip. Existing clipboard and inline-edit behavior is unchanged.
- Source: `85c71ef8d4288339b889e68c60dcaf0b2c4c9677`; regression test: `d882c46b5b7d729708b3d1289822b538f76e0b3c`. Local Flutter validation and macOS hover verification are pending.

### Icon-only Chat actions — focused test result

- User-reported timeline Widget tests passed **24/24**. Scoped analysis has no errors or warnings; three non-blocking interpolation info lints remain. Formatter verification must be rerun after the two reported formatting changes, and macOS hover behavior remains pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-20 — UMRMP Batch 01: Managed Runtime Registry & Data Model

- Added a durable, typed inventory for installed runtime versions, separate from the existing inference executable resolver. Records bind the full platform target (OS, architecture, backend, ABI), package digest, signed manifest identity and candidate fingerprint.
- Registry persistence is atomic and private; it requires an existing application state root, stores only managed-root-relative package/entrypoint paths, rejects unsafe/corrupt records, and enforces at most one active version per runtime/target.
- Added focused Backend regression tests and exported the new domain types. No startup wiring, runtime acquisition, active-pointer mutation, health check, model compatibility or inference behavior was added.
- Architecture: ADR-092. Contracts: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md` and `docs/protocols/RUNTIME_REGISTRY_CONTRACT.md`.
- Source commits: `e84b2cd3520c305e458add772a007e9ac654233c`, `1da8015c0c9b2d8c68d94abd73147a3ac4c467e3`, `b124ae79d61065a85e3088747895c2888b002a34`, `46582e9bfc026a24e87e10023a8bc4bf883c90db`, `4c45cd820a88bce85b0d34863739c910710cfb35`, `b2e383fd7c241892a539fdf80a07c7ed88809a6f`; tests: `0fc8db09c01f2a6d1ae0542505823ab185557075`, `b22635ea7aeb0889598a118d40493edd93ac594b`, `a63b1162019bf26459b710d0a50188952abb3522`; exports: `74b132ab7a53e5442e31ccf99d3ca612a34e3505`.
- User-reported local validation passed: 14/14 focused tests, compileall and Ruff (`All checks passed!`). Packaged-runtime and end-to-end acquisition acceptance remain out of scope. Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog validation

- Batch 03 focused Backend validation is complete: 44/44 catalog/manifest/dependency/loader tests passed, targeted compileall succeeded, and targeted Ruff reported `All checks passed!`.
- The catalog remains a read-only resolver. Runtime download, installation, consent, activation and execution are not enabled by this batch. See `docs/history/VALIDATION_LOG.md` for commands and evidence.


## 2026-11-21 — UMRMP Batch 04: User Consent & Approval Workflow

- Added a lazy trusted v2 candidate provider and authenticated review/decision API. The provider re-fetches and verifies the signed manifest/replay state on explicit review and before recording each decision; candidate drift requires a new review.
- Added candidate-bound Approve/Decline/Defer decisions, 15-minute review/approval expiry, bounded single-use review sessions, a private atomic consent journal and one-time approval consumption.
- Active managed runtime updates require a separate confirmation dialog and explicit update-approval flag.
- Added Desktop review UI for signed manifest/package identity, target, license, dependencies, source revision and provenance.
- Approval remains consent-only: no download/install/activation path is called. The empty packaged acquisition config and unprovisioned replay state keep real candidate discovery fail-closed.
- Local focused validation: Backend 142/142 tests, compileall and Ruff PASS; Desktop service tests 83/83 PASS, formatter check 0 changed files, and macOS Runner tests 10/10 PASS. Scoped Flutter analyzer exited 1 with 2 unused-field warnings and 49 info lints; this known analyzer debt is accepted and recorded, not reported as PASS.
- Batch 04 is closed for the consent workflow scope. Packaged candidate discovery remains fail-closed until release trust configuration and the existing replay checkpoint are provisioned; runtime download/install/activation/health-check/rollback are not enabled. See ADR-095 and `docs/history/VALIDATION_LOG.md`.

### 2026-11-21 — Batch 06 trusted activation-candidate lookup bridge

Added `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` to expose only an exact candidate from the current trust-verified catalog, reusing the consent provider's shared release-config, replay-checkpoint, manifest-verification and catalog-resolution path. The focused Backend suite passed locally: 41 tests and 11 subtests; targeted compileall completed without errors; Ruff reported `All checks passed!`. The unused patch binding found by the first Ruff run was removed in commit `94b71f6d467f47605714cba8261576949adb6946`. This does not wire the activation controller into release composition or enable packaged activation/inference routing.


## 2026-11-21 — Batch 06 startup recovery validation

- The startup recovery lifecycle gate's focused local validation is now PASS after the B023 test fix in commit `894f64bc2b1be634ba8e02f2ce9f0d244be12654`: targeted Ruff passed and the five-suite pytest run passed with 44 tests plus 3 subtests.
- Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`. This is a focused validation result; Batch 06 and packaged production acceptance remain open.


## 2026-11-21 — Batch 06 Windows runtime probe supervision (SOURCE COMMITTED; VALIDATION PENDING)

- Extended the runtime probe runner with a Windows-native Job Object supervisor. The process is created suspended, assigned to a kill-on-close Job Object, then resumed; inherited handles are restricted to explicit standard streams.
- Bounded stdout/stderr reader threads preserve the 64 KiB per-stream limit and timeout contract. Remaining descendants are terminated after the primary process exits so inherited pipe handles cannot hold the probe open.
- Added cross-platform dispatch coverage and Windows-only integration tests for normal output, timeout, output overflow and descendant cleanup. No OS sandbox or CPU/memory quota is claimed.
- Source, test, ADR and contract commits plus required local commands are recorded in `docs/history/VALIDATION_LOG.md`. Local validation is pending; Windows-native integration still requires a Windows host.


## 2026-11-21 — Windows runtime probe supervision: validation-driven corrections

- Corrected the Windows dispatch regression so it patches the already imported Windows supervisor rather than resolving a lazy module path while the shared os.name value is patched.
- Corrected the Windows runner lazy-import formatting, Windows module import ordering, and process cleanup conditional.
- Source commits: e637da66ae88f0233ece2e4b3556948c6b41e2b9, 1529044c0cc17df1afae2c728d0c844886cbf328, d92186acdfaaf32a08d8b0ff32dec77a07ac669a, daf1a221996b911fe4cb2453c3f5f122448a7dbb.
- Corrected local validation remains pending; see docs/history/VALIDATION_LOG.md.


## 2026-11-21 — Windows runtime probe import-order correction

- Follow-up macOS validation confirmed 10 focused tests passed, 4 Windows-native tests skipped, and compileall completed; Ruff exposed one remaining I001 import-order issue.
- Corrected the Windows module import ordering in commit `e66f308ca4eacbc81a80d3406e47a67f031307b3`. Final Ruff rerun remains pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — Windows runtime probe supervision: macOS validation

- Focused macOS validation passed against source commit `0525dd1f7d82c4ef2fcb37af193172e691f1a0fa`: 10 tests passed, 4 Windows-native tests skipped; targeted compileall completed without errors; Ruff reported `All checks passed!`.
- Windows-native Job Object integration remains pending a Windows host. This result does not claim OS sandboxing, CPU/memory quotas, full Batch 06 completion or packaged production acceptance. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-21 — Windows compatibility deferred until macOS product acceptance

- macOS remains the primary implementation and acceptance platform. The committed Windows runtime-probe supervisor and tests are preserved; the macOS POSIX/dispatch slice is locally validated (10 passed, 4 Windows-native tests skipped; targeted compileall and Ruff passed).
- Windows-native Job Object integration remains unvalidated because no Windows host is available. This does not block macOS implementation and does not establish full Windows compatibility.
- A dedicated numbered Windows compatibility phase will be defined only after the complete macOS product scope and applicable acceptance gates are complete, following a fresh repository/architecture/contract audit. Until then this is a deferred roadmap candidate, not an active phase. See `docs/roadmap/ROADMAP.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-22 — UMRMP Batch 06: durable Registry publication and ambiguous installer recovery validated

- Focused macOS validation passed: **59 tests + 11 subtests** across Runtime Registry, Manifest v2 Installer and Activation; targeted compileall and Ruff passed; `git diff --check` was clean.
- The activation fsync-failure regression expectation was corrected to include the durable Registry synchronization performed during pointer recovery. Test correction commit: `eb8a41a149b38982ec06f2718058fcc3f6c57bc2`.
- This is a focused local validation result only. POSIX Registry directory-entry durability is improved, but Windows durability, whole-package power-loss guarantees, external writers, packaged acceptance and full Batch 06 remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 Runtime Probe nested package-path symlink hardening

- Recorded developer-reported macOS focused validation for the callback resolver's nested package-directory symlink regression: 14 passed, 2 subtests passed; targeted compileall completed without reported errors; Ruff passed.
- Evidence is limited to `tests/test_runtime_probe_callbacks.py` and its targeted compile/lint scope. Windows-native, release provisioning, packaged Runtime and real inference acceptance remain open; Batch 06 is not complete.


## 2026-11-22 — Batch 06 RuntimeProbePolicy environment validation

- RuntimeProbePolicy now independently enforces the signed environment allowlist and runner-aligned value/aggregate byte limits, strict UTF-8 encodability and NUL rejection.
- Added regressions for unsupported keys, NUL/invalid UTF-8 values, oversized individual values and aggregate overflow.
- Source: 62fa5aa1f6364773677489ad81a226ab191f435c, b4b9f10c25fbb56ee6cc677924f22ec9cd879aee; tests: aebd1bc90b378ed8eb6c4d351db93bc5f78ea6fb, e1f3153faa1253f9efea80f0143d53f4dcd262ed.
- Local validation is pending; Batch 06 remains open.


## 2026-11-22 — Batch 06 RuntimeProbePolicy direct argument-vector hardening

- RuntimeProbePolicy now validates direct construction of health/capability argument vectors against the RuntimeProbeRunner contract: maximum argument count, non-empty strings, NUL rejection, strict UTF-8 encodability, per-argument byte limit and aggregate byte limit.
- The runner retains independent final validation immediately before process execution.
- Added regressions for NUL-containing arguments, invalid Unicode surrogate input and vector size/count constraints.
- Source: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; tests: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`; Ruff correction: `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`.
- Developer-reported focused macOS validation: 18 passed, 11 subtests passed; targeted compileall passed; targeted Ruff passed. This does not close Windows-native, release provisioning, packaged Runtime or real inference acceptance. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 RuntimeProbePolicy timeout validation hardening

- Direct `RuntimeProbePolicy` construction now rejects NaN and infinite timeout values and maps unrepresentably large numeric values to `RuntimeProbePolicyError` rather than exposing a raw conversion exception.
- Added a regression covering NaN, positive infinity, negative infinity and a very large integer timeout.
- Source: `7a19fc8f66908e2a549cd101d7db1a61f11e0fca`; test: `dd4bb2ca8396379441247daabe9da8a7d2381930`.
- Developer-reported focused macOS validation: 19 passed, 15 subtests passed; targeted compileall completed without reported errors; targeted Ruff passed. Windows-native, release provisioning, packaged Runtime and real inference acceptance remain open. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-22 — Batch 06 release startup composition integration validated

- Developer-reported focused macOS validation: **92 passed, 22 subtests passed in 3.57s** across Runtime Activation, probe callbacks, consent provider and Backend lifespan tests.
- Targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**.
- Startup exception handling was narrowed to expected release-composition failures, and lifespan tests now use flattened context managers. Commits: `d52a6f6ef30528c8170b7d3c4c188b15a83b3d7a`, `4dccb6892955c91fef1dd413c51d1ac3bbf6b8f7`.
- This validates the focused macOS integration slice only. Production trust/replay provisioning, signed Runtime probe policy/artifacts, Windows-native acceptance, packaged lifecycle and real inference remain open; Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-22 — Batch 06 Windows-native acceptance registered for deferred execution

- Registered the existing five-test Windows Job Object integration suite in `backend/tests/test_runtime_probe_windows.py` and complementary Windows dispatch/limit-structure checks in `backend/tests/test_runtime_probe_runner.py`.
- Added exact Windows-host pytest, compileall and Ruff commands plus required OS/Python/test evidence fields to `docs/history/VALIDATION_LOG.md`.
- No Windows host is currently available; tests remain explicitly DEFERRED. macOS skips are not Windows acceptance. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 packaged release-input preflight harness

- Added a read-only preflight command for actual macOS app-bundle trust configuration, pre-existing replay checkpoint, signed manifest, exact host target, complete review metadata and candidate-bound signed probe policies.
- Added regressions for successful release-input inspection, missing signed probe policy, empty release config and missing app-state root.
- The preflight does not provision or mutate replay state, install or execute a Runtime, enable acquisition, or claim packaged inference readiness.
- Explicitly reports macOS hard memory isolation as unsupported and preserves ADR-066 bundled-engine inference separation.
- Source: `d291e809927b5fce345f628c6a9d68ee45bb3`; tests: `531384cdac231c3474e914bd8b360435579d3a06`; hardening/style follow-ups: `2b68605c35e48cc5d2433b0c9ce66dd141913d88`, `0f345eefd4c18ab1364332514c589b9eaf0d56bf`.
- Local pytest, compileall, Ruff and diff validation are pending. This does not close Batch 06.

- Follow-up import-order cleanup: `32b0fba84a4ce9b0d76e0b0cca5ada9228f7ae7f`. Local validation remains pending.

- Tightened the preflight evidence boundary: reports only `release_policy_inputs_verified`, explicitly discloses that app-bundle code signature, artifact bytes and actual probe execution are not checked, and rejects symlinked `Contents` resources. Source: `c6a0c63c52d8b9887081b025770784038ffd7756`; regression: `1ce36a60580e2fa5b4f2dd87107d27628e9fd79c`. Validation remains pending.

- Formatting follow-ups for preflight source/tests: `fdf9f1e90f20e814d4fb69f12fcb8ada5ecd56a6`, `c8a82f72ddf5828ef6c696fcd71d49aa2f39e367`. No validation PASS is claimed.


### 2026-11-22 — Batch 06 preflight validation-driven correction

- Corrected release-config/app-state validation order and macOS canonical-path handling after the developer's local run exposed three failing tests.
- Corrected the three Ruff findings in the preflight script/test (unused shebang, dynamic default sentinel, nested context managers).
- Source/test commits: `7dbea02e075ba9d889180f41597023f41c738227`, `0404de306f01b067dcfd2988ec84831a487b9afd`, `629e99c39eaa86e3c79b38f93d91412693dcd7ed`, `6beb2554c41d9f73b5bfdf53d9a57e6b6489de89`.
- The first developer-reported run was 1 passed / 3 failed and Ruff reported 3 findings. Corrected local rerun is pending; no PASS is claimed. Batch 06 remains OPEN.

- Follow-up test assertion now expects the canonicalized app-state path: `59942b4068661a7cb7804b2ab69a6379ac06566a`. Local rerun remains pending.


### 2026-11-22 — Batch 06 missing-state fixture isolation

- Developer's second local run: preflight tests 3 passed / 1 failed; compileall and diff-check had no reported errors; Ruff reported all checks passed.
- Remaining failure was a stale invalid-config fixture in the missing-app-state test. Updated it to mock successful config parsing so the test exercises only the missing-state boundary.
- Test commit: `f78931e750ddf7f723b63acf6fac3ab6f9d22367`. Corrected local rerun remains pending; no PASS is claimed.


## 2026-11-22 — Batch 06 packaged preflight local validation

- Developer-reported macOS run of `tests/test_runtime_batch06_preflight.py`: **4 passed in 0.05s**.
- Targeted `compileall` completed without reported errors; targeted Ruff returned **All checks passed!**; `git diff --check` reported no errors.
- This validates the focused preflight regression suite after the missing-state fixture correction. It does not close production trust/replay, signed Runtime probe/artifact, packaged lifecycle/crash-restart/rollback, Windows-native, Darwin hard memory isolation, or real inference gates. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 packaged acceptance harness

- Added fail-closed macOS app-bundle code-signature verification to the read-only release-input preflight. A valid code signature is not conflated with approved Team ID or notarization.
- Added an opt-in real-package activation/rollback exercise using the exact signed candidate and health/capability probe policies. It requires a pre-existing LKG rollback target and verifies exact restoration.
- Added a separate recovery command intended to run in a fresh process after packaged relaunch/process-interruption testing.
- Added focused unit regressions for signature failure, activation/rollback safety preconditions, exact restoration and recovery results.
- Local validation is pending. Production trust/replay inputs, actual Runtime artifacts, Windows-native/package durability, Darwin hard memory isolation and ADR-066 real inference remain open. Batch 06 remains OPEN. See `docs/history/VALIDATION_LOG.md` and `docs/protocols/RUNTIME_RELEASE_SIGNING.md`.
- Follow-up: the acceptance command is dispatched by the frozen `packaged_entrypoint.py` and explicitly included in the PyInstaller backend. Release instructions now invoke the app-bundled backend executable with `--batch06-acceptance`, rather than using source-checkout Python. Entry-point tests and local validation are pending.
## 2026-11-22 — Windows Runtime Probe aggregate memory cap

- Windows Job Objects now enforce both the existing 512 MiB per-process memory limit and a 512 MiB aggregate committed-memory limit across the supervised job/process tree.
- Added structural regressions for both limit flags and values. Local validation and Windows-native acceptance are pending; Darwin memory isolation remains unresolved. Batch 06 remains OPEN. See ADR-105 and `docs/history/VALIDATION_LOG.md`.
## 2026-11-22 — Explicit replay-checkpoint provisioning gate

- Added an opt-in packaged-backend operation to provision the initial private sequence-zero replay checkpoint from the trust domain in the signed app-bundled public trust config.
- Requires explicit confirmation, verifies app-bundle signature integrity, does not fetch manifests or modify trust roots, and refuses to overwrite existing state.
- Tests and local validation are pending. The checked-in empty config remains fail-closed; no production trust values or checkpoint were fabricated. Batch 06 remains OPEN.
## 2026-11-22 — ADR-066 bundled llama.cpp real-inference smoke gate

- Added a packaged acceptance operation that verifies the bundled llama.cpp binary's signature, digest, size, architecture and release inventory, then performs actual GGUF text generation with an explicitly supplied local model.
- The report records response length and digest without logging model output. The operation is independent of UMRMP trust/replay provisioning and does not change routing.
- Local validation and real package/model execution are pending. This proves only llama.cpp text generation, not the complete four-engine/vision inference gate. Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Runtime Management entry point and model-download handoff (SOURCE COMMITTED; VALIDATION PENDING)

- Added a dedicated Runtime Management navigation destination in Local AI Setup; it reuses the existing consent, installed inventory, activation and rollback controls.
- Completed GGUF artifact/package downloads and local model imports now hand off to Runtime Management with contextual guidance. MLX image packages disclose the MLX-Gen 0.38.0 dependency and current UMRMP integration gap.
- No trust configuration, replay state, runtime catalog or installer policy was fabricated or weakened. Model-specific compatibility resolution and automatic managed Runtime installation remain open.
- Desktop local formatting, focused Flutter tests and analyzer validation are pending. No validation PASS is claimed.

## 2026-11-22 — UMRMP Batch 07/08 Integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Connected candidate-bound approval to a durable RuntimeInstallOperationManager API with operation ID, latest/by-ID status, progress and cancellation.
- Added explicit model compatibility API and signed Manifest v2 model_compatibility profiles bound into candidate fingerprints. Installable candidates also require signed health/capability probes across the full dependency closure; manifest draft tooling accepts explicit probe declarations.
- Bound model-specific candidate review to managed model ID, explicit task and exact signed candidate identity.
- Added Flutter model compatibility selection/gating and runtime install progress/recovery/cancellation UI.
- Added focused Backend and Desktop regression tests. Local execution remains pending; no PASS is claimed.
- Live acquisition remains fail-closed while release-owned trust config is {}, and real signed manifest/profile/artifact/replay inputs are absent.


## 2026-11-23 — UMRMP focused Ruff validation

- Recorded developer-reported local Ruff validation for the 14-file Batch 07/08 Backend scope: `All checks passed!`.
- The result is lint-only; Python tests/compileall and Desktop validation remain pending. No Batch 06/07/08 operational acceptance is implied.
- Detailed command scope and evidence boundary: `docs/history/VALIDATION_LOG.md`.

## 2026-11-23 — UMRMP focused Backend and Desktop validation

- Developer-reported local Backend validation: targeted Ruff passed on the 14-file scope; seven focused unittest modules passed **151 tests**.
- Developer-reported local Desktop validation: focused native inference service suite passed **92 tests**; Dart formatter reported **0 changed files** across three files; targeted Flutter analyzer completed with **64 info-level diagnostics** and no reported warning/error diagnostics.
- A SQLite `ResourceWarning` for an unclosed connection appeared during one passing Backend test and remains a cleanup item.
- These results are focused validation evidence only. No full Batch 06/07/08 operational acceptance, packaged signed Runtime lifecycle, or real inference acceptance is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-23 — UMRMP open-world model requirement discovery (SOURCE COMMITTED; VALIDATION PENDING)

- Recorded ADR-107 and amended the normative UMRMP contract: model specialties, tasks, formats and Runtime engines are open/extensible identifiers, not a product allowlist.
- Backend model task and format identifiers now accept validated extension values. ModelInspector recognizes normalized file-extension identifiers; trusted ModelFormatInspector adapters can be injected and registered by application composition.
- Removed fixed task restrictions from the model compatibility API and Desktop service, and removed the former built-in format/task allowlists from signed Runtime Manifest v2 model_compatibility parsing.
- Added regression source for custom task IDs, an injected custom-format inspector and signed diffusers/video_generation compatibility declarations.
- Validation has not been executed by the assistant. Developer-local focused tests, compileall, Ruff, Flutter analysis and diff checks remain pending. This source slice does not complete generic downloaded-model inventory, default non-GGUF adapters, automatic post-download readiness handoff or end-to-end model-to-inference routing. Batch 08 remains OPEN.

Implementation commit range (directly on main): `75d871ba66b7866e482bc4dd965dd0fa0e0f669a` through `3d67353a8a2223323449a86271b0017d4e5643e4`. No branch was created. The source changes are committed, but no local test/analysis/format command was executed as part of this work.

## 2026-11-23 — UMRMP generic download-to-inference flow (SOURCE COMMITTED; VALIDATION PENDING)

- Expanded Hugging Face Discovery to unfiltered model search; removed heuristic task inference from model names/tags and made specialty labels source-metadata driven.
- Added revision-pinned generic model package file manifests for non-GGUF models, server-side metadata review, bounded pipeline/architecture metadata persistence in durable download tasks and atomic completion markers.
- Extended managed model inventory and model-scoped compatibility to generic package identities; task metadata is resolved automatically from the pinned source revision when available.
- Added bounded Safetensors header/config inspection alongside the existing GGUF parser.
- Removed the remaining fixed task allowlist from Runtime consent review. Runtime acquisition capabilities now derive from trusted registered inference adapters.
- Added adapter-aware candidate filtering, explicit model readiness state, generic managed inference dispatch, and a Desktop inference action gated on the exact active Runtime.
- Desktop now routes completed generic packages to Runtime Management, checks compatibility automatically when task metadata is present, and rechecks after Runtime activation/rollback.
- Added/updated Backend and Desktop regression source for generic package metadata, inventory, dynamic tasks, Safetensors inspection, adapter capability registration, consent review and managed inference dispatch.
- Current concrete baseline remains GGUF + Safetensors inspection and GGUF text generation via `llama.cpp-cli`; Safetensors has no inference adapter. Other formats/tasks/engines require their own trusted inspectors and signed Runtime adapter support. This is not universal arbitrary-model execution.
- No tests, compileall, Ruff, Dart format or Flutter analysis were executed by the assistant for this latest batch. Prior developer-reported PASS results apply to the earlier commit range only. Batch 08 remains OPEN.

## 2026-11-23 — UMRMP generic package artifact and task binding hardening (SOURCE COMMITTED; VALIDATION PENDING)

- Generic package inventory no longer chooses the largest file as a primary model artifact. It selects a verified-size GGUF or Safetensors artifact only when a single supported weight format is present; selection within that format is deterministic.
- Packages without a supported/unambiguous weight artifact remain visible but have no runnable path. Compatibility returns an incomplete state; consent review and inference fail closed.
- Pinned pipeline task metadata is authoritative. Desktop preserves hyphenated task identifiers; Backend rejects client task overrides that conflict with the pinned source task.
- Added Backend regressions for oversized config-vs-weight selection, unsupported metadata-only packages, incomplete readiness and task-source mismatch; added a Desktop service regression for hyphenated task preservation.
- Source commits: d3c7983f22bcf1cf14da6e3e88f78e7f446f2b6c, 15f157b38c46049259a88f58194b90f9be58790e, 2a2193ccf78f744d17f6c7b0b311b77577045b8b, 6ba6b9451d508a9fa79257c44956460261a10476, 4fe0616706fcaf3ab4bd191b1a1c39a85d65c198, 85e64c0f9b5ad5c6fb22c2f9768dadf33cd5c7b9, 92731e170ba4850acd97ab754847ac137629d482, 9ffbd8c385fbf685c3663c69dd2b4c274b973491.
- The only registered managed inference adapter remains llama.cpp-cli for GGUF text_generation. Safetensors inspection is not Safetensors inference support. Signed release trust/replay/probe inputs and real runtime artifacts remain required.
- No local tests, compileall, Ruff, Dart format or Flutter analysis have been executed for this batch. Batch 08 remains OPEN.

- Follow-up hardening: malformed pinned task metadata now fails closed in compatibility, runtime review and inference. Source commits: e808e2f4e086332511331c426e3186f203fea163, 1fc782e9e7db1b369fc3fc3354a215160ad30131. Validation remains pending.


## 2026-11-23 — ADR-107 generic model flow focused validation

- Developer-reported local Backend validation: **227/227 focused unittest tests passed**, targeted compileall over 23 files completed without errors, and Ruff passed on 15 files.
- Developer-reported local Desktop validation: model presentation tests **15/15 PASS**, native inference service tests **95/95 PASS**, Dart formatter check **4 files / 0 changed** after formatting, and Flutter analysis **69 infos / 0 warnings / 0 errors**.
- The validation applies to the focused source/regression scope at `425ade9e4e5aedf37f23aaf51e3cdc5172294862`. Formatter-only local changes were not committed; unrelated local Backend data was excluded.
- This is focused validation, not operational acceptance. Production signed trust/replay inputs, real Runtime artifacts and lifecycle, platform isolation acceptance, non-GGUF inference adapters and packaged end-to-end inference remain open. ADR-107 source regression validation is PASS; Batch 08 remains OPEN.


## 2026-11-23 — Independent Model/Runtime Storage recovery alias correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer-reported focused Backend validation ran 52 tests: 49 passed, with two startup-recovery errors and one fsync fault-injection test failure. The exact failing tests and root causes are recorded in docs/history/VALIDATION_LOG.md.
- Corrected recovery to canonicalize existing storage roots consistently with installer initialization while retaining final-root symlink/type rejection. Updated the fsync fault-injection test to compare canonical filesystem paths.
- Local revalidation and Ruff results are pending. This is not a PASS and does not establish packaged Runtime installation or end-to-end acceptance.


## 2026-11-23 — Independent Model/Runtime Storage Backend tests pass; Ruff import cleanup (SOURCE COMMITTED; RUFF RECHECK PENDING)

- Developer-reported focused Backend suite passed **52/52 tests** after the runtime recovery path-alias correction.
- Ruff then reported a single I001 import-format issue in runtime_bootstrap.py; the import was reformatted without behavioral changes.
- Ruff recheck and Desktop validation remain pending. Full Runtime acquisition/activation/model inference acceptance remains separate and OPEN.


## 2026-11-23 — Independent Model/Runtime Storage Desktop partial validation (FORMAT GATE PENDING)

- Developer-reported Backend Ruff recheck passed.
- Developer-reported Desktop service test passed: 96 tests.
- Dart format check reported that all three target files would change. Since output was suppressed with `--output=none`, no source files were rewritten; formatting remains pending.
- Flutter analyze printed 56 info-level diagnostics and no warning/error diagnostics in the supplied output; the process exit status was not separately captured.
- Do not mark Desktop validation fully PASS until formatting is applied and rechecked. Full Runtime E2E remains separate and OPEN.


## 2026-11-23 — Validation scope decision

Developer confirmed Dart formatting is not required for this batch. No format-only changes will be made. The format-check differences and 56 Flutter analyzer info-level suggestions are accepted as non-blocking. Backend focused tests (52/52), Backend Ruff, and Desktop service tests (96/96) are developer-reported PASS. Full managed Runtime E2E remains OPEN.


## 2026-11-24 — Repair duplicated Native Inference screen class body (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Desktop analyzer report exposed a malformed splice in `native_inference_screen.dart`: a byte-for-byte duplicate of 3,914 source lines had been inserted between the Runtime Discovery search method and its continuation. The duplicate also contained a second `NativeInferenceScreenState` method body and a misplaced duplicate painter declaration, prematurely closing the State class. The repair removes only that exact duplicate block, restores the split task-slug regular expression using the Backend's `[a-z][a-z0-9._-]{0,127}` contract, and leaves one canonical copy of each method and painter. No model/runtime behavior is intentionally changed.

Developer-reported Flutter analysis failed before this correction with cascading scope errors and duplicate declarations. Re-run focused Flutter tests and targeted `flutter analyze`; no local validation PASS is claimed for this correction.


## 2026-11-24 — Runtime Discovery method continuation correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The prior splice repair removed the duplicate class body but left the Runtime Discovery method's split expression incomplete. This follow-up restores the complete task-slug validation, conditional assignment, source-status update and `setState` closure. The remaining class body is retained once. Local Flutter analyzer and focused test results are still pending.


## 2026-11-24 — Remove residual duplicate task assignment (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Final source inspection found one residual duplicated assignment in the reconstructed Runtime Discovery method. The duplicate line is removed; the method now has a single task assignment followed by the anchored task-slug check, source-status update, and complete async error/finally handling. Local Flutter validation remains pending.


## 2026-11-24 — Fix Runtime Discovery const-expression compile errors (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Desktop validation after the Native Inference screen splice repair found three compile-time const-expression issues in `discovery_runtime_section.dart`: interpolated managed-model metadata was placed inside a const widget subtree; `OutlinedButton.icon` was incorrectly invoked as const; and a conditional `widget.task` expression was placed inside a const Text. Removed only those invalid const qualifiers while retaining const on static child values. Existing focused widget coverage exercises upstream results with managed model metadata and unknown task. Developer-reported service suite reached 100 passing tests, but both focused test files failed to load because the shared screen dependency did not compile. Targeted analyzer reported 2 errors and 63 info-level lints. Re-run analyzer and both focused Flutter test files after pulling; no Desktop PASS is claimed.


## 2026-11-24 — Universal Runtime Discovery focused Backend validation closed

- Developer-reported Ruff check passed for the five targeted Runtime Discovery/API source and test files.
- Developer-reported focused unittest suite passed **10/10**.
- Developer-reported targeted compileall completed without diagnostics.
- This closes the focused Backend validation gate for the current Runtime Discovery implementation. It does not claim generic Runtime installation, signed artifact acceptance, activation, readiness or end-to-end inference; those remain open.


## 2026-11-24 — Add read-only GitHub latest Release asset discovery (VALIDATION PENDING)

- Added a local API for latest stable Release metadata for exact official upstream repositories.
- Returns bounded release identity and asset metadata; filters asset URLs to HTTPS github.com release-download paths belonging to the exact repository.
- Publisher-provided SHA-256 is explicitly unverified; asset OS/architecture remains not assessed.
- No download, execution, installability, trust promotion or managed Runtime lifecycle is enabled.
- Focused service/API regression tests added. Developer-local Ruff, unittest and compileall validation pending.


## 2026-11-24 — Fix GitHub Release asset URL userinfo filtering (VALIDATION PENDING)

The developer-reported 14/15 test run exposed that the valid GitHub asset was rejected. HTTPX represents absent URL username/password as empty strings, not `None`; checking `is not None` therefore rejected every ordinary asset URL. The URL validator now rejects non-empty `url.userinfo` instead, while preserving HTTPS/host/repository-path/port/query/fragment checks. The regression fixture now also includes a credential-bearing github.com URL and asserts that only the valid repository asset remains. Ruff, focused unit tests and compileall must be rerun locally.


## 2026-11-24 — GitHub Release metadata discovery focused Backend validation PASS

Developer-reported validation on `d7a2cb0ead5d8af9aeb69b79a3e7f96e7ba2980a`: targeted Ruff passed; Runtime Discovery service/API tests passed **15/15**; targeted compileall completed without diagnostics. This closes the focused read-only Release metadata discovery validation gate only. Artifact acquisition, verification, installer adapters and managed Runtime lifecycle remain out of scope.


## 2026-11-24 — Approve four next official Runtime targets (ROADMAP; IMPLEMENTATION PENDING)

Approved Ollama (`ollama/ollama`), whisper.cpp (`ggml-org/whisper.cpp`), OpenVINO (`openvinotoolkit/openvino`) and MLX-LM (`ml-explore/mlx-lm`) as the next Runtime targets after the existing llama.cpp baseline. Added a per-runtime adapter and acceptance roadmap. This is target selection and architecture planning only: it does not make upstream artifacts installable or close managed UMRMP installation, activation, readiness or inference. Real signed Manifest v2 packages, trust roots, replay state and signed probe policies remain required. Developer-local validation is pending because this commit changes documentation only.


## 2026-11-24 — Universal Runtime Extension Platform foundation (BATCH 1 SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Reframed Runtime support from a finite engine allowlist to a data-driven extension platform; the four previously approved engines are acceptance examples, not product limits.
- Recorded ADR-111, Runtime Extension Descriptor v1, code gap analysis and the four-batch implementation roadmap.
- Added strict bounded JSON parsing with duplicate-key/unknown-field rejection, immutable typed descriptor records, publisher/source origin validation, target-bound artifacts, digest/size limits, requirement and Runtime dependency declarations, allowlisted install operations, inference protocols and probe types.
- Added focused parser regression tests. Local Ruff, unittest and compileall validation remain pending.
- This batch does not implement remote catalog synchronization, descriptor signature verification, host/dependency resolution, generic artifact download, plugin sandboxing, UMRMP mapping or Desktop integration.
- Source commit: d3c3a50453f6018303199516ceed312967269c05.


## 2026-11-24 — Runtime Extension Platform Batch 1 validation and Batch 2 source

- Developer-reported Descriptor v1 Batch 1 validation passed: 13/13 tests, targeted Ruff passed, and targeted compileall completed without diagnostics.
- Added a Runtime-ID-independent connector registry with bounded registration/query/results, HTTPS origin policy and explicit unverified discovery state.
- Added host target/requirement evaluation and deterministic dependency-first planning, with required dependency failures/cycles failing closed and optional missing dependencies surfaced as warnings.
- Batch 2 local validation is pending. No production network connectors, signature verification, signed Extension loading, artifact download, Manifest v2 integration, installation, activation, inference or Desktop integration are claimed.

 
## 2026-11-24 — Runtime Extension Platform Batch 3 source foundation

- Added signed Extension Manifest v1 admission, strict bounded parsing, publisher-bound Ed25519 verification, dedicated extension trust-domain enforcement, signing-key and extension-ID revocation checks, and bounded WebAssembly module digest validation.
- Added explicit capability grant checks and a fail-closed sandbox dispatch boundary. No concrete WASM runtime is included; no extension execution or OS/WASM isolation acceptance is claimed.
- Added a bounded OpenAI-compatible Chat Completions adapter with configured origin allowlisting, loopback-only HTTP, disabled redirects/ambient proxies and bounded request/response resources.
- Added focused tests and `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`.
- Local validation is pending. Durable consent-backed capability grants, a concrete sandbox runtime, runtime-registry dispatch integration and Batch 4 UMRMP mapping remain open.


## Batch 3 validation-feedback corrections (SOURCE FIX COMMITTED; REVALIDATION PENDING)

- Developer-local validation identified two misplaced Extension admission regression tests under the OpenAI protocol test class; moved them into `RuntimeExtensionHostTests`, where their fixture state is initialized.
- Applied Ruff SIM117 by combining the HTTP client and streaming response async context managers into one parenthesized `async with` statement.
- No behavior or acceptance scope was expanded. Re-run targeted Ruff, the focused unittest module and compileall on the corrective HEAD. Batch 3 remains unaccepted pending local validation and the documented concrete sandbox/lifecycle integration gates.


## 2026-11-24 — Runtime Extension Host Batch 3 focused validation PASS

- Developer-reported local Ruff validation passed for `runtime_extension_host.py`, `runtime_openai_protocol.py` and `test_runtime_extension_host.py` (`All checks passed!`).
- The focused `tests.test_runtime_extension_host` suite passed **18/18**.
- Targeted `compileall` for both implementation modules completed without diagnostics.
- This validates only the listed source/test slice. A concrete WASM sandbox, real isolation evidence, durable consent-backed grants/revocations, runtime-registry dispatch and real sandbox integration tests remain open; Batch 3 is not fully accepted.


## 2026-11-24 — Add concrete Wasmtime Runtime Extension sandbox (LOCAL VALIDATION PENDING)

- Added a pinned Wasmtime 51.0.0 backend for executing admitted WebAssembly modules without linking host imports or configuring WASI.
- Added per-invocation Engine/Store/Instance, memory/table/instance limits, fuel budget and epoch-based execution interruption.
- Defined a checked Extension ABI v1 and bounded input/output memory transfers.
- Added real-WASM integration coverage for signed-host dispatch, forbidden imports, ABI validation, output bounds and fuel exhaustion.
- Local Ruff, focused tests and compileall are pending. This does not claim OS-process isolation or complete Batch 3 acceptance.


## 2026-11-24 — Wasmtime sandbox focused validation PASS

Developer-reported local validation on `d865afbdb89a5129163bea2abf2727b801619acb`: targeted Ruff passed; combined Runtime Extension Host and Wasmtime sandbox suites passed **29/29**; targeted compileall completed without diagnostics; pinned Wasmtime 51.0.0 installation succeeded. The epoch-timeout regression now deterministically triggers the watchdog, avoiding a timing race with fuel exhaustion. This closes only the focused Backend lint/unit/compile gate. OS-process isolation, durable consent/revocation, runtime-registry dispatch, Manifest v2 integration and full Batch 3 acceptance remain open.


## 2026-11-24 — Durable Runtime Extension authorization and dispatch focused validation

- Developer-reported local Ruff passed for the durable Extension runtime/state store, composition hook, inference adapter registry, FastAPI entry point and focused tests.
- The combined Runtime Extension runtime, inference adapter, Extension Host and Wasmtime sandbox suites passed **45/45**.
- Targeted compileall completed without diagnostics.
- Validation was performed locally after fast-forwarding to `c707ebf60131ee93dae7fb84655d972ca19b6639`.
- This validates the focused Backend source slice only; it does not claim full Batch 3 or end-to-end inference acceptance.


## 2026-11-24 — Release-owned Runtime Extension trust and capability-consent source

- Added a dedicated release-owned Extension trust config path from the signed macOS app bundle to Backend, with isolated external Debug trust and strict publisher/key/revocation validation.
- Added bounded signed Extension ZIP package review and authenticated approve/decline, effective-grant listing and exact-package capability-revocation APIs backed by the durable Extension State Store.
- Added a Desktop capability review panel that displays verified identity/digest, only enables the capability implemented by the current host, lists current grants and supports per-capability revocation.
- The checked-in Release trust resource remains empty by design; production trust is not enabled until reviewed public keys and publisher mappings are supplied by Release/Security owners.
- Source is committed for developer-local validation; no PASS is claimed for this batch yet.


## 2026-11-24 — Runtime Extension Discovery lint corrections

Applied the developer-reported Ruff corrections to the live Host Collector / Discovery / Requirement Resolver slice: use `collections.abc.Callable` and declare FastAPI query constraints through `Annotated` metadata to avoid B008. Source commits: `7db02e8dcfa13f9ff9fdf7e4712cf245f4b7ea65`, `c0255dfd4f98cac0e122a7cdedb064f265e1adff`. Pre-correction evidence: focused tests 30/30 PASS; Ruff failed on the two corrected findings; targeted compileall completed without diagnostics. Corrected-HEAD local revalidation remains pending.


## 2026-11-24 — Runtime Extension Discovery import sorting

Corrected the remaining Ruff I001 by placing `collections.abc.Callable` before `dataclasses.asdict` in `runtime_extension_discovery.py`. Commit: `ba3731d9b847d1740ee5697afa64a4fa3a386ec3`. Latest developer evidence before this correction: focused tests 30/30 PASS; compileall completed without diagnostics; Ruff reported only this I001. Corrected-HEAD revalidation pending.


## 2026-11-24 — Host Collector / Runtime Extension Discovery focused validation PASS

- Developer-reported targeted Backend Ruff passed for the Discovery, Resolution, API, application entry point and focused test files (`All checks passed!`).
- Focused Discovery/Resolution/API unittest suites passed **30/30**.
- Targeted `compileall -q` completed without diagnostics.
- This closes only the focused Backend lint/unit/compile gate. Official production connectors, descriptor publisher-signature verification, signed Manifest v2 mapping and installer execution, live inference dispatch, managed engine adapters, Desktop E2E and real Release trust provisioning remain open.

## 2026-11-24 — First official Runtime Extension source connector (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `OfficialLlamaCppRuntimeExtensionConnector`, registered by default in the app-owned Runtime Extension source registry.
- The connector reads only the pinned `ggml-org/llama.cpp` latest stable Release API entry from `runtime_source_catalog.json`; it uses a bounded response, rejects redirects/duplicate JSON keys, disables ambient proxy configuration, and validates release identity plus asset host/path.
- Descriptor v1 records are emitted only for supported archive assets with a valid SHA-256 digest reported by GitHub. Missing digests are omitted, never synthesized. Target matching does not infer CPU support from an accelerator-named asset.
- Added focused connector tests for descriptor parsing, unverified trust state, missing digest, query filtering, redirect rejection and duplicate JSON keys.
- This is discovery only: upstream digest metadata is not locally verified artifact integrity or publisher signature. The only source catalog entry remains llama.cpp; no additional engines, signature trust, Manifest v2 mapping or UMRMP installation are implemented in this batch.
- Developer-local Ruff, focused unittest and compileall are pending. Exact commands are in `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Official llama.cpp Runtime Extension connector (LOCAL VALIDATION PENDING)

The default Runtime Extension source registry now includes a trusted-core connector for the pinned official llama.cpp GitHub Releases source. It emits unverified Descriptor v1 records only for supported archive assets with an upstream-reported SHA-256, with bounded metadata handling, redirect/proxy restrictions, release/asset URL validation and explicit backend target markers. Focused tests cover parsing, missing digest behavior, query filtering, redirects, duplicate JSON keys and CPU/Metal classification. Ruff, focused tests and compileall must be run locally; no PASS is claimed yet.

The connector registry now supports multiple trusted-core connectors per `source_kind`, keyed by stable `connector_id`, with one aggregate result cap per source kind. Regression coverage verifies that two GitHub Release connectors can be selected together without changing the Descriptor v1 trust boundary.

## 2026-11-24 — Official llama.cpp Runtime Extension connector focused validation PASS

The developer-local focused Backend validation on commit `a8475702a09b4baf7e3695249f1ee89eb20f9050` is complete: targeted Ruff **PASS**, the combined official-source/registry/discovery/Descriptor v1/catalog unittest suite **42/42 PASS**, and targeted compileall completed without diagnostics. The only post-validation source correction was the Ruff-required removal of one excess blank line in the test import block. Discovery remains unverified and non-installable; publisher signatures, local artifact verification, Manifest v2 mapping, UMRMP lifecycle and broader integration remain open. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Publisher-bound Runtime Descriptor signature admission

- Added exact-byte detached Ed25519 verification for Descriptor v1, with bounded signature envelope parsing, strict descriptor parsing, active release-key validation, publisher binding and descriptor-ID revocation.
- Extended release-owned Extension trust configuration with optional descriptor-specific publisher bindings and revocation IDs while preserving existing config compatibility.
- Composed the descriptor trust policy into Backend app state only when explicit descriptor publisher bindings are provisioned.
- The Release trust resource remains `{}` and the current llama.cpp connector has no signed descriptor envelope; live discovery is still unverified/non-installable. No trust key was invented.
- Developer-local Ruff, focused tests and compileall are pending.

## 2026-11-24 — Runtime Extension → trusted UMRMP v2 candidate bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `RuntimeExtensionUMRMPBridge` to bind publisher-verified Descriptor v1 dependency plans to an exact candidate from the independently trust-verified current Manifest v2 catalog. No Manifest or signature is synthesized from Descriptor data.
- The bridge checks exact root identity, target, required dependency closure, per-package dependency metadata, artifact URL/SHA-256/size/archive format, supported archive-installer operations, complete review metadata and signed probe policies.
- Added measured-host plan compilation and registered source-origin/repository-pin admission to the existing discovery/source registry; the llama.cpp connector is pinned to `ggml-org/llama.cpp`.
- Added authenticated `POST /api/v1/native-inference/runtime-consent/extension-review`. It verifies a bounded signed descriptor set and creates a normal existing UMRMP consent review session. Existing decisions, durable one-time approval, install operation manager, downloader and `RuntimeManifestV2Installer` remain the only install path.
- Review does not download/install/activate. Approval remains subject to fresh signed Manifest/replay/candidate revalidation and existing installer safeguards.
- Added focused bridge tests and ADR-113. Current llama.cpp discovery still has no descriptor signature envelope and Release trust remains `{}`; live extension review therefore remains unavailable until valid release trust and signed source data are supplied.
- Local Ruff, focused unittest and compileall are pending developer-local execution. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Runtime Extension active Runtime binding and protocol invocation API

- Added authenticated `POST /api/v1/runtime-extensions/bindings` and `POST /api/v1/runtime-extensions/dispatch`.
- Binding requires the persisted exact-package protocol capability grant and the active managed Runtime identity; Runtime ID/target are derived server-side.
- Invocation re-admits the signed package and durable grants, then dispatches only through the app-owned `extension` protocol dispatcher.
- Added bounded JSON/base64/package/input validation; no caller-supplied grants, executable paths, Runtime identity or arbitrary module path is accepted.
- Hardened `bind_verified_extension` to reject inactive Runtime identities.
- Package ZIP bytes are re-supplied per call and are not persisted by these APIs. The normal managed GGUF generation route is unchanged.
- Developer-local validation confirmed: Ruff clean, 62 focused tests passed, compileall and `git diff --check` clean (2026-11-24). A real signed Extension inference smoke test and production Release trust are still outstanding.

## 2026-11-24 — Unified Model Inventory T1 validation accepted

The source-aware Hugging Face/Ollama model inventory contract and read-only aggregate inventory endpoint passed corrected-main developer-local validation: Ruff clean, 89 focused/regression tests passed, targeted compileall and `git diff --check` completed without diagnostics. The earlier Ruff import-order issue and test mock contract mismatch were corrected before this final run. T1 is accepted within its stated inventory scope; downstream compatibility, Desktop workflow, managed runtime lifecycle and real inference remain separate open work.


## 2026-11-24 — T2 source-aware Install engine entry flow (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Runtime Discovery now resolves model selections through the canonical Unified Model Inventory, covering Hugging Face-managed packages and models present only in the local Ollama daemon.
- Desktop preserves source kind, canonical source model ID, immutable/provider revision, artifact ID and canonical task; Ollama inventory is refreshed during Downloaded Models initialization and manual refresh.
- Backend rejects stale and ambiguous references, validates task consistency, and reports Ollama daemon unavailability distinctly. Unknown task/architecture remain unknown while read-only discovery continues.
- Added Backend regressions for Hugging Face and Ollama handoff, provider outage, stale identity, ambiguous revisions and task mismatch; updated Desktop service tests for source-aware query construction.
- No compatibility result, install authorization, managed installation, activation, inference or readiness is inferred. T3 remains open.
- Backend and Desktop developer-local validation is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-24 — T2 Ollama SHA-256 revision length correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer-reported Backend run passed Ruff and compileall but failed one of 30 tests: the Ollama-only Runtime Discovery request returned HTTP 422. The source contract permits `sha256:` plus 64 hexadecimal characters (71 total), while the T2 API query and Desktop validator capped revision at 64. Both bounds now accept the complete provider digest; no digest verification or trust promotion is implied. Backend and Desktop local revalidation is pending.

## 2026-11-24 — T3 Compatibility-backed Recommendation validated

- Completed source-aware compatibility recommendation integration across Backend and Desktop, preserving source kind, canonical model identity, revision, artifact ID and task.
- Corrected the Desktop Runtime Discovery request to use the existing runtime handoff revision/artifact identity fields.
- Updated widget-test expectations for the reason code rendered in both the status label and explanatory text.
- Developer-local validation on `4b48e617d312dc0803a6fcd2d0a5655491b9a485`: Backend Ruff PASS, 152 focused/regression Backend tests PASS, targeted compileall clean; Desktop focused widget/service tests PASS (119), targeted analyzer has no errors (82 info-level lints remain), and `git diff --check` PASS.
- T3 is accepted only within this focused compatibility-recommendation scope. Full application/E2E validation, actual runtime installation/activation/readiness and live inference remain separate work.

## 2026-11-24 — T4 Unified Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a Desktop service operation that composes model-scoped Legacy Runtime Discovery with measured-host Runtime Extension descriptor discovery.
- Kept the existing Legacy model context and source identity contract unchanged.
- Normalized Extension descriptors for the shared result list while retaining descriptor ID, publisher/source identity, trust state, compatibility state and requirement plan.
- Enforced the Desktop boundary: Extension records are always unverified and non-installable; Extension lookup failure is reported independently and does not discard Legacy results.
- Unified the Discovery Runtime result presentation and explicitly displays Extension provenance, trust and host compatibility.
- Added service and widget regressions for two-source composition and non-promotion of trust/installability.

Source commits: `ff78d533597a8ee2854227c7d8b65b21867ff890`, `34fc0fe2806e53473cdc7fd391f8e76262067801`, `4bdfa959a4e4d3fe077fafa041d13fe7c8750389`, `200d4652878ecbdca68c7f0048464675adc49b8e`, `f4e44d5332576b3966deb1d29fed5f54399621fa`, `d9e3da503671c38aa1793067b6201f46a01fd0fe`.

Local Flutter tests/analyzer and `git diff --check` are pending. No T4 validation PASS is claimed.

## 2026-11-24 — T5 Runtime Consent regression fixture correction

- Corrected the Runtime Consent API test Storage fixture to instantiate the real `ManagedInferenceStorage` contract with all three roots, fixing the app bootstrap import test without changing production behavior.
- Completed the source-scoped approval compatibility fixture with the signed Manifest sequence and digest required for exact installable Candidate binding; the approval-time candidate-removal regression remains intact.
- Source commit: `5a38ebf6e2d4c702cc18c5a6c4bbb3d41ba9f283`.
- Developer-local Backend revalidation is pending. No PASS is claimed; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — T5 Backend focused validation PASS

- Developer-local Backend validation on source HEAD `28982dbde`: Ruff **PASS**, focused Runtime Consent/provider/UMRMP bridge/native inference unittest suite **127/127 PASS**, and targeted `compileall` **PASS**.
- The Backend validation slice is complete. Overall T5 remains open pending Desktop Flutter tests/analyzer, root `git diff --check`, and genuine signed Release candidate evidence; no real installation/activation/readiness is claimed.
- Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-24 — Repair duplicated T5 Desktop Native Inference service

Restored `native_inference_service.dart` from the clean T4 service baseline and reapplied the T5 exact-source candidate-review method. Removed repeated/interleaved service content while preserving the T5 source selector validation and source-identity response checks. Static declaration inspection reports a single service class and no duplicate static method declarations. Commit: `ecff22273300576949a79b8ad6e0e88b2bcaeb25`. Local Dart format, Flutter tests, analyzer and root diff-check remain pending; no Desktop validation PASS is claimed.


## 2026-11-24 — T5 Desktop focused validation results

Developer-reported local results after service recovery commit `ecff22273300576949a79b8ad6e0e88b2bcaeb25`: focused Flutter tests `discovery_runtime_section_test.dart` and `native_inference_service_test.dart` passed **125/125**; targeted `flutter analyze` showed **83 info-level lint diagnostics** and no error/warning diagnostics in the supplied output; root `git diff --check` passed. Dart formatting was intentionally omitted at the developer's request. Analyzer process exit code was not supplied, so no clean analyzer PASS is claimed. Overall T5 remains OPEN pending genuine signed Release candidate evidence. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Native-only Runtime discovery catalog integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `backend/agent/inference/runtime_discovery_catalog.json`, a bounded schema-v1 catalog of nine exact official upstream Runtime repositories and their descriptive format/task metadata.
- Runtime Discovery now loads and validates official source identities from the JSON catalog instead of a Python hardcoded tuple; bounded public GitHub search remains available and unverified publishers remain explicitly untrusted.
- Removed Homebrew formula discovery from the active Runtime Discovery service and removed the Homebrew installation endpoint. Runtime discovery is native-source-only; no package manager or container engine is invoked.
- Preserved the authenticated model-scoped Desktop API and exact-repository read-only GitHub Release metadata endpoint. Release assets remain unassessed and non-installable until the existing signed UMRP v2 gates pass.
- Added ADR-118 and updated the Runtime Discovery contract. Developer-local Ruff, Backend unit tests, compileall, focused Flutter tests/analyzer and root diff-check are pending; no validation PASS is claimed.

### Native-only Runtime catalog follow-up

- Removed the obsolete Homebrew installer implementation and its dedicated tests.
- Removed the Homebrew install client, confirmation flow and discovery-card action from Desktop; Runtime discovery cards are now discovery-only and managed installation remains on the signed-candidate review path.
- Updated the Desktop service fixture to use the official GitHub Runtime identity.
- Follow-up source commits: `12925f6498993b21cb23222b3eb406488f5c5df6`, `8ccf43ffb40562fd5ebfaba15eed5aaa08ad5575`, `ec330706722ba5a4cb4351ade64c2b8ab150d2b6`, `42813f9f920500be92079eef99cec54f9e035e9c`, `f06668cc4c3b7917fab340b37783d2120b0811ff`, `35a5e97acd69d12044a3bab0addab9d09dd0acee`. Local Flutter/Backend validation remains pending.

## 2026-11-24 — Runtime catalog lint correction

- Corrected the invalid catalog source-type exception in `backend/agent/inference/runtime_discovery.py` from `RuntimeError` to `TypeError` to satisfy Ruff TRY004. Commit: `ddb8bd2087abab8ef81092ec7fc8c55ad6e9878a`. The developer's 19 focused Backend tests and `compileall` passed before this one-line correction; Ruff must be rerun after pulling the fix.

## 2026-11-24 — Native-only Runtime catalog Desktop test assertion correction

Corrected a stale Extension discovery widget-test expectation from the misspelled `UMRMP` to the canonical `UMRP` wording already rendered by the UI. No production behavior changed. Commit: `e7880b80d42a7a177e1e205154155674fefe2cfb`. Developer-local rerun of the two focused Flutter test files, targeted analyzer and root diff-check is pending.

## 2026-11-24 — Native-only Runtime catalog focused validation

Developer-local focused validation now passes: Backend Ruff and 19 tests; Desktop NativeInferenceService 115 tests and Discovery widget 10 tests; root `git diff --check`. Targeted Flutter analyzer completed with 82 info-level findings and no warning/error diagnostics in the supplied output; informational lint cleanup remains. This closes only the named focused validation scope, not real Runtime download, signed candidate review, installation, activation, readiness or inference.

## 2026-11-24 — T6 managed Runtime inference UI wiring

Added a model-specific managed inference panel to NativeInferenceScreen. It is exposed only for an active, compatibility-ready managed GGUF text-generation model and calls the existing authenticated managed inference service. Backend retains exact active-candidate and adapter checks. Added widget tests for prompt dispatch, busy-state and response/error rendering. Local Backend/Flutter validation and real signed-candidate/model smoke remain pending. See `docs/protocols/UMRMP_RUNTIME_INTEGRATION_AUDIT.md`.

T6 follow-up: the Desktop inference panel now additionally requires explicit `readiness=ready` and `inference_adapter_available=true` alongside `model_ready=true`, GGUF and `text_generation`. Source commit: `785d9f240c5ab843ca6ff8ffdeefcd23469192aa`.

## 2026-11-24 — T6 Backend validation follow-up

The developer-reported T6 Backend run exposed a missing local Wasmtime wheel at application import, a brittle finite request-state mock in the Ollama image cancellation regression, and one Ruff import-order error. Source follow-ups defer the Wasmtime sandbox import until Extension host creation, make the cancellation fixture stable across lifecycle reads, and sort imports. Commits: b0ca87c629517ad3aeb953612650d997307e2079, 37768ab254c621afad500b5a08e21dc933e1a5b8, 08cae0ae49e57b6d67a505e48f35ca760bd5791f. Local revalidation is pending; T6 remains OPEN.

## 2026-11-24 — T6 Backend validation PASS

Developer-local focused Backend validation passed: 132 pytest tests and 42 subtests, Ruff clean, compileall clean, and git diff --check clean. Desktop validation and genuine signed-runtime/real-model operational acceptance remain pending.


## 2026-11-24 — T6 managed Runtime → adapter → inference focused validation PASS

- Developer-reported Desktop focused tests passed **118/118** across `managed_runtime_inference_section_test.dart` and `native_inference_service_test.dart` on source HEAD `191ebc2d66988406fb8856993200982fbb8ad9fb`.
- Targeted `flutter analyze` completed with **79 info-level findings and no warning/error diagnostics**. These informational lints are non-blocking.
- Repository-root `git diff --check` passed with no diagnostics.
- Dart formatting was not run, per the developer's instruction; formatting is not an acceptance gate for this batch.
- Combined with the previously recorded Backend focused result (**132 tests + 42 subtests**, Ruff clean, compileall and diff-check clean), T6's focused Backend/Desktop validation is PASS.

Operational T6 acceptance remains OPEN pending genuine signed-candidate/replay provisioning, real installation and activation, signed probes, restart recovery and real model inference through the managed adapter without mocks or fallback.

## 2026-11-24 — Runtime Discovery source-origin badges (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Discovery Runtime cards now show `official source` with the green success color only for exact app-allowlisted upstream project identities.
- Community/unverified records and Runtime Extension records without verified publisher signatures show `informal source` with the orange warning color.
- The badge is presentation-only and does not promote publisher trust, release verification, compatibility, installability or the signed UMRP installation gate.
- Added a dedicated orange `MyAgentTokens.sourceInformal` design token and widget assertions for both labels/colors. Developer-local Flutter tests, targeted analyzer and root `git diff --check` remain pending; no validation PASS is claimed.

Final color-token/UI/test commits: `88080b26a5e4c9d1751608cd39135186076cf757`, `a64e8210d040c3034ed33e42fa01cbb4ec7cf9aa`, `d4af56baea2a2241fa7434c595523616b4caa001`.

Source commits: Desktop badge UI `487af5c9d5f25d92e4bd859695cb04ca08e5374a`; widget assertions `8086714d049267bb0a5c5a2a4714ac675c6d783c` and `fc70fc43c351f3024e43d838a7e6e0f0ca55c66b`. Contract/context synchronization commits: `18a51c07d7f4f9dadced7073730b621509533979`, `98fae54f2487112920c9536c5c4a2eae5f6dc28b`, `87c2cf43c4e81c41935068d0e3c132491d83ef44`, `0e2f119ff2fea6552d46b4a35d441f5dbfec058b`, `195467a8d7fb64a3f498f8b4ce159fc86f677e95`.
Orange-token follow-up commits: `88080b26a5e4c9d1751608cd39135186076cf757` (design token), `a64e8210d040c3034ed33e42fa01cbb4ec7cf9aa` (UI), `d4af56baea2a2241fa7434c595523616b4caa001` (test). Final documentation synchronization commits are recorded in `MYAGENT_PROJECT_CONTEXT_UPDATED.md`.

## 2026-11-24 — Runtime Discovery source-origin badges locally validated

Developer-reported macOS validation on `55cecb62265ffa7a90fd4bcfd57fa558eaf52e39`: Discovery Runtime widget tests **10/10 PASS**; targeted Flutter analyzer completed with 3 info-level `prefer_interpolation_to_compose_strings` findings and no warning/error diagnostics; repository-root `git diff --check` PASS. No formatter run (not an acceptance gate). This closes the focused badge UI validation only; T6 signed Runtime installation/recovery and real managed-model inference remain OPEN. Full evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — llama.cpp Release Candidate build preparation

Added an immutable upstream source commit pin for evaluation (`b1b770d90d94cad9e9ea5b993bdbc383a522fb28`, release label `v1.0.0`) and native macOS Apple Silicon build/audit commands to the Runtime Release Runbook. The GitHub-reported commit signature is verified, but the tag is unsigned and release metadata is mutable; this is not release approval or runtime trust. Actual build/audit is blocked in the current Linux x86_64 execution environment because the builder forbids cross-compilation. No artifact or digest was fabricated. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-24 — Prepared pinned llama.cpp macOS arm64 Build/Audit runbook

Expanded the Runtime Release Runbook with an exact Metal build procedure for the developer-confirmed Apple Silicon target, including native toolchain preflight, immutable source checkout, clean submodule checks, separate archive audit, SHA-256 capture and CLI smoke tests. No Homebrew or container tooling is used. Execution remains pending on the user's Mac; no artifact or validation PASS is claimed. See `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.


## 2026-11-25 — llama.cpp macOS install RPATH correction

The native macOS CLI smoke exposed a missing `LC_RPATH` despite the CLI implementation dylib being packaged under `lib/`. The builder now sets `CMAKE_INSTALL_RPATH=@loader_path/../lib`, with a focused regression assertion. The runbook records the diagnosis and a separate portability caveat for absolute Homebrew OpenSSL dependencies. Existing pre-fix artifacts are not corrected retroactively; a fresh native build and local revalidation are pending. This change does not establish runtime trust, provenance, source-artifact linkage or Release/T6 acceptance.

Commits: builder `03bd228791def5e552d5f86d45721db219e0b981`; test `ab467e1903e1df3098299f470d33345f4063ad02`; runbook `948988d1044101bf8b79ea00f5919b60df8216d4`; validation record `e603948f14b3e3d48d7556d6972ebf230a2f6988`.

Follow-up `1114aa0ae4d4cc52842a9fb49fa5c3d6d9d87f9a` scopes the Mach-O RPATH setting to Darwin builds only; Windows builds retain their platform-native configuration.


## 2026-11-25 — llama.cpp v3 macOS package diagnostics

- Fresh Darwin arm64 archive now carries the required relative Mach-O RPATH; extracted CLI `--version` and `--help` work without post-extraction mutation.
- Audit report and independent SHA-256 were captured for v3.
- Remaining blocker: executable and shared-library dependencies still point to absolute Homebrew OpenSSL 4 dylibs absent from the archive. Package portability and Release/T6 acceptance remain open; see Validation Log and Runtime Release Runbook.


## 2026-11-25 — macOS llama.cpp OpenSSL dependency isolation

- Disabled optional upstream cpp-httplib HTTPS/OpenSSL integration for Darwin native builds to prevent absolute Homebrew OpenSSL dylib dependencies in the packaged runtime.
- Kept the setting platform-scoped; non-Darwin builds retain their prior CMake default.
- Added regression coverage and documented the explicit no-HTTPS trade-off. Local tests and a fresh native archive validation are pending.
- Source commits: `6329e68ec85397a0f7fd5b10ae92067a71e9518c`, `823d7572af62e1ae57a9ef69da9d8e53d6fde739`; runbook: `ffd20c91431b3996ea7c6a39af658622d13698a6`; validation record: `4d26c90d7d1638714c0259a8391a7957d92839da`.


OpenSSL reporting follow-up: build metadata now distinguishes the Darwin builder override from the upstream CMake default on other platforms without asserting that OpenSSL was found. Commits: `83a14e49b537508c29c4efb794cbb7b9a542a782`, `6d5fdc809b96cb40168d50124916171923e4efc5`, `724394c000b55daff369305a17bfd930e43aa39e`; runbook clarification `22faf6cb9d037db1758dc6f866c5bcd810394f41`. Validation pending.

## 2026-11-25 — Runtime Extension model-adapter execution implementation

- Added an authenticated package-store-backed binding endpoint for `inference.model_adapter`, deriving the active Runtime candidate from the Backend and requiring exact signed declaration support plus current durable consent.
- Added async Runtime execution leases; activation, rollback and recovery wait for all active inference leases. Lease acquisition is cancellation-safe.
- Added the host-mediated prepare/finalize executor using separate invocations through the existing no-import Wasmtime host. It revalidates immutable package bytes, publisher signature, module digest, current consent/revocation and full Runtime candidate identity.
- Integrated optional Extension transforms into `generate-managed` while retaining the existing trusted app-owned Runtime driver and unchanged behavior when no model-adapter binding exists.
- Added focused tests for lease exclusion, strict guest payload validation, binding API and managed inference lease wiring.
- Source commits: `fcdb78b991c09cc423d7f6904a772efe1ac96bb7`, `ae4d0a5059c504e901e7b41339a5e0f09dc4b27d`, `ae228c1f113a7a79cb6c1d091cec4bd1c02fd89e`, `2c0d959fd37b2e6aeb60146ad6248f657cfd202e`, `35307ab510ead64d6e667a7ac669e0a61539f5e0`, `25a290be98dbeb56d017560201cbef0cabb7ae89`, `01002b75abc4f230bd8ca70d44725855b8c21674`, `216302fc1e506702aeb59b7a210b565ff10b7b1a`.
- **Validation: PENDING.** No test or validation PASS is claimed. See `docs/history/VALIDATION_LOG.md` for developer-local commands.


### ADR-119 follow-up hardening — 2026-11-25

- Added writer-priority to the Runtime lifecycle lease so queued activation/rollback/recovery cannot be starved by newly arriving inference requests.
- Bounded model-adapter binding JSON streaming, required UTF-8 JSON content and kept the execution lease alive until a cancelled worker-thread binding write completes.
- Latest source commit: `862fbb81a539a563b26e23b9b822c29dc005f7d9`. Local validation remains pending.


## 2026-11-25 — Validation feedback and Ruff remediation

- Developer-reported focused suite on commit `7804f19801c25e36499c74c3e62aea596ad4eded`: 152 passed, 20 subtests passed, one AnyIO/Pytest deprecation warning; compileall and diff-check passed.
- Ruff reported seven issues (three import formatting and four blind-exception/silent-pass findings). Follow-up commits normalize imports and make cancellation cleanup explicit without silent exception swallowing.
- Re-run Ruff and focused pytest against latest `main` before marking ADR-119 validated.


## 2026-11-25 — Validation feedback and Ruff remediation

- Developer-reported focused suite on commit `7804f19801c25e36499c74c3e62aea596ad4eded`: 152 passed, 20 subtests passed, one AnyIO/Pytest deprecation warning; compileall and diff-check passed.
- Ruff reported seven issues (three import formatting and four blind-exception/silent-pass findings). Follow-up commits normalize imports and make cancellation cleanup explicit without silent exception swallowing.
- Re-run Ruff and focused pytest against latest `main` before marking ADR-119 validated.


## 2026-11-25 — ADR-119 focused validation progress

- Developer-local focused pytest: 152 passed, 20 subtests passed, one AnyIO/Pytest deprecation warning (2.64s), on source snapshot `c5dbb0dd3a8dc081624492ecd058e2416e70c5eb`.
- Targeted compileall and root diff-check passed on that snapshot.
- Removed the final Ruff I001 extra-blank-line finding in `runtime_extension_model_adapter.py` (source commit `2a85514c08cea9ac18d3485bb14ac78f9841d75e`). Developer reran Ruff 0.17.6 on that commit: **All checks passed**; targeted compileall also passed.
- A consolidated pytest and diff-check rerun on the latest commit remains requested. Real signed-package/model-backed managed inference smoke and operational ADR-119 acceptance remain pending.


## 2026-11-25 — ADR-119 focused validation status

- Focused developer-local validation passed on the synchronized macOS checkout: 152 tests and 20 subtests passed in 2.60s; one non-failing AnyIO/Pytest `CallSpec2` deprecation warning remains.
- Ruff 0.17.6 and targeted compileall passed on source commit `2a85514c`; subsequent changes through `b18cbe5de` were documentation-only.
- Root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD` completed without diagnostics.
- Operational acceptance is still pending a real signed Extension, active managed Runtime binding and model-backed `generate-managed` smoke test.


## 2026-11-25 — Direct official GitHub Runtime asset acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added an allowlist-backed resolver and consent-gated downloader for exact official GitHub Runtime repositories already in the Runtime Discovery catalog.
- Selects only one explicit OS/architecture asset for Darwin/Windows x86_64/arm64; rejects missing or ambiguous matches.
- Downloads with bounded sizes and restricted HTTPS release-CDN redirects; verifies publisher SHA-256 when available and always records the locally computed SHA-256 with truthful provenance status.
- Added authenticated `POST /api/v1/native-inference/runtime-discovery/releases/acquire`; response explicitly reports `not_installed`.
- Added mocked HTTP regression coverage and ADR-120. ADR-118's exclusive signed-MYAGENT-Manifest acquisition gate is superseded for the direct official-upstream route.
- **Not implemented in this slice:** typed upstream candidate admission into the existing consent/installer/Registry/activation/recovery path; PyPI and vendor-specific adapters; Ollama service lifecycle; runtime-specific inference adapters.
- Source commits: `b309ccc3a6e0ba98eb6eca1d163db6c4d03e87a9`, `b2dde482ab5c470a86daf7d993260be5c8ab9c7f`, `86356b1d53a895497d283be9ec707b0963fd2d1f`, `df10185700a2f4ec60a0820dba82e194f462e777`, `e8aadbd3c0c959abc4a8017c5db954f25647185f`.
- **Validation: PENDING** on developer macOS; no local test or lint PASS is claimed.


### 2026-11-25 — Desktop official Runtime download action

- Wired the registered `ggml-org/llama.cpp` upstream adapter to the existing Runtime Discovery card.
- Added a second explicit consent dialog, a bounded Desktop HTTP client call, response identity/SHA-256 checks and a clear `not_installed` result.
- Other official Runtime sources remain discoverable but do not expose a download button until their distribution adapter is registered.
- Added Desktop service/widget regression tests. Local Flutter and Backend validation is pending.


### Review handoff

- Opened draft PR [#342](https://github.com/MiladShzDev/workflow/pull/342) for the first direct-upstream llama.cpp acquisition slice. It is intentionally not merged; CI/local validation and the subsequent managed-install integration remain outstanding.

## 2026-11-26 — Managed whisper.cpp ASR dispatch

- Added the dedicated whisper_cpp model-package type to the existing Hugging Face download task/downloader flow, restricted to ggerganov/whisper.cpp, one pinned .bin artifact, and source metadata identifying automatic speech recognition.
- Added read-only inventory for completed digest-verified Whisper packages and an authenticated multipart transcription endpoint that resolves only an opaque model ID.
- Bound transcription to the exact active signed whisper.cpp Runtime, exact declared host target and Runtime activation execution lease.
- Added streamed model SHA-256 revalidation, app-owned temporary audio staging, WAV/MP3/FLAC/OGG validation, 100 MiB upload cap, language/thread/deadline bounds and cancellation cleanup.
- Added Desktop service methods for managed Whisper inventory/transcription and focused Backend regression tests.
- Developer-local validation and real transcription smoke are pending; no operational acceptance is claimed.

- Serialized whisper.cpp transcription to one in-flight process per adapter instance and added a concurrency regression.

- Added the pinned python-multipart 0.0.32 Backend dependency required by FastAPI multipart parsing; the route rejects unsupported hosts before model inventory/dispatch and serializes model hashing, audio staging and inference to one active request.

The metadata resolver is exposed through an authenticated, host-derived read-only review endpoint; API regressions cover successful metadata review and fail-closed unsupported-host behavior. No Desktop install action or package provisioning is included.

## 2026-11-27 — MediaPipe focused validation

Developer-local macOS focused validation passed: 35/35 MediaPipe adapter and bundled-registry tests, targeted Ruff, compileall and root diff-check. This closes the focused source regression gate only; real model-backed TFLite embedding, model/tokenizer compatibility, vector quality, provisioning, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — TensorFlow Lite BERT-style embeddings adapter

Added a narrow macOS arm64 CPU TensorFlow Lite adapter for local BERT-style text embeddings. It requires a local TFLite FlatBuffer, model configuration and tokenizer JSON; validates static token-input and float embedding-output contracts; executes offline through the CPU Interpreter with bounded threads, output, deadline and serialized process ownership. The Backend and Desktop catalogs now declare the TensorFlow `embeddings` task. Focused local validation is pending; model-backed embedding and operational acceptance are not claimed.
## 2026-11-27 — PyTorch TorchScript embeddings adapter

Added a source-specific PyTorch adapter for offline BERT-style embeddings from a local TorchScript bundle on macOS arm64 CPU. Backend and Desktop catalogs now declare the embeddings task; registry inventory is 19 implemented drivers and 11 deferred declarations. Local validation and real model-backed smoke remain pending.

## 2026-11-27 — Diffusers CogVideoX video adapter source update

- Added and registered a task-specific offline Diffusers CogVideoX text-to-video adapter for local model artifacts on Linux x86_64 CUDA.
- Added bounded generation options, local-only model loading, process-group timeout/cancellation cleanup and MP4 signature/size validation.
- Registry inventory is now 20 implemented drivers and 10 fail-closed declarations across the unchanged 30 catalog identities.
- Video-specific Chat asset persistence/API and Desktop playback are not implemented by this change. Local validation and real model-backed CUDA smoke remain pending.


## 2026-11-27 — PaddleNLP focused source validation

Developer-reported macOS validation passed: 30/30 bundled-adapter unit/regression tests, targeted Ruff and targeted compileall. This closes source-level validation only. Repository diff-check was not reported; real Linux x86_64 CPU model-backed embeddings, dependency provisioning, model/tokenizer compatibility, embedding quality, Desktop integration and operational acceptance remain unverified. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-27 — PaddlePaddle CPU image-classification adapter (source committed; validation pending)

Added a narrow Paddle Inference driver for local combined `inference.pdmodel` / `inference.pdiparams` bundles on Linux x86_64 CPU. The driver uses an explicit preprocessing manifest and fixed image-classification contract; it does not imply generic Paddle execution, object detection, training or GPU support. Registry inventory is now 22 implemented and 8 deferred. Local validation and model-backed smoke remain pending.


## 2026-11-27 — TensorRT focused local validation complete

- Developer-reported macOS validation: 48 focused adapter/registry tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics.
- The initial test import-order finding was fixed on `main` in commit `9b5b7d388673491626866312abb9d1d50ef79baa`; the developer reran Ruff after pulling the fix and confirmed PASS.
- Focused source validation is closed. Linux x86_64 CUDA model-backed classification, trusted model-plan approval, API/Desktop dispatch integration and operational acceptance remain unverified. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-27 — Runtime-specific deferred-adapter security gates

- Refined the six remaining fail-closed declarations with stable, runtime-specific deferred reasons and added regression assertions for the exact mapping.
- No new inference driver was enabled by this change. All six remain `adapter_state=deferred` with empty supported format/task/host matrices until a bounded execution contract is implemented and validated.
- Local unittest/Ruff/compileall validation is pending; no validation PASS is claimed.


## 2026-11-27 — Restricted ComfyUI text-to-image driver added

- Added `ComfyUIManagedInferenceAdapter` for a single local `.safetensors` checkpoint on Linux x86_64 CUDA. It executes a fixed built-in core-node sequence; caller workflow JSON and external custom nodes are not loaded.
- Added bounded request validation, a one-request semaphore, isolated child execution, deadline/cancellation process-group cleanup and bounded PNG output validation. Generic `generate()` fails closed; `generate_image()` is the supported task-specific entrypoint.
- Registry inventory is now 25 implemented drivers and 5 deferred declarations. Local tests/Ruff/compileall and Linux CUDA model-backed smoke are pending; no validation PASS is claimed.
- ComfyUI source commits: adapter `cfa728dbd42e771e49f1a39c2d2e805c1e389159`, registry `42ad95e53c926a13a7ea1dc31423798486ced5e3`, focused tests `78625abce1638475d1a075c1e1f7a08be32d7908`, registry regression `82e12602331b645f2a557d0fdb5b71150ab2d075`, and hardening follow-ups `71cbe572a91a52ae760cd0beda12487aefb5dd21`, `76f4bab6b029bc3eb4cd35ec8d82f21fc022bbf6`, `ec8c6ca18184e4684cbe306dfde526e57e4fc193` and `c1c0b24f356374f39170631a82a52fc51807ee0f`.

## 2026-11-27 — ComfyUI focused source validation complete

- Developer-reported macOS validation passed: 48 ComfyUI adapter/registry tests, targeted Ruff, compileall and root `git diff --check`.
- Fixed the macOS canonical `/var` → `/private/var` path-alias false rejection while preserving rejection of arbitrary symlinked parents; added a regression test for symlinked parent rejection.
- This closes focused source validation only. Linux x86_64 CUDA model-backed generation, trusted checkpoint approval, API/Desktop image dispatch integration and operational acceptance remain pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-27 — ADR-123 Phase II Batch 2 validation complete

- Developer-reported macOS validation passed: 95/95 focused Runtime manifest, package target, catalog, signature, release preparation and release verification tests; targeted Ruff; compileall; root `git diff --check`; and `git show --check` on `0a962e63815754006030b5f3567fcfd36320fbf5`.
- Batch 2 focused source validation is closed. Production acquisition remains fail-closed pending release-owned signing/trust configuration, approved immutable artifact hosting, actual signed release artifacts and durable production replay-state provisioning. ZIP/TAR.GZ remains the only generic installer archive contract; model-backed/operational installation acceptance is not claimed.
- Evidence: `docs/history/VALIDATION_LOG.md`.
 to the existing model-scoped compatibility and signed-candidate review flow.
- Enabled Install only for the exact mapped Runtime ID when the current compatibility response reports both installability and a registered inference adapter; the 30-entry discovery catalog remains non-authoritative and unchanged.
- Bound card-triggered review and displayed consent to the selected model/source/revision/artifact/task and exact Runtime ID. Existing one-time consent, update confirmation and fresh Backend revalidation remain authoritative.
- Reused the existing durable install operation, progress polling, cancellation, latest-operation recovery and inactive Registry publication. No parallel installer or trust bypass was introduced.
- Added widget regressions for exact Runtime ID callback routing and disabled states.
- Developer-local Flutter/Backend formatting, tests and analyzer validation are pending. Production acquisition remains fail-closed because release-owned trust/replay inputs and signed artifacts are not provisioned.

## 2026-11-28 — OpenVINO PyPI optional metadata validation

- Corrected the optional-metadata regression fixture to generate CPython 3.14-compatible wheel filenames for the Python 3.14 resolution target.
- Developer-reported local validation passed: 34/34 focused tests, targeted Ruff, compileall and `git diff --check`.
- This is source-level validation only. Live PyPI review/acquisition, managed installation, Runtime activation/readiness and model-backed inference remain unverified.
- Evidence: `docs/history/VALIDATION_LOG.md`; source HEAD: `00cbe96db5f43472b65a40cc89e0b1a563e13935`.


## 2026-11-28 — MLX-LM managed provisioning source validation

Added a source-specific MLX-LM PyPI dependency resolver, wheelhouse contract and acquisition flow for Apple Silicon Metal, CPython 3.14; bound the exact wheelhouse to a Direct Upstream candidate and the existing consent workflow; and extended the existing managed Runtime installer to install exact wheels offline and publish an inactive `mlx-lm` inventory record. Desktop presents the review/install operation within the MLX-LM engine card. No parallel installer, synthetic signed Manifest identity, publisher-trust claim, Runtime activation or inference path was introduced.

Developer-reported local validation on `3204ff1d8ab43659ed7b82484f85dc309a815aa0`: 116 focused Backend tests passed; targeted Ruff, compileall and root `git diff --check` passed. Earlier focused Desktop tests passed 134 cases; analyzer reported 86 info-only diagnostics. The first failing digest-mismatch test was traced to a buffered mock response and corrected to use an async byte stream; the final full Backend rerun passed. Live acquisition/installation, activation/readiness and model-backed inference remain pending. See `docs/history/VALIDATION_LOG.md`.

---


## 2026-11-28 — MLX-LM Desktop candidate-review timeout

- Increased the authenticated Desktop candidate-review request timeout from 15 to 60 seconds after a live local review call took 22.588128 seconds and returned HTTP 200.
- Added a delayed-response regression test that waits 16 seconds, exercising the former timeout boundary.
- Developer-reported local validation: flutter test test/native_inference_service_test.dart passed 125/125 tests; dart format completed; root git diff --check passed.
- Targeted flutter analyze reported 86 info-level diagnostics and no warning/error diagnostics in the output; analyzer is not clean.
- This is focused Desktop client validation, not managed Runtime installation or activation. The live candidate remained PyPI-metadata-only, without publisher identity verification or signed-candidate binding. See docs/history/VALIDATION_LOG.md for evidence and limitations.


## 2026-11-28 — MLX-LM one-click install and fixed-height engine cards (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- The first MLX-LM **Install** click now carries the explicit consent through exact PyPI review, wheelhouse acquisition/byte verification, fresh server-owned candidate review, one-time approval and the existing durable installation operation. The redundant second **Install verified candidate** action is removed from the MLX-LM path.
- Candidate display is reduced to engine name and version; trust caveats remain available through an info tooltip. No candidate fingerprint, package URL, size or digest is accepted from the UI as authority.
- All Bundled inference engine cards have a fixed 300 px height and a reserved activity area for bounded progress/status/error presentation.
- Added service orchestration and widget regression coverage. Local formatter, Flutter tests, analyzer and root diff-check are pending developer execution; no validation PASS is claimed.
- Successful install remains an inactive Runtime record and does not imply activation, readiness or inference.


### Validation — 2026-11-29
- Developer-local Ruff revalidation for `backend/scripts/audit_llama_cpp_build.py` and its tests passed: `All checks passed!`.
- The previously reported 17 focused unit tests remain the latest test evidence; they were not rerun in this checkpoint.
- No claim is made for native package portability, signed release trust, managed installation, activation/readiness or inference.


## 2026-11-29 — Backend Ruff remediation (PARTIAL)

- Corrected import ordering in the runtime consent workflow/provider, llama.cpp release installer and consent API; added the missing `struct` import in the llama.cpp release installer test.
- The supplied baseline contains 698 diagnostics across 304 files. This is a focused initial batch, not a claim that the full report is clean. Remaining diagnostics require safe autofix review and manual semantic fixes.
- Local Ruff/tests/format validation remains pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — Inference typing/import cleanup (SOURCE ONLY)

- Updated standard-library collection typing imports to `collections.abc` across inference adapters and runtime manifest trust/loader modules; modernized UTC usage in signature verification and removed unused imports/bindings.
- Changes are committed to `main`. Local lint and regression validation remain pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-11-29 — Targeted Ruff follow-up

- Applied focused style and unused-variable fixes across selected Software Factory, task completion, task output, and verification tests using the developer's 678-diagnostic Ruff report.
- Corrected the documented API vision test path: `backend/tests/test_api_vision_inference.py` exists; `backend/tests/test_api_vision.py` does not. Validation remains pending.

## 2026-11-29 — llama.cpp / Runtime focused lint and regression validation

- Targeted Ruff passed across all 19 changed-scope implementation and test files (`All checks passed!`).
- Developer-local focused Runtime suite passed: 192 tests and 25 subtests, with one non-blocking AnyIO `CallSpec2` deprecation warning.
- Preserved explicit UTC `Z` timestamp normalization and documented the narrow Ruff `FURB162` suppression rather than applying its unsafe behavior-changing autofix.
- Validation evidence and remaining operational boundaries: `docs/history/VALIDATION_LOG.md`.

## 2026-11-29 — llama.cpp card review no longer waits on unrelated engines

- The standalone llama.cpp review now bypasses unrelated OpenVINO and MLX-LM metadata resolution, while preserving the signed-catalog fallback and the exact official GitHub release candidate.
- Direct release-review failures are returned to Desktop as explicit API errors rather than being hidden as an empty candidate list.
- Added focused provider regression coverage. Local validation remains pending; installation, activation and inference are not claimed.


## 2026-11-29 — llama.cpp direct-release candidate contract (SOURCE COMMITTED; DESKTOP VALIDATION PENDING)

- Fixed Desktop review parsing for `source_kind=direct_upstream_release`. The previous validator only recognized signed-manifest and PyPI direct-upstream candidates, so it rejected the valid llama.cpp GitHub release candidate before showing the review screen.
- Added source-specific checks for the official `ggml-org/llama.cpp` repository, release tag/version, GitHub asset URL and size binding, target, publisher digest shape, metadata-only trust status, empty package-artifact list, and inactive/not-installed state. This does not relax the signed-manifest or PyPI candidate contracts.
- Source commit: `79139e1956d36f4361a1599df992dd9517e41056`.
- Flutter tests/analyzer and live candidate review remain pending developer validation. No download or installation is claimed.


## 2026-11-29 — llama.cpp upstream download failure diagnostics

- The latest live install operation failed at the upstream download boundary with the generic `RUNTIME_UPSTREAM_DOWNLOAD_FAILED` code (release `b12846`); the operation record did not retain the underlying transport exception, so its exact cause cannot be reconstructed retroactively.
- The downloader now maps transport failures to bounded safe categories (timeout, connect, read/write, protocol, proxy, generic network) and local filesystem failures to permission, capacity, I/O or generic storage categories. Exception messages, URLs, paths and response bodies remain suppressed.
- A regression test covers connection-failure classification, absence of exception text in the public reason, and temporary-file cleanup.
- Source commit: `d69f9bba`; regression-test commit: `6d38c0f2`. Local pytest/Ruff validation is pending. No live download or installation is claimed.


## 2026-11-29 — Desktop inventory-unavailable widget regression assertion corrected

- Corrected the inventory-unavailable widget regression to assert that all 30 visible Install buttons are disabled (null callbacks), rather than expecting the labels to disappear. Developer-reported focused Flutter validation passed: 144 tests. Analyzer completed with 83 info diagnostics and no warning/error diagnostics; formatter, diff-check and live restart verification remain pending.


## 2026-11-29 — Neon installed-engine badge on downloaded model cards
- Moved the installed inference engine indicator into the specialty metadata row by making it compact enough to sit inline.
- Replaced the default Material chip with a dark teal gradient badge, cyan/mint neon outline and restrained glow; retained the memory icon and Runtime ID/version tooltip. Ollama uses the same badge style.
- No changes to runtime detection, install/activation behavior, or model metadata.
- Local Flutter tests, formatter, analyzer and diff-check are pending.


## 2026-11-29 — Lapis-blue runtime badge palette
- Changed the downloaded-model installed-engine badge from mint/teal to lapis/azure blue neon (`#4F7DFF` accent, `#0A1D4A` dark base, `#DCE7FF` label).
- Preserved the compact inline layout, memory icon, luminous border/glow and Runtime ID/version tooltip. No runtime behavior changed.
- Local validation pending.


## 2026-11-29 — Task-aware GGUF Runtime identification
- Runtime resolution now considers both artifact format and model task; GGUF alone no longer implies llama.cpp.
- Added `stable-diffusion.cpp` as the compatibility Runtime for GGUF video-generation models such as Wan 2.2 TI2V 5B; retained llama.cpp for GGUF text-generation models.
- Normalizes `Text-to-Video` and equivalent task labels to `video_generation`; ambiguous combinations fail closed.
- Catalog contract expanded from 30 to 31 entries. The new engine entry is identification-only and does not imply an available managed installer.
- Local validation pending.


### Follow-up — Wan 2.2 display label and honest engine status
- Normalize the current catalog label `Text To Video` to `video_generation`.
- For Wan-style GGUF video models, show **Requires stable-diffusion.cpp** instead of an Install engine action while no managed installer exists.


## 2026-11-29 — VG-01 baseline and upstream audit recorded

- Added a source-backed implementation map for the Backend Runtime registry/composition, current Diffusers and ComfyUI adapters, managed model downloader, Native Inference API, image-only Chat asset manager/API and Desktop Chat specialty boundary.
- Recorded preliminary official upstream evidence for Diffusers/MPS/CogVideoX, ComfyUI native video/core nodes and Apple Silicon availability, and stable-diffusion.cpp Wan/GGUF/Metal support with the upstream Metal performance caveat.
- Clarified the implementation gap: ComfyUI's MYAGENT adapter is currently T2I-only despite catalog-level video declarations; stable-diffusion.cpp has no MYAGENT video adapter or managed installer; Diffusers is limited to CogVideoX T2V on Linux x86_64 CUDA.
- VG-01.0 and VG-01.1 remain open pending exact developer host facts and pinned candidate/dependency/provenance audit. No code tests, installation, model-backed video generation or Chat delivery are claimed.
- Details: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`; project context updated.


## 2026-11-29 — VG-01 developer host facts recorded

- Recorded the developer MacBook Air M4 / 16 GB unified-memory / macOS 27.2.1 / arm64 / Python 3.14.6 target and confirmed PyTorch is absent from the active project virtual environment.
- Prioritized ComfyUI for a disposable macOS feasibility spike based on official M1-M4 and Python 3.14 upstream installation guidance, without claiming MYAGENT adapter or video-model support.
- Kept Diffusers and stable-diffusion.cpp conditional; no source implementation, environment modification, tests, installation or model-backed generation is claimed.
- Details: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

## 2026-11-29 — VG-01 host-target foundation locally validated

Developer-reported local Backend validation passed: 28 focused unittest cases, targeted Ruff, targeted compileall and repository-root `git diff --check`. The tested Apple Silicon M1-M4 profiles share the same positively probed Metal host-family target; Intel macOS remains a separate x86_64 CPU target. This closes validation for the initial host-target foundation only; engine provisioning and video execution remain in progress.


## 2026-11-29 — VG-01 signed Python wheelhouse installer (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added an optional signed CPython environment contract to Runtime Manifest v2 and bound the interpreter version, wheelhouse/venv paths, installed-size ceiling and each wheel's project/version/filename/SHA-256/size into candidate identity. The existing managed installer now verifies the signed archive and each wheel, builds a fresh managed venv in private staging, installs only explicit wheel paths offline, runs dependency/version checks and publishes through the existing inactive Registry lifecycle. Windows candidates fail closed until process-tree cancellation is implemented for Windows. This does not fetch or resolve packages from PyPI and does not modify the active project `.venv`.

Source commits include `d32c24b8`, `b0c6cab7`, `855048ce`, `27ce62ab`, `3edaed8c`, `776c91e1`, `99164476`, `114983b0`, `54252a54`, `3f31ef39`, `a942c3a5`, `6e20fc26` and `889801bf`; focused test/fixture commits are listed in the VG-01 roadmap. Backend tests, Ruff, compileall and diff-check are pending developer-local validation. No managed Runtime installation, activation or inference is claimed.


## 2026-11-29 — Computer Use application-intent test import cleanup (SOURCE ONLY)

- Consolidated test-local imports from `agent.computer_use.application_intent` into the module-level import block in `backend/tests/test_computer_use_application_intent.py`.
- The source diff removes repeated local import statements without changing test assertions or application behavior. Ruff and focused test execution remain pending developer-local validation; no PASS is claimed.


## 2026-11-29 — Computer Use application-intent test import cleanup validated

Developer-reported local validation on exact `main` HEAD `b251f83ca6bf587a9fe2ecd86dc8ac916dc25cfd`: targeted Ruff passed; focused pytest passed with 30 tests and 25 subtests. This closes the local validation gate for the import-only test cleanup; no suite-wide Ruff status is implied.


## 2026-11-29 — macOS Computer Use verification test import cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Consolidated standard-library and project imports in `backend/tests/test_macos_computer_use_verification.py` at module scope.
- Removed repeated function-local imports, migrated `datetime.now(timezone.utc)` to `datetime.now(UTC)`, and aliased the imported process manager to avoid collision with local test doubles.
- The source diff changes test import organization and UTC spelling only; all 16 test methods and their assertions remain. Targeted Ruff and pytest validation are pending developer execution.
- Source commit: `472f274daaa5539c91ac3dedf905c03379615f2a`.

## 2026-11-30 — ADR-080 CU-A Session Store directory hardening

- Anchored Session Store lock, snapshot and event-ledger operations to verified directory descriptors and captured directory identities; snapshot temporary-file publication/cleanup and directory fsync are descriptor-relative.
- Added regressions for symlink replacement and replacement by a different real directory. Tightened the directory-open requirement to `O_NOFOLLOW` plus `O_DIRECTORY`.
- Developer-reported macOS validation: 53 focused tests passed; targeted Ruff passed; compileall and repository-root `git diff --check` completed without diagnostics. One non-blocking AnyIO `PytestRemovedIn10Warning` remains.
- Source/test/lint commits: `dc76def3`, `95204e5e`, `3d5912e6`, `dcaf8458`, `4c74d77d`, `c501c8ba`, `0b43e537`, `40c9b7d9`.
- This validation does not establish live macOS TCC responsible-process attribution or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred.


## 2026-11-30 — Diffusers macOS arm64 CPython 3.14 wheelhouse builder (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a target-host release builder that resolves pinned PyTorch/Diffusers/Transformers/Accelerate roots using pip's resolver, downloads binary wheels only, verifies wheel identity/tags/size/SHA-256, and verifies downloaded wheel bytes against the resolver report. Execution of downloaded wheels is disabled by default; an explicit post-review flag is required for disposable offline installation and package/CogVideoX/MPS import checks.
- Added an opt-in torchvision root because the current dependency audit treats it as conditional.
- The builder emits a deterministic wheelhouse ZIP, hash-locked requirements, resolver report and explicit metadata-only audit record; it does not sign, publish or enable an application candidate.
- Added focused tests for resolver-report validation and downloaded wheel integrity.
- Local tests and target-host execution are pending. No signed release or application installation is claimed.

## 2026-11-30 — Diffusers otool regression fixture correction

- Corrected the mocked `otool -L`, `otool -D` and `otool -l` output in the native-audit tests: fixtures now contain actual line breaks instead of literal backslash-`n` sequences.
- No production parser behavior or audit policy changed. Test commit: `0b84ff8bbc710ccb60fe1158018f313cbc4ba591`.
- Developer-local rerun is pending. The v2 audit CLI generated 49-package / 66-binary reports, but native and license review remain manual; publisher identity is unverified and the candidate remains unsigned/non-installable.

## 2026-11-30 — Diffusers offline video-export smoke gate

- Extended the explicit disposable-venv smoke to invoke `diffusers.utils.export_to_video` using synthetic RGB frames and validate a bounded MP4 output.
- Added regression coverage for valid MP4 output and malformed output rejection.
- The new check remains opt-in behind `--run-offline-install-smoke`; it was not executed as part of this source change. Supply-chain, native dependency and license review remain mandatory.
- Source commit: `3e66e4d5d0687573cfdced7b6b496fa14504af2e`; test commits: `829997ce5337410e0e7b6125373f9310fac19200`, `84bd621f8901191436dca04fe2724e94f3deda11`. Local validation pending.

## 2026-11-30 — Diffusers wheelhouse test import-order correction

- Developer reported 10 focused unittest cases passing; compileall and repository-root diff-check completed without diagnostics.
- The same validation exposed one Ruff `I001` import-order finding in the test module. Corrected the import order only; source commit: `a39fc7ff0d41b49947c59cec363be9004a01066c`.
- Ruff rerun on the corrected HEAD remains pending. No package installation or inference smoke was run.


## 2026-11-30 — Diffusers wheelhouse builder Ruff revalidation

- Developer reran targeted Ruff after the test-module import-order correction; both `scripts/prepare_diffusers_macos_wheelhouse.py` and `tests/test_prepare_diffusers_macos_wheelhouse.py` passed with `All checks passed!`.
- This closes the targeted lint follow-up only; it is not a repository-wide lint claim. No offline installation smoke, video export against the built environment, inference, supply-chain approval, signing or installability is implied.
- Validation evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-11-30 — Diffusers SPDX dependency graph and resolver binding

- Extended the macOS arm64 wheelhouse audit to produce SPDX `DEPENDS_ON` relationships from PEP 508 requirements in the pip resolver report, including environment-marker evaluation and transitive extras propagation.
- The audit rejects missing active dependencies, version mismatches, orphan packages, direct-URL requirements and missing root requirements. It now records dependency graph completeness and edge count.
- Bound the builder's per-package `Requires-Python` / `Requires-Dist` metadata to the pip resolver report before using it for the SBOM.
- Added focused regressions for extras propagation, incomplete closure, orphan wheels, version mismatch and tampered resolver metadata.
- Source commits: `bbd122cfc85866a283ab63e319ce3768c1ffdd3a`, `87225e7e0029fae23bfa7f0abc1486cd365cc008`, `973785daa6a949f85f4b4f31d3bc8f75cbbaa089`, `149e1cb51355eda2c28e873621e79f4b456c3735`; test commits: `4d51b3566f806e756a1ee31b7e43bd979ff06433`, `844fc950b903cdaabbf0f1ec30e4299bc2293c07`.
- Local focused tests, Ruff, compileall and diff-check are pending. This does not clear human native/license/provenance review or make a signed/installable Runtime candidate.

## 2026-11-30 — Diffusers install-time host revalidation and focused validation

Added `diffusers_install_host_policy.py` and integrated it into Runtime Manifest v2 installation. Immediately before archive acquisition, Diffusers installation now independently revalidates the exact target against the current host: Apple Silicon macOS 15+ with a positive Metal capability probe for `darwin/arm64/metal/macos-arm64`, or Linux x86_64 with verified NVIDIA device/memory evidence for `linux/x86_64/cuda/generic`. Unsupported tuples and inconclusive probes fail closed with a safe install error. This is package-install host eligibility only; it does not establish CogVideoX/MPS inference support.

Added seven focused policy regression tests. Developer-local validation subsequently passed: 71 focused tests, targeted Ruff (`All checks passed!`), targeted compileall and `git diff --check`. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence provenance.

Commits: `0447b27ba50217fe88daf9b18a4bf14fc5733081`, `b1a80e60c59bcfb47708d120922e523c7fc2f382`, `1d9eb4c12cf71c0dc3cb1c14ca75f10cc24d2593`, `6e4fd9a23e000385e2837fc6a761b2d8b2f123fd`.

## 2026-11-30 — ADR-080 CU-B concrete Provider adapter pair registry (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added a closed `ProviderToolAdapterRegistry` that binds the OpenAI Chat Completions request projector to its matching response decoder and the Ollama Chat request projector to its matching response decoder. Binding construction accepts only the exact reviewed concrete pairs; unknown IDs, mismatched pairs, duplicate IDs, mutable binding collections and Session capability adapter-identity drift fail closed. Capability-based resolution requires the negotiated adapter ID to equal the Session-bound lease adapter ID.

This is a composition/allowlist primitive only. It does not select Provider configuration, perform capability discovery or network transport, wire TaskRunner/ProviderBridge, admit Tool Calls, dispatch Tools, create Operations, authorize Actions or access Workspace. No provider-specific live call is made. Regression source covers the closed pair catalogue and fail-closed conditions.

Scope: `backend/agent/computer_use/provider_tool_adapter_bindings.py`, `backend/tests/test_provider_tool_adapter_bindings.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use runtime, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; TaskRunner/Provider transport integration and trusted dispatch remain open.


## 2026-11-30 — ADR-080 CU-B Request-fenced Provider Interaction lifecycle (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `ProviderToolInteractionLifecycle` to persist Session activation, IterationStarted, ProviderInteractionStarted, ProviderInteractionCompleted and IterationCompleted through SessionStore CAS. Iteration and Provider-interaction IDs are generated by the Backend. Every transition re-reads the current Session and executes under a new RequestStateManager cancellation/deadline/identity fence; stale correlation, Request terminalization, Request/Session identity drift, active Tool Call slots and invalid Session state fail closed. The existing Request-bound Tool admission method now delegates to the shared Request-fenced transition primitive while preserving its additional execution-admission guard.

This batch provides durable lifecycle orchestration only. It does not connect TaskRunner or ProviderBridge to real Provider transport, perform capability discovery, build/send Provider requests, decode/admit responses, dispatch Tools, create Operations, authorize Actions or access Workspace. The existing ProviderBridge remains text-oriented; no real Provider call or Computer Use operation was executed.

Source: `backend/agent/core/request_state.py`, `backend/agent/computer_use/provider_tool_interaction_lifecycle.py`. Regression source: `backend/tests/test_provider_tool_interaction_lifecycle.py`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, macOS/TCC or E2E were executed. No PASS is claimed. CU-B remains partial; Provider transport/TaskRunner integration, response ingress wiring and trusted Tool dispatch remain open.

Implementation commit: `b6997bfdc0e00d3bcc9c9e7ea81a0d9c588a25a0`.

## 2026-11-30 — ADR-080 CU-B Provider Tool transport declaration immutability

ProviderToolTransportRequest now snapshots Provider-facing declarations as bounded canonical JSON bytes at construction. Its public declaration accessor and wire projection return fresh objects, so mutations to the caller's input, a retrieved declaration, or a previous wire payload cannot alter the transport request. Construction rejects non-JSON values, non-string object keys, non-finite numbers, excessive nesting, more than 64 declarations, and payloads above 256 KiB. Added focused regression source in backend/tests/test_provider_tool_transport_request.py.

This is transport-payload integrity hardening only. It does not compose capability discovery, enable Provider transport, dispatch Tools, create Operations, authorize Actions, or access Workspace. Tests and static validation were NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — ADR-080 CU-B trusted Provider capability profile resolution

Added `ProviderToolCapabilityProfileResolver`. It resolves a trusted capability ceiling only when the exact Session destination still matches an enabled API/Local `DynamicHTTPProvider`, its immutable Provider/Model fingerprint, and an explicitly configured adapter from the closed OpenAI Chat Completions / Ollama Chat request-response pair registry. The profile's Tool names and schema versions come exclusively from the Backend-owned closed Tool Schema Registry; Provider configuration cannot add Tool names. Empty Registry remains an empty profile. Runtime-definition drift, ambiguous Model configuration, disabled/non-dynamic Providers, stale destination fingerprints and unsupported adapters fail closed.

This is trusted profile resolution only. It does not perform a remote Provider capability handshake, create a Session capability lease, send Tool declarations, wire TaskRunner/ProviderBridge, admit/dispatch Tools, create Operations, authorize Actions or access Workspace. Added regression source in `backend/tests/test_provider_tool_capability_profile_resolver.py`.

Source commit: `e5367caa881eb1711dd7a49d157095a451344201`; regression source commit: `62418cc1bb9919bbc847ebddec576b8a9d9550c6`.
Validation: NOT RUN by explicit request. No pytest, Ruff, formatter, compileall, static/type checks, Provider calls, Tool dispatch, Computer Use operations or E2E were executed. No PASS is claimed.


## 2026-11-30 — ADR-080 CU-B Session-bound capability negotiation composition

Added ProviderToolDiscoveryAdapterRegistry and ProviderToolCapabilityNegotiationService. The service composes the trusted Provider capability profile resolver, the closed reviewed request/response transport catalogue, an explicitly injected discovery adapter, the Backend Tool Schema Registry and the durable Session Store. After asynchronous discovery it re-reads the Session and rejects stale revision or destination results. Missing adapters and malformed declarations fail closed.

This is composition infrastructure only: no concrete remote OpenAI/Ollama discovery implementation is registered, no AgentContainer/RequestWorker/ProviderBridge integration is added, and no negotiated Provider request, Tool dispatch, Operation, Action authorization or Workspace access occurs. The lease is descriptive and in-memory.

Source commits: 121b1bf0dba30fba9981e85c85b34935a91f61fc, 333a4b87981250cb9b5150c77f55607332d0c2ae, d8d4243fcad1c4b4d19cff232c608b4e4beb21bc, caf1c19a5c766eba9dd08bd1b3b3b1ab28f4bf0d. Regression source commit: 46af5150540fc9431a63cd043de1074d11ae8f6d. Validation: NOT RUN by explicit request; no PASS is claimed. CU-B remains partial.


## 2026-11-30 — ADR-080 CU-B Request-fenced capability lease completion

Hardened Provider capability negotiation so the exact owning Request is checked through RequestStateManager before discovery begins and again after the asynchronous handshake completes. Both checks use the immutable Request/Session binding (Request, Conversation, Provider, Model and Provider fingerprint) and the existing serialized cancellation/deadline fence. The post-handshake callback re-reads the durable Session and validates the Session-bound lease while the Request fence is held; a cancelled/terminal Request, expired deadline, identity drift or changed Session revision rejects the result. Network/Provider discovery remains outside the Request lock.

This does not add concrete OpenAI/Ollama discovery implementations or production AgentContainer/RequestWorker/ProviderBridge wiring. It does not dispatch Tools, create Operations, authorize Actions or access Workspace. Regression source includes Request cancellation during async discovery; validation was NOT RUN by explicit request and no PASS is claimed.

Source commits: 83af6cce4b60a326f0ab8a74a0f766e315021260, c35cdf0698ada6490f977ada5757daf6618f61d0. Regression source commit: 202d09948d2d64555d9a83d450ea5f393a4f3d4f.


## 2026-11-30 — Semantic classifier Ruff import-spacing correction

Applied the exact one-line whitespace correction reported by developer-local `ruff check --diff agent/semantic/nlu.py`: removed the surplus blank line after the `get_all_providers` import. Source commit: `0ee9ef13d1cb3b300a3c96d0d4ff156da0434e14`. Developer-local Ruff rerun and focused regression validation are pending; no new PASS is claimed.


## 2026-11-30 — Semantic classifier Ruff import-spacing correction

Applied the exact one-line whitespace correction reported by developer-local `ruff check --diff agent/semantic/nlu.py`: removed the surplus blank line after the `get_all_providers` import. Source commit: `0ee9ef13d1cb3b300a3c96d0d4ff156da0434e14`. Developer-local Ruff rerun and focused regression validation are pending; no new PASS is claimed.


## 2026-11-30 — Safe diagnostics for ChatGPT outbound prompt mismatch

Added metadata-only diagnostics to the Desktop ChatGPT Fetch probe so `outbound_prompt_mismatch` can be distinguished between invalid JSON and a successfully parsed request body that does not contain the exact original prompt. Diagnostics expose only body source, parse status, expected prompt length, number of visited string values and longest string length; no request content or prompt fragments are logged. The exact-match fail-closed gate is unchanged. Source commits: `6834b8cb6ca839d94807b08cca2e6fd7a8039b34`, `fcc3cc41cbc229f70f037c3c72973707b8f95c92`. Local validation pending.

## 2026-11-30 — Provider output-only request contract

Removed Provider-backed semantic classification from generic ApplicationIntentIntegration admission. ProviderBridge now wraps both ordinary execution prompts and response-only prompts with an output-only contract: return the requested answer/artifact only, honor explicit output formats, and omit unsolicited introductions, conclusions, follow-up offers and explanations. Interaction-kind labels are no longer included in Provider-visible prompt text. TaskRunner progress now describes local request gating rather than semantic classification, and conversation context is attached locally without a classification result. Updated Provider and Semantic Request contracts and focused regressions.

Source commits: `2c2c37ceed4c4c99efb348ce61d50d76d57b6b52`, `c7fe958d17af0695e5c4b9f35daadeabc066d368`, `3e0b4136690801b8bde61b81fea5a84e160a807f`, `0b83b1e579f2c584a9cf8dff055233a591be5651`, `fb36fc495c8e6ba7ce99aa7373e5c9bd4bf29c27`, `d44e0a192b11f665e70e5c05433a0d0cc99a5fc2`, `901753b8b77ffb8fe6ae8eb86e931e97da1c335e`, `19e6db89776788933c91e9c42a9fe90283416f71`, `875c08f7d0c1602f500d92ec8ed44f93e8e6c7b1`, `b0e47c494f0b6ba9dde6a68a9be5a270114018b6`.

### 2026-11-30 — Provider-free local request resolution follow-up

Removed the remaining asynchronous Provider-backed semantic interpretation of the original request from ExecutionEngine's normal execution path. Request operation admission now uses the deterministic local resolver; if it cannot resolve an action and an explicit Provider is available, the original request proceeds to Provider generation with the output-only contract. The same contract now also covers typed Provider Tool transport. Updated process lifecycle regression fixtures to inject the local resolver instead of the removed Provider-backed request interpreter.

### 2026-11-30 — Provider output-only final coverage

Applied the output-only wrapper to typed Tool transport as well as ordinary text Provider calls; removed the unused asynchronous Provider-backed request-interpretation helper from ExecutionEngine; aligned the direct Provider API intake comment/error event with local-only admission; and clarified that media-only requests must return the media artifact without a textual description. Added regressions for execution prompt construction and local request resolution. Local validation remains pending.

### 2026-11-30 — Remove Provider classification API surface

Deleted the dedicated Provider classify method, classification-only prompt template and NaturalLanguageIntentResolver.classify_async entrypoint. The normal request path already uses local-only request resolution; the remaining Provider-facing output contracts no longer mention classification or internal intent labels at all. Regression coverage now asserts the classifier APIs are absent and generic request admission never invokes an injected Provider interpreter.


## 2026-12-01 — Diffusers per-wheel structural security review

- Added a non-executing wheelhouse review tool that binds the exact archive, builder audit and Trust Decision report.
- Validates nested wheel ZIP structure, safe member paths/types, distribution METADATA/WHEEL identity, platform tags and RECORD hashes/sizes.
- Surfaces native binaries, startup hooks, bundled scripts and console entry points for manual review.
- Adds P0/P1/P2 review triage policy; all packages remain pending human review.
- Explicitly does not perform source-code review, malware analysis, install/import/execute wheels, or grant security/install/runtime approval.
- Local tests, Ruff, compileall, diff-check and real wheelhouse review remain pending.
- Source: `f0b80bddb0383b60751f7f45f348c7b113f02112`, `543d56eb78a5ed628859ce9886be0ee65fbec506`, `85940bca3e8128b4904462f514f6a0688ba0166d`; tests: `94ced6b332de42c8e758c7d61bf2ef57a294f34b`; policy: `3f8799b276d06ca04d39f5f615a89026fb665693`.


Offline validator follow-up hardening: expanded the read-only sandbox runtime-library allowlist and ensured timeout cleanup kills the complete sandboxed process group. Final source revision: `5170881fe2184ac6a40299068610fea2e5205195`. Local validation remains pending.


## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.


## 2026-12-01 — Computer Use feedback claim recovery and regression alignment

- Fixed TaskRunner's durable feedback claim rejection classification to match the RequestStateManager transition status and revalidate the persisted claim before reporting duplicate dispatch or mismatch.
- Updated feedback-recovery tests to spy on the real async resume method, model the compact versioned JSON payload, and configure the durable transition boundary.
- Separated RequestWorker's fail-closed missing-session-guard test from its successful dispatch case so the latter uses an independent queued claim.
- Updated ExecutionEngine regression fixtures to explicitly select Provider execution rather than local response-only resolution.
- Added the missing conversation identity to the Computer Use approval API fixture.
- Corrected touched-test Ruff import ordering, SIM117 context management and unused unpacked bindings.
- Corrected the related RequestState response-contract test's import order and four nested context-manager lint findings.
- Local retest is pending; the developer-reported pre-fix suite result was 15 failed / 169 passed. No validation PASS is claimed.

Commits: `a82fb05b20c7535fda999b864503f3e1a84810df`, `28543577d8709765091da937143b5b6aa7e8ded8`, `62f7d55e961bea8652fd067c309c0fe7695e89ef`, `4bf17a711831f0a6da990f2cc70c843c828bc7f4`, `502bab5e9faed8459be2e65aced06198703ef432`, `0269957a74c7a202652eb61eb9b097324288e0cb`, `d5a3d1c117ce3f51e325d730ec52c8999a254288`, `136f185b2431062c82bdaf221581a4c67c06d91c`.


## 2026-12-01 — Record Diffusers macOS offline installation implementation contract

Added `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` as the canonical six-batch contract: Offline Release Bundle Contract; macOS Offline Bundle Builder; Managed Offline Runtime Installer; Consent/API/Desktop Integration; Real macOS Offline Acceptance; and separate macOS/MPS Model Inference follow-on. It reuses the existing Runtime lifecycle, excludes model weights from the wheel bundle, and explicitly disallows unsandboxed execution as a workaround. Documentation-only change; no source implementation or validation was performed.



## 2026-12-01 — Diffusers Offline Release Bundle Contract (Batch 1 source committed; validation pending)

Added the v1 offline release manifest contract and focused regression tests. The manifest binds the fixed macOS arm64 / Metal-intent / CPython 3.14 / cp314 target, exact Diffusers root versions, lock-file size and SHA-256, canonical wheel inventory, wheel tags and active dependency closure. Its deterministic SHA-256 fingerprint excludes only the fingerprint field itself; a separate candidate identity is derived from local manifest data without a PyPI resolver. The online PyPI wheelhouse contract remains unchanged. The field-level contract is documented at docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md.

Source/test commits: a119b036bd67bafea3df7c567d27799dd12f2a26, 3ccecb24a00ec1e5d8bdad1417a53190a937aed6, b11fab422dcb04c3983578efad48278785f24d70, 70e1ee2ca1be20bdb645c1be5fed13e67d9bb50f, c0cdbc01ec787052ea21edfcaf43676493d8c690; protocol documentation commit: c4784c5a8d800c76066166c87b17ffe30439d399.

This is source and test authoring only. No local pytest, Ruff, compileall, diff-check, builder run, archive byte verification, installation, or macOS runtime validation was performed in this execution. Batch 1 is not declared PASS; developer-local validation is required.


## 2026-12-01 — ADR-080 CU-E Session-admission failure boundary

- Replaced exception/traceback logging in Task-level Session admission failure with metadata-only Request ID and exception-type diagnostics.
- TaskRunner now checks whether the parent Request was durably moved to failed; false and exceptional outcomes return distinct stable statuses and explicitly set request_terminalized=false.
- Added two regression cases for Request terminalization rejection and persistence exception. Tests and static validation were not run by explicit user instruction.
- This does not provide a cross-store transaction or guarantee cleanup of a SessionCreated event committed before a later Session snapshot-write failure.

Source: ae512d41170e4fda5f6d305692577a625814873f, 5fc9a661ac6bf41d97987b191011f9e2465e0718. Regression commits: 9b622d6aeba758b7a0aead41f4150805e64bdda4, 47e4df9ff4a53d09cb44940474cbf97c03099e55. Validation NOT RUN; CU-E remains PARTIAL.

## 2026-12-01 — ADR-080 CU-E interrupted Task Session-admission recovery

- Startup recovery now terminalizes a created Request only when its complete persisted identity proves Task-level Computer Use admission and its Request ID matches the Request-store key.
- The live Request and Task-level binding are revalidated under the admission lock before writing failed.
- The stable reason is computer_use_session_admission_interrupted; the existing terminal callback reconciles a matching durable Session without replaying work or erasing an active Operation fence.
- Ordinary Requests and local-chat registrations without Task-level binding are not affected.
- Added two regression cases; tests and static validation were NOT RUN by explicit user instruction.

Source commits: 5073eafbfedb34a787871ed287e2246606fc04ee, fb0e09f2488ff772cc3ae106817d3ff4ebf6d152. Regression commit: 8d2a10569fef8af9c2fd3bcd0fe2328755ee2a91. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E isolate startup recovery candidates

- Replaced whole-map deep-copy enumeration in `recover_interrupted_requests` with per-Request snapshots under the admission lock.
- Invalid Request keys, non-dictionary states, key/state identity mismatches and ordinary copy failures are skipped independently with metadata-only diagnostics.
- Revalidated exact live Request ID and observed status before persisting recovery terminalization.
- Added a regression case proving an uncopyable/non-dictionary candidate does not block an independent interrupted Task-level Request.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commits: dfa0110e81d40de14c4700c922d0703c846530bb, f8815c2102aa057a546f1c12cfc9cdceedd5e342. Regression commit: 62e5fc23c3da3436c2c3551404217c4eb675c777.

## 2026-12-01 — CPC-001 Batch 1 focused regression result
- Recorded the user-reported successful run of the four focused Flutter test files (143 tests; `All tests passed!`).
- Formatter, full analyzer, and live WebView smoke/E2E checks remain pending; this does not yet constitute full Batch 1 acceptance.

## 2026-12-01 — CPC-001 Batch 1 analyzer follow-up

The developer-reported focused Flutter test run completed successfully (`All tests passed!`). The subsequent full `flutter analyze` exposed an unrelated malformed duplicate tail in `desktop/lib/widgets/conversation_timeline.dart`: a truncated fragment followed by duplicate widget/class declarations, plus an undefined `imageAssetId` reference in the retained timeline renderer. The source was repaired on `main` by removing only the malformed duplicated suffix, retaining the first complete implementations, and deriving the active image asset ID from the already-parsed asset ID list. This change does not alter local inference/routing behavior or the CPC cloud-provider bridge scope. The analyzer must be rerun against this revision; no analyzer PASS is claimed. Formatter and live WebView smoke/E2E validation remain pending.


## 2026-12-01 — ADR-080 CU-E startup Recovery persistence isolation

- Added per-candidate recovery persistence handling so one RequestStore exception does not stop unrelated Request recovery.
- When save raises, read back the Request and confirm exact Request ID, target status, update timestamp and recovery reason before accepting a post-replace transition.
- Leave unconfirmed candidates unchanged in memory and skip terminal cleanup; continue independent candidates.
- Prevent an uncertain durable-completion save from falling through into a contradictory interrupted-failure transition.
- Added regressions for a pre-write save failure, a save exception after successful file replacement, and uncertain completion persistence that must not be downgraded to failure.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: ba172a672e94eaa42a502cd7c862413a1d31275d. Regression commits: f7ff7548648aff0b1137ad2260216ef21c637260, 44d3df65c69baf15dd77eda369a6d326e3238c18.

## 2026-12-01 — Diffusers Batch 3 read-only offline bundle verification

- Added a bounded ZIP verification boundary for transferred Diffusers offline release bundles.
- Requires a caller-supplied detached archive SHA-256; validates archive file identity/size, exact unique member inventory, member path/type constraints, manifest contract/fingerprint, lock bytes, wheel sizes/digests and ZIP CRC.
- Performs no extraction, pip invocation, package import, virtualenv creation, Registry publication or Runtime activation.
- Returns verified archive/manifest identity only; installability remains false. Integrity hashes do not establish publisher identity or security approval.
- Added focused tests for success, wrong archive digest, duplicate/unexpected members and corrupt wheel bytes.
- Local pytest/Ruff/compileall/diff-check are pending; no validation PASS is claimed. Existing package execution remains blocked until a supported macOS isolation boundary is available.

Source commit: `303ffa08414c85e905811fae84961d58edc7c39b`. Test commit: `193109c31dfa36e19f8b4c1d3731c03c0d95f9e6`.


## 2026-12-01 — Diffusers Batch 3 verifier focused validation

- Recorded developer-local focused pytest result: 6 passed; two expected/non-blocking warnings (AnyIO pytest deprecation and duplicate ZIP fixture warning).
- Targeted Ruff passed after correcting one C401 and two SIM117 findings in the verifier tests.
- `compileall` for the verifier source and `git diff --check` were reported successful before the final test-only lint cleanup; neither was rerun after that cleanup.
- This closes focused source/test validation for the read-only verifier slice only. Managed offline candidate integration, safe package execution, installation, Registry publication, Runtime activation and MPS inference remain unimplemented/unverified.


## 2026-12-01 — Diffusers offline Runtime candidate identity

- Added a dedicated offline candidate schema derived from the verified transferred bundle, separate from the PyPI-bound candidate.
- Re-verifies archive checksum and exact bundle identity before candidate construction; fingerprint binds target, Python version, bundle/archive identity and sorted wheel inventory.
- Candidate remains non-installable; publisher identity and signature remain unverified. No package execution, installer integration, Registry publication or Runtime activation.
- Source commit: `c92f7df676b2bcb103136c871a8a9bfb614a342d`; digest-pattern correction: `824d59d081efef7d6a39bbe32ef8cf40e4e443f7`.
- Focused developer-local validation is pending; no PASS is claimed.

---

## 2026-12-01 — Diffusers Batch 3 offline candidate identity and focused validation

Added a dedicated offline Runtime candidate identity derived from a re-verified transferred bundle, distinct from the PyPI-bound candidate. The candidate binds target/Python identity, bundle fingerprint, detached archive digest/size and sorted wheel inventory; it remains non-installable and does not publish to Registry or activate Runtime. Developer-local focused validation is now recorded: 9 tests passed with 2 warnings; targeted Ruff passed after import-order correction; compileall and diff-check completed without reported diagnostics. Managed installation and execution remain blocked pending supported macOS isolation.

## 2026-12-01 — Diffusers Batch 3 macOS offline isolation primitive

Added a dedicated fail-closed Seatbelt runner and regression tests for the future offline managed installer. It explicitly denies network access, limits filesystem writes to private staging, restricts reads to system and selected Python runtime roots, and refuses to launch package-controlled commands unless a sandboxed preflight succeeds. No installer integration or Runtime publication is enabled yet; local validation remains pending.


## 2026-12-01 — CPC-001 Batch 4 focused Flutter regression result

Recorded the developer-reported command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart`: both focused files passed, with final output `00:01 +54: All tests passed!`. This validates the focused bridge and authenticated image-asset service tests after the nullable capture-metadata fix; it is not live WebView or full integration acceptance. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-01 — CPC-001 Batch 4 all-provider request correlation regression

Added a table-driven Flutter regression covering ordinary execution/planning admission and exact request-capture correlation across all five cloud WebView Providers and their short/canonical IDs. The new test source is committed; its updated focused test run is pending. It does not claim live Provider UI compatibility.


## 2026-12-01 — CPC-001 Batch 4 focused Flutter tests pass

The developer reran `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` after the all-provider request-correlation matrix was added. Result: `00:01 +55: All tests passed!`. This confirms the two focused Flutter test files, including the five-provider short/canonical ID matrix; it does not constitute live WebView or full integration acceptance.

## 2026-12-01 — Diffusers Batch 3 Managed Offline Runtime Installer integration

Added a transferred-bundle entry point to the existing managed Runtime installer, with archive/candidate revalidation, streamed wheel extraction and digest checks, sandbox-only venv/pip/probe execution, inactive atomic Registry publication and distinct `offline_bundle` provenance. Added focused regressions for candidate drift, sandbox fail-closed behavior and Registry serialization. Local validation is pending; target-host sandbox startup failure remains unresolved.

## 2026-12-01 — CPC-001 Batch 4 capture completion provenance hardening

- Hardened image capture admission to require a stable, request-correlated DOM completion probe, no visible Stop control, an enabled Send control, a connected fresh assistant node and a positive completion timestamp.
- Bound the final media metadata to the exact probe Request ID and capture generation; Desktop rejects stale or incomplete DOM completion evidence before transferring image bytes.
- Added focused negative regression cases for stale identity/generation, unstable response, active generation, disabled Send, detached response node and missing completion timestamp.
- Source: `126bc9cd90dff72598240031e67e5ae01c8a595e`, `cda291fef6abb073bc651c6c1239d94556512cd8`, `b36903e07e3dd13c2bf880b675fa26f5b67ac871`; tests: `61bda8a6e7bb5011857ce422255d066d2562dc9a`, `7feb7dbe264fccdf351abe86b0311afd5c049394`, `4341ca22455e89f40598949298d905aa231bb909`.
- Local retest is pending; live Provider UI compatibility remains deferred.

Implementation commit anchors: installer `fd7d9f6b9ca249a4c761de122cf6fe73491644b2`; sandbox runner `35508307cd50e4b6974a4c8476bf2b2481efb719`; Registry provenance `e3cf0a08afd33aa75ea899b9589c0934f65ab850`; focused installer tests `67f8966a2796e956d483a6cc40ea9788c873616b` and `01118c2b86ae6cd9125734a79c3ec49060ed4652`. Follow-up hardening and test corrections are listed in `docs/history/VALIDATION_LOG.md`.

## 2026-12-01 — CPC-001 Batch 4 all-provider WebView origin isolation

- Added fixed canonical hostname mapping for all five cloud WebView Providers and their short/canonical Desktop IDs.
- The Desktop send boundary now validates the active WebView hostname before any composer mutation or prompt submission.
- Exact hosts and true subdomains are accepted; cross-Provider origins, lookalike suffixes and non-target IDs fail closed with `provider_host_mismatch`.
- Added regression coverage for all five Provider hosts, aliases, true subdomains, cross-Provider origins and lookalike suffixes.
- Developer-reported focused Flutter validation passed: `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` — 56 tests passed. Live Provider UI validation remains deferred.

Source: `4085cecae5e85e3d3b9f45655c4ffc9330b820d4`; tests: `33bef7113b8de6234632f3c2ef3adc76d343a209`; protocol: `7ff172e252787088d6c115854db98554e1b61c81`; ADR note: `9a9f5492c51031f76891d6ce9ec336c2938cecca`.



## 2026-12-01 — Diffusers Batch 3 focused validation recorded; Seatbelt remains blocked

- Recorded developer-reported focused regression result: 76 tests passed, 15 subtests passed, with two non-failing warnings.
- Targeted Ruff, compileall and repository-root diff-check completed cleanly.
- The real macOS Seatbelt preflight failed with `diffusers_offline_isolation_preflight_failed`; no installation or package execution is authorized. No unsandboxed fallback or removal of network denial is permitted.
- Batch 3 source/test validation is PASS; actual installation, Runtime publication/activation, publisher identity, signature, human security approval and MPS inference remain blocked or unverified. See `docs/history/VALIDATION_LOG.md`.
 
## 2026-12-01 — CPC-001 Batch 4 Provider-scoped assistant response extraction

- Added fixed assistant selector and content-boundary profiles for Claude, Gemini, Copilot and Perplexity; ChatGPT retains its request-correlated network/SSE response path.
- Added visible assistant-root extraction with nested-match deduplication, DOM-order selection, and removal of hidden accessibility labels and UI controls from cloned response content.
- Removed whole-page body text as the ordinary response fallback for the four non-ChatGPT target Providers.
- Updated the completion observer to use the same Provider-specific selector profile and detect both newly appended turns and in-place latest-node updates.
- Added selector-profile regression coverage for all five Providers and short/canonical IDs.
- Local validation is pending; public selector references do not replace live authenticated WebView checks.

Source: `d4289a605eee98461366c603e85a64b4134acc59` (initial selector-scoped snapshot); deduplication: `af6c69b7696c485509a96fa830f8752bfadd237b` (assistant-root deduplication); non-target compatibility: `7f748421b10536a18bc564e5a272b0fb65515106`; Copilot whole-turn extraction: `0adec4349e06504004f335c1f2de6c17d6515ec3`; primary-selector priority: `4a6a1d7a6ae4f287dba7a45a1e76f83d53ec820f`; tests: `17ab225f6460c314ca7fd2547917d79070e0974f`; Copilot whole-turn regression: `2b1e9b328301c475b8a511dff823a38af1c76bfc`; protocol: `b70b5daf580c98ecf50df4842c074a4c0fc6915c`, `1cc1c418148acd71b0e65b75137252ccac347563`.

## 2026-12-01 — CPC-001 Batch 4 focused Flutter validation — 57 tests PASS

Recorded the developer-reported macOS command `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart`, which completed with `00:01 +57: All tests passed!` after provider-scoped assistant response extraction and its selector regression test were added. This supersedes the prior 56-test result for the focused files. Dependency resolution noted 22 newer package versions incompatible with current constraints; no dependency changes were made. This is focused Desktop validation only. Live Provider DOM compatibility, actual image capture, Backend API validation and integrated/live WebView E2E remain pending; Batch 4 remains PARTIAL.


## 2026-12-01 — Diffusers Batch 3 installer diagnostics and focused validation

- Seatbelt preflight now validates the same host-Python read policy used for package execution and exposes stable isolation diagnostics, including return code and signal name.
- The managed installer preserves the isolation failure diagnostics instead of reducing them to a generic installer error.
- Developer-reported focused local validation: 77 tests passed, 2 warnings, 15 subtests; targeted Ruff passed; compileall and `git diff --check` completed without diagnostics.
- Target-host Seatbelt preflight still fails with `SIGABRT` (return code `-6`). Real installation, package execution, Runtime publication/activation and inference remain blocked; no unsandboxed fallback is permitted.
- Commits: `848ef6075d83de0e512bcffce7f299ae144eae68`, `c1a5e4cc4c09a1561fe2f3462d684ed9658eab78`.


## 2026-12-01 — ADR-080 CU-E startup Request snapshot identity fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened `RequestStateManager.snapshot_requests` to reject invalid Request-store keys, unreadable embedded Request IDs and key/state identity mismatches before copying or returning a recovery candidate. Failures are isolated per candidate with metadata-only diagnostics; independent valid snapshots continue. Regression source covers all three rejection cases. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 exact assistant-node provenance hardening

- Bound generated-image capture to the exact DOM completion-probe object and assistant node selected at capture start.
- Revalidated Request ID, capture generation, probe identity, node identity and node connectivity during asynchronous byte retrieval and before capture completion; final metadata must prove these invariants before Desktop reads image chunks.
- Required the selected assistant node to remain unchanged for the full DOM stability interval, preventing a replacement node with identical text/HTML from inheriting the prior node's completion proof.
- Added Desktop negative metadata regressions, including rejection of each missing provenance assertion, and Backend cancellation-tombstone coverage for late image ingress.
- Source commits: `5e7ca5853f902472281c82cc26423e1d2b5bb77d`, `156745fcdb98df8cfc57d4a4647b3ea7c928243d`, `01d30e723d140eec1817a390d8d0bfe2a95b8d33`, `e426d17b03db5afc7939325c435c71fae6f64ecd`.
- Local validation after these changes is pending; Batch 4 remains PARTIAL and live WebView E2E remains deferred.


### CPC-001 Batch 4 — per-chunk capture provenance

The Desktop image reader now repeats exact Request/generation, probe-object, assistant-node, connected-node and stable-completion checks for every Base64 chunk, followed by a final proof before capture buffers are consumed. Source commit: `2d39f70e9e39dbb8fd4b7a44223ab6f9df109cec`. Local validation remains pending.


## 2026-12-01 — ADR-080 CU-E built-in Request snapshot identity types (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup Request snapshot identity checks to require exact built-in string types for the Request-store key and embedded `request_id`. The embedded identity is type-checked before equality, preventing arbitrary objects or string subclasses from executing custom comparison behavior during recovery enumeration. Added regression source with a comparison-raising identity object. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `658badb07edca52a51bc6ce4e20036f9477ea2da`.
Regression commit: `a93bb159cfbf682235b62f386afd3ce9f909ac4b`.


## 2026-12-01 — Diffusers Batch 3 cancellation cleanup regression

- Added coverage for cancellation at the first offline-installer staging checkpoint.
- The regression verifies no sandbox or package-controlled process starts, an existing active offline-bundle Runtime remains unchanged, and owned staging is cleaned.
- Source/test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.
- Local validation is pending; the previous 77-test result predates this test. The macOS Seatbelt preflight remains blocked (`SIGABRT`, `-6`); no real installation is claimed.

---

## 2026-12-01 — CPC-001 Batch 5 evidence consolidation started

- Recorded developer-reported focused Desktop validation: **57 Flutter tests passed** across the WebView bridge and Chat image-asset service test files.
- Recorded developer-reported focused Backend validation: **28 pytest tests passed, 1 non-blocking AnyIO deprecation warning** across Provider output ingress and Chat asset API tests.
- Recorded targeted Ruff clean and targeted compileall completion without diagnostics.
- Updated CPC-001 documentation to distinguish focused regression evidence from full-project regression and live macOS WebView acceptance.
- Batch 5 remains ACTIVE. Full Backend/Desktop/local-model non-regression suites and live five-Provider / same-conversation image acceptance remain pending; CPC-001 is not closed.


## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence

- Hardened the final known pre-registration Worker-refusal cleanup boundary to require exact built-in Request/Operation/digest strings and type-check persisted claim fields before equality.
- Added regression coverage for string-subclass inputs and comparison-raising stored values; invalid claims cannot trigger a Request-store write.
- Source: `5ec77784da0786d142c0315a00d29193f07c3845`; regression: `3cc72a7bde561e1535a906f1f9e823a070f63e12`.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence

- Hardened the retained compatibility feedback-claim preparation helper to require exact built-in string inputs and type-check stored Request/Operation/claim identities before equality.
- Added regression coverage for string-subclass inputs and comparison-raising stored values; malformed claims cannot trigger a Request-store write.
- Source: `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression: `1b09016f6eed4abeb97445d98ed611fd9a235139`.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence

- Hardened the atomic Operation-scope-release/feedback-claim and Worker admission boundaries to reject custom Request mappings and type-check lifecycle/claim strings before equality.
- Require the execution-admission fence to be absent/`None` or exactly `False` at both the claim and final task-registration boundaries.
- Added regression coverage for custom mappings, string-subclass lifecycle fields and already-admitted Request state.
- Source: `154c26b3ddd56420c9525673c7e7d835bfae9447`, compatibility follow-up: `791fdbd2da8da992079fec2f839bfbda43855498`; regression: `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence

- Hardened startup recovery to reject custom Request mappings and require exact built-in Request-store key, embedded Request ID and lifecycle status values before snapshot/copy and live compare-and-persist.
- Specialized feedback-dispatch interruption classification now requires exact built-in claim-state, Operation ID and digest strings; malformed metadata receives generic recovery, not the specialized claim classification.
- Source: `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression: `2cce58020086d7ad67fdb40ac7f46ff50f607b60`.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.



## 2026-12-01 — ADR-080 CU-E feedback-resume snapshot identity hardening

- Require exact built-in Request and Session dictionaries at the central feedback-resume entry.
- Independently reject custom Session mappings at the final Worker admission guard; preserve the durable feedback claim on guard rejection.
- Validate Session resource-budget metadata as a built-in dictionary before comparison.
- Add/update focused regression source for custom Request/Session mappings.
- Source commits: `581907f7b26f6380aeb5eead0e77a95ba5e1deef`, `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`; regression: `466296c85d382005837bc7ae7619732647bdf456`.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E bounded canonical feedback JSON tree

- Added a bounded built-in JSON-tree validator at the digest canonicalization boundary.
- Both persisted Operation-feedback and approval-rejection validators now reject custom nested containers/scalars, non-string object keys, cycles, depth greater than 32 and more than 4096 visited values before schema inspection or digest comparison.
- Required exact built-in top-level feedback dictionaries; canonical serialization continues to reject non-finite numbers.
- Added regression source for nested custom Mapping/list/string values, cycles, excessive nesting and custom approval-feedback mappings.
- Source: 1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b; regressions: 2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Batch 3 sandbox executable allowlist

- Restricted offline sandbox payload execution to the exact host Python interpreter or a regular interpreter resolved inside private staging.
- Rejected external/relative executables, staging interpreter symlink escapes and NUL-containing command arguments before preflight or process creation.
- Added regression coverage for external shell and symlink-escape rejection.
- Local pytest, Ruff, compileall and diff-check are pending; the target-host Seatbelt SIGABRT remains unresolved.
- Source commit: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`; test commit: `bb67c5b88a6bef6a672e354abcb137d1b6714530`.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E approval-rejection retry proof hardening

Hardened the already-rejected Operation retry evidence boundary: exact built-in Request/Session and ledger container types are required, all event entries are validated before a match is accepted, and untrusted identity values are type-checked before equality. Added regression source for custom containers and equality-raising values. Validation was not run by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E complete feedback-candidate validation

Unified live feedback resume and startup recovery on one complete-ledger selector. Every feedback candidate is validated before selection, so malformed older OperationVerified/Reconciled/ApprovalDecided evidence cannot be masked by a newer valid event. Added regressions for malformed earlier candidates, equality-raising fields and mismatched caller Request identity in the approval retry path. The retry helper now also requires both stored Request and Session identities to match the caller Request ID. Validation was not run by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E feedback source snapshot and reconciliation hardening

- Require exact built-in Session/Operation snapshots and bounded canonical JSON source trees before constructing verified Operation or approval-rejection feedback.
- Require exact built-in Session snapshots and exact Operation identity/status/digest arguments during feedback replay validation.
- Validate Request/Operation/fresh Session snapshots and the complete prior Session event ledger before cross-store terminal Operation reconciliation accepts OperationVerified/Reconciled proof.
- Add regression source for custom source mappings/containers, untrusted identity subclasses and malformed/equality-raising reconciliation events.

Tests and static validation were NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E terminal Request reconciliation identity fence

- Reject custom Request/Session mapping snapshots in the shared immutable-binding assertion.
- Require exact built-in strings for all Request/Session binding fields before comparison.
- Validate bounded Request and Session snapshots before terminal Request reconciliation and require an exact active Operation ID before recording ReconciliationRequired.
- Add regression source for custom mapping snapshots.

Tests and static validation were NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — Diffusers Batch 3 Seatbelt loader compatibility follow-up

- Added narrowly scoped macOS system read roots and file-map-executable permissions for system frameworks and /usr/lib, based on a successful target-host diagnostic.
- Preserved deny-by-default, deny-network and staging-only writes; did not add the diagnostic's blanket filesystem read permission.
- Added a regression for loader permissions and rejection of broad root-subpath access.
- Source commits: 0cb41e8242103ccffd443849acf505885c7192a1, 2bef3994d62ae12095af64a2322c7dc9670c239c; test: 9f466f8be5c4150eb29d00e18bb3fba0bb301aef.
- Local validation and actual production preflight rerun are pending; no installation or Runtime activation is claimed.

## 2026-12-01 — Diffusers Seatbelt bounded diagnostics and macOS runtime integration regression

- Added opt-in, bounded (8 KiB) stderr capture for the offline sandbox runner while preserving discarded stdout/stderr by default for production calls.
- Failed sandbox commands now expose their exit code, signal name and opt-in diagnostic excerpt through the typed isolation exception.
- Added a macOS-only integration regression that creates a copied staging venv under the production Seatbelt profile, then executes its interpreter under the same network-denying profile.
- Local validation of these latest source/test commits is pending. Batch 3 remains PARTIAL/BLOCKED; no successful host/staging interpreter execution or installation is claimed.
- Source: `5aeac291be7db54ed54708d8e9b259825ab1d252`, `154fdce63e2e0a319dbc302044a31059fcdf2eda`; tests: `5cb8833ffd7da3b4f18b1aed8ef0cec0ce3cd5b1`, `aea465f5f4f2b4f46aff43330dc3fddcb90c10dc`, `7015abe5bd91a527e613a8ea5e034f8a25f22911`, `3d461a7029f9dcaf252270a71d7dda4fcdce1cb5`.

## 2026-12-01 — Scope executable mappings for macOS Seatbelt Python launch

- Addressed the local macOS integration failure (`sandbox-exec` exit 71 / `Operation not permitted`) by allowing executable mapping only for the exact host Python launcher/realpath and for executables beneath the private staging root.
- Added lexical launcher path and its parent to the narrowly scoped read roots so `execvp` can traverse a venv launcher symlink; the resolved executable and parent are also covered.
- Added regression assertions for the host interpreter mapping and staging-only executable mapping. No broad filesystem reads or network permissions were added.
- Local validation of this change remains pending. The prior local run reported 10 passed / 1 failed against the previous commit; do not treat that run as validation of this fix.
- Commits: `8570b8e5717af2d0e1a8a238a9245c3ea90911f5`, `5e84305777b338e2d35337508f5bbf14e5f83b5b`, `665607e08eca450f3b975814b4a486b74465c2b0`.

### Seatbelt host Python launch path

- Updated the sandbox runner to execute the resolved host Python target directly when the validated command names the exact host interpreter. This avoids relying on Seatbelt to traverse a venv launcher symlink during `execvp`; the host interpreter remains explicitly allowlisted and no arbitrary executable is permitted.
- Added a unit regression assertion for the normalized launch path. macOS host/staging Python integration remains unvalidated pending the user's local test result; offline runtime status remains BLOCKED.

### Seatbelt staging-path metadata traversal

- Added exact directory-vnode metadata permissions for the ancestor chain of the private staging root. This permits filesystem path traversal to the staging directory without granting directory-content reads or write access outside staging.
- Regression assertions cover the staging ancestors. The local macOS venv integration still requires rerun; runtime remains BLOCKED until it passes.


## 2026-12-01 — Diffusers Seatbelt canonical staging-path normalization (LOCAL VALIDATION PENDING)

- Normalize absolute command arguments and HOME/TMPDIR/VIRTUAL_ENV values only when their resolved targets remain inside the private staging root. This removes macOS temporary-directory aliases such as /var/folders when the canonical Seatbelt profile is rooted at /private/var/folders.
- Paths outside staging remain unchanged; deny-by-default, network denial and staging-only writes are unchanged.
- Added regression coverage for in-stage canonicalization and preservation of external paths.
- Local macOS Seatbelt integration rerun is pending; no installation, Registry activation or inference is claimed.
- Source: 3319a92f44172df4623fbe1911b8408d58c8697b; regression: 473da80c3c1d24d3ac88e212d1db276d00e3ba73.


## 2026-12-01 — CPC-001 Batch 5 ChatGPT outbound mismatch diagnostics

- Recorded a repeated developer-local macOS ChatGPT WebView smoke: Backend health, app launch, WebView preflight and provider send transport succeeded, but the Request failed closed at exact outbound prompt verification.
- Captured body was parsed from `init.body`; one same-length 1497-character candidate differed from the expected prompt at UTF-16 index 37 (common prefix 37, suffix 15). This narrows the mismatch to prompt/editor/request serialization but does not yet identify the transformation stage or character.
- Kept exact prompt equality enforcement unchanged. No source fix or live-response acceptance is claimed.
- Recorded separate unresolved Request reconciliation/resource cleanup and runtime configuration diagnostics without attributing them to the ChatGPT mismatch.
- Evidence: developer-supplied macOS transcript for Request `35fcae80-0aa3-4e47-a48f-d327ff0af511`; Validation Log entry dated 2026-12-01.
- CPC-001 Batch 5 remains ACTIVE.


## 2026-12-01 — Diffusers Seatbelt exact Python base executable access (LOCAL VALIDATION PENDING)

- The macOS venv bootstrap may copy `sys._base_executable`, which can be a Homebrew `opt` symlink distinct from `sys.executable`. The Seatbelt profile now permits read and executable mapping of only that exact path and its resolved target, with exact ancestor-directory metadata traversal.
- No broad `/opt/homebrew` read rule, network access or writes outside staging are added.
- Regression assertions cover the lexical and resolved base executable and reject a broad Homebrew subtree rule.
- Developer-local macOS integration validation is pending. No package installation, Registry activation or inference is claimed.
- Source: 88809e61f084dd1cf895f597ae355813073df353; regression: b14c5a3b731d037d8046ad088ee333f617f36270.

## 2026-12-02 — Diffusers Seatbelt exact executable metadata permissions (LOCAL VALIDATION PENDING)

- The reported macOS integration failure persists at the exact Homebrew `sys._base_executable` path after the prior file-read and executable-map grants.
- The profile now grants `file-read-metadata` for only the exact lexical and resolved host/base Python executable files, separately from directory-vnode metadata traversal. No Homebrew subtree read, network permission or external write is introduced.
- Added a regression assertion that both base-executable path forms receive the exact metadata grant.
- Local macOS integration rerun is pending; this is a targeted diagnostic fix, not a sandbox PASS or installation claim.
- Source: `4a7609124a38c96768a3385f5d6e12fd7e81c11e`; regression: `5900a9ffbd5a9c7a8a64e0701d3376ebda78a7a1`.



## 2026-12-01 — ADR-080 CU-E exact Session lifecycle scalar fence (SOURCE + REGRESSION; VALIDATION NOT RUN)

Feedback resume now type-fences the initial Session ID, positive revision, lifecycle status, cancellation state and active-slot identifiers before comparison. The same shared predicate validates fresh Session snapshots at terminalization, atomic scope-release/feedback-claim and final Worker admission boundaries. Custom scalar values (including equality-overriding revision objects), malformed lifecycle fields and non-string active identifiers fail closed before equality, scope release or Worker submission. Existing Session revision matching, Request admission-lock atomicity and at-most-once feedback semantics are preserved.

Implementation: `backend/agent/task_runner.py`; regression source: `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
Source commits: `d9d1ed08c89f248e8f29e1eb4b318d2435f71880`, `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``.
Regression commit: `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.


 
## 2026-12-01 — Project/Conversation context ownership isolation

- ExecutionEngine now resolves durable ProjectContext by the request's Project ID instead of reusing one global default context for every project.
- Response-only CHAT/QUESTION requests no longer create/update Project task-history records or return unrelated Project context; transcript context remains bound to the explicit Conversation ID.
- Removed the production global ContextEventListener subscription that previously appended events from all requests into the default Project context. Provider/action metadata is now written through the owning project's execution context.
- Added regression source for per-project isolation and single-/multi-Provider Chat exclusion. Local validation is pending; no test PASS is claimed.
- Existing default-project data is preserved; no automatic migration or deletion was performed.

## 2026-12-02 — ADR-080 CU-E startup terminal snapshot omission retry

- `snapshot_requests()` now retains eligible terminal Computer Use Request IDs in the in-process terminal cleanup retry set when an individual initial deep-copy fails.
- The failed candidate remains unchanged and is not sent to cross-store cleanup during the failed snapshot pass; unrelated Requests continue. The existing retry sweep performs the later isolated callback outside the Request admission lock.
- Added regression source for transient initial copy failure and successful retry. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `25eb26babdac6914b2835c7f2027faa3cd911c48`; regression: `e5164c8470d681207573a4f331b2c4d5a6edf7ec`.



## 2026-12-02 — Diffusers Seatbelt exact sysconfig Python alias

The offline sandbox profile now recognizes CPython's configured base-interpreter path from `sysconfig.BINDIR` when (and only when) that exact executable resolves to the already verified `sys._base_executable`. The exact alias receives literal read, metadata and executable-mapping grants required by venv bootstrap; its ancestor directories receive metadata-only traversal grants. No Homebrew subtree read grant is added. A regression assertion covers the configured alias when present.

Source commit: `4e27bac85f32f71daa94dd298e9a11a7ed090d0f`. Test commit: `e2ecdb1342860006b6037a95c5a4c743925e62cd`. Local validation after this change is pending; the prior developer run remains 1 failed / 11 passed with EPERM on the configured Homebrew alias. No installation or isolation PASS is claimed.


## 2026-12-02 — Seatbelt Homebrew opt/bin alias identified and narrowly allowlisted

- Developer diagnostics confirmed that `/opt/homebrew/opt/python@3.14/bin/python3.14` is a symlink resolving exactly to the verified `sys._base_executable` in the Homebrew Cellar. Both `/opt/homebrew/opt/python@3.14` and the executable path itself are symlink components.
- The runner now derives this one Homebrew formula-prefix `bin` alias from the validated CPython framework prefix, requires the executable itself to be a symlink, and admits it only when strict resolution equals the verified base executable. Exact file read, metadata, executable mapping and ancestor metadata permissions are emitted; no Homebrew subtree permission is added.
- Regression coverage asserts the exact alias and its symlink vnode metadata rules when the current interpreter layout exposes the verified alias.
- Source: `be863e241a462134df68a88c8da4563826ac487d`; test: `aef1bb7784745a3ea4ffb81a24fe036978a2c53b`.
- Local validation of this follow-up is pending. The previous run remains 1 failed / 12 passed; no PASS, package install, Registry activation or MPS inference is claimed.


## 2026-12-02 — Conversation-owned context routing Ruff follow-up

- Developer-local focused unittest output reports 8 passing RequestWorker/ExecutionEngine context-scope tests.
- The developer's Ruff rerun identified two remaining findings in `request_worker.py`: import formatting (I001) and one `asyncio.TimeoutError` alias (UP041). Both were corrected in source commit `a6f822995509fc2c6dfa183e45d20e753effe117`.
- Post-fix Ruff and behavioral revalidation are pending; see `docs/history/VALIDATION_LOG.md`. This is not a full backend or E2E acceptance claim.


## 2026-12-02 — Conversation-owned context routing focused validation PASS

- Developer-local focused unittest selection passed: 8 tests across RequestWorker Conversation scoping and ExecutionEngine ProjectContext isolation/deletion/response-only behavior.
- Targeted Ruff check passed with `All checks passed!` across the four changed Python source/test files.
- This confirms only the focused regression/lint scope; full backend and Desktop E2E acceptance are not implied.
- Exact commands and evidence boundary: `docs/history/VALIDATION_LOG.md`.


## 2026-12-02 — Batch 3 pinned CPython packaging source

Added a macOS packaging-script source slice to stage the exact PBS 20261124 CPython 3.14.10 ARM64 install-only runtime. It pins asset ID/size/SHA-256, verifies download bytes, validates archive path/type/link constraints including dangling-link rejection before extraction, preserves upstream runtime notices, and records provenance. Commit: `b5874714e1b3dfc4618864ff1ca23d48954b6fa4; link-target hardening 2494d268aaefeda5de793be9455952ca6f19d493; bounded tar-reader 7eec7b8a8cb5a3459086dae4fb2b47aa35e68366; executable-mode correction a6ed4140c6f2aef01de37acba59d8c1fccbbaea3`. Local validation and Xcode packaging are pending; the Batch 3 install gate remains closed.


## 2026-12-02 — ADR-080 CU-F read-only Workspace Tool source

- Added Backend-owned `inspect_workspace` and `read_workspace_file` Provider Tools through a trusted Local Agent handler.
- Bound new Computer Use Sessions to the active Workspace identity without performing Workspace I/O inside the Request admission lock.
- Enforced exact active Session/Tool correlation, Request and deadline fences, post-read rechecks, descriptor-relative no-follow path access, strict UTF-8 and bounded directory/file output.
- Workspace proposal, mutation and test/process Tools remain unregistered pending their separate digest-bound Workspace Operation approval and Action execution boundary.
- Regression source added. Tests, lint, formatting, static checks and runtime validation NOT RUN by explicit user instruction. CU-F remains in progress.


## 2026-12-02 — ADR-080 CU-F independent Workspace proposal/approval source

- Added `propose_workspace_changes` as a side-effect-free Provider Tool.
- Added separate durable Workspace Operation records, distinct from Computer Use UI Operations.
- Canonicalized proposed Actions with ActionProtocol; restricted mutation Actions to the Workspace allowlist and derived/validated every relative path.
- Bound the immutable digest to Request, Session, Conversation, Provider/Model, Workspace identity, policy fingerprint, exact Actions, path set and deadline.
- Added authenticated Desktop list and exact-digest approval/rejection endpoints; terminal Request cancellation invalidates pending/approved Workspace proposals.
- Regression source added. Tests, Ruff, formatting, static checks and runtime validation NOT RUN by explicit instruction. CU-F remains in progress; no mutation or process Tool is enabled.

## 2026-12-02 — ADR-080 CU-F durable Workspace Operation claim source

- Added an exact-digest claim transition for approved Workspace Operations, bound to Request, Session, Conversation, Workspace and policy fingerprint.
- Added terminal result persistence restricted to stable result codes; repeated claims and stale bindings fail closed.
- Added interrupted-claim recovery to `outcome_unknown`; unknown outcomes are never replayed.
- Added regression source for one-time claim, stale policy, interrupted recovery, exact-digest result recording, legacy approval-record compatibility and terminal-state consistency.
- No Action or ProcessManager execution is connected. Cross-process exclusion and startup recovery wiring remain pending. Tests/static validation NOT RUN by explicit instruction.

## 2026-12-02 — ADR-080 CU-F cross-process ledger serialization

- Added a persistent OS-level exclusive lock around Workspace Operation ledger transactions, supplementing the in-process lock.
- POSIX flock and Windows byte-range locking are supported; unsupported platforms fail closed.
- Added lock-descriptor regular-file validation and no-follow opening where supported.
- Added regression source for two spawned processes racing to claim the same approved Operation.
- No Action/ProcessManager execution was enabled. Tests and static validation NOT RUN.

## 2026-12-02 — ADR-080 CU-F closed Workspace proposal parameter schema

- Replaced unbounded nested Action parameters with bounded closed properties and explicit required/additionalProperties constraints.
- Added trusted per-Action required/allowed parameter enforcement, bounded content and lowercase prior-digest validation.
- Added regression coverage for all five Action shapes and malformed/missing/extra parameters.
- Workspace Action execution remains disabled; local validation pending.

## 2026-12-02 — ADR-080 CU-F approved Workspace Action dispatch source

Registered the identity-only execute_workspace_action Tool and connected it to the trusted Local Agent's canonical ActionExecutor path. Dispatch requires a separately approved digest-bound Workspace Operation; the complete immutable Action set is validated before claim, and the durable claim is serialized against Request cancellation. Side effects run outside the Request lock under the Worker Lease, with freshness and Workspace identity checks and no-replay UNKNOWN handling. run_workspace_tests and Desktop approval UI integration remain pending. Validation NOT RUN.

Source commits: handler 77429e7ff9872b17fe0081ef64e1534c369d2ce4; Registry schema ce6904e1340fe177081d5616f95dc6ce8bbeabc9; AgentContainer composition 84450e9106ead03c1057d36ae9b7f2fd9877d90c; schema regression 86645c044e6a7a14750194d960aaf678838d1453. Follow-up source/documentation commits: handler boundary wording b462328995d0b3bf8eb0496a21634f8df247a1ee; Registry documentation 9373a90911f772fe56dd836aebc96893742d503e; composition comments 08397e03a5f6963032a3c26d43f2e36a39959d6b; architecture note e88b4d82ce8acd10ffd279017c6825e49ea35327.

## 2026-12-02 — ADR-080 CU-F fixed-profile Workspace test execution source

Added the two-phase run_workspace_tests Tool and immutable, separately approved test Operation. The Backend binds one Python test-file path and SHA-256, fixed python_pytest profile, timeout/deadline and complete Request/Session/Provider/Model/Workspace/policy scope. After approval, execution uses only the Backend's Python interpreter and fixed pytest argv via ProcessManager (shell=False), with request-scoped cancellation, lease deadline, no-follow target checks and bounded output. Unknown outcomes are non-retryable and never replayed. Worker Lease expiry is capped by original Operation expiry. Request cancellation now latches before process registration. Validation NOT RUN.

**Implementation commits:** Workspace test Operation/lease: 856a82220479d0d3c6dede0edc0c440d93c2dc73, ec8cf7441b2f73481341d9a55000ef4c8edd22b5, 90ccbc06730ff1b1e07a2b2659657914b3c7c50f, 362a4857ea9e9f36457176b1c2a615e1759c1413. Trusted test/action handlers: 650a8bc6b6b1d7d87ed5067dc92dc180fba5b6f5, 7ad469fb7c235ed64724db38331532288917e12e, 8105ad6950c324bd44238fee002f9cc4902e954f, 242298fe3ccb3cc0b274a8032f43a1bcbf143926. Registry: d61123ee7485412d0349c3884f837336a4ee4779. Tool Result status: 86be65c1b7ea3a58920419ba73df3115941dc13e. Composition/cancellation: c8a61c73d3d0521beb562fcbb75e33ab99f58646, 13063e275e3ed42c099f37bf5df948c51a7d5aae, d8bdf0e7d6cc134daea8271869402e2c0cccef4e. Regression source: 1a086935c8a0bf307aeb9d42d3caf6e4fb3f6f4c, 7b79c7ea1cf55b70293fa15c18d76f6ad15083af, dd5f91b5fb7c40673594247e5b16f8c9bc76e3db.

**Final source follow-ups:** test target policy/result freshness: handler commit a4a953405bbb6f43bc4e2e06039533e6fd4b6239; regression commit 95c4d6fd0040448e23bb96b841b25b05d2f991b3. Desktop approval UI gap recorded in c3bcf5c33db93bdca69e46aa133adbd745dc2a67.


## 2026-12-02 — Request recovery regression isolation and deadline comparison correction

- Isolated the terminal-reconciliation regression test in a temporary RequestStore so it does not collide with persistent developer-local request IDs.
- Corrected the Computer Use deadline guard: the UTC comparison against the current time is now executable code rather than text accidentally swallowed by an inline Ruff comment. This restores the intended expired-deadline check and avoids rejecting every otherwise-valid deadline.
- Removed an unused BLE001 suppression and retained Python 3.10-compatible `timezone.utc` usage with a targeted UP017 suppression.
- Developer-reported validation on the prior revision: the focused recovery suite had one setup error (persistent request ID collision) and Ruff had three findings. Re-run both locally against this commit; no post-fix PASS is claimed.

## 2026-12-02 — Computer Use Request deadline guard regression coverage

- Added focused RequestStateManager regressions proving that a correctly bound active Computer Use Request can pass the Session transition deadline guard and that an expired Request is rejected.
- These tests specifically protect the UTC comparison restored in the preceding fix.
- Developer-local execution of the new tests and targeted Ruff remains pending; no validation PASS is claimed.

## 2026-12-02 — Isolate RequestState persistence test storage

- Added a per-test temporary RequestStore fixture for tests that previously constructed RequestStateManager with its shared default `data/requests` directory.
- This prevents pre-existing local Request JSON files from changing recovery candidate counts or colliding with fixed test request IDs, while retaining shared storage within each individual test where required.
- Added the missing `patch` mock import and removed the unused `Path` import.
- Latest developer validation before this change: recovery suite 8/8 passed; persistence suite reported 4 failures and 4 errors, including persistent-store contamination and undefined `patch`; Ruff reported the corresponding unused/undefined imports. Re-run locally after pulling; no post-fix PASS is claimed.

## 2026-12-02 — Align persistence regressions with strict snapshot contracts

- Updated the unreadable-status subclass regression to assert the current fail-closed behavior: non-exact dict snapshots are rejected as invalid state before invoking overridden mapping accessors.
- Updated the snapshot-copy diagnostic assertion to the current stable event name, `REQUEST_RECOVERY_SNAPSHOT_READ_OR_COPY_FAILED`.
- Live snapshot-failure tests now inspect the internal status field directly after deliberately injecting an uncopyable payload; calling the public defensive-copy getter in that state would itself correctly raise the injected deepcopy error and would not test recovery behavior.
- Latest developer run: recovery tests 8/8 passed; persistence tests had 4 errors/failures due these stale assertions/getter usage; Ruff passed all checked files. Re-run locally after pull; no post-fix test PASS is claimed.

## 2026-12-02 — Diffusers managed CPython installer focused validation

- Developer reran `compileall` for the installer and its focused test module; compilation passed.
- `tests.test_diffusers_offline_runtime_installer` passed all 8 tests after correcting the frozen app fixture to match `Contents/Resources` in the `.app` bundle.
- Targeted Ruff reported `All checks passed!`.
- This closes focused Python installer/resolver validation only. Native macOS XPC/Worker execution, signing, effective sandbox confinement, end-to-end wheel installation and Registry activation remain unvalidated/gated; Batch 3 remains PARTIAL/BLOCKED.


## 2026-12-02 — ADR-131 local ad-hoc XPC development profile selected (DESIGN ONLY)

Selected a development-only path for exercising the macOS XPC build/protocol without paid Apple Developer Team provisioning. The profile will use ad-hoc signing, retain App Sandbox and inherited Worker sandbox, replace the App Group dependency with a private XPC-service container, and bind local peers to exact signed identifiers. It is explicitly non-executing: CPython/pip/wheels remain disabled and execution_enabled=false. Production Team-bound signing and App Group requirements remain unchanged. No source implementation or macOS validation was performed in this design update; Batch 3 remains PARTIAL/BLOCKED.


## 2026-12-02 — CU-F UTC alias regression correction (USER-REPORTED FAIL; SOURCE FIX COMMITTED; REVALIDATION PENDING)

The developer reran the two focused unittest modules after the Ruff cleanup. The Workspace handler module ran 16 tests and failed 4 with NameError: `timezone` remained at three runtime call sites after its import was replaced by `UTC`, and the test module referenced `UTC` without importing it. The ProcessManager module ran 21 tests and failed 3 because terminal evidence timestamping still referenced `timezone.utc` after the import cleanup. These failures are import-alias regressions; no behavior-level assertion failure was reported.

Corrected all remaining UTC references to use the imported `datetime.UTC` alias consistently, including the Workspace test fixture. Source commits on `main`: `2c8ca9bdeae397e30459b9c92f868cf566447c4d` (Workspace handler), `b3fb8b3375c7cf2eb7f43b519bb775b416e9d603` (ProcessManager), and `a2ee15e48f1448870d88b9cf1e4258b54acc9920` (Workspace tests).

The supplied local evidence is FAIL (16 tests: 4 errors; 21 tests: 3 errors). Post-fix unittest and targeted Ruff validation have NOT RUN; no PASS is claimed. Next step is to pull `main` and rerun both focused unittest modules and targeted Ruff. Production Workspace mutation execution remains gated.


## 2026-12-02 — CU-F focused unittest PASS; final import-order lint cleanup pending recheck

Developer-local evidence on the UTC-corrected `main` revision: `test_computer_use_workspace_tool_handlers.py` passed 16/16 and `test_process_manager.py` passed 21/21 (37/37 total). The targeted Ruff command over the seven CU-F files then reported exactly three fixable `I001` import-order findings: WorkspaceToolHandlers, ProcessManager and its Workspace handler test module. No runtime or behavioral test failures were reported in this run.

Applied import-order-only corrections directly on `main` (no behavior changes): `f6b4f9b00a54bf822b36d7ba3969a5661065bb7f` (Workspace handler), `76ae66067ad204599c95ba5281fd5d4715175df1` (ProcessManager), and `88c3ea68f335f8bbb689a024a396d1d52283a487` (Workspace handler tests). The 37/37 test result is developer-reported evidence on the immediately preceding UTC-corrected revision; tests have not been rerun after these import-only edits. Targeted Ruff recheck is pending, so lint is not yet marked PASS. CU-F remains in progress and production Workspace mutation execution remains gated.


Import-order follow-up: final inspection of Ruff's suggested grouping showed the test's `agent.filesystem` import belongs after `agent.core.request_state`; this ordering was corrected in `ff04da3fa057a6a48a49e3fc22e8835710bbaaee`. Ruff has not yet been rerun on the final tree.


## 2026-12-02 — CU-F Desktop Workspace Operation response binding

Hardened the authenticated Desktop Workspace Operation service: list and decision responses are now checked against canonical immutable Operation/Approval/Conversation/digest bindings, nested envelope identity, Request ID and the known lifecycle status set. Added regression tests for cross-Conversation leakage, nested identity mismatch, unknown statuses, cancellation compatibility and decision-response identity mismatch. Local Flutter formatting/tests/analyzer remain pending; no validation PASS or production execution enablement is claimed.

Follow-up: require the nested immutable envelope Request ID to match the top-level Request ID and add a negative regression for mismatch.

## 2026-12-02 — CU-F Desktop response binding validation

Developer-reported local checks: WorkspaceOperationService regression suite passed 9/9 and targeted Flutter analyzer reported no issues. Dart formatting verification remains pending because its command was not present in the supplied terminal output. No dependency upgrades were applied. Production Workspace execution remains gated.

## 2026-12-03

- Added a fixed `--offline-runtime-capabilities` opt-in to the sandboxed macOS Runner process. The Runner calls the existing read-only XPC capability method directly, avoiding an invalid standalone launch of the sandbox-inheriting helper. Added exact-argument XCTest coverage. Local validation pending.

## 2026-12-03 — CU-F Workspace Operation recovery formatting check (LOCAL WORKTREE ONLY)

The developer ran Ruff formatting on `workspace_operation_store.py` and `test_computer_use_workspace_operation_store.py`; the subsequent `ruff format --check` reported both files already formatted. This is developer-reported formatting evidence for the local working tree only. The resulting formatted contents have not been synchronized to `main`, and tests, Ruff lint, compileall and runtime validation for the recovery-isolation change remain pending. Production Workspace mutation and test execution remain gated.

## 2026-12-03 — CU-F Workspace Operation recovery isolation locally validated

The developer's local targeted Ruff check passed for `agent/computer_use/workspace_operation_store.py` and `tests/test_computer_use_workspace_operation_store.py`. The focused unittest module passed **29/29**. This confirms the per-record recovery-failure isolation regression and targeted lint scope only; full-backend, Desktop/E2E and production acceptance are not implied. Production Workspace mutation and test-execution gates remain unchanged.

## 2026-12-03 — CU-F Workspace approval rendering and frozen-runtime safety

Corrected the Desktop Workspace approval card to display the canonical Action `name` stored in immutable Operation envelopes; updated the widget fixture to match the Backend contract. Also prevented the packaged PyInstaller Backend bootloader from being mistaken for a Python interpreter: frozen builds omit the pytest Tool schema/handler unless a trusted absolute interpreter is explicitly supplied. This deliberately fails closed and does not claim packaged pytest support. Local validation is pending. Production Workspace mutation remains gated.


## 2026-12-03 — CU-F provider schema lint follow-up

The developer-reported focused provider/handler/composition unittest selection passed 51/51. The accompanying Ruff run found four lint issues; source fixes on `main` moved Mapping to `collections.abc`, use `TypeError` for invalid object inputs, and normalized the composition import block. Commits: `95e660886e1ea2e19e03a2e74407756cd07da84f`, `7710930370f9ae67defcff128bd4999f5dea2d6f`, `13d90b7fcb806952f7d7cb88836af132e4268fd0; final single-name import wrapping and duplicate-module merge: `679f5dd050ab77478098eba9a1652dca4bcfced3``. Post-fix validation is pending; CU-F remains in progress and production Workspace execution gates remain closed.


## 2026-12-03 — CU-F final import-order correction

The developer reran the focused selection: 51 unittests passed; Ruff reported one remaining `I001` in the composition root. Corrected imported-name ordering and class separation in commit `16fabe0ccb28ac20589f9ad7637b8f2ad20bd416`. Final post-fix Ruff and unittest verification is pending.


## 2026-12-03 — macOS Runner XCTest validation

Recorded developer-reported local Debug XCTest success for the `Runner` scheme: **63 RunnerTests passed, 0 failures, 0 unexpected failures**. This is a validation/documentation milestone; no implementation or security policy changed. Stage/transfer integration, output transfer, confinement, cancellation/timeout and package execution remain unvalidated; Batch 3 remains PARTIAL/BLOCKED.


## 2026-12-03 — ADR-080 CU-G Provider Capability Matrix

Added the canonical immutable Computer Use capability policy and wired Tool profile resolution and API Vision model eligibility through it. API Vision remains exact protocol/model allowlisted; Local Ollama Vision requires live runtime probing and pre-send authorization; Local GGUF and WebView remain text-only for Computer Use. Tool adapter eligibility is Provider-type-specific and remains bounded by the closed adapter pair and Tool schema registries. Added positive/negative matrix and resolver regression tests. Local validation pending; no PASS claimed.


## 2026-12-03 — ADR-080 CU-G focused test fixture corrections

Corrected two CU-G regression defects reported by the developer: recognize the valid `local` Provider type in the matrix test, reject only an unknown type, and bind both Local resolver fixtures to the required loopback Ollama endpoint. Aligned canonical matrix module references with `agent.provider_capability_matrix`. Post-fix local unittest, Ruff and compileall validation remain pending.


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

## 2026-12-03 — COC-001 T2 canonical Mapping boundary correction

After developer-reported validation of 89 focused tests with 2 failures, tightened two proof boundaries in `backend/agent/task_runner.py`: Request snapshots must be exact built-in dictionaries before field reads, and feedback candidates must carry exact built-in feedback dictionaries before event selection/projection. This restores the established fail-closed statuses for custom mappings. Source commit: `3fc4bdf78b3a0c6169a9d1349d5ed31a6331f318`. Post-fix local unittest, Ruff and compileall have not been run; no PASS is claimed.

## 2026-12-03 — COC-001 T2 guarded custom Mapping access

- Relaxed exact-dict checks at the Request snapshot and feedback candidate boundaries so hostile `dict` subclasses reach guarded field-read and projection paths; accessor failures remain fail-closed and cannot proceed to Session admission or durable claims.
- Preserved rejection of malformed outer event/payload mappings and updated the regression to assert feedback accessor failure at the validation boundary.
- Developer-reported validation on the preceding revision: 89 focused unittest cases with 3 failures; Ruff passed; compileall completed without errors. These results predate this correction. Post-fix validation is pending.
- Source commit: `2327c153dfacf85091e89c113b3a7b8a25f8dad6`; test commit: `5a4294105ecb49243de8fea751f0e5274cced6ba`.


## 2026-12-03 — Batch 3 verified Worker workspace staging macOS XCTest PASS

Developer-reported macOS Debug Runner workspace test completed with `** TEST SUCCEEDED **`; every RunnerTests case shown passed. Coverage in the supplied output includes exact verified-wheel copying into the private Worker workspace, private file/directory permissions, symlinked-root rejection, owner-marker mismatch retention, bounded cleanup and aggregate wheelhouse bounds. Xcode successfully signed the test bundle and app artifacts. Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-24-59--0800.xcresult`.

This validates the workspace-staging source slice only. XPC execution dispatch, command-sequence enforcement, Runtime output transfer and effective sandbox/network confinement remain outstanding. Batch 3 remains PARTIAL/BLOCKED and `execution_enabled=false`.

## 2026-12-03 — COC-001 T4 ChatGPT active conversation route correction

Restored the fresh-thread adapter from the compiling parent after the preceding route patch introduced a malformed regex. Reapplied bounded ChatGPT `/c/{conversation-id}` validation, gated by exact outbound prompt proof and same-origin POST observation. Added focused route-shape regression tests. Local Flutter validation is pending; no PASS is claimed.

## 2026-12-03 — COC-001 T4 ChatGPT route proof follow-up

Corrected JavaScript regex escaping for the ChatGPT `/c/{conversation-id}` route and retained the initial fresh-thread proof's canonical `/` identity. The active conversation route is accepted only with exact outbound prompt verification, same-origin POST observation and matching Request ID/generation. Local Flutter validation is pending; no PASS is claimed.


## 2026-12-03 — ADR-080 Computer Use Task runtime source alignment (VALIDATION PENDING)

- Registered a bounded read-only `observe_application` Provider Tool, backed by a Request/Task-manifest-bound target resolver, fresh macOS AX observer and the existing untrusted observation assembler.
- Added same-Provider continuation in a new bounded Session iteration after successful AX observation.
- Routed Desktop Computer Use for eligible Local Ollama and API Providers through TaskService/TaskRunner instead of the legacy inference-only proposal path; Desktop now polls `awaiting_computer_use` as a non-terminal status.
- Added exact supported simple app-intent TaskPostconditionManifest derivation; compound tasks do not receive a weaker inferred success condition. The production Tool Registry defaults to application-only, with all CU-F Workspace Tools/tests excluded.
- Narrowed the production Task Provider Tool Registry to `observe_application` and `propose_operation`; CU-F Workspace tools/tests remain excluded.
- Added focused regression tests. Validation and live macOS acceptance have not been run on this source revision. ADR-080/CU-H remains NOT ACCEPTED.


- Desktop Computer Use selection now requires the exact reviewed API/Local Tool adapter plus exact-model declaration for both application Tools; generic Vision/model-name eligibility and Local GGUF are not treated as Tool Calling support.


### 2026-12-03 — Focused Task completion requires durable AX Tool evidence (SOURCE IMPLEMENTED; VALIDATION NOT RUN)

A Task postcondition that declares `required_tool=observe_application` cannot be finalized from process/focus state alone. `TaskPostconditionEvidenceCapture` now requires a matching successful `ToolCallCompleted` Session event for `observe_application`, bound to the exact manifest application ID and carrying a non-empty evidence-reference list. `TrustedProviderToolConsumer` persists the Tool name, canonical application ID, result status and evidence references in the terminal Session event; non-success Tool Results are recorded as `ToolCallRejected`. The finalizer then independently captures and verifies the current application-focused postcondition as before. Focus-only Tasks omit `required_tool` and do not authorize reading application content.

This prevents a Provider from claiming that it observed or focused an application without actually completing the authorized AX Tool Call. The AX Tool description instructs the Provider to use it before declaring an application-focused Task complete. Application-running-only launch Tasks retain their existing independent process-state verification. Validation NOT RUN.


## 2026-12-03 — Batch 3 Runtime output transfer source slice (VALIDATION PENDING)

Added a fail-closed StageStore inventory for the validated Worker runtime/venv, identity-bound output manifest, bounded raw XPC chunk reads and Runner manifest validation. Added regression source for output digest/chunk handling and symlink/hardlink rejection. This does not yet connect the signed helper or Backend adapter to Installer staging; execution remains disabled and local macOS validation is pending.


## 2026-12-04 — ADR-080 CU-I.1 focused local validation

Developer-reported macOS/Python 3.14.6 run of the CU-I.1 intent, Provider Tool contract, admission and interaction-lifecycle pytest selection: **39 passed, 1 warning in 0.59s**. The warning is AnyIO's pytest `CallSpec2` deprecation notice. This closes the focused test gate only; CU-I remains partially implemented and structured-output/mediator routes and full ingress/continuation integration remain open.


## 2026-12-04 — Batch 3 fixed offline Worker orchestration and regression validation

Connected the verified offline bundle to the fixed Helper/XPC Worker command sequence, bounded Runtime output collection and the existing managed Installer handoff. Developer-reported checks: Ruff passed; focused Backend pytest **75 passed** (2 non-failing warnings, 4 subtests); XPC adapter unittest **14 passed**; full native RunnerTests **TEST SUCCEEDED**. This is focused regression evidence only—not a live offline install or proof of effective sandbox/network denial. Batch 3 remains PARTIAL/BLOCKED and both Worker execution gates remain disabled.


## 2026-12-04 — ADR-080 CU-I.1 native ingress provenance integration

The native Provider Tool response path now constructs and verifies ProviderToolIntent from trusted Backend state before admission. The immutable original task digest comes from the Session task manifest, the projection digest is computed from the exact outbound Provider prompt, and the Tool schema digest is derived from the closed schema registry. Existing ProviderToolCall v1, Session event/replay schema, admission and trusted execution/approval boundaries are unchanged. Structured-output and mediator routes remain disabled. Focused local revalidation is pending.


CU-I.1 follow-up: native intent construction and the live turn now independently recheck the original task digest against the immutable Session task manifest. Added regression coverage for manifest-digest drift. This source revision remains pending developer-local validation; no test PASS is inferred from the earlier 39-test run.


Added an ingress-level regression proving that the Backend-constructed native intent is checked before the existing admission service and that stale task-manifest provenance fails without admission. Source/test commit: 529e6dcb1a365613451f7bfa7375e8fb6c446fcb. Local revalidation is pending.


ProviderToolResponseIngress now independently validates the active capability lease and interaction slot against the trusted Session snapshot before parsing and admission. Updated ingress regression fixture for active Session lease validation. Source/test commits: dcdfeda4cdf3704978fb69ea9c2c61bf957933e2 and 1a94c0365ea3d4197e7f813ff38b7d0666c6b442. Local validation pending.

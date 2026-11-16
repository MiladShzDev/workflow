## 2026-11-16 — Unified Chat paperclip attachments (SOURCE + REGRESSION TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the split image and Computer Use text-file controls with one general paperclip picker using `FileType.any`. Any file can be selected and previewed; one file per message is supported, and unsupported file/model combinations display `Not supported` instead of being silently discarded.
- Ordinary Local Chat accepts bounded UTF-8 text/reference files for Local GGUF/Ollama, JPEG/PNG/WebP for verified GGUF vision, and JPEG/PNG/WebP for Ollama only after live `/api/show` confirms `vision`. Other formats and Providers without attachment transport remain unsupported.
- Ollama image dispatch is bound to an active local Request and rechecked immediately before the image-bearing inference POST. Computer Use remains text-only with its existing disclosure approval/one-time release.
- Selected file bytes are transient; conversation history stores only a filename marker. Limits: 20 MiB selection, 64 KiB text, 4 MiB images.
- Architecture decision: ADR-082; contract: `docs/protocols/CHAT_ATTACHMENT_CONTRACT.md`. Source commits: Desktop composer `8315c80a29c8a5aaec39a7bd897eb7454a16cf6c`, capability fallback/MIME follow-up `8790a408f90e52ee1ef43e686f983dec9b181b90`, `999768c61c5e788be4d83b7a14d1932735cc15bd`, final picker/filename cleanup `c390576385f8e4e3db7e85db81809ebd5602fa37`, centralized MIME policy `2d7bd90fef2a223dfd847d5fc37ae80f322f8faf`, final shell integration `e726e83c7a2d83a720f2f65e3817e9393dc96b11`, unsupported image feedback `bab04a6997d0d0cc147abfc177a5a7e1a3487309`, final image error mapping `c07513467578e4a32177b8a7d102c9237243f7a3`; attachment policy `aa8ecf12ded39d83cb47e1c0396333cd7d51d1a2`; local inference service `e5001baea3fcdc3268971a19265654953eecd8df`, `0ff3796017464bd194281e683bdea1382510c979`, Ollama dispatch authorization comment `41913a816f69ec4d5d39a0c74e170b5c02df537a`; Backend route `7f364907013a4ba8faf28099f7c0d98d235d9b70`, request guard `494a0e3ac47609dacf665005926cac50248d0e55`, final endpoint contract `cc34ae35e3ca7d84e44ea0b47d8e010f24acba12`, final Request guard `47aa0e0dedffebff781d3e5b5a8bce8bf8a51fc9`; ADR `70053c25442637d8d1605a38cda89d053c9a40c7`. Regression commits include `5e9db96e67f845c75e4cb7961bc6b6bd7b86560c`, `95aa90cf81bcade0ebd9d812c912db5f1a8b6ec2`, `8cdfc2af116d7f16fba66bee5af774485b5ca0e2` and `0bbebb6c6780cd6eaaaee95358cc607bff52f889`, Backend test cleanup `3209c45c47cd52b2c4ec4ecd8ed0f2ff5e1b94f4`, Request identity test `ba933eb782a6688dd424048182293f99f41285ba`, final Backend fixture/format `f6cf8d2fb0918f5747dfb4941054d7377e61785c`, Desktop widget single-button assertion `d6349bc7550edc9c9f5896e0b5f45694d6b85f4e`, text MIME regression `443a391156bcb6ddce2931c145aff609e9adff57`, bounded PNG dispatch fixture `1032bc2b2b6072e2f60b1fa66f582ae26a89978e`, non-vision capability route test `b6e339170951daf7fbf84d181a37d089f201afd9`, required-Request identity test `6ce20419c5c733b1a50426341efc156bc0fa6972`, final JPEG fixture formatting `681eba4204975f5d9c89ad6670d232002c7e0ced`, expanded text/dotfile policy `68c2fd68ce06ffaa1f7c9a7582297f9095834ee3`, Computer Use filename guard `cb1dd8d817877da7acfbf1e9706a1337221ee4de`, Desktop Request guard/tests formatting `f7d2e1c47209dfb9a568ecafa3cd29b50f2e5567`, `acd7d5f2d3de8eb8fe709e8c07e95e140f8d8b98`, `f7d416a8f0fb83a43b2ca4008df2f21be900cf45`, `7d8645076d6a2a2762b909e9ff86a0a6cd1ac84d`, `b174628d5a72c475c8f438e3b7d25dfc065d2153`, `9fd2b3052b931d75faefd0dcfe9becbfb061b227`, `56e510a653cbbe13d224710343fcb4857d5afd33`, `71adb0141d3753020671f015515faa41382030f9`, `9d70587b3a1b5dc6c1efad4e36bf1426268db924`, final policy tests `475ecb5e21009b4d76946cd6937ae1912e52b5a1`, Local Ollama tests `71adb0141d3753020671f015515faa41382030f9`; shared validator formatting `2f8b8e8ef200227d99d0cf1ec509347eeca3830e`; final Backend test formatting `98c5e69fed04c45a1f077b56d8d272b78d0b46f7`.
- Local Flutter formatting/tests/analyzer, focused Backend tests, rebuilt macOS app and real GGUF/Ollama image smoke tests are pending. No PASS is claimed.

## 2026-11-16 — Connect chat image attachment controls

- Fixed the missing AgentShell → AgentHome callback wiring for selecting an image, displaying its filename and clearing the pending image. The image selection and local GGUF send implementation already existed; the visible button had a null callback.
- Added a widget regression for picker callback invocation, pending filename display and clear callback.
- Source commit: `c6e2a66a7cb5a72d879d82368a8c3992e3a58dd9`; regression commit: `997b8d5aa6cc5637efe7bbe02280ba55f3f328af`.
- The paperclip control is intentionally separate: text-file disclosure for Computer Use with Local Ollama, not a general attachment picker.
- Flutter test/format/analyzer and rebuilt macOS app image smoke test remain pending; no runtime PASS is claimed.

## 2026-11-16 — GGUF vision macOS path fix validated

- Developer-reported focused vision tests passed (8/8).
- Developer-reported targeted Backend suite passed (87/87, 1.873 seconds).
- Documented Python compileall checks completed successfully.
- Validation scope is the targeted tests and compile targets, not the entire repository or hardware-backed model inference. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-16 — Correct GGUF vision macOS canonical-path regression assertion

- Fixed the vision integration test to compare resolved Path values for both the main model and mmproj process arguments. This handles macOS /var to /private/var canonicalization without weakening the assertion that the server receives the intended files.
- Runtime code is unchanged. Test commit: eed97653f8330e46f5eb5b86590ca66e0e783589.
- Focused and full Backend reruns remain pending; no validation PASS is claimed.

## 2026-11-16 — Correct GGUF vision regression fixtures and isolate Keychain-dependent test

- Corrected PNG signature/fixture bytes, compared the resolved macOS executable path, and included the optional `llama-server` digest/size in the runtime-verifier test inventory.
- Isolated public Hugging Face metadata review tests from the machine's real Keychain credential by mocking token lookup to return no token. This prevents test output from including user credentials.
- Follow-up commits: `c0810416bedaf236eec27429fe4ef85af8684779`, `610298a0a5d8067e9d8b7375a4e480a2b6026f2f`, `e3aa31bf0c45d8299e13d46687a7fe12c9293225`, `00a3b2db8781eb99c7f2efd65002a9bcc8e8696a`.
- First developer-reported Backend run: 87 tests, 5 failures, 82 passes. Corrections are committed; rerun required. No PASS claimed.


## 2026-11-16 — Exclude GGUF projector sidecars from chat Providers

- Identified why Gemma's `mmproj-model-f16-4B.gguf` appeared as a second downloadable model: managed GGUF inventory treated every package `.gguf` file as a standalone model.
- Backend inventory now omits delimited `mmproj`/`projector` sidecar filenames but retains their downloaded files in the package.
- Desktop filters auxiliary files from the downloaded-model Provider picker and chat model selector, rejects them in manual GGUF selection, and labels existing saved entries as auxiliary rather than chat models.
- Backend inference rejects a projector file explicitly instead of invoking llama.cpp with it as the primary model.
- Added Backend inventory/inference regressions and a Desktop classification policy test. Local validation and a real Gemma generation check are pending; no PASS is claimed.
- Source/test commit SHAs: Backend/helper: `fcd270e7663754ec610b47265e4decb3c08a7a36`, `3ce2d012ff1f366a447f8db971cad53709e0af4e`, `6efd66e9d47a00be127b1825fb820a911651f0f2`; Backend regressions: `6d91428957ca7fe9f7b9430974c4215661349929`, `5795f064b364b5b2899845640958c63a27f2a45f`; Desktop policy/UI: `fd78975fe7bd965b7adf12b50cef4e7a69684277`, `964176cd88ba51cc566830836867d282cad45381`, `0d8961378f8059f5f35e72a2027b790e23697385`, `c102e00c023aa619b6412a88a3eeede83d298ad3`, `eac9029172d61975c7b595cbfb48cd1f739b4768`, `d2809eb1745ecf660cbb1eb8c7b8015cc176d4e4`.

## 2026-11-16 — Use system browser for gated Hugging Face licence review

- Replaced the embedded gated-model WebView with the operating system's external browser. The model page now uses the browser profile used for OAuth sign-in, avoiding the separate WebView cookie/session context and its reported scrolling problem.
- Kept the OAuth token in the Backend OS-native SecretStore; it is never injected into the browser page. After the user completes the licence/access step, MYAGENT checks the exact pinned package using its stored credential.
- Added explicit guidance to use the same Hugging Face account and browser profile. Manual access requests may still require repository-owner approval.
- Source commit: `267ef3c156bd8b5dae21ef6115b381eab493625f`. Local formatting, focused Flutter tests/analyzer, and live browser/access validation remain pending.

## 2026-11-16 — Fix gated Hugging Face WebView interaction and clarify access retry

- Routed pointer gestures to the embedded WebView so page scrolling works inside the review dialog; made the dialog responsive to the available desktop viewport and added page-load progress.
- Replaced the misleading `I accepted / requested access` action with `Check access & continue`. The action retries the exact package and rechecks upstream access; it does not accept terms or grant access.
- Clarified that the user must use the same Hugging Face account connected in MYAGENT, and that a manual access request may remain pending for owner approval. Access-denied feedback now states this explicitly.
- Local formatting, focused Flutter tests/analyzer, and live WebView/access checks are pending; no PASS is claimed.

## 2026-11-16 — Move Hugging Face connection toggle to Discovery header

- Moved the connection control beside the model-library selector at the top of Discovery.
- Consolidated connect and disconnect into one button whose label reflects credential state (`Connect` / `Disconnect`).
- Removed the connection/token explanatory copy and duplicate inline connection actions. OAuth flow and credential storage were not changed.

## 2026-11-16 — Embedded Hugging Face gated-model licence review

- Replaced the gated-model external-only review step with an in-app WebView showing the exact Hugging Face model page.
- The WebView is entered only for repositories explicitly marked `gated: true`; public model download behavior is unchanged.
- Restricted embedded navigation to HTTPS Hugging Face domains and retained an external-browser fallback for sign-in/identity-provider compatibility.
- OAuth PKCE and token redirect/callback handling are unchanged. Local Desktop formatting, focused Flutter tests/analyzer, and live gated-access validation are pending; no PASS is claimed.

## 2026-11-16 — Fix macOS Keychain "item not found" handling (credential store unavailable)

- Symptom after the OAuth token-format fix: `Could not save Hugging Face token: HUGGING_FACE_CREDENTIAL_STORE_UNAVAILABLE`.
- Root cause: `_MacOSKeychainGateway` treated `status == 44` as "item not found", but the Keychain APIs return `errSecItemNotFound` = `-25300`. The first save looks the item up before adding it, so every first-time save (and every delete of a missing item) raised `NativeSecretStoreError`, which the API reported as a 503.
- Fix: compare against `-25300` for lookup and delete. Other non-zero statuses still fail closed.
- Diagnostics: the credential PUT 503 now carries a bounded `reason` (OS status text for native-store errors, otherwise only the exception class name; never token data) and Desktop appends it to the error message.
- Added regression tests with a fake Security framework covering first-save, missing-item delete and fail-closed behaviour on other statuses. Backend native-secret/Hugging Face suites pass; live macOS confirmation pending.

## 2026-11-16 — Accept dotted Hugging Face OAuth access tokens

- Root cause of `unexpected_token_format; token_length=573; ascii_punctuation:2`: the live OAuth access token has the `hf_` prefix but contains two `.` separators, which the `[A-Za-z0-9_-]` allowlist rejected (the earlier length-limit change was not the actual cause).
- Widened the token allowlist to the RFC 6750 bearer-token alphabet `[A-Za-z0-9._~+/-]` with optional trailing `=` padding, keeping the `hf_` prefix and 10–4,096 length bounds. Applied consistently in Desktop (OAuth exchange, diagnostics, credential save) and Backend (credential storage, metadata review, package download). Whitespace and control characters remain rejected.
- Updated the diagnostic character classes and tests: the malformed-token regression now uses `!`, and the OAuth/credential success tests use a dotted 573-character token.
- Backend Hugging Face tests pass (31). Flutter tests and live OAuth confirmation pending.

## 2026-11-16 — Repair OAuth diagnostic source edit

- Restored `desktop/lib/services/native_inference_service.dart` from the known-good snapshot after a malformed edit caused Dart parser errors, then reapplied the redacted token character-class diagnostic without changing unrelated service code.
- Corrected source commit: `8ea3bdc0a0790628e1cee7604e5acc170772f8db`. Local formatting and Flutter test validation pending.

## 2026-11-16 — Add redacted invalid-character classes to Hugging Face OAuth diagnostics

- HTTP-200 OAuth token format failures now include counts for ASCII punctuation, whitespace and non-ASCII code points only. No token characters or substrings are exposed.
- Added a regression proving a punctuation-containing synthetic token is classified and remains absent from the error.
- Source commit: `ab473725c4cef5b534b02fcd487450e09ae0364e`; test commit: `1567e40e2d7740af8700f47849a832da1713aa09`. Local formatting and Flutter validation pending.

## 2026-11-16 — Accept bounded long Hugging Face OAuth tokens

- The reported safe diagnostic `unexpected_token_format; token_length=573` identified a valid-prefix token rejected by the previous 512-character maximum. Raised the bounded maximum to 4,096 characters while retaining the `hf_` prefix and URL-safe character allowlist.
- Applied the same rule across Desktop OAuth/credential validation and Backend credential storage, metadata review, and package download.
- Added long-token regressions for Desktop OAuth exchange/persistence, Backend credential storage, metadata review, and package download authorization.
- Source commits: `ef36f64966f9678f7338c468961d1fc00a3928ec`, `36cfb720e2f567857afef90de7dc64da3789870a`, `fee79b17f5c4b8ebb7b6a1c67e1fd63f2e5637d1`, `d46ff608b24d977f7459ae5e73a6e6f6debc003b`. Regression commits: `53b18ab109e13eef5309e48dd421bc4b70423aac`, `4e920c6038a6e0fb9a3a0952a99a7cc06c2e686d`, `43c5158f592c178eb054594623f3c38c9abed62f`, `9737c82bd549a680ec14b8ced2db26b72a330f64`, `0dd1fc39c9d33207252b6c779093f9714e1f190b`.
- Local validation pending; live OAuth confirmation pending.

## 2026-11-16 — Add redacted Hugging Face OAuth HTTP-200 response diagnostics

- Added safe metadata to malformed HTTP 200 token-exchange errors so the actual response shape can be identified without revealing credentials or response values.
- Added regressions for missing access-token fields and secret-value redaction.
- Source/test commits: 82695721d50845686e639f5a424ee72819df6820, 02e034dbf4ab675153a877649059ec122ec15a03. Local validation pending.

## 2026-11-16 — Hugging Face OAuth token-exchange diagnostics

- Replaced the generic token-exchange failure with a bounded diagnostic containing the allowlisted OAuth error code (or HTTP fallback) and status. Raw upstream descriptions and credential-bearing response data are not surfaced.
- Added regressions for `invalid_client` and malformed HTTP 200 token responses.
- Documented that the Hugging Face OAuth Application must be public (no configured Client Secret) because the native Desktop client uses Client ID + PKCE and intentionally ships no secret.
- Source/test commits: `90a123848f055dc7ebc1bf2d9ac3fa90748a1ed1`, `3a1f367198846aa0ba5f539ec28da37d5bd21734`. Local validation pending.



## 2026-11-15 — CU-A Evidence Store recovery journal hardening validated

- Added bounded no-follow regular-file reads for recovery journals and regression coverage for FIFO, symlink and oversized journal files.
- Developer-reported focused Backend validation: **58 passed, 14 subtests passed** across evidence store, capture, verifier and finalizer suites.
- This closes only the focused local validation gate for this recovery-journal hardening slice. CU-A remains PARTIAL; CU-B remains BLOCKED; live TCC attribution and final ADR-080 E2E remain outstanding.


## 2026-11-15 — CU-A fail-closed exception boundaries validated

- Adapter observation and evidence persistence now convert unexpected ordinary exceptions into explicit unverified outcomes rather than allowing exceptions to escape the completion-evidence path.
- Added regression coverage for unexpected adapter and persistence exceptions.
- Developer-reported focused Backend validation: **49 passed, 14 subtests passed** across the evidence store, postcondition capture, verifier and finalizer suites; targeted `compileall` for the three affected modules completed without reported errors.
- This closes the focused local validation gate for this exception-boundary slice only. Live macOS/TCC diagnostics and final ADR-080 E2E remain outstanding. CU-A remains PARTIAL; CU-B remains BLOCKED.


## 2026-11-15 — CU-A AX element process identity binding (FOCUSED VALIDATION PASS; DEVELOPER-REPORTED)

- Hardened Task postcondition capture so the AX application element PID must equal the uniquely resolved target application's PID.
- For a frontmost target, the AX focused-window element PID must independently match that same target process. AX PID lookup failures or mismatches fail closed as unavailable.
- Added a focused regression assertion for the native helper's process-identity checks. Local pytest and Swift type-check remain pending; live TCC responsible-process attribution remains open.

## 2026-11-15 — CU-A AX process-identity binding focused validation completed

- Developer-reported focused Backend tests: **24 passed, 1 skipped in 0.07s** for `test_macos_accessibility_observer.py` and `test_macos_task_postcondition_capture.py`.
- Developer-reported Swift helper `swiftc -typecheck` and targeted Python `compileall` both completed without reported errors.
- This closes the focused local validation gate for the AX process-identity binding source change only. Live TCC responsible-process attribution and complete ADR-080 acceptance remain open; CU-A remains PARTIAL and CU-B remains BLOCKED. E2E remains deferred until full contract implementation.

## 2026-11-15 — CU-A Desktop parent-cancellation race cleanup

- Added typed cancellation resolution: confirmed cancellation, exact-Request terminal status after a cancellation race, or unresolved.
- Desktop now releases the matching retained Session prompt and stops polling only for confirmed cancellation or a validated terminal Request status. Unknown/live/mismatched status preserves the context and reports unresolved cancellation.
- Added focused TaskService regressions for confirmed cancellation, terminal-race resolution, live Request, mismatched Request identity and blank ID.
- Local Flutter test/formatter validation is pending; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred.


## 2026-11-15 — CU-A Desktop parent-cancellation reconciliation focused tests passed

- Developer-reported focused Flutter command covering `task_service_computer_use_cancellation_test.dart` and `native_inference_service_test.dart`: **58 tests passed**.
- Mocked HTTP 409 cancellation-conflict messages appeared in the expected race/unresolved test cases; the suite ended with `All tests passed!`.
- Dart formatter validation remains pending. This closes only the focused Desktop regression-test gate; CU-A remains PARTIAL, CU-B remains BLOCKED and ADR-080 E2E remains deferred until the full contract implementation is complete.

## 2026-11-15 — CU-A terminal cleanup fail-closed regression tests passed

- Developer-reported focused backend suite covering Approval Store, Operation Store, Agent Container composition, Session lifecycle and Request terminal cleanup: **82 passed, 5 subtests passed**.
- The result validates the new corrupt-record fail-closed regression cases within the targeted suites. This is not E2E or full ADR-080 acceptance; CU-A remains PARTIAL and CU-B remains BLOCKED.


## 2026-11-15 — CU-A durable Session file read hardening (SOURCE + REGRESSIONS COMMITTED; LOCAL VALIDATION PENDING)

- Replaced check-then-read access for Session event ledgers and snapshots with a bounded regular-file reader using `O_NOFOLLOW`, `fstat` regular-file validation and a bounded read loop. This closes the symlink time-of-check/time-of-use gap and rejects oversized records before reading their contents.
- Added focused regressions for symlinked event ledgers, symlinked snapshots and oversized regular files.
- Source commits: `c730183f9610fa52c986bb9d828a2526bfd8d184`, `7f5f3bdd91502090c32653cde53c97554ee543ce`; test commit: `f83aaeb718a4b5fcf7f1d981f9e67991c8fdb882`.
- Local validation is pending. No PASS is claimed. Run the focused Session Store and lifecycle regression modules before treating this hardening as validated. This is not E2E or full ADR-080 acceptance. CU-A remains PARTIAL; CU-B remains BLOCKED. ADR-080 E2E remains deferred until complete CU-A through CU-H implementation and required dependencies are finished.


## 2026-11-15 — CU-A durable Session file read hardening focused tests passed

- Developer-reported focused backend suites for Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission: **44 passed**.
- This validates the bounded no-follow Session file read changes and the relevant lifecycle/admission regressions. Focused tests only; CU-A remains PARTIAL and CU-B remains BLOCKED. No E2E or overall ADR-080 acceptance is claimed.


## 2026-11-15 — Harden Session Store against special files and oversized appends

- Added no-follow/nonblocking regular-file validation for Session lock, snapshot and event-ledger access, and preflight aggregate-size enforcement for event appends.
- Added FIFO and append-overflow regression tests. Local validation pending; no PASS claimed.


## 2026-11-15 — Session Store special-file regression validation passed

- Developer-reported focused Backend validation: **48 passed in 0.52s** across Session Store, Session lifecycle, Provider interaction correlation and Task Runner Session admission.
- Fixed the FIFO lock test's setup to tolerate an absent initial lock file (`unlink(missing_ok=True)`); test fix commit: `0e2a8704d143d8b40e707a711fc906e6533e7046`.
- This is focused regression evidence only; CU-A remains PARTIAL, CU-B remains BLOCKED, and no E2E or overall ADR-080 acceptance is claimed.


## 2026-11-15 — CU-A Evidence Store duplicate JSON key rejection validated

- Evidence records and recovery journals now reject duplicate JSON object keys rather than accepting ambiguous JSON payloads.
- Added focused regressions for duplicate keys in both persisted record and recovery journal parsing.
- Developer-reported focused Backend validation: **60 passed, 14 subtests passed in 0.36s** across evidence store, capture, verifier and finalizer suites.
- This closes only the focused validation gate for this slice. CU-A remains PARTIAL; CU-B remains BLOCKED; live TCC responsible-process attribution and full ADR-080 E2E remain outstanding.

## 2026-11-15 — CU-A Evidence Store duplicate JSON key validation rerun

- Follow-up developer-reported focused Backend validation: **61 passed, 14 subtests passed in 0.30s** across Evidence Store, postcondition capture, verifier and finalizer suites (same command as the prior 60-test run).
- This confirms the focused duplicate-key/recovery and completion-evidence regression slice only. CU-A remains PARTIAL; CU-B remains BLOCKED; live macOS/TCC responsible-process attribution and full ADR-080 E2E remain outstanding.

## 2026-11-16 — Persist and apply Local AI hardware tuning

- Added Save Changes/Discard changes controls and saved/unsaved/error feedback to Hardware & Model Tuning.
- Persisted versioned per-user GGUF tuning settings and connected the local GGUF provider to use them on subsequent prompts.
- Added unit coverage for persistence, validation, safe defaults and parameter resolution. Local execution of formatter, Flutter tests/analyzer and real inference remains pending.

## 2026-11-16 — Local AI tuning validation follow-up

- Recorded developer-reported focused Flutter test PASS (65 tests) and formatter idempotence.
- Recorded analyzer result transparently: 101 issues, not a clean analyzer pass. Follow-up cleanup addressed diagnostics in the new settings store and test import; local revalidation remains pending.

## 2026-11-16 — Hugging Face package download credentials and actionable recovery (SOURCE + TESTS UPDATED; VALIDATION PENDING)

- Added authenticated Desktop-only token management backed by the OS-native SecretStore; token values are never returned or journaled.
- Scoped Hugging Face bearer authorization to `huggingface.co` and stripped it before CDN/Xet redirects.
- Added actionable HTTP/network/storage error categories and preflight free-space validation while retaining partial files for safe resume.
- Added focused regression tests for credential storage, token secrecy, origin scoping and failure categories. Ollama code paths were not changed; regression validation remains pending.


## 2026-11-16 — Hugging Face public metadata review without Keychain access

- Fixed public Hugging Face metadata review to proceed without an optional token when the OS credential vault is unavailable.
- Kept package-download credential lookup strict; added API regressions proving the review fallback and strict download behavior.
- Developer-reported focused Backend run exposed the regression (2 failed, 71 passed, 18 subtests); revalidation after the fix is pending.


## 2026-11-16 — Stable Hugging Face metadata review error codes

- Prevented free-form exception messages from leaking through the metadata review API error-code field.
- Only exact authentication-required/access-denied service codes map to dedicated 401/403 responses; generic failures use HTTP 502 and `HUGGING_FACE_REVIEW_FAILED`.
- Added API regression coverage. Developer-reported focused run before this fix: **1 failed, 74 passed, 18 subtests passed**; revalidation remains pending.


## 2026-11-16 — Hugging Face focused Backend regression validation passed

- Developer-reported focused suite: **76 passed, 20 subtests passed in 1.66s** across Hugging Face review, package download, recovery, native inference API and Ollama pull tests.
- This confirms the regression fixes for optional Keychain fallback and stable metadata-review error codes within the focused Backend suite.
- Desktop formatting/Flutter validation and manual download/resume/end-to-end checks remain separate and are not claimed as passed.


## 2026-11-16 — Replace manual Hugging Face token entry with OAuth PKCE browser sign-in

- Removed the personal access-token text field and manual device-code entry from the Native Inference model catalog.
- Added public OAuth Authorization Code + PKCE (S256), a one-shot loopback callback, and secure token persistence through the authenticated Backend SecretStore endpoint. No Client Secret is embedded.
- Public model access remains unauthenticated; gated model authentication errors offer Connect Hugging Face and automatically retry the exact pending package after browser consent.
- Added Desktop regressions for PKCE parameters, callback state validation, successful token persistence and explicit user denial. Local formatting, Flutter tests/analyzer and live authorization/download checks remain pending.


## 2026-11-16 — Correct Dart OAuth loopback test socket API

- Replaced the unsupported `Socket.shutdown()` call in the raw loopback OAuth test helper with `Socket.close()` so the request output is closed using Dart's `IOSink` API while the response stream remains readable.
- Developer-reported rerun before this fix failed at test compilation; formatter completed and analyzer reported 99 issues including the compile-time API error. Focused Flutter tests and analyzer must be rerun locally; no PASS is claimed.


## 2026-11-16 — Handle OAuth user denial in the awaited callback flow

- The loopback callback now completes with a nullable no-code result on `access_denied`; the main awaited OAuth flow raises the expected `StateError`. This avoids an unhandled `Completer.completeError` occurring before the caller consumes the callback future.
- Developer-reported validation immediately before this fix: 54 tests passed and the denial test failed; `flutter analyze` reported 90 info-level issues and no errors/warnings. Re-run required; no PASS is claimed.


## 2026-11-16 — Hugging Face Desktop OAuth focused tests pass

- Developer-reported `flutter test test/native_inference_service_test.dart`: **55 tests passed** after the OAuth denial callback fix.
- Developer-reported `flutter analyze`: 90 info-level diagnostics, with no warning/error diagnostics in the supplied output.
- Live browser authorization, public/gated downloads, resume and end-to-end inference remain unverified.
## 2026-11-16 — In-app Hugging Face gated model access prompt

- Propagated Hugging Face's gated-repository flag through catalog search/detail metadata and displayed access status in model details.
- Gated model Download now opens an in-app prompt with repository/license information, a browser handoff to Hugging Face, and an explicit continue/retry action. Hugging Face itself records the user's acceptance or access request; manual approval may still be required.
- Access-denied package tasks retain the exact model details and offer an in-app review/retry path. Public model download and existing safe resume behavior are unchanged.
- Added focused Backend and Desktop regression coverage. Local formatter, Backend/Flutter tests, analyzer and live gated-download flow remain pending; no PASS is claimed.

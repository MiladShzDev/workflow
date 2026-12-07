## 2026-12-07 — Diffusers local Backend execution path (SOURCE COMMITTED; VALIDATION PENDING)

## 2026-12-07 — stable-diffusion.cpp release installation source changes (LOCAL VALIDATION PENDING)

Committed the Backend official GitHub release resolver/consent path, source-specific native ZIP extractor and managed Runtime installer, runtime-scoped API review, Desktop engine-card flow, service-side candidate validation, and focused Backend/Flutter regression source. The target is macOS arm64/Metal only. Installation publishes an inactive Runtime; model weights and inference adapter are out of scope.

Not run by the assistant: Backend unittest, Ruff, compileall, Flutter format/test/analyze, macOS target-host release download/install, or post-install activation/readiness. No validation PASS or successful installation is claimed.


**Source change:** The primary Direct Upstream PyPI Diffusers consent flow now calls RuntimeManifestV2Installer.install_diffusers_wheelhouse() directly after exact candidate revalidation and PyPI wheelhouse acquisition. It no longer calls the XPC Worker capability probe, XPC stage transfer, Worker command sequence or Runtime Output collector. The installer uses the running Backend interpreter (sys.executable), verifies exact wheel size/SHA-256, installs the wheelhouse locally, runs pip check and exact-version/Diffusers/CogVideoX/MPS checks, then publishes an inactive Registry record through the existing managed transaction. The API/Desktop readiness field is backend_readiness_code.

**Validation commands:** NOT RUN in this environment. Required developer-local checks:
- Backend focused: python -m unittest tests.test_runtime_consent_provider tests.test_runtime_consent_api tests.test_diffusers_runtime_installer tests.test_diffusers_runtime_installation
- Backend lint: ruff check agent/inference/runtime_consent_provider.py agent/inference/runtime_consent_workflow.py agent/inference/runtime_manifest_v2_installer.py api/runtime_consent.py tests/test_runtime_consent_provider.py tests/test_runtime_consent_api.py tests/test_diffusers_runtime_installer.py tests/test_diffusers_runtime_installation.py
- Backend compile: python -m compileall -q agent/inference/runtime_consent_provider.py agent/inference/runtime_consent_workflow.py agent/inference/runtime_manifest_v2_installer.py api/runtime_consent.py
- Desktop: dart format --output=none --set-exit-if-changed lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart; focused flutter test for native_inference_service_test.dart and bundled_inference_engines_section_test.dart; flutter analyze on the changed Dart files.
- Live target-host acceptance: rebuild/restart the local Backend and Desktop, then perform one in-app Diffusers 0.43.0 Install and confirm the inactive Runtime record and installation status.

**Result:** Source commits are present; tests, lint, compile, Flutter checks and live installation have NOT been run here. The previous XPC Worker failure is bypassed for the Direct PyPI route by architecture, not claimed fixed. The offline ZIP-bundle path remains separate. No install PASS, activation PASS or MPS inference PASS is claimed.

## 2026-12-07 — Worker signing metadata API compile correction pending

Developer-reported macOS Debug build failed because `SecCodeCopySelf` supplied a `SecCode` where `SecCodeCopySigningInformation` requires `SecStaticCode`. Source correction now creates a static code object for `Bundle.main.executableURL` via `SecStaticCodeCreateWithPath` before reading signing information. Correction commit: `3291bf388e9f768480c46c7b1c6c89abdb2be59c`.

**Validation:** The corrected build has not yet been rerun. No claim of compilation, RunnerTests success, or successful Diffusers installation.

## 2026-12-07 — Worker Team ID metadata fix pending local validation

**Source change:** Worker Team ID is now read from `SecCodeCopySigningInformation` for `SecCodeCopySelf`, with strict 10-character Team ID validation. Parent process lookup and strict Service code-signature requirement are unchanged. Added regression coverage for the pure signing-metadata extractor.

**Commits:** `993f9c46aa729376dd7186be033be9e883a7ef48`, `40ef026389ff80db972068a9c0ce5f6ee06e0f69`, `49e50959c24f2acb7a009df9ec742d18fefcf98d`.

**Validation:** NOT RUN in this environment. macOS Worker/Service build, RunnerTests, signed XPC Worker execution and live Diffusers 0.43.0 installation remain pending. The previous `worker_service_parent_invalid` result is not considered resolved until the rebuilt app passes the live installation path.
## 2026-12-07 — Worker stdin EOF fix pending validation

A live Diffusers 0.43.0 attempt reported `create_environment / worker_execution_request_invalid`. Source inspection found that the Worker stdin reader treated nil from `FileHandle.read(upToCount:)` at EOF as an error and discarded accumulated request bytes. The bounded collector now preserves bytes at EOF and rejects empty, oversized, and errored input. Added tests for multi-chunk EOF, empty input and oversized input. The new tests have not yet been run on macOS. Rebuild the app and embedded XPC Worker, run RunnerTests, then retry Diffusers. Prior RunnerTests pass applies to the earlier source revision only. Installation remains failed/unverified.

## 2026-12-07 — macOS RunnerTests pass; Worker exit-classification follow-up pending

**Developer-reported command/result:** Xcode ran the complete `RunnerTests` target on the developer's Mac. All listed test cases passed and the run ended with `** TEST SUCCEEDED **`. The output includes the request-bound Worker execution response test and the Worker execution preflight failure test. This evidence applies to the source revision built for that run; it does not validate the subsequent exit-status classification commits below.

**Follow-up source change:** after the live Diffusers 0.43.0 failure remained `create_environment / worker_process_nonzero_exit`, the Service was updated to distinguish the Worker's explicit exit statuses 64 and 78 using fixed safe categories. The new regression test `testOfflineRuntimeWorkerProcessExitCodesMapToSafeFailureCategories` has not yet been run locally. Rebuild the macOS app/XPC Service and rerun RunnerTests before the next live install attempt.

**Status:** prior RunnerTests run PASS (developer-reported); latest source batch validation PENDING; Diffusers installation remains FAILED / unverified. No install success is claimed.

## 2026-12-07 — Diffusers create_environment Worker non-zero exit diagnosis (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported live install result: `OFFLINE_RUNTIME_XPC_WORKER_CREATE_ENVIRONMENT_WORKER_PROCESS_NONZERO_EXIT`.

Repository source tracing established:
- The Backend retains the failing Worker command stage (`create_environment`) and fixed Service failure code.
- `OfflineRuntimeService.runWorkerCommand` maps a non-zero exit of the embedded Worker executable to `worker_process_nonzero_exit`.
- `OfflineRuntimeWorker.executeRequest` has a combined preflight/input guard that returns nil for rejected effective sandbox/inheritance/network entitlements, trusted Service-parent validation, or request read/decode; the Worker entrypoint then exits nonzero. The reported code does not prove which branch occurred; it establishes an observability gap, not the precise runtime cause.

Source correction now decodes a bounded valid request before checking the security preflight conditions and emits a request-bound fixed failure code for each rejected security condition. Invalid/unreadable requests remain fail-closed. Added a deterministic RunnerTests classifier regression. Commits: `47e70924dea30273c949239919ae93a2b556796e`, `89debab9a6e7e8acbe7ba606144975714340f6f5`, `9233da5067f2acc4650bdcb20d7b91497f1a9a15`, `55e391350a48e3801c9dd2e8ad21d40279c60487`.

Validation:
- Command: not run in this environment (macOS Xcode build/XCTest required).
- Result: pending developer-local validation.
- Tests: new preflight classifier regression added; not yet executed.
- Status: SOURCE COMMITTED / VALIDATION PENDING. Live Diffusers install remains failed and unverified.

## 2026-12-07 — macOS RunnerTests passed for XPC Worker diagnostics

- Developer-reported command: `xcodebuild test -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS'` (run from `desktop/`).
- Result: `TEST SUCCEEDED`; all displayed `RunnerTests` cases passed, including `testOfflineRuntimeWorkerExecutionResponseIsBoundToRequest`.
- Scope: validates the local macOS Runner test target and Swift protocol response contract. It does not establish a successful live Diffusers installation.
- Next validation: rebuild/launch the app containing the updated XPC Service and retry the Diffusers 0.43.0 offline install; capture the new structured failure code if it still fails.

## 2026-12-07 — XPC Worker structured failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Evidence: developer-reported live Diffusers install failed with the wrapped code `OFFLINE_RUNTIME_XPC_WORKER_EXECUTE_INVALID_RESPONSE` (the UI line break split `INVALID_RESPONSE`).
- Repository inspection: `OfflineRuntimeXPCClient.performStageRequest` maps a nil reply or a response rejected by `decodeExecutionResponse` to `invalidResponse`; `OfflineRuntimeService.executeCommand` previously returned nil for multiple preflight, workspace, Worker process and response failures.
- Change: Service now returns a bounded protocol-v1 failed response for recognized valid-command failure categories. Added XCTest coverage for decoding a request-bound failed response.
- Commands: none run in the developer's local macOS environment for this change.
- Result: source committed; macOS build, RunnerTests, Backend tests/Ruff/compileall and live Diffusers retry are pending. No install success is claimed.

## 2026-12-07 — XPC transport regression fixture correction

Developer-local validation exposed one failing regression: the new `test_execute_command_preserves_safe_xpc_transport_diagnostic` fixture contained a literal backslash-plus-`n` rather than a newline, so the allowlist parser correctly did not recognize the diagnostic line. Corrected the fixture to provide an actual newline in source commit `ef0ec2a79d05841c993b91a60f4ab4351d9e1da1`. The user's run also reported Ruff PASS and compileall PASS; unittest must be rerun to confirm the fixture correction. No runtime behavior change was required.

## 2026-12-07 — Execute-command XPC failure categories (LOCAL VALIDATION PENDING)

Follow-up to the Backend stderr-preservation fix: the signed OfflineRuntimeClient now emits the XPC client's fixed execute-command failure category (`xpc_execute_connection_interrupted`, `xpc_execute_connection_invalidated`, `xpc_execute_connection_timed_out`, `xpc_execute_invalid_response`, etc.) instead of collapsing all execute-command XPC errors into `xpc_stage_transfer_failed`. Backend maps only the exact bounded `xpc_execute_[a-z0-9_]{1,80}` token to `offline_runtime_xpc_worker_execute_<reason>`; arbitrary stderr remains suppressed. Added a classifier regression. Source commits: `f60cbad26efa9de35f333eac134b124c2b309a9b`, `2571cfb7a4e2fe3f9cea3d46491886736e1a0442`, `8dcfddd09cad71de5450b6a82aa19bde9799ad8b`. Local Backend tests/Ruff/compileall and macOS Runner/Service build/XCTest are pending. No live XPC or install PASS is claimed.

Validation commands from `backend/`:
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```
The OfflineRuntimeClient Swift change additionally requires local macOS build/XCTest. This source-editing session did not run local validation.

## 2026-12-07 — Diffusers XPC transport diagnostic source change (LOCAL VALIDATION PENDING)

The Backend XPC command adapter now retains the Helper's bounded stderr and, when a fixed Worker command exits nonzero without a valid JSON response, surfaces only a recognized safe diagnostic token. `xpc_stage_transfer_failed` is mapped to `offline_runtime_xpc_worker_stage_transfer_failed`; unrecognized stderr (including paths/free-form text) remains hidden and the generic `offline_runtime_xpc_worker_command_transport_failed` is retained. Added regressions for both allowlisted mapping and sensitive-text rejection. This is diagnostic-only: no Worker execution, wheel, sandbox, network, signature, consent or install policy changed. Source/test commits: `4cb45c7e7228667e82c170583f09c6eed08e15e3`, `6db7d10fd10fe303f56f6cc28cb9a58984fa3ca5`. Local unittest/Ruff/compileall and a repeat live Debug install are pending; no install success is claimed.

Developer-local commands from `backend/`:
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```
Result: NOT RUN in this source-editing session. The next live install should report the safe underlying diagnostic token if one is emitted; signed macOS XPC acceptance remains unverified.

## 2026-12-07 — Worker diagnostic commit identities

Backend implementation: `55805117627b85a550f24d168e4c2ae0dc2556b3`.
Backend regression tests: `e8639a6b28967ff8ca6cfb55f874f3f9df1165c5`.
Changelog/context/validation and XPC contract sync: `27042e9089e820ce57bc5b450aff079c407316de`, `2e2d5c61bbde454c1e3f5d05c916517765aec2eb`, `7cc45b2a1fdebc327245d65a73ef5e82c31fe596`, `99aaec9fba6ee11d2c07635a56a605f0dcf112ac`.

## 2026-12-07 — Diffusers Worker command error propagation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source revision:** `e8639a6b28967ff8ca6cfb55f874f3f9df1165c5` (Backend diagnostic implementation and regression tests are committed on `main`; documentation sync follows).

**Change:** `execute_command` validates the Worker response envelope before using its bounded `error_code`, and includes the fixed command stage in the raised Backend error. Regression tests cover `install_wheels/worker_command_failed` and `create_environment/worker_command_timed_out`. No security or install behavior was relaxed.

**Developer-local commands (pending; not run in this remote source-editing session):**
```bash
cd backend
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Result:** NOT RUN — local macOS/CPython validation and live signed-app XPC Install remain required. No PASS is claimed. On the next live attempt, report the complete exact `Error:` token and `Stage:` from the card; the expected diagnostic should identify the Worker command stage.

## 2026-12-06 — Diffusers review-card overflow regression validation PASS (DEVELOPER-REPORTED)

**Validated revision:** `86a5433f77f40ee99d92f3abb692cb5355a4727c` on `main`.

**Command (from `desktop/`):**
```bash
flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart --reporter expanded
```

**Reported result:** `All tests passed!` — **154 tests passed** across the two selected test files. The run includes the Diffusers local offline-bundle selection route and the PyPI/offline-bundle locked review-card Widget cases. No RenderFlex overflow or test failure appeared in the supplied output.

The validated layout keeps the expanded Diffusers review card at 456 px and reserves a 100 px activity region for ordinary cards; the test suite confirms the tested UI states render without overflow. This is focused Flutter regression evidence only. Dart format validation, targeted `flutter analyze`, macOS packaged-app runtime acceptance, XPC installation, Diffusers/Torch imports, MPS inference and image generation were **not** part of this run and remain separate gates.

Evidence is developer-reported from the exact command/output supplied in the conversation; this documentation update did not execute local Flutter commands.

## 2026-12-06 — Provider HTTP failure diagnostics (SOURCE + REGRESSION ADDED; LOCAL VALIDATION PENDING)

- Added a typed HTTP transport failure containing only status code and an optional strictly bounded stable API error code.
- ProviderBridge now surfaces that safe metadata in the existing failure result rather than replacing it with the generic `Provider execution failed` reason.
- Added regression coverage for extracting a known 422 code, rejecting unsafe diagnostic text, and preserving the safe code through ProviderBridge.
- No raw response body, upstream message, prompt, request payload, headers, credential, or local path is propagated.
- Local pytest, Ruff and compileall have not been run in the developer environment. No validation PASS is claimed. The exact cause of the previously observed Computer Use 422 remains unconfirmed pending a Debug retest with this change.

Suggested local validation from `backend/`:
```bash
python -m pytest tests/test_provider_http_error_contract.py tests/test_provider_bridge.py -q -rs
ruff check agent/providers/http.py agent/execution/provider_bridge.py tests/test_provider_http_error_contract.py
python -m compileall -q agent/providers/http.py agent/execution/provider_bridge.py
```
---

## 2026-12-06 — ADR-137 bounded tokenizer extraction local validation PASS (DEVELOPER-REPORTED; TOKEN REVIEW PENDING)

From backend/ on developer-local macOS / CPython 3.14:
- `python -m unittest tests.test_gguf_metadata_parser`: **10 tests passed**.
- Targeted Ruff over the parser, tokenizer inspector CLI and parser tests: **All checks passed!**
- Targeted compileall over the same three files: exited successfully without diagnostics.
- `scripts.inspect_gguf_tokenizer` against the selected Gemma 3 4B IT Q4_0 GGUF wrote a 1,461-byte JSON sample containing 16 initial vocabulary entries and 4 special-token entries; reported vocabulary count 262,144.
- `scripts.inspect_gguf_chat_template` extracted the inert 1,322-byte UTF-8 chat template; SHA-256 `6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59`, matching the previously inventoried fingerprint. The command reported zero literal `json_schema` mentions; this is a textual observation only.

This closes the local parser regression, lint, compile and real-GGUF extraction-tool execution gates for this bounded batch. The sample JSON and template text have not yet been reviewed in this conversation. No tokenization execution, canonical Google tokenizer comparison, provenance/license verification, converter selection, Core ML conversion/load/generation parity or ANE execution is established. The original tokenizer.model, tokenizer.json and config.json remain unavailable. LGCF-ANE-T1 remains **PARTIAL / BLOCKED**.

Exact commands were supplied by the developer in the conversation. Evidence is developer-reported; no claim is made that this documentation environment independently ran the commands or accessed the model volume.

---

## 2026-12-06 — CU-GGUF.2 focused static checks PASS (DEVELOPER-REPORTED; APP RUNTIME GATE OPEN)

After fast-forwarding the local checkout to origin/main, the developer ran targeted Ruff checks and Python compileall from backend/ against:
- agent/inference/gguf_computer_use_inference.py
- api/native_inference.py
- tests/test_gguf_computer_use_inference.py
- tests/test_gguf_computer_use_live.py (Ruff)
- agent/inference/gguf_computer_use_inference.py and api/native_inference.py (compileall)

**Reported result:** Ruff: **All checks passed!**; compileall: exited successfully with no diagnostics. Combined with the previously recorded real Gemma live test (1 passed) and focused integration selection (38 passed, 17 subtests passed), the targeted CU-GGUF.2 developer-local pytest/static-check gates are PASS.

**Scope note:** these static checks cover the explicitly listed files only. The fast-forward also introduced separate GGUF metadata parser and Diffusers XPC changes; this run is not evidence that those new files or their tests were validated. The local llama-server remains a developer candidate, not the signed /Applications/MyAgent.app runtime. Packaged/signed-app runtime verification and broader release acceptance remain open; CU-GGUF.2 is not declared fully closed.

---

## 2026-12-06 — CU-GGUF.2 focused + real-model live validation PASS (DEVELOPER-REPORTED; RELEASE GATES OPEN)

**Environment:** developer-local Apple Silicon macOS, CPython 3.14 virtual environment; commands executed from backend/ against the existing Gemma 3 4B IT Q4_0 GGUF and previously identified local llama-server candidate. No inference-engine source or binary was changed by this validation.

**Real-model live command:**
```bash
MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER="$HOME/Documents/Develop/myagent/build/macos-arm64-inference-artifacts-macos27-candidate-01/candidate/llama.cpp/bin/llama-server" \
MYAGENT_GGUF_COMPUTER_USE_MODEL="/Volumes/SSD/myagent/models/google--gemma-3-4b-it-qat-q4_0-gguf-4aa2e0b6e2b076b6d24b/gemma-3-4b-it-q4_0.gguf" \
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```
**Reported result:** **1 passed in 19.62s**, with one non-failing AnyIO pytest-plugin deprecation warning. The updated live harness completed the real positive Gemma text-completion request and passed the deterministic negative control that changes the returned envelope's Tool name to an unregistered sentinel and requires rejection by the production decoder.

**Focused integrated command:**
```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_live.py \
  tests/test_provider_tool_structured_output.py \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_route_integration.py \
  -q -rs
```
**Reported result:** **38 passed, 17 subtests passed in 11.08s**, with one non-failing AnyIO pytest-plugin deprecation warning. This includes API, inference, live completion, structured-output, ingress-provenance and route-integration coverage.

**Warning:** PytestRemovedIn10Warning originates from the installed AnyIO pytest plugin importing the deprecated _pytest.python.CallSpec2 alias under CPython 3.14. It did not fail either run.

**Disposition:** the focused GGUF text-completion and real-model live-test gates are **PASS (developer-reported)**. The live test uses the developer candidate binary, not the signed /Applications/MyAgent.app runtime. Targeted Ruff and compileall reruns on the exact current checkout, packaged/signed-app runtime verification and broader release acceptance remain separate gates; therefore CU-GGUF.2 is **not declared fully closed** by these pytest results alone. Preserve the unchanged shared strict decoder, trusted Registry, Request-bound ingress/admission and execution approval gates.

---

## 2026-12-06 — ADR-137 embedded-tokenizer inventory consistency check (METADATA-ONLY PASS)

**Input:** developer-supplied base inventory JSON `gemma-3-4b-it-q4_0.inventory.json` available in this conversation runtime.

**Checks:** a local Python inspection asserted that the architecture is gemma3; token, score and token-type element counts are all 262,144 and equal; BOS=2, EOS=1, padding=0 and unknown=3 are within the vocabulary range; add_bos_token is true; add_eos_token is false; and the Hugging Face tokenizer JSON fingerprint, merges inventory and added-token inventory are absent/null.

**Result:** **10/10 structural metadata checks passed.** The three embedded-array SHA-256 fingerprints matched the values already reported by the developer's enriched-inventory output.

**Limit:** the supplied JSON contains array counts and fingerprints, not token strings/scores/types. The raw GGUF and canonical tokenizer assets were not available to this check. No tokenization behavior, canonical token-ID parity, normalization/pre-tokenization parity or chat-template behavioral parity was tested. This is not a tokenizer compatibility PASS; canonical behavioral parity remains BLOCKED.
## 2026-12-06 — ADR-137 embedded-tokenizer evidence limitation recorded (DOCUMENTATION SYNC; NO NEW VALIDATION CLAIM)

The developer confirmed that only the selected Gemma 3 4B IT GGUF is available; the original Google tokenizer.model, tokenizer.json and config.json are not available. ADR-137 and the T1 compatibility/contract documents now record the tokenizer arrays, special-token IDs/flags and chat-template fingerprint reported by the enriched GGUF inventory, and distinguish structural inspection from canonical tokenizer parity.

No local test, Ruff, compileall, converter, Core ML or ANE command was run as part of this documentation-only update. This entry is not a validation PASS. Tokenizer behavioral parity remains BLOCKED; LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — GGUF text-completion focused validation and live-test correction (PARTIAL PASS; LIVE RETEST PENDING)

**Developer-reported focused command:** the six-module pytest selection documented below completed with **38 passed, 1 non-failing warning, 17 subtests passed in 23.70s**. The warning is the installed AnyIO pytest plugin's deprecated `_pytest.python.CallSpec2` alias under CPython 3.14; it is not a project test failure.

**Developer-reported real-model run:** Gemma 3 4B IT completed the positive request. The returned `observe_application` Tool Intent passed the production decoder and trusted Registry with arguments `{"application_id":"com.apple.TextEdit"}`. The test then failed at its negative control because it expected unconstrained text completion to emit `myagent_prompt_contract_sentinel`; Gemma returned `observe_application` again. This demonstrates that the old negative harness incorrectly depended on model obedience to a conflicting prompt. It does not show that an unregistered Tool was admitted or executed.

**Harness correction committed:** `backend/tests/test_gguf_computer_use_live.py` now performs one real positive completion and creates a deterministic adversarial response by changing the Tool name in a copy of that live envelope to the unregistered sentinel. The unchanged production decoder must reject it. This cleanly separates model interoperability from deterministic fail-closed validation. Source/test commit: `a82c3d11cfcacc9e329e86770b61dfaf5796e49d`.

**Remaining validation:** rerun the updated live test, targeted Ruff and targeted compileall locally. The focused 38-test run was against the previous test harness; it does not validate this latest test edit. CU-GGUF.2 remains OPEN / BLOCKED pending the updated live rerun and remaining integrated/release gates. No signed app-bundle acceptance is claimed.

---

## 2026-12-06 — Gemma fenced-JSON failure and narrow GGUF normalization (VALIDATION PENDING)

**Observed local evidence supplied by developer:** focused suite reported 34 passed, 1 failed, 15 subtests passed; Ruff reported all checks passed; targeted compileall completed successfully. The only failure was the live Gemma test: llama-server returned a normal assistant completion whose content contained the expected Tool Intent JSON wrapped in one standalone ```json fence. The shared strict JSON decoder rejected the Markdown wrapper at JSON parsing. The same live test failed again when run alone.

**Correction committed:** `GGUFTextCompletionAdapter.normalize_completion_payload` removes only one complete standalone JSON-labelled fence at the GGUF transport boundary. It does not parse, repair or validate JSON. The unchanged Provider decoder and trusted Registry remain authoritative. Preambles/trailing prose, alternate labels, malformed or incomplete fences and embedded fences are left unchanged and rejected by strict decoding. Prompt guidance now explicitly forbids Markdown fences. Unit tests cover the normalization allow-case and reject-cases.

**Current validation:** correction is committed; developer-local pytest, Ruff, compileall and repeated live Gemma execution have not yet been run. No PASS is claimed for the correction. Re-run the focused suite and live test, then append exact results here.

---
## 2026-12-06 — ADR-138 text-completion source batch (SOURCE COMMITTED; LOCAL VALIDATION NOT RUN)

**Scope:** Backend GGUF Tool Intent prompt projection; removal of engine-side constrained JSON response format; revised ADR-138 and local GGUF protocol; updated inference and live test expectations.

**Source evidence:** committed on `main` in the source commits recorded in the recent commit history. The inference request body no longer sends `response_format`; the validated Tool Intent schema is rendered into bounded prompt text by `GGUFTextCompletionAdapter`. The endpoint still accepts the trusted response-format contract as Backend input so it can validate and project that schema. The model response remains untrusted and must pass the existing Provider response adapter, trusted Tool Schema Registry and Request-bound ProviderToolResponseIngress.

**Validation status:** NOT RUN in this environment. No pytest, Ruff, compileall, live Gemma completion, end-to-end admission or signed app-bundle PASS is claimed.

**Required developer-local commands** (from `backend/`):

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

Then run the opt-in live test against the same existing local llama-server and Gemma 3 4B IT GGUF using the environment variables documented in `docs/protocols/LOCAL_GGUF_INFERENCE.md`. A successful completion proves text-generation interoperability only; integrated Request-bound admission must be covered by the focused ingress tests. CU-GGUF.2 remains OPEN / BLOCKED until evidence is supplied.

---

## 2026-12-06 — ADR-138 pinned developer candidate binary identity confirmed (IDENTITY PASS; RUNTIME GATE STILL BLOCKED)

The developer supplied the exact local binary version and SHA-256 for the executable used in the live Gemma test:

- Version: `0.7.0-dev (build 11669, commit 620d2225c)`
- Build target: AppleClang 21.0.0.21000401, Darwin arm64
- Full source commit represented by the version: `620d2225cc436ab0b001e3200e590e3b286ef9ab` (the unchanged project pin)
- SHA-256: `cf2f25165b0e6bd8eaf4496fbdc7ea96c4741e95d47ac01e42171d80d00b96d2`
- Developer-reported path: `/Users/milad/Documents/Develop/myagent/build/macos-arm64-inference-artifacts-macos27-candidate-01/candidate/llama.cpp/bin/llama-server`

This confirms the tested executable is the previously identified developer candidate built from the existing pin; it is not a newly built PR #31862 candidate and is not evidence of the executable embedded in the signed `/Applications/MyAgent.app`. It does not change the previous live result: UDS readiness succeeded, but the positive completion failed before generation with the Gemma grammar/prompt prefix mismatch; the negative control did not run.

Upstream review remains source-only: llama.cpp PR #31862 is merged at `57577675aaefbc37119e7246f526843af2f44836`, 1,184 commits ahead of the pinned baseline. Its patch passes JSON Schema into chat parsing and explicitly drops output-format grammar if the chat template returns no grammar text. Therefore the candidate must be built separately and the exact Gemma schema/template path must be proven with both positive and conflicting-schema negative live controls. No pin/build-lock/manifest/verifier change, schema relaxation, retry/fallback, or signed-app acceptance is authorized by this identity evidence. CU-GGUF.2 / ADR-138 remains OPEN / BLOCKED.

---

## 2026-12-06 — ADR-138 live Gemma completion re-run reproduces grammar/prompt prefix failure (FAIL; candidate gate not reached)

**Environment:** developer-reported macOS, CPython 3.14.6; live opt-in test ran with both model and server environment variables set. The selected Gemma 3 4B IT Q4_0 GGUF and executable passed file/executable preflight. The test collected and ran (not skipped).

**Result:** `tests/test_gguf_computer_use_live.py::GGUFComputerUseLiveInteropTests::test_packaged_server_enforces_strict_schema_over_private_uds` **FAILED** after 30.37s; 1 warning from the installed AnyIO pytest plugin (`CallSpec2` deprecation). The server reached health readiness over private UDS and accepted the chat-completion request, but returned HTTP **400** before token generation: `Failed to initialize samplers: std::exception`.

**Bounded stderr evidence:** `common_sampler_init: error initializing grammar sampler`. The generated grammar root requires the model prefix `<start_of_turn>model\n`, while the actual generation prompt is `<start_of_turn>model ` (trailing space). The prompt prefix therefore does not match the grammar's required prefix and sampler initialization aborts. The positive case failed first; the conflicting-schema negative control did not execute.

**Interpretation:** the missing environment variables from the earlier skipped run are resolved. This reproduces the old pinned-runtime Gemma chat-template / output-format grammar prefill incompatibility. It is not a schema-enforcement pass, and it provides no evidence that the negative control is effective. The selected template extraction reported zero literal `json_schema` mentions; that observation is consistent with investigating the upstream parser/template path but does not alone prove schema is ignored.

**Disposition:** live gate **FAIL** on the tested developer candidate; CU-GGUF.2 / ADR-138 remains **OPEN / BLOCKED**. No strict-schema relaxation, unconstrained retry, source pin promotion, build-lock/manifest/verifier edit or signed app acceptance. Next: preserve the current artifact; build upstream PR #31862 merge commit `57577675aaefbc37119e7246f526843af2f44836` in an isolated source/build tree, inspect its exact Gemma template/parser behavior, and rerun both live controls. Record source commit, recursive submodules, toolchain/build configuration and artifact hashes. Do not describe the local candidate as the signed packaged runtime.

---
## 2026-12-06 — ADR-138 developer Ruff and GGUF template extraction follow-up (PARTIAL PASS; LIVE GATE PENDING)

**Environment:** developer-reported macOS, CPython 3.14 virtual environment; commands executed from backend/.

**Exact commands and results:**
```bash
ruff check agent/inference/gguf_parser.py scripts/inspect_gguf_chat_template.py tests/test_gguf_metadata_parser.py tests/test_gguf_computer_use_live.py
python -m scripts.inspect_gguf_chat_template --model "$MYAGENT_GGUF_COMPUTER_USE_MODEL" --output-template /tmp/myagent-adr138/gemma-3-chat-template.jinja
grep -n -C 3 'json_schema' /tmp/myagent-adr138/gemma-3-chat-template.jinja
```
- Ruff: **All checks passed!** This validates the prior RUF012 correction on the developer's current checkout.
- Template extraction: **PASS**; GGUF v3, UTF-8 template size **1,322 bytes**, SHA-256 **6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59**. Output path: /tmp/myagent-adr138/gemma-3-chat-template.jinja.
- The extractor reported **0 literal json_schema mentions**. This is only a textual observation; it does not prove whether a candidate parser can or cannot supply/consume schema data by another mechanism. The template was not executed.
- The preceding focused pytest evidence remains **21 passed, 1 skipped, 1 warning, 5 subtests passed**; the live test was skipped on that earlier invocation because its environment variables were not set in that shell. The variables are now confirmed non-empty in the developer's shell, but the live test has not yet been rerun.
- The preceding targeted compileall completed without diagnostics.

**Disposition:** Ruff and safe template extraction are **PASS (developer-reported)**. Actual template/parser compatibility, candidate runtime build, live positive and conflicting-schema negative controls, and signed app-bundle verification remain **PENDING**. Do not infer strict-schema acceptance from the absence/presence of a literal template string. CU-GGUF.2 / ADR-138 remains **OPEN / BLOCKED**; source pin and strict contract remain unchanged.

---
## 2026-12-06 — Developer local validation of ADR-138 tooling

**Environment:** macOS, CPython 3.14 virtual environment; results supplied by the developer.

- Focused pytest: **21 passed, 1 skipped, 1 warning, 5 subtests passed (0.51s)**. The live llama-server test was skipped because at least one of `MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER` / `MYAGENT_GGUF_COMPUTER_USE_MODEL` was unset or empty. The warning is the existing third-party AnyIO use of the deprecated pytest `CallSpec2` alias.
- Targeted Ruff: **FAILED** on `RUF012` for the parser's class-level scalar lookup table. Source correction committed as `fbe4d06d1a6d15734162a0cb81760a5b0faf2de7` using a `ClassVar` annotation. Ruff rerun is pending.
- Targeted compileall: completed without diagnostics.
- Chat-template extraction: **NOT RUN**. The command received a path without the `.gguf` suffix, consistent with the model environment variable expanding to an empty or incorrect value. No template output or schema-use evidence was produced.

**Disposition:** parser/unit source checks are encouraging, but the live strict-schema acceptance remains untested and CU-GGUF.2 remains OPEN / BLOCKED. Next actions: rerun Ruff, set and verify the exact model and server paths in the current shell, extract/review the Gemma template, then run the live positive/negative strict-schema gate against an isolated candidate and finally the signed app-bundled runtime.

---

## 2026-12-06 — ADR-138 acceptance tooling implemented (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** continued CU-GGUF.2 under ADR-138 without changing the llama.cpp source pin, build lock, bundled manifest, verifier pin, strict schema or public error contract.

**Source changes:**
- Added bounded extraction of the selected GGUF tokenizer.chat_template as inert text, with a 256 KiB cap, digest and a standalone no-overwrite inspection command. The template is never evaluated.
- Added parser regressions for exact template extraction/digest and missing, wrong-type and oversized metadata rejection.
- Extended the opt-in real-runtime Computer Use test with a positive constrained response and a conflicting-schema negative control. The control asks for observe_application while allowing only a sentinel Tool name, so a server that silently discards the schema should fail the test.
- Added the ADR-138 local inspection, candidate-build, live-test and signed-app verification procedure to docs/protocols/LOCAL_GGUF_INFERENCE.md.

**Validation status:** no local pytest, Ruff, compileall, candidate build, live model request, signature or app-bundle verification was run by this implementation session. All are **PENDING**. The previously supplied live run against the old pinned runtime remains **FAIL** at sampler initialization (HTTP 400); the new positive/negative live harness has not yet been run.

**Disposition:** source implementation committed; ADR-138 acceptance remains **BLOCKED**. The current llama.cpp pin 620d2225cc436ab0b001e3200e590e3b286ef9ab and all bundle pin/manifest/verifier artifacts remain unchanged. No schema relaxation, unconstrained retry or runtime promotion was introduced.

---

## 2026-12-06 — ADR-137 / LGCF-ANE-T1 Gemma 3 GGUF inventory focused validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Reported results:**
- Pytest: **23 passed, 6 subtests passed in 0.24s**.
- Ruff: **All checks passed!**
- Compileall: completed without diagnostics.
- One non-failing warning: AnyIO's `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. The warning originates in the installed third-party pytest plugin, not the changed project files.

**Disposition:** the focused Gemma 3 architecture-metadata inspector and managed-package integration regression, targeted lint and bytecode-compilation gates are **PASS (developer-reported)**. The commands were run by the developer on the local checkout; this documentation environment did not independently execute them. This evidence does not establish model provenance/license, converter feasibility, tokenizer behavioral parity, Core ML conversion/load/generation, numerical parity, or ANE execution. LGCF-ANE-T1 remains **PARTIAL / BLOCKED** pending the real Gemma tensor/architecture reconciliation and subsequent conversion/runtime gates.

---

## 2026-12-06 — CU-GGUF.2 upstream patch review (DOCUMENTATION / SOURCE REVIEW ONLY; NO RUNTIME VALIDATION)

**Repository baseline:** current `main` source pin remains `620d2225cc436ab0b001e3200e590e3b286ef9ab`.

**Evidence reviewed:**
- Upstream llama.cpp PR [#31862](https://github.com/ggml-org/llama.cpp/pull/31862), merge commit `57577675aaefbc37119e7246f526843af2f44836`.
- Exact upstream merge diff: stores JSON Schema for chat-template parsing and clears output-format grammar when the template returns no grammar text.
- GitHub commit comparison: project pin is the merge base; candidate merge commit is **1,184 commits ahead**.
- Current project lock/manifest/verifier all pin the old revision; the source lock is explicitly `PINNED_BASELINE_NOT_BUILD_VALIDATED`.

**Finding:** the upstream change may fix the observed grammar-prefill crash when the model chat template consumes the JSON Schema input. If the selected Gemma 3 template does not consume that input, the changed path may clear the output-format grammar, which would remove the constraint rather than prove strict generation. The exact embedded template has not yet been tested with a candidate built from the merge commit.

**Disposition:** no pin, manifest, verifier or build-lock change made. No candidate build, real-model completion or schema-enforcement result is claimed. The existing developer-reported focused API/inference pytest (14 passed, 5 subtests), Ruff and compileall evidence remains valid only for the already-tested MYAGENT source state. The latest live GGUF test remains **FAIL** (HTTP 400 sampler initialization); CU-GGUF.2 remains **BLOCKED / NOT ACCEPTED**.

**Next validation required:** isolated candidate build; inspect exact Gemma template behavior; live strict-schema positive case plus a negative schema-enforcement control; then packaged signed-bundle verification. No local command was run for this source-review-only documentation batch.

---

## 2026-12-06 — CU-GGUF.2 focused validation PASS; live runtime blocked by upstream grammar-prefill defect

**Developer-reported local environment:** macOS, CPython 3.14 virtual environment, commands executed from `backend/`.

**Exact commands and results:**
```bash
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py tests/test_gguf_computer_use_live.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py tests/test_gguf_computer_use_live.py
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```

- Focused pytest: **14 passed, 1 non-failing AnyIO PytestRemovedIn10Warning, 5 subtests passed (0.37s)**.
- Targeted Ruff: **All checks passed!**
- Targeted compileall: completed without diagnostics.
- Real-runtime live test: **1 failed (27.00s)**. The candidate llama-server started and passed health readiness over private UDS, but `POST /v1/chat/completions` returned HTTP 400: `Failed to initialize samplers: std::exception`.

**Root-cause evidence:** bounded stderr shows `common_sampler_init` failing while pre-filling the generated JSON grammar. The grammar root requires the Gemma turn prefix `<start_of_turn>model\\n`, while the actual generation prompt ends with `<start_of_turn>model ` (space). The pinned llama.cpp source at `620d2225cc436ab0b001e3200e590e3b286ef9ab` unconditionally feeds generation-prompt tokens into output-format grammar in `common/sampling.cpp`; a mismatch corrupts grammar state before generation. This is an upstream runtime/template integration defect, not a failure in MYAGENT's schema validator or UDS transport.

Upstream merged fix: [llama.cpp PR #31862](https://github.com/ggml-org/llama.cpp/pull/31862), merge commit [57577675aaefbc37119e7246f526843af2f44836](https://github.com/ggml-org/llama.cpp/commit/57577675aaefbc37119e7246f526843af2f44836), which carries JSON Schema through the chat-template parsing path instead of applying the schema grammar to template boilerplate. The current project pin is an ancestor of that merge commit and predates it by 1,184 upstream commits.

**Disposition:** focused API/inference pytest, Ruff and compileall gates are PASS for the developer-reported source state. Real GGUF strict-schema completion is **FAIL / NOT ACCEPTED**. No schema weakening, unvalidated retry, or fallback was introduced. Runtime pin/build compatibility must be resolved before repeating live acceptance. The tested executable is the developer's candidate build artifact, not proof of the final signed app-bundle executable.
 
---

## 2026-12-06 — Developer-reported real Gemma 3 4B IT GGUF inventory (OBSERVATION ONLY; NOT T1 ACCEPTANCE)

A developer-local artifact inspection was supplied for `gemma-3-4b-it-q4_0.gguf`. The script compared the computed SHA-256 with the expected digest, inspected the GGUF with `GGUFCompatibilityInspector`, checked that file size and modification time did not change during inspection, and exported a JSON inventory.

- SHA-256: `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2` (matched the developer-provided expected digest).
- File size: 3,155,051,328 bytes; GGUF version 3; architecture `gemma3`.
- Tensor inventory: 444 tensors — F32: 205, F16: 1, Q4_0: 238.
- Tensor payload layout: complete according to the inspector; unknown type codes: none.
- Tokenizer metadata: model `llama`, pre-tokenizer `default`, vocabulary count 262,144; BOS=2, EOS=1, padding=0, unknown=3.
- Inventory JSON was written to the developer's external model volume as `gemma-3-4b-it-q4_0.inventory.json`.

**Evidence classification:** developer-reported local output; the documentation environment did not independently access or re-hash the model file. This artifact is Gemma 3, not the Phi-4-mini Q8_0 exploratory candidate currently described in this matrix. The inventory does not establish model provenance/license, converter compatibility, tokenizer behavioral parity, operator/graph reconstruction, Core ML conversion, model loading, generation parity, or ANE execution. The `tokenizer_model=llama` field is recorded as GGUF metadata only and must not be interpreted as proof of tokenizer equivalence.

**Disposition:** real-artifact inventory evidence is now available for this Gemma 3 file, but it is not an admitted T1 representative model. No architecture/quantization profile or converter is approved; LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — CU-GGUF.2 live inference rejection diagnostics (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-reported live run with the candidate macOS ARM64 llama-server (`0.7.0-dev`, build `11669`, llama.cpp commit `620d2225c`) and the real Gemma 3 4B IT Q4_0 GGUF passed model-file preflight and server readiness over the private UDS, then received HTTP **400 Bad Request** from `/v1/chat/completions`. The focused API/inference tests reported **12 passed, 1 failed, 5 subtests passed**; the live interoperability case failed at completion. Ruff reported one I001 import-order issue in the live test; targeted compileall completed without diagnostics. AnyIO emitted one non-failing `PytestRemovedIn10Warning`.

The inference adapter now consumes error response bodies only within the existing 8 KiB bound and attaches the upstream HTTP status plus a normalized, 512-character maximum error message to the internal exception. The public stable error code remains `gguf_tool_completion_failed`; upstream details are not returned by the API. The live acceptance test reports these bounded diagnostics on failure. Added a regression for diagnostic extraction and process reaping, and corrected the live-test import ordering.

Source commits: `764b288c8745aec570325b6b95993c8a86da807e`, `f1caca5785f0677594daeec6e0b8da45d46b659a`, `5ede0b6a0b8313eeb5ed9c0894c690c58b25a44d`.

**Developer-local revalidation of these corrections is PENDING.** The prior HTTP 400 does not establish successful strict-schema interoperability. Re-run the focused pytest selection, Ruff and compileall; then rerun the live case to obtain the exact bounded llama-server rejection reason. CU-GGUF.2 remains unaccepted.

---

## 2026-12-06 — LGCF-ANE-T1 bounded GGUF inventory focused local validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Reported result:** pytest **16 passed, 1 warning, 6 subtests passed in 0.15s**; Ruff **All checks passed!**; compileall completed with no diagnostics. The sole warning is the third-party AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it is non-failing and outside the changed project files.

**Scope:** closes the focused synthetic GGUF inspector/package-inventory pytest, targeted Ruff and compileall gate for the committed implementation, including tensor-data offset accounting, known GGML storage extents, unknown-type handling, serialized type labels and completion-marker persistence. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish inspection of a real model artifact, converter feasibility, Core ML conversion, model loading, inference, or ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED pending the separately documented real-artifact and converter feasibility gates.

---

## 2026-12-06 — LGCF-ANE-T1 serialized GGML type-label mapping correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused validation reported **1 failed, 15 passed, 6 subtests passed**. Ruff passed and targeted compileall completed without diagnostics. The remaining integration failure exposed a serializer-only mapping defect: `tensor_type_labels` is an ordered tuple of display-label/count pairs, but the downloader treated it as a code-to-label mapping. The serializer now builds its mapping directly from raw `tensor_type_counts` and the inspector's canonical `GGML_TYPES` table. The package integration regression now checks the label on both the tensor entry and the histogram entry. Re-run the focused pytest, Ruff and compileall commands before claiming PASS. No real-model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — DRX-01.3 Backend focused validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact command:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v && ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py && python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Reported result:** unittest **18 tests, OK** (6.687s); Ruff **All checks passed!**; compileall completed with no diagnostics. No ResourceWarning appeared in this revalidation.

**Scope:** closes the focused DRX-01.3 Backend unittest/Ruff/compileall gate for the current committed source. This does not establish signed Runner→Helper→XPC streaming or a real Diffusers installation; those remain separate runtime acceptance gates.

Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---

## 2026-12-06 — LGCF-ANE-T1 GGUF tensor-data offset and Ruff correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused output reported **2 failed, 14 passed, 6 subtests passed**. Both failures came from the inspector adding the fixed 24-byte GGUF header twice: the metadata reader begins at file offset zero, so its `bytes_read` already includes magic, version, tensor count and metadata count. The aligned data offset now uses that absolute consumed-byte count plus tensor descriptors, counting the header exactly once. Existing exact-offset coverage exercises this boundary. Ruff's six RUF012 findings are addressed with explicit `ClassVar` annotations, and RUF007 with `itertools.pairwise`. Developer-local Ruff/pytest revalidation is pending; compileall was reported to complete without diagnostics before these corrections. No model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — CU-GGUF.2 live smoke preflight correction (SOURCE COMMITTED; LIVE ACCEPTANCE PENDING)

Developer-reported first invocation of the new live smoke used the literal example model path `/absolute/path/to/your-model.gguf`. The 12 existing API/inference tests and 5 subtests passed; the live test failed before process launch because the example path does not exist (`model_file_unavailable`). Therefore this run provides no llama-server/real-GGUF interoperability evidence. The same run found Ruff I001 in the new test's import ordering; compileall completed without diagnostics.

The live test now checks that the configured server path is an existing executable file and the configured model path is an existing file before entering the inference service, with actionable assertion messages. Import ordering was corrected. Source commits: `a034a94c351eeb378f7747f0c08571587459a565` and `30e81ae46b851072ac72baa521a52fb65a2b67f6`. These source fixes have not yet been locally revalidated. CU-GGUF.2 live acceptance remains pending until the test runs with the actual packaged executable and a real local GGUF and reports 1 passed, 0 skipped.

## 2026-12-06 — LGCF-ANE-T1 known GGML tensor storage layout inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Change:** GGUFCompatibilityInspector now derives expected storage byte lengths for the GGML type/block layouts pinned to `ggml-org/llama.cpp@c8abb2d842ab729f9a5fb819f6348fd0d62518ef`. It computes the aligned tensor-data section offset using the full 24-byte fixed GGUF header plus metadata and tensor descriptors, then validates block-dimension divisibility, known tensor range bounds and overlap between measurable ranges. Unknown/deprecated type codes remain visible with null storage size and make `tensor_payload_layout_complete=false`; no guessed size is used. Managed package inventory now persists each known `storage_size_bytes`, layout completeness and unknown type codes. Tensor payload bytes are still not read or dequantized, and no conversion eligibility/readiness is inferred.

**Source commits:** Inspector `161ad56daddfce0dcfb2fcb6bcc4612ac848f08b`; focused tests `42bc56866c68d24c3d2808ac70f89c930414a192`; downloader serialization `ff44d2bc1fb8efbaf5f022542b981c995cf12035`; integration assertion `ccd3bd8aef68d4e64fabe23d7c198cd45cbbef9d`; diagnostic compatibility correction `cfb0fd46d26756f3da845acca699f6e18138a02c`; upstream layout revision pin `88c294bcd993fa13317a9e1a33aa4f90793a8f70`; report provenance field `27205a2f162d80b2ed3bc8dc13c9c1f74640fbeb`; fixed-header offset correction `15c0535ea7c0166035dd53439f79c8700ce650d1`; exact data-section offset regression `c3cd56866de95589777c9c0265b5e77b086a2050`; serialized revision `f1ebde7b895c7eba447b24907ede7c55e569dddd`; integration provenance assertion `c5892b136de50cac72ed395267862215da7ca11b`.

**Focused regression source:** `backend/tests/test_gguf_compatibility_inspector.py` now contains 14 test cases, including exact Q8_0/F16 extent calculation, exact aligned data-section offset, out-of-bounds ranges, overlapping ranges, invalid block dimensions and unknown-type incomplete reporting. `backend/tests/test_gguf_package_compatibility_integration.py` additionally asserts that the managed completion inventory persists the new layout fields.

**Developer-local validation — PENDING; no PASS is claimed by this source-editing environment:**

Run from `backend/`:

```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Status:** Source and documentation are committed to `main`; developer-local pytest/Ruff/compileall are pending. Real-model inventory, exact artifact digest verification, converter admission, Core ML load/generation and ANE placement remain unverified. This batch does not close LGCF-ANE-T1.

---

## 2026-12-06 — CU-GGUF.2 real llama-server/real-GGUF smoke harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added opt-in `backend/tests/test_gguf_computer_use_live.py`. With explicit executable and model paths, it exercises the production service against the supplied real llama-server and GGUF, including server startup/readiness, private UDS binding, HTTPX UDS transport, API-key authentication, strict JSON Schema completion, response decoding, and process/socket cleanup. It skips when the two required environment variables are absent; a skipped test is not acceptance evidence. The test does not download model data.

Developer-local execution is pending. On macOS, from `backend/`:

```bash
export MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER="/Applications/MyAgent.app/Contents/Frameworks/InferenceEngines/llama-server"
export MYAGENT_GGUF_COMPUTER_USE_MODEL="/absolute/path/to/your-model.gguf"
export MYAGENT_GGUF_COMPUTER_USE_MODEL_ID="$(basename "$MYAGENT_GGUF_COMPUTER_USE_MODEL")"
export MYAGENT_GGUF_COMPUTER_USE_THREADS=4
export MYAGENT_GGUF_COMPUTER_USE_GPU_LAYERS=0
export MYAGENT_GGUF_COMPUTER_USE_CONTEXT_SIZE=2048
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```

Expected acceptance signal: **1 passed, 0 skipped**. Preserve failures verbatim. Optional hardware/model settings may be adjusted to fit the host, but the executable must be the packaged, verified `llama-server` and the model must be a real local GGUF. This smoke does not establish Desktop routing, full Backend validation, model quality generally, or end-to-end CU-I acceptance. Existing focused API/inference pytest (12 passed, 5 subtests), Ruff and compileall PASS evidence remains scoped to the prior test selection; the new live test has not yet been run. See `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

## 2026-12-06 — CU-GGUF.2 focused pytest, Ruff and compileall PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Focused regression:**
```bash
python -m pytest tests/test_gguf_computer_use_inference.py::GGUFComputerUseInferenceTests::test_runs_verified_server_with_constrained_json_and_reaps_process -q
```
Result: **1 passed** (0.12s).

**API + inference regression selection:**
```bash
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
```
Result: **12 passed, 5 subtests passed, 0 failures** (0.36s). One non-failing third-party AnyIO `PytestRemovedIn10Warning` was emitted for the deprecated `_pytest.python.CallSpec2` alias.

**Lint:**
```bash
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```
Result: **All checks passed!**

**Bytecode compilation:**
```bash
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```
Result: completed with no diagnostics.

**Scope:** developer-reported local evidence closes the focused pytest, Ruff and compileall gates for the GGUF Computer Use API/inference selection and the corrected HTTPX AsyncClient factory-boundary UDS transport assertion. The documentation environment did not execute these commands.

**Remaining acceptance:** full Backend validation and live interoperability with the packaged `llama-server` plus a real GGUF model remain outstanding. This focused validation does not constitute full CU-GGUF.2 acceptance.

---

## 2026-12-06 — LGCF-ANE-T1 managed GGUF compatibility integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Change:** the existing explicit-consent package_type=gguf downloader now runs GGUFCompatibilityInspector after the unchanged GGUFMetadataParser validation for each .gguf artifact. The completion marker/task result includes tensor name, dimensions, raw type/label, offset, type histogram and bounded tokenizer fingerprints/special-token/template digests. The serialized inventory is capped at 16 MiB. Inspector/report-bound failures raise a stable package error and prevent completion-marker publication. Existing completion status and ready=false / generation_enabled=false behavior are preserved.

**Source commits:** downloader integration `4c3d1fe0d43cd7f973e1490bc7164569b55b6dae`; synthetic integration tests `76d23c26cc7f57709997e33e8ee57a69d0fe68ef`. Documentation sync commits are recorded in the Git history.

**Regression source:** backend/tests/test_gguf_package_compatibility_integration.py covers successful inventory persistence and duplicate tensor-name rejection before completion-marker publication. The tests use in-memory httpx.MockTransport and synthetic GGUF bytes; they do not download a real model.

**Local validation — NOT RUN by this source-editing environment:**

```bash
cd backend
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py tests/test_hugging_face_model_package_download.py -q
ruff check agent/inference/model_package_downloader.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/model_package_downloader.py tests/test_gguf_package_compatibility_integration.py
```

No local PASS is claimed. Real-model inspection, converter approval, Core ML load/generation and ANE placement remain unverified. No model download was initiated by this change.

---

## 2026-12-06 — CU-GGUF.2 UDS transport fixture focused pytest PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Focused regression:**
```bash
python -m pytest tests/test_gguf_computer_use_inference.py::GGUFComputerUseInferenceTests::test_runs_verified_server_with_constrained_json_and_reaps_process -q
```
Result: **1 passed** (0.12s).

**API + inference regression selection:**
```bash
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
```
Result: **12 passed, 5 subtests passed, 0 failures** (0.36s).

One non-failing third-party AnyIO `PytestRemovedIn10Warning` was emitted because the installed plugin imports the deprecated `_pytest.python.CallSpec2` alias. This does not affect the pytest result.

**Scope:** validates the AsyncClient factory-boundary UDS transport assertion and the focused GGUF Computer Use API/inference regressions, including streamed request handling and process cleanup. This is developer-reported local evidence; the documentation environment did not execute these commands.

**Status:** focused local pytest gate for the corrected test double is **PASS**. Ruff and compileall were not included in this latest supplied terminal output and are not newly claimed here. Full Backend validation and live packaged llama-server + real-GGUF interoperability remain outstanding; CU-GGUF.2 is not fully accepted.

---

## 2026-12-06 — CU-GGUF.2 UDS transport test-double correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Finding:** the UDS transport implementation already passed httpx.AsyncHTTPTransport(uds=socket_path) into httpx.AsyncClient. The failing regression patched AsyncClient with a preconstructed _Client instance via return_value, so the test inspected the test-double's empty constructor kwargs rather than the arguments passed to the HTTPX client factory.

**Change:** the regression now uses a factory side effect to construct and retain the _Client with the actual constructor arguments. It asserts the transport against client_factory.call_args.kwargs and continues to verify the streamed request payload, constrained response format, UDS path and process cleanup. Production inference code and transport behavior are unchanged.

**Source commit:** c3eb53d6ce756fd59d3e2814db69fe94cec8e685.

**Local validation — PENDING:** developer must run the focused pytest selection, targeted Ruff and compileall commands below. No PASS is claimed by this source-editing environment.

```bash
cd backend
python -m pytest tests/test_gguf_computer_use_inference.py::GGUFComputerUseInferenceTests::test_runs_verified_server_with_constrained_json_and_reaps_process -q
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```

**Status:** source/test-double correction committed to main; focused local validation and live llama-server/real-GGUF interoperability remain pending.

---

## 2026-12-06 — DRX-01.1 Runner streaming relay macOS XCTest PASS (developer-reported)

**Environment:** developer's local macOS host; Xcode Runner scheme; destination `platform=macOS`.

**Command:**
```bash
cd desktop && xcodebuild -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' test
```

**Result:** developer-reported terminal output ends with `** TEST SUCCEEDED **`. The complete `RunnerTests` suite passed, including the DRX-01.1 regressions for bounded big-endian frame-header parsing, command-specific/exact-EOF input bounds, and inclusive runtime-output limits. The same run also passed the existing Runner/XPC/Worker regression suite. Xcode emitted informational notes that three Run Script build phases execute on every build because dependency-analysis execution is disabled; these were not test failures.

**Scope and limits:** this validates the Runner scheme build and XCTest suite for the committed DRX-01.1 source. It does not validate the Helper's DRX-01.2 stream adapter, Backend integration, live signed Runner→Helper→XPC streaming, real Diffusers installation, sandbox/network confinement, or Registry publication. The Helper still expects the previous request format; the new end-to-end framing is not operational until DRX-01.2 is implemented.

**Status:** focused local Runner XCTest PASS (developer-reported). DRX-01 remains incomplete; DRX-01.2–01.5 and runtime acceptance remain pending.

---

## 2026-12-06 — CU-GGUF.2 bounded response streaming source (LOCAL VALIDATION PENDING)

**Finding:** the Computer Use inference adapter previously called `response.json()` on a fully buffered HTTP response and only checked the assistant content size after parsing. The content check therefore did not bound memory consumed by an oversized or malformed server response.

**Change:** switched the completion request to HTTPX streaming, accumulated decoded response bytes only while the total remains at or below 8 KiB, and rejected an over-limit body before reading further chunks. JSON decoding now occurs only after the bounded body is complete; invalid UTF-8/JSON maps to the existing stable `invalid_llama_server_response` reason. The assistant content retains its independent 8 KiB byte ceiling. Process cleanup and the single-server capacity lease remain in the existing `finally` path.

**Regression:** added a chunked oversized-response test that proves the reader stops at the first chunk crossing the 8 KiB ceiling and still reaps the child process. Updated the HTTP test double to exercise the streaming API; cancellation regressions now cancel the streaming request.

**Source commit:** cbcd12deb29e96b8f769cf40b14ae4bcb26f3a73.

**Local validation — NOT RUN by this environment:**

```bash
cd backend
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```

**Status:** source and regression are committed; local pytest/Ruff/compileall are **PENDING**. This does not establish live llama-server/real-GGUF interoperability or overall Computer Use acceptance.

---

## 2026-12-06 — CU-GGUF.2 repeated-cancellation cleanup focused Backend validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14, local virtual environment; commands executed from `backend/`.

**Scope:** GGUF Computer Use API boundary and inference-service process lifecycle, including the regression that injects a second cancellation while cleanup is running.

**Commands and results:**

```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py -q
```
Result: **11 passed, 5 subtests passed, 0 failures** (0.32s).

```bash
ruff check \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: **PASS — All checks passed!**

```bash
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: completed without diagnostics (**PASS**).

Pytest emitted one non-failing third-party AnyIO PytestRemovedIn10Warning because its plugin imports the deprecated _pytest.python.CallSpec2 alias. This warning did not affect the test result.

**Source under test:** inference cleanup is delegated to a shielded task; a repeated cancellation does not interrupt process termination/escalation/reaping, the original cancellation is propagated after cleanup, and the capacity lease is released in the final guard. Regression: test_reaps_server_when_request_is_cancelled_again_during_cleanup.

**Source commit:** 62b204b2f35e46b20b5eb0035d969e35f85ab5b0. The corresponding protocol/history documentation was previously committed in cd49e6095a74adb796ce06629853ac7c350bf056; this entry records the developer-local evidence after that commit.

**Status:** focused Backend pytest, Ruff and compileall gates are **PASS** for the reported local revision. This is not full Backend validation and does not establish live llama-server/real-GGUF interoperability or overall Computer Use acceptance.

Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---

## 2026-12-06 — CU-GGUF.2 Native API boundary regression source (LOCAL VALIDATION PENDING)

**Scope:** the new `POST /api/v1/native-inference/gguf/computer-use` API boundary and its delegation to the verified bundled llama-server service.

**Source commit:** `8ec2daf21d11ce0dc24033291b8cd3b01f88e572`.

**Added coverage:** unexpected-field rejection before runtime verification; fail-closed behavior when the bundled runtime is unverified or has no verified `llama-server`; exact model/messages/response-format/tuning/mmproj forwarding after verification; stable HTTP status/reason-code mapping for invalid input, missing model, timeout, runtime-busy and process-start failures; and service cleanup escalation when a child ignores graceful termination (SIGTERM → SIGKILL → wait/reap).

**Source commits:** API boundary tests `8ec2daf21d11ce0dc24033291b8cd3b01f88e572`; process cleanup escalation test `dba0440810c3da9b00f977f3ef12da1f68ea8410`; import-order correction `184cfd7834e10600477df09f152f4997e348347`.

**Local command — NOT RUN by this environment:**

```bash
cd backend
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```

**Result:** NOT RUN. The GitHub source-editing environment does not execute the project's developer-local Backend virtual environment. No test, Ruff or compileall PASS is claimed for this new file. The developer-local command above is the required validation before this batch can be marked validated.

**Status:** source and regression tests committed to `main`; local validation pending. This does not establish real llama-server/model interoperability or full CU-GGUF.2 acceptance.

---

## 2026-12-06 — CU-GGUF.2 focused Desktop validation PASS (developer-reported)

**Environment:** macOS, Flutter local environment; commands executed from `desktop/`.

**Commands and evidence:**

```bash
flutter test \
  test/computer_use_model_selection_policy_test.dart \
  test/computer_use_operation_model_binding_test.dart \
  test/computer_use_operation_service_test.dart \
  test/services/computer_use_operation_runner_test.dart
```
Result: **PASS — 44 tests passed, 0 failures**.

```bash
flutter analyze \
  lib/main.dart \
  lib/models/computer_use_model_selection_policy.dart \
  lib/models/computer_use_operation_model_binding.dart \
  test/computer_use_model_selection_policy_test.dart \
  test/computer_use_operation_model_binding_test.dart
```
Result: **PASS — No issues found**.

```bash
git diff --check
```
Result: completed with no diagnostics (**PASS**).

The dependency resolver reported 23 packages with newer versions incompatible with the current dependency constraints; this is informational and did not fail the commands. A `dart format` command/result was not included in the supplied evidence and is therefore not claimed.

**Desktop source corrections validated:** post-await widget lifecycle guard and null-aware map fixture construction. Relevant source commits: `066813d5b4a8b7af7f0d4b8b0d12e48eecb11f4f`, `269444000ad55528a38bd6375e0e4bec3533a86e`, `7d75f1a9beb54571493a08efc93d3e4a82545d87`.

**Status:** focused Desktop Flutter tests, targeted analyzer and diff-check are **PASS**. Together with the separately recorded focused Backend pytest/Ruff/compile batch, this establishes focused CU-GGUF.2 Backend + Desktop regression validation only. Formatter evidence, full Backend suite, broader Desktop suite, live llama-server/model interoperability and overall Computer Use acceptance remain outstanding.

Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---

## 2026-12-06 — LGCF-ANE-T1 bounded compatibility inspector focused validation

**Environment:** CPython 3.13.5, isolated local scratch harness at /mnt/data/lgcf_t1/backend; this was not the repository's developer Backend virtual environment.

**Implementation commit:** f28d1a58a03650e489414945add20b7695749244. **Documentation commits:** f4683b6f90962ba126337453d1486320c08af1cc (ADR/matrix/roadmap/validation) and f190ba27c1cb3ea9a8d9687e28d69eb6fa40929e (contract sync).

**Commands and results:**
- python -m unittest tests.test_gguf_compatibility_inspector -v — **10 tests passed**.
- python -m compileall -q agent tests — completed without diagnostics.
- A local source check verified no Python line exceeds 120 characters.
- ruff check — **NOT RUN**; Ruff is not installed in the scratch environment.

**Coverage:** tensor descriptor extraction; raw tensor-type histogram; tokenizer token-array fingerprint; special-token IDs and template digest; duplicate tensor names/metadata keys; invalid alignment/offset; excessive tensor count; tokenizer array type/cardinality; invalid boolean; out-of-range special IDs; symlink and suffix rejection.

**Limitations:** synthetic fixtures only. The repository's full Backend suite, existing parser regression modules, Ruff, real GGUF acquisition/hash, real-model inspection, converter execution, Core ML load/generation, numerical parity and ANE residency were not run. This does not establish real-artifact compatibility or close LGCF-ANE-T1.

---

## 2026-12-06 — CU-GGUF.2 focused Backend validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14.6, local virtual environment; commands executed from `backend/`.

**Scope:** CU-GGUF.2 local GGUF Computer Use inference, Provider Tool capability profile resolution/negotiation, and Provider runtime factory.

**Commands and evidence:**

```bash
python -m pytest \
  tests/test_gguf_computer_use_inference.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_tool_capability_negotiation.py \
  tests/test_provider_runtime_factory.py -q
```
Result: **50 passed, 7 subtests passed, 0 failures** (0.28s).

```bash
ruff check \
  agent/inference/gguf_computer_use_inference.py \
  agent/computer_use/provider_tool_capability_profile_resolver.py \
  agent/computer_use/provider_tool_discovery_adapters.py \
  agent/providers/http.py \
  agent/provider_capability_matrix.py \
  api/native_inference.py \
  tests/test_gguf_computer_use_inference.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_tool_capability_negotiation.py \
  tests/test_provider_runtime_factory.py
```
Result: **PASS — All checks passed!** on the final lint-only corrections.

```bash
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  agent/computer_use/provider_tool_capability_profile_resolver.py \
  agent/computer_use/provider_tool_discovery_adapters.py \
  agent/providers/http.py \
  agent/provider_capability_matrix.py \
  api/native_inference.py
```
Result: completed without diagnostics (**PASS**).

The pytest and compileall commands were run immediately before the final two lint-only edits (module import spacing and removal of an unused test import); the final Ruff rerun was performed after those edits. Those two edits do not change runtime behavior. Pytest emitted one non-failing third-party AnyIO `PytestRemovedIn10Warning` because its plugin imports the deprecated `CallSpec2` alias.

**Source corrections in this batch:** invalid input type checks now raise `TypeError`; redundant cancellation re-raise was removed while preserving `finally` cleanup; built-in `TimeoutError` is used; import ordering/spacing and a nested test context manager were corrected; an unused test import was removed. These are narrow correctness/style/test-maintenance changes. No CU-GGUF protocol, provider admission, capability policy, execution authority, or lifecycle boundary was broadened.

**Relevant source commits:** `bbd2c5afd05804d22cda63cbd930667a46b5628b`, `56ae1239e1ec50d001b6a23daed6737cb24dd051`, `be27a68bcbf0e3ad36ce9dcb26491f6f56f39c83`, `89f0cc45376d032be0178ae0ed178889aa4a0976`, `19f74caa67ce29a42d98d51b8454d0436db0c8aa`, `923521b5297ce629c225c808789220d39a3b601b`, `72d3752ca3d09beac143bfc0c68576d9f2b1107d`, `9c7c1f4c4671856a04ad876e773b0802f58804ec`, `6f004e04f128418df57b0e55bf8f301911476f66`, `9c21e4301d8b83b4bd9f6c32079c3ef3826aafb7`.

**Status:** this focused CU-GGUF.2 Backend pytest/Ruff/compile batch is **PASS** on the developer-reported local source state. It does not establish full Backend acceptance, Desktop/Flutter validation, live provider interoperability, or overall Computer Use acceptance. The full Backend baseline and Desktop gates remain separate.

Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---

## 2026-12-06 — LGCF-ANE-T1 external converter research (LOCAL VALIDATION NOT RUN)

**Repository revision inspected:** `d14dbd8f65e2ad62fb5e6071415522d445587a1c` (`main`) before this documentation update.

**Scope:** ADR-137 / LGCF-ANE-1 T1; current GGUF parser/tests; external converter and exact model-candidate feasibility.

**Local source evidence inspected:** `backend/agent/inference/gguf_parser.py`, `backend/tests/test_gguf_metadata_parser.py`, `docs/backend/GGUF_METADATA_PARSER.md`, `docs/protocols/LOCAL_GGUF_COREML_ANE_INFERENCE_CONTRACT.md`, and the T1 compatibility matrix. Parser coverage remains synthetic/header-only and does not establish real tensor/tokenizer compatibility.

**External research:** Apple's Core ML Tools Unified Conversion API documents TensorFlow/PyTorch source models, not GGUF. A public `videlalvaro/ane-book` repository documents a bespoke Phi-4-mini Q8_0 GGUF port with graph reconstruction, Q8_0 dequantization, Core ML Tools 9 and model-specific validation. A candidate Hugging Face artifact is `unsloth/Phi-4-mini-instruct-GGUF`, file `Phi-4-mini-instruct.Q8_0.gguf`, reported file revision `78eb92a` and SHA-256 `26188c6050d525376a88b04514c236c5e28a36730f1e936f2a00314212b7ba42`. These external claims/digests were not independently downloaded or verified in the local runtime. The converter repository was not pinned to an immutable commit, source-reviewed or executed.

**Commands:** No local pytest, unittest, Ruff, compileall, conversion, Xcode, Core ML load/generation, ANE residency or performance command was run. No local PASS is claimed. GitHub Actions is not used as local validation evidence.

**Result:** External feasibility lead identified; Phi-4-mini Q8_0 selected as an exploratory spike candidate only. No model/quantization/converter is approved. T1 remains PARTIAL / BLOCKED. T2/T3 remain gated.

**Required next evidence:** immutable converter commit and dependency pins; source/security/license review; exact GGUF bytes and SHA-256 verification; tensor/tokenizer/template inventory; Apple Silicon conversion fixture; numerical and generation parity against the exact source artifact; supported Core ML runtime and placement evidence.

References: https://github.com/videlalvaro/ane-book ; https://alvaro-videla.com/ane-book/02-porting-recipe.html ; https://huggingface.co/unsloth/Phi-4-mini-instruct-GGUF/blob/main/Phi-4-mini-instruct.Q8_0.gguf ; https://apple.github.io/coremltools/docs-guides/source/target-conversion-formats.html .

---

## 2026-12-06 — COC-001 T3 focused local validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14.6, local virtual environment; commands executed from `backend/`.

**Commands and results:**
- Exact 12-module `python -m unittest ...` selection covering Memory Context Projection, RequestWorker, ExecutionEngine, ConversationStore, API admission and Computer Use feedback recovery — **150 tests, OK**.
- `ruff check` over the 10 targeted T3 source/test files — **PASS: All checks passed!**, after the two import-order-only corrections in commits `c9694bf1a073703525a0dc14c3636a0e6f33bb86` and `413dc33af787be8e472297b081273f87f7eabff8`.
- `python -m compileall -q agent api tests` — completed without diagnostics (**PASS**).

The lifecycle and feedback messages printed during unittest are expected scenario logs; the test runner concluded `OK`. The two Ruff findings from the preceding run were confined to test import ordering. No production behavior was changed.

**Status:** the focused T3 unittest, Ruff and compile gates are **PASS** on the developer-reported local source state. This does not establish full Backend validation, Flutter/Desktop validation, live WebView behavior or overall COC-001 acceptance.

Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---

## 2026-12-06 — Provider API Admission + Request State focused local validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14.6, pytest 9.2.0, local virtual environment; commands executed from `backend/`.

**Commands and results:**
- `python -m pytest -vv --tb=long tests/test_provider_api_admission.py` — **6 passed, 2 subtests passed, 0 failures** (0.42s).
- `python -m pytest -vv --tb=long tests/test_request_state_response_contract.py` — **55 passed, 13 subtests passed, 0 failures** (0.20s).
- `ruff check tests/test_provider_api_admission.py tests/test_request_state_response_contract.py` — **PASS: All checks passed!**

One non-failing third-party AnyIO `PytestRemovedIn10Warning` was emitted by each pytest process; it does not affect the test result.

**Status:** focused Provider API Admission and Request State response-contract batch is **PASS** on the developer-reported local source state. The earlier Request State result (50 passed / 5 failed) is superseded by this successful rerun after test-fixture corrections in `f53f9b16af689d51551f2eceb75361213281a16a`. No Production lifecycle, cancellation, ownership, admission or security fence was changed in that correction.

**Scope limits:** this does not establish full Backend suite acceptance. The previously reported full Backend run (37 failed, 4,987 passed, 17 skipped, 911 subtests passed) remains a separate outstanding validation baseline. Remaining failure groups require their own focused diagnosis and developer-local reruns.

Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---

## 2026-12-06 — LGCF-ANE-T1 repository feasibility inspection (LOCAL VALIDATION NOT RUN)

**Repository revision inspected:** `205780bc331280d6227c0cd3d5fe3a0bfe4eb92c` (`main`).  
**Scope:** ADR-137 / LGCF-ANE-1 registration, GGUF parser inventory and conversion-source feasibility.

**Evidence inspected:** `backend/agent/inference/gguf_parser.py`, `backend/tests/test_gguf_metadata_parser.py`, `docs/backend/GGUF_METADATA_PARSER.md`, `docs/protocols/LOCAL_GGUF_INFERENCE.md`, `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`, native inference contracts and official Core ML Tools documentation.

**Result:** The current parser does not expose tensor-level quantization/layout or the complete tokenizer contract. Core ML Tools documents TensorFlow/PyTorch source representations, not direct GGUF input. No reviewed exact-GGUF converter, pinned toolchain, representative model fixture or Core ML adapter was found. `llama` is exploratory only. See `docs/protocols/LOCAL_GGUF_COREML_ANE_COMPATIBILITY_MATRIX.md`.

**Local validation:** NOT RUN. This environment has no checked-out project working tree or Apple Silicon/macOS Core ML toolchain. No pytest, Ruff, Flutter, Xcode, conversion, model-load, generation, ANE telemetry or performance test was executed. No PASS is claimed.

**Disposition:** Documentation-only partial progress. LGCF-ANE-T1 remains PARTIAL / BLOCKED until all matrix evidence gates pass.

---

## 2026-12-06 — Request State focused rerun: five test-fixture corrections (SOURCE COMMITTED; LOCAL RERUN PENDING)

Developer-reported macOS/Python 3.14 validation from `backend/`:
- `python -m pytest -vv --tb=long tests/test_provider_api_admission.py`: **6 passed, 2 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning`.
- `python -m pytest -vv --tb=long tests/test_request_state_response_contract.py`: **50 passed, 5 failed, 13 subtests passed**, one non-failing AnyIO warning.
- `ruff check tests/test_provider_api_admission.py tests/test_request_state_response_contract.py`: **All checks passed!**

Failure analysis and source correction in `f53f9b16af689d51551f2eceb75361213281a16a`:
- Snapshot test now checks manager-owned state presence directly rather than calling `get()`, whose documented isolation contract deep-copies and therefore must fail for the deliberately uncopyable fixture.
- Cleanup test now expects the exact built-in-dict fence to reject a dict subclass before its custom accessor can execute; it no longer expects an unreachable candidate-read exception.
- Cleanup/reconciliation callback mocks are reset after fixture setup so assertions count only callbacks from the operation under test, not the initial terminal transitions.
- No Production code or security/lifecycle fence was changed.

**Current status:** correction source is committed; rerun of both focused pytest commands and Ruff is pending. The earlier Request State run remains recorded as **FAIL (5)**; no PASS is claimed for the corrected source until developer-local rerun evidence is supplied.

## 2026-12-06 — Provider API admission / Request State test-contract corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Source commits:** `320124dc99d1c59dd8cac760cde3d685b5c8e28a`, `526950b63678d7d248eaf10ea02fb325cf31b7c8`, `97e18428becbc642abcae105a4e1170fd6b00e76`.

**Implemented:** the Provider API test fake now accepts the production keyword-only `memory_owner_scope` argument and asserts the Provider Panel request is Ephemeral. Request State fixtures now use unique IDs across managers sharing the test's isolated RequestStore. Tests for malformed mapping subclasses now assert the existing exact-built-in-dict rejection behavior without invoking untrusted accessors; Request identity comparison and lifecycle fences remain unchanged.

**Validation pending (developer-local, from `backend/`):**
```bash
python -m pytest -vv --tb=long tests/test_provider_api_admission.py
python -m pytest -vv --tb=long tests/test_request_state_response_contract.py -k "feedback_claim_and_dispatch_require_builtin_lifecycle_state or feedback_claim_transition_rejects_untrusted_identity_values_without_comparison or feedback_dispatch_admission_rejects_untrusted_claim_values_without_comparison or terminal_cleanup_retry or terminal_reconciliation or snapshot_requests"
ruff check tests/test_provider_api_admission.py tests/test_request_state_response_contract.py
```

**Result:** not run in this environment. No PASS is claimed. Production code was not changed in this batch.

---

## 2026-12-06 — Diffusers post-approval failure diagnostics focused validation PASS (developer-reported)

**Environment:** macOS, Python 3.14 virtual environment; commands executed from `backend/`.

**Pytest:**
```bash
python -m pytest tests/test_runtime_consent_provider.py -q
```
**Result:** **41 passed, 7 subtests passed, 1 non-failing AnyIO PytestRemovedIn10Warning, 0 failures** (0.18s).

**Ruff:**
```bash
ruff check agent/inference/runtime_consent_provider.py tests/test_runtime_consent_provider.py
```
**Result:** **PASS — All checks passed!**

**Scope:** validates the provider's bounded, allowlisted post-approval failure-code propagation and focused regression coverage. The prior failed operation `6caf6691-b238-40f1-8179-f89426b78f06` predates this diagnostic path and cannot be retroactively diagnosed. A fresh explicit review/approval is required to exercise the corrected path and reveal a more specific sanitized reason code if installation fails again.

**Not run / not claimed:** compileall, full Backend suite, real Diffusers wheel download/XPC installation, Registry publication, activation or inference. This is a focused provider pytest/Ruff PASS only.

**Source commits:** `ac65b5fef013448cb8f413a8e197addf72800bf1`, `157bcba4ee62b88c99b334ce5f58b5cbb2364fe9`, `71dd22ce62d2bf43cf37e190cab6d96e78d296ab`.

---

## 2026-12-06 — CU-GGUF.2 source implementation (VALIDATION PENDING)

**Source commits:** `0be648428334bdd7692026fea27166ba8e8c5c76`, `493e3f0402950c00f85e59d37716f77610a7c047`, `3a2c18f39374fa2157059c3ca86683d7d4c9243e`, `3cc61a5e56cc150af1d79be52e2219235273e929`, `70a9858d3106f650f0b675c38c2a1a56d50e784d`, `b7e503d486f895450b9ccdd347566677c845a422`, `9a810e7a163fff0277a36abdbfbd2e6454c3877c`, `3c9a60d6a0bf65ebbbdae41790d985bf717a7bc2`, `b893be20d6f361a53e233ce2b808f29179add5e2`, `46d12732c01852a8a42e65d359ade6871b8b3c61`, `dd40747fdc753f58a830eec372dbff76b2c1e61b`, `fb10784aed6d2c671e9fa0c353eaaadfd562e96f`, `d3795968a264c48937b24aed8ab3bcb0c888dc40`, `64a26d48175dbdfab184d7aea02318530aaaad12`, `ab6b6d193937772c2e8eca0b99f2696795282933`, `8f6730125bf5b8cc52be502d55bc07629ae4a3af`, `2e96ea654656f55b48d134a05fc16174a84eecca`, `91145a7597688abf6366d61d9ea9a39224b8878d`, `abe8d5dd5509e35b76a80d2ca797a45f306b34a1`, `ae855208764031117c7a0b60ef3bdcebe59d153b`, `9c72cb2f781a6cbb4fd7c8797d1ff121fa1055ea`, `a62202bd3c8ea0fa003c6deafdcafa8b346f9095`, `648e927fbb0b51ca9edc3b3a7161ddd55ee59ebe`, `51623f265863ebd90f16b90143bcaded3d9ecb25`, `15c7b2433684ad45b950ad745f33a17d5410a275`, `538df4ee6f80752869344ea7c54d6b3a3a6c449b`, `1121b2e07e9e31b74713e860e671294891869166`, `1018345500c190250c4b63599902d3c8ff7a2a63`, `467ce248b8723ec08ff418f2ebed5eaca775c6a7`, `758a88f0a9b7f59f479efcda071f0ae23c5b4332`, `61fb001a00ee0525e556a289f14b7687ec6fb760`, `9027f94e76f4f9debdc89a045859916a4ec5bae5`.

**Implemented:** GGUF llama-server constrained structured-output service and API route; local protocol/adapter mapping; exact GGUF model identity and tool endpoint configuration; Desktop primary model selection; exact legacy GGUF Provider upgrade; resolver/discovery/HTTP transport checks; backend and desktop regression coverage.

**Commands not executed in this environment:** no local pytest, Ruff, compileall, Flutter test, Dart format or Flutter analyzer command was run. Therefore status is **SOURCE COMMITTED — VALIDATION PENDING**, not PASS.

**Developer validation commands:**

Backend (run from `backend/`):
```bash
python -m pytest tests/test_gguf_computer_use_inference.py tests/test_provider_tool_capability_profile_resolver.py tests/test_provider_tool_capability_negotiation.py tests/test_provider_runtime_factory.py -q
ruff check agent/inference/gguf_computer_use_inference.py agent/computer_use/provider_tool_capability_profile_resolver.py agent/computer_use/provider_tool_discovery_adapters.py agent/providers/http.py agent/provider_capability_matrix.py api/native_inference.py tests/test_gguf_computer_use_inference.py tests/test_provider_tool_capability_profile_resolver.py tests/test_provider_tool_capability_negotiation.py tests/test_provider_runtime_factory.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py agent/computer_use/provider_tool_capability_profile_resolver.py agent/computer_use/provider_tool_discovery_adapters.py agent/providers/http.py agent/provider_capability_matrix.py api/native_inference.py
```

Desktop (run from `desktop/`):
```bash
flutter test test/computer_use_model_selection_policy_test.dart test/computer_use_tool_route_policy_test.dart test/services/provider_definition_service_test.dart
dart format --output=none --set-exit-if-changed lib/main.dart lib/models/computer_use_model_selection_policy.dart lib/models/computer_use_tool_route_policy.dart lib/screens/provider_panel.dart lib/services/provider_definition_service.dart test/computer_use_model_selection_policy_test.dart test/computer_use_tool_route_policy_test.dart test/services/provider_definition_service_test.dart
flutter analyze
```

A successful mocked test run is not real-model acceptance. After local tests pass, a real GGUF Computer Use smoke test with a verified bundled llama-server, an eligible text/chat GGUF checkpoint and (where applicable) its exact mmproj is still required. Visual screenshot payload integration is not claimed by this slice.

---

## 2026-12-05 — ADR-080 CU-I.8 focused local validation PASS (developer-reported)

**Environment:** macOS, Python virtual environment; commands executed from `backend/`. Evidence was supplied by the developer and was not independently executed in this documentation environment.

**Focused pytest command:**
```bash
python -m pytest \
  tests/test_provider_tool_route_integration.py \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_mediator_orchestrator.py \
  tests/test_provider_tool_mediator_lifecycle.py \
  tests/test_provider_tool_interaction_lifecycle.py -q
```
**Result:** **39 passed, 9 subtests passed, 1 warning, 0 failures** (0.72s). The warning is a non-failing AnyIO `PytestRemovedIn10Warning` concerning its use of the deprecated `_pytest.python.CallSpec2` alias.

**Targeted Ruff command:**
```bash
ruff check \
  agent/computer_use/provider_tool_response_ingress.py \
  agent/computer_use/provider_tool_mediator_orchestrator.py \
  core/agent_container.py \
  tests/test_provider_tool_route_integration.py \
  tests/test_provider_tool_response_ingress_provenance.py
```
**Result:** **PASS — All checks passed!** Ruff initially reported one fixable I001 import-formatting issue in `provider_tool_mediator_orchestrator.py`; `ruff check --fix agent/computer_use/provider_tool_mediator_orchestrator.py` reported **1 error fixed, 0 remaining**, and the complete targeted Ruff command above was rerun successfully. The formatting-only correction is committed as `1bd4572f315434ef290e0f3124e767e8f9246e60`.

**Targeted compileall command:**
```bash
python -m compileall -q \
  agent/computer_use/provider_tool_response_ingress.py \
  agent/computer_use/provider_tool_mediator_orchestrator.py \
  core/agent_container.py
```
**Result:** **PASS** — completed without diagnostics.

**Status:** focused local CU-I.8 pytest, targeted Ruff and compileall gates are **PASS** on the developer-reported source state, including the final import-formatting correction. The test assertion contract correction is committed as `54431bdec2920c416429eb63fc2dbc3befec99d6`; the Ruff formatting correction is `1bd4572f315434ef290e0f3124e767e8f9246e60`. This is not live Provider/remote-call acceptance, full Backend acceptance, or full ADR-080/CU-H acceptance. Integrated/live routing and remaining CU-H acceptance stay open.

---

## 2026-12-05 — CU-I.7 Request-bound route diagnostics Backend + Desktop Viewer validation PASS (developer-reported)

**Environment:** macOS; Python virtual environment and Flutter; commands run from the `backend/` and `desktop/` directories respectively.

**Backend:**
- `python -m pytest tests/test_computer_use_tool_route_diagnostics.py tests/test_provider_tool_interaction_lifecycle.py tests/test_provider_tool_mediator_orchestrator.py tests/test_request_worker.py -q` — **53 passed, 8 subtests passed**, with one non-failing third-party AnyIO `PytestRemovedIn10Warning` (2.08s).
- Targeted Ruff over `agent/core/request_state.py`, `core/agent_container.py`, `agent/task_runner.py` and `tests/test_computer_use_tool_route_diagnostics.py` — **All checks passed**.
- Targeted `python -m compileall -q agent/core/request_state.py core/agent_container.py agent/task_runner.py` — completed with no output/errors.
- The shell was already in `backend/`; the attempted additional `cd backend` returned “No such file or directory” and did not prevent the subsequent commands from running successfully in the current directory.

**Desktop:**
- `flutter test test/screens/task_execution_viewer_test.dart test/screens/task_execution_viewer_lifecycle_test.dart` — **16 tests passed**.
- Targeted `flutter analyze lib/screens/task_execution_viewer.dart test/screens/task_execution_viewer_test.dart test/screens/task_execution_viewer_lifecycle_test.dart` — **No issues found**.
- Dart formatter check and `git diff --check` were not included in this run and are not claimed.

This validates the focused CU-I.7 Backend route-diagnostics and Desktop Task Execution Viewer slices on the developer's local environment. It does not establish integrated/live Provider routing acceptance, full CU-I.8 acceptance, or full ADR-080/CU-H acceptance.

---

## 2026-12-05 — CU-I.7 Backend targeted Ruff revalidation PASS (developer-reported)

**Environment:** macOS, Python virtual environment, command executed from `backend/`.

**Command:**
```bash
ruff check agent/core/request_state.py core/agent_container.py agent/task_runner.py tests/test_computer_use_tool_route_diagnostics.py
```

**Result:** **PASS — All checks passed!** This rerun confirms removal of the previously reported RUF100 finding after source correction commit `64b87f3466b8a76a516fc7516135f3b245165aac`.

Together with the previously reported focused pytest result (**53 passed, 8 subtests, one non-failing third-party warning**) and targeted compileall completion, the Backend focused test/lint/compile checks are now developer-reported PASS for their respective runs. Note: pytest and compileall were run before the comment-only Ruff correction; only Ruff was rerun after that correction. Desktop Task Execution Viewer validation, integrated/live Provider routing and full ADR-080/CU-H acceptance remain outstanding. This is not full CU-I.7 acceptance.

---

## 2026-12-05 — CU-I.7 Backend local validation (DEVELOPER-REPORTED PASS; RUFF CORRECTION COMMITTED)

Developer-reported local results for the focused Backend suite:
- pytest: 53 passed, 1 third-party PytestRemovedIn10Warning, 8 subtests passed (2.13s).
- compileall: passed with no output.
- Ruff: found one RUF100 issue, an obsolete BLE001 noqa on the capability-negotiation exception handler in core/agent_container.py. The directive was removed without changing exception handling or fail-closed behavior.

Correction commit: 64b87f3466b8a76a516fc7516135f3b245165aac. Re-run the same Ruff command to confirm the correction. The pytest and compileall results above are developer-reported and precede this comment-only source correction. Desktop validation and integrated/live CU-I.7 / full ADR-080 acceptance remain outstanding.

---

## 2026-12-05 — CU-I.7 Request-bound route diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Source commits add bounded durable per-interaction route records to Request state, expose them through Task status, and render them in Desktop Task Execution Viewer. Records contain Request/Session/iteration/interaction identity, Backend-selected route, primary Provider/model/protocol, and optional mediator Provider/model identity. Unavailable reason codes are fixed and allowlisted. No prompt, Tool arguments, credentials or raw Provider response is recorded.

Validation has not been run in this environment. Required developer-local checks:
- From backend/: python -m pytest tests/test_computer_use_tool_route_diagnostics.py tests/test_provider_tool_interaction_lifecycle.py tests/test_provider_tool_mediator_orchestrator.py tests/test_request_worker.py -q
- From backend/: ruff check agent/core/request_state.py core/agent_container.py agent/task_runner.py tests/test_computer_use_tool_route_diagnostics.py
- From backend/: python -m compileall -q agent/core/request_state.py core/agent_container.py agent/task_runner.py
- From desktop/: dart format --output=none --set-exit-if-changed lib/screens/task_execution_viewer.dart test/screens/task_execution_viewer_test.dart
- From desktop/: flutter test test/screens/task_execution_viewer_test.dart test/screens/task_execution_viewer_lifecycle_test.dart
- From desktop/: flutter analyze lib/screens/task_execution_viewer.dart test/screens/task_execution_viewer_test.dart test/screens/task_execution_viewer_lifecycle_test.dart
- git diff --check

Desktop regression source now includes a Task Execution Viewer widget test for the Backend-selected mediator route and exact mediator identity. Test commit: 7a9c47a5b01d2e9b626cb99745febbc943bb62a7.

Source commit: dd796565e579d2bd48a9b8ed466fdd98ab5ef691. Task status projection and regression follow-up: 954c5570f87b6949e38295b88d0a98b9ee28608f. Documentation commit: c71b6363affb9e67dacd63b0f54b7bdd76dc0fa3. Current main also contains the subsequent unrelated commit 063e9e836af036999282e1d3b3421974a9b8e8e2.

Status: IMPLEMENTED IN SOURCE — VALIDATION PENDING. No integrated/live Provider or full ADR-080/CU-H acceptance is claimed.

---

## 2026-12-05 — CU-I.7 focused Desktop validation PASS (developer-reported)

**Environment:** macOS, Flutter, executed from `desktop/` after pulling the viewport-fixture correction.

**Command and result:**
- `flutter test test/computer_use_tool_route_policy_test.dart test/computer_use_tool_route_screen_test.dart` — **PASS: 8 tests passed** (six policy cases plus two route-screen widget tests).
- Targeted `flutter analyze` across the route screen, policy model and both test files — **PASS: No issues found**.
- `git diff --check` — **PASS: clean** (no output).
- Dart formatter check was not included in the supplied command/output and is therefore **not claimed**.

The Flutter dependency resolver reported 23 packages with newer versions incompatible with current dependency constraints; this is informational and did not prevent the tests or analyzer from passing. This is focused Desktop validation only. It does not establish full CU-I.7 integration, Backend Request-bound active-route diagnostics, live Provider behavior, or CU-H/ADR-080 end-to-end acceptance.

Relevant test-fixture commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. Validation evidence supplied by the developer on 2026-12-05.

---

## 2026-12-05 — CU-I.7 Widget test viewport correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer's rerun on the dependency-injected widget tests still reported the mediator opt-in key and recoverable-load error text as absent, while all six policy cases passed and targeted `flutter analyze` reported no issues. Review of the screen/test layout identified that these controls are below the initial viewport in a lazy `ListView`; the widget tests had retained Flutter's default 800×600 logical viewport, so offscreen children were not guaranteed to be built. The test now uses a deterministic 1200×1800 logical viewport for both cases and resets view metrics during teardown. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`.

This is a reasoned test-fixture correction, not yet confirmed by a passing rerun. Re-run Dart format, the two focused Flutter test files, targeted analyzer and `git diff --check` locally. The previously reported six policy cases and analyzer PASS remain valid for the prior source state; the Widget suite remains FAIL/PENDING until rerun evidence is supplied. No CU-I.7 integrated or live acceptance is claimed.

---

## 2026-12-05 — CU-I.7 Desktop route screen dependency isolation (SOURCE COMMITTED; LOCAL FLUTTER VALIDATION PENDING)

**Change:** `ComputerUseToolRouteScreen` now accepts optional Provider loader/updater callbacks while retaining `ProviderDefinitionService` as the production default. The widget regression test supplies deterministic in-memory Provider definitions and captures the exact saved configuration through the injected updater. This removes the widget test dependency on the service process-global HTTP client and avoids constructing/resetting a real HTTP client in this focused UI test. Added a failure-path regression confirming the page exits loading state and presents its recoverable error while retaining the opt-in control.

**Source commit:** `10f86d0e482f4dd5057571cf543f7a4a24d8fb64`.  
**Test commit:** `0128dce298ab45e4ce34768a4be7799418064061`.

**Developer-local validation required (from `desktop/`):**

```bash
dart format --output=none --set-exit-if-changed \
  lib/screens/computer_use_tool_route_screen.dart \
  test/computer_use_tool_route_screen_test.dart
flutter test test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart
flutter analyze lib/screens/computer_use_tool_route_screen.dart \
  lib/models/computer_use_tool_route_policy.dart \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart
git diff --check
```

**Result:** not run in the implementation environment. No Flutter test, formatter, analyzer or full CU-I.7 acceptance PASS is claimed. User-local validation is pending. The change does not implement Request-bound active-route diagnostics or alter Backend routing/execution authority.

---

## 2026-12-05 — Managed CPython in XPC Service bundle: Runner-hosted capability probe PASS

**Command (developer-local, macOS, Debug, `-derivedDataPath build/service-standalone`):**

```bash
xcodebuild -workspace macos/Runner.xcworkspace -scheme Runner -configuration Debug \
  -destination 'platform=macOS' -derivedDataPath build/service-standalone -allowProvisioningUpdates build
codesign --verify --strict "$APP/Contents/XPCServices/OfflineRuntimeService.xpc"
codesign -d --entitlements - --xml "$APP/Contents/XPCServices/OfflineRuntimeService.xpc"
"$APP/Contents/MacOS/desktop" --offline-runtime-capabilities
```

**Result:** `** BUILD SUCCEEDED **`; strict verification of the re-sealed `.xpc` exited 0 with no output; the Service entitlements remained exactly `app-sandbox` + the team-prefixed App Group `J2NACNR7GZ.dev.miladshz.myagent.offline-runtime`. Probe response: `managed_python_bundle_valid=true`, `managed_python_probe_status=ready`, `failure_code=none`, `sandbox_enabled=true`, `sandbox_inherited=true`, `network_client_enabled=false`, `worker_ready=true`, `status=worker_verified_execution_disabled`, `execution_enabled=false`.

**Before (same host, same command, previous layout with the runtime in the host app's `Contents/Resources`):** `managed_python_interpreter_open_failed` / `bundle_invalid`, `worker_ready=false`; `python3.14` was already correctly signed (Team ID `J2NACNR7GZ`, entitlements exactly `app-sandbox` + `inherit`).

**Source commits:** signing `2daedf1`; diagnostics `3668bed`; Service-bundle layout `6817474`.

**Scope:** confirms the sandboxed Worker can open, validate and launch the pinned `python3.14 --version` from the XPC Service bundle. Developer-reported output; not independently executed by the agent. Not validated: Runner XCTest after this change, `venv --copies` / pip / wheel installation, output transfer, network-denial and filesystem-confinement, cancellation/timeout. Execution gates (`execution_enabled`, Registry publication) remain closed. Known next risk: `venv --copies` of a shared-library CPython must resolve `libpython3.14.dylib` from the copied interpreter.

**Status:** PASS (probe only)

---

## 2026-12-04 — Offline Runtime XPC signing isolation (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

**Change:** OfflineRuntimeService Debug and Release now explicitly disable Xcode base-entitlement injection. This targets the XCTest temporary-exception entitlements observed on the Service and nested Worker in the Runner test-built app. Runner's own XCTest signing settings and the Worker strict allowlist are unchanged.

**Source commit:** `0eebc42a5d554313d69860b26092ea756c01f2f7`.

**Validation:** Not run in the implementation environment. Pending developer-local clean Runner XCTest, effective embedded Service/Worker entitlement inspection, and a fresh Runner-hosted capability probe. No Worker execution/install gate was enabled.

---

Validation scope: source and regression instrumentation only. No Xcode build, XCTest, live XPC probe or target-macOS validation was executed in the implementation environment. Developer-local validation is required. No execution gate was changed.

---

## 2026-12-04 — Managed CPython bundle validation diagnostics (SOURCE COMMITTED; TARGET VALIDATION PENDING)

The Worker capability probe now reports a fixed, allowlisted `managed_python_bundle_failure_code` when the pinned CPython bundle fails structural validation. Categories distinguish bundle path/ancestor layout, each required directory, Worker/interpreter/shared-library/license file checks, ARM64 Mach-O checks, and Provenance readability, JSON, schema and pinned-value failures. The Service promotes the Worker category into its existing bounded `diagnostics.failure_code` as `managed_python_<category>`. No filesystem path, errno, raw error, file contents or environment data is returned.

The validation predicate remains fail-closed and retains its existing filesystem checks; the prior Boolean API remains as a compatibility wrapper. This diagnostic does not relax file validation, execute package commands, invoke pip, install wheels or enable Runtime publication. Both execution gates remain false. Target-macOS Xcode build, Runner XCTest and a fresh Runner-hosted capability probe are pending.

---

## 2026-12-04 — Worker runtime probe diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** read-only diagnostics across the signed XPC Service → Worker → managed CPython startup probe.

**Changes:** The Worker now reports whether effective entitlement inspection was available, the effective App Sandbox/inheritance/network entitlement booleans, managed-CPython bundle validity, and a fixed managed-Python probe status. The Service separately reports Worker Process launch, timeout, termination status, response receipt and strict response validation. Runner's existing `--offline-runtime-capabilities` JSON includes the bounded diagnostics. Raw NSError descriptions, paths, environment values and arbitrary subprocess output are not exposed.

**Safety boundary:** Service still launches only `--protocol-version`; the Python check runs only `python3.14 --version`. No venv, pip, wheel installation, Runtime publication or Registry mutation is reachable. Swift `workerExecutionEnabled` and Backend `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED` remain false.

**Validation:** not run in this GitHub editing environment. Required developer-local clean Xcode build, focused/full Runner XCTest and Runner-hosted capability probe are pending. No macOS runtime acceptance is claimed.

---

## 2026-12-04 — Local Chat false Vision-error classification correction (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Desktop Local Chat error classification and the Ordinary Chat attachment failure contract.

**Evidence from source inspection:**
- `desktop/lib/main.dart` passed every code in `_isUnsupportedAttachmentError` through the same Vision-specific user message, regardless of whether the current Request had an image attachment.
- The list included `BUNDLED_RUNTIME_NOT_VERIFIED`.
- The active Backend `POST /api/v1/native-inference/gguf/generate` route returns `BUNDLED_RUNTIME_NOT_VERIFIED` before invoking GGUF inference; the same code is also used by the GGUF Vision route. It is therefore not an image-specific error.
- The existing Local Chat dispatch passes image bytes/media type only from the current explicitly selected image attachment. The new policy additionally requires that attachment fact before mapping image-specific errors.

**Changes:** Added `LocalInferenceErrorPolicy`, separated the GGUF runtime-readiness message from Vision capability failures, and added focused policy regression tests. Updated `CHAT_ATTACHMENT_CONTRACT.md`.

**Command:** Not run in this environment. Required developer-local validation:
```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/main.dart lib/models/local_inference_error_policy.dart test/models/local_inference_error_policy_test.dart
flutter test test/models/local_inference_error_policy_test.dart
flutter analyze
```

**Source commit:** `c8b768c083bec98e2d581a7205a68e2f535c2f4d`.

**Result:** NOT RUN — local Flutter SDK/macOS runtime execution is unavailable in this GitHub editing session. No PASS is claimed. A real GGUF text-generation smoke test still requires a verified bundled llama.cpp runtime; this change does not bypass that security gate.

---

## 2026-12-04 — ADR-080 CU-I.2 developer-local Ruff/compileall checkpoint

Developer-reported macOS execution from the `backend/` directory:

**Ruff command**
```bash
python -m ruff check \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py
```
**Result: FAIL — 9 findings across four test modules:** four `I001` import-order findings (`test_computer_use_trusted_tool_consumer.py`, `test_provider_runtime_factory.py`, `test_provider_tool_adapter_bindings.py`, `test_provider_tool_response_ingress_provenance.py`); one unused `asyncio` import (`F401`); three loop-variable capture findings (`B023`) in `test_provider_runtime_factory.py`; and one unused local `registry` assignment (`F841`) in `test_provider_tool_adapter_bindings.py`. Ruff reported five automatically fixable findings and one additional unsafe fix. The corresponding source corrections were subsequently committed on `main` (see the CU-I.2 correction record below); local Ruff rerun is still pending.

**Compile command**
```bash
python -m compileall -q .
```
**Result: PASS** — command completed without reported errors or output.

**At the time of this run:** pytest PASS (85 passed, 1 warning, 11 subtests); compileall PASS; targeted Ruff FAIL (9 findings). The findings have since been corrected in source on `main`, but targeted Ruff and post-correction pytest reruns remain pending. This does not establish full Backend, live Provider, Desktop/macOS runtime or CU-H end-to-end acceptance.

## 2026-12-04 — ADR-080 CU-I.2 Ruff source corrections committed (LOCAL RERUN PENDING)

Corrected all nine findings reported by the developer's targeted Ruff run:

- Sorted imports in `test_computer_use_trusted_tool_consumer.py`, `test_provider_runtime_factory.py`, `test_provider_tool_adapter_bindings.py` and `test_provider_tool_response_ingress_provenance.py`.
- Removed the unused `asyncio` import.
- Bound the protocol-specific response payload as a lambda default argument in `test_provider_runtime_factory.py`, avoiding loop-variable capture while preserving each protocol's mocked response.
- Removed the unused local registry assignment from the adapter identity-drift test.

Source commits on `main`: `1d22442c1de8a526b2b8687efd197b23a8f5e501`, `0eedffe9b86e6a873b5c7c38179c8aacf4c2d1a7`, `9b67de1608ab3d14bdbe9d1dd7b007fd1d9e114f`, `525eb608a9212b507f07f7d8a5312601c5e2511b`.

**Validation status:** fixes are source changes only. Ruff has not yet been rerun locally, and the focused pytest suite has not been rerun after these edits. Do not mark the corrected tree PASS until developer-local evidence is supplied.

---

## 2026-12-04 — Diffusers Worker → Installer handoff focused Backend validation PASS (developer-reported)

**Command** (run from `backend/`):
```bash
python -m pytest -q \
  tests/test_runtime_consent_provider.py \
  tests/test_runtime_consent_workflow.py \
  tests/test_diffusers_offline_runtime_installer.py
```

**Result:** **86 passed, 1 warning, 4 subtests passed**. The warning is the non-failing AnyIO `CallSpec2` deprecation warning.

**Validated source path:** Direct Upstream PyPI approval → exact wheelhouse acquisition and digest-bound XPC transfer → fixed Worker Create/Install/Validate sequence → bounded Runtime-output collection → Installer-owned staging and revalidation → existing atomic inactive Registry publication. Provider regression covers the XPC result handoff to `install_diffusers_wheelhouse_runtime_output()`; Installer regressions cover verified output copying/publication and rejection paths.

**Scope limits:** this is focused local Backend regression evidence only. It does not prove a live signed XPC package run, effective sandbox/network denial, a real Diffusers installation on the target Mac, Registry crash recovery under live interruption, activation, readiness or MPS inference. Keep `workerExecutionEnabled=false` and `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED=false`.

---

## 2026-12-04 — ADR-080 CU-I.2 focused local pytest PASS (developer-reported)

Developer-reported macOS execution from the `backend/` directory of the seven-file CU-I.2 focused selection:

```bash
python -m pytest \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py -q
```

**Result:** **85 passed, 1 warning, 11 subtests passed in 0.78s**. No test failures or errors. The sole warning is the non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. This records focused pytest evidence only. Ruff and compileall results have not been supplied and remain pending; full Backend, live Provider, Desktop/macOS runtime and CU-H end-to-end acceptance are not implied.

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; FOCUSED PYTEST PASS; RUFF/COMPILEALL PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

**Developer commands to run from `backend/` (not executed here):**

```bash
python -m pytest \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py -q
ruff check \
  agent/computer_use/provider_tool_adapter_bindings.py \
  agent/computer_use/provider_tool_capability_profile_resolver.py \
  agent/computer_use/provider_tool_turn.py \
  agent/computer_use/provider_tool_response_ingress.py \
  agent/execution/provider_bridge.py \
  agent/execution/request_worker.py \
  core/agent_container.py \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py
python -m compileall -q \
  agent/computer_use/provider_tool_adapter_bindings.py \
  agent/computer_use/provider_tool_capability_profile_resolver.py \
  agent/computer_use/provider_tool_turn.py \
  agent/computer_use/provider_tool_response_ingress.py \
  agent/execution/provider_bridge.py \
  agent/execution/request_worker.py \
  core/agent_container.py \
  tests/test_provider_tool_response_ingress_provenance.py
```

**Pytest result:** developer-reported **85 passed, 1 warning, 11 subtests passed in 0.78s**. The AnyIO `CallSpec2` deprecation warning is non-failing. Focused pytest is PASS. **Ruff and compileall:** pending developer results. Live Provider and CU-H acceptance remain separate.

---

## 2026-12-04 — Diffusers review card overflow regression validation PASS

Developer-reported local macOS Flutter validation after commit `0680b3aa1c879e117914e8338e9394135d2aaa82`:

**Command**
```bash
flutter test \
  test/bundled_inference_engines_section_test.dart \
  test/services/runtime_install_target_policy_test.dart
```

**Result:** **23 tests passed, 0 failed.** The focused suite includes the regression coverage for the Diffusers Direct Upstream PyPI review card layout. Flutter dependency resolution completed successfully; package-update notices were informational.

**Scope and limitations:** This is focused Desktop widget/policy test evidence only. It does not establish full Desktop validation, macOS XPC Worker execution, effective sandbox/network confinement, real Diffusers installation, or Registry activation. The native XPC and Backend execution gates remain closed.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation PASS

Developer-reported local macOS validation for the current CU-I.1 implementation:

**Pytest command**
```bash
python -m pytest \
  tests/test_provider_tool_intent.py \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_contract.py \
  tests/test_provider_tool_admission.py \
  tests/test_provider_tool_request_admission.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_provider_bridge.py \
  tests/test_agent_container_computer_use_composition.py
```
**Result:** 104 passed, 0 failed, 1 non-failing AnyIO `PytestRemovedIn10Warning`; elapsed 0.85s.

**Ruff command**
```bash
ruff check \
  agent/computer_use/provider_tool_intent.py \
  agent/computer_use/provider_tool_response_ingress.py \
  agent/computer_use/provider_tool_turn.py \
  agent/execution/provider_bridge.py \
  core/agent_container.py \
  tests/test_provider_tool_intent.py \
  tests/test_provider_tool_response_ingress_provenance.py
```
**Result:** All checks passed.

**Compile command**
```bash
python -m compileall -q \
  agent/computer_use/provider_tool_intent.py \
  agent/computer_use/provider_tool_response_ingress.py \
  agent/computer_use/provider_tool_turn.py \
  agent/execution/provider_bridge.py \
  core/agent_container.py \
  tests/test_provider_tool_intent.py \
  tests/test_provider_tool_response_ingress_provenance.py
```
**Result:** completed without reported errors.

**Scope and limitations:** This is focused CU-I.1 Backend validation on the developer's local macOS checkout. It is not full Backend validation, live Provider acceptance, Desktop acceptance, or CU-I.2 acceptance. The warning originates in the installed AnyIO pytest plugin and did not fail the run.

**Status:** CU-I.1 focused local validation PASS based on developer-provided terminal evidence; broader ADR-080/CU-I acceptance remains open.

---

## 2026-12-04 — Provider presentation HTML channel (VALIDATION PENDING)

Added a presentation-only channel for ordinary ChatGPT Web Provider answers. The active `ProviderBridge.respond` path remains on its normal execution transport: Desktop recognizes the exact request-bound response marker pair, captures stable assistant HTML only when visible HTTPS images are present, and carries that HTML separately from the response text. Backend validates the original response text and output contract before using the bounded passive HTML as the displayed text-format result. Structured outputs, Action validation/execution, Request identity and Request Lifecycle semantics are unchanged. Desktop source: `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend source: `e28bd0b70f25f7cd963080c498538c402cd073d9`; regression tests committed. Formatter, analyzer, Flutter tests, Backend tests and live Web Provider E2E have not been run here.

Required local validation:
```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/services/webview_bridge_service.dart test/services/webview_bridge_service_test.dart test/widgets/rich_response_renderer_test.dart
flutter test test/services/webview_bridge_service_test.dart test/widgets/rich_response_renderer_test.dart test/widgets/conversation_timeline_test.dart
flutter analyze lib/services/webview_bridge_service.dart lib/widgets/rich_response_renderer.dart
cd ../backend
pytest tests/test_provider_bridge.py
ruff check agent/execution/provider_bridge.py tests/test_provider_bridge.py
```

Result: PENDING — no local validation or live Web Provider acceptance evidence.

---

## 2026-12-04 — Backend Consent and Desktop Install remain fail-closed pending XPC acceptance

The native XPC Service still reports `execution_enabled=false`. Backend now mirrors that state with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`: a Diffusers Direct Upstream PyPI review may be shown, but `approval_ready=false` / `installable=false`, and the approval API rejects approval before consuming the one-time decision. Desktop displays the explicit reason and keeps the Install Diffusers control disabled. This prevents a user-facing Install action from consuming consent and then failing at the native hard gate.

Do not flip the Backend constant or Swift `workerExecutionEnabled` independently. Both may be enabled only after live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS installation/recovery acceptance pass.

Backend gate and regression: `0881530987aaf1020239310291a60b52982b9fdb`. Desktop gate and widget regression: `fa59ed8a4c1ef40d6334c5f5344c35cadd825795`. Local validation pending.

---

## 2026-12-04 — Diffusers Direct PyPI → XPC Worker handoff (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Implemented source and regression coverage for the ordinary in-app Diffusers Install path:
- Direct PyPI approval now downloads the reviewed wheel closure and routes it through `DiffusersOfflineXPCStageClient.execute_install_sequence` rather than the legacy in-process Installer package-execution path.
- XPC transfer compares copied filename/size/SHA-256 inventory against the approved PyPI release set before issuing Create/Install/Validate commands; mismatch triggers stage discard and blocks Worker execution.
- Installer independently revalidates the wheelhouse and returned Runtime-output manifest, copies the venv into owned staging, and publishes an inactive Registry record with direct PyPI provenance.
- CPython target is constrained to 3.14 to match the bundled CPython 3.14.10 Worker.
- Desktop label/copy now accurately describes official PyPI download and no longer implies the user must provide an offline ZIP.

Source commit: `e5a6fdbdffe756d7f3cee66f428980105027481b`.
Regression/UI test commit: `9fdb48c31d0dedba3c5da466ad5f5fd65ba1f294`.

**Validation:** no local pytest, unittest, Ruff, compileall, Flutter test/analyze or diff-check has been run for these new changes in this environment. Status: **SOURCE COMMITTED / VALIDATION PENDING**. Do not treat GitHub commit success as test evidence. The actual macOS signed Helper/Worker sandbox and network-denial gates remain disabled.

---

## 2026-12-04 — ChatGPT image capture follow-up (SOURCE COMMITTED; VALIDATION PENDING)

The first implementation measured getBoundingClientRect() on detached cloned image elements. Detached elements have no layout box, so valid images could be filtered out. Corrected this by measuring each connected original image and applying the result to its corresponding clone; changed the primary ChatGPT selector to the full assistant message so media outside nested markdown nodes is captured; raised the bounded HTML snapshot ceiling to 256 KiB. Added response-source diagnostics to distinguish rendered DOM from network text without logging response content. Commits: source `47d6e1c771b965cf1c020a80c68c6dc9218c8967`; diagnostics `8a4cc2f4f5347aa2c73dc5f9fe6b71256505a9c5`. Local formatter/analyzer/tests and live Provider smoke test have not been run; validation remains PENDING.

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation update (DEVELOPER-REPORTED)

Developer-reported macOS validation from `backend/`:
- Focused CU-I.1 pytest selection: **101 passed, 1 warning** (AnyIO/PytestRemovedIn10Warning concerning the deprecated `CallSpec2` API).
- Targeted `python -m compileall -q` over the five CU-I.1 runtime modules and two focused test modules completed without output/errors.
- Initial targeted Ruff check found one `I001` import-block formatting issue in `provider_tool_intent.py`. Running `ruff check --fix agent/computer_use/provider_tool_intent.py` fixed it; the complete targeted Ruff command then reported **All checks passed!**

The reported diff is limited to removing one excess blank line between the final import and the module constant. That exact whitespace-only correction has now been synchronized to `main`. The 101-test and compileall runs preceded this final whitespace-only correction; pytest/compileall have not been rerun on the corrected commit. Ruff PASS is on the corrected local tree. This is focused CU-I.1 validation only, not full Backend, live Provider, structured-output, mediator or end-to-end acceptance. Structured-output and mediator routes remain unimplemented/disabled.

---

## 2026-12-04 — ChatGPT response DOM image preservation (SOURCE COMMITTED; VALIDATION PENDING)

**Scope:** Desktop WebView bridge and focused response-only bridge regression.

**Implementation:** Stable request-bound ChatGPT DOM completion now returns a bounded sanitized presentation snapshot when it contains loaded HTTPS images. The snapshot keeps inline DOM ordering and surrounding content; invalid, unloaded, hidden, oversized, or non-HTTPS images are removed. Flutter prefers this snapshot only when it contains an image, and otherwise retains the existing network SSE/text path. Request Lifecycle, request identity, execution events, and generated-media asset capture are unchanged.

**Commits:** source `2f34739d2d7148701458c3cc247855a834b113c6`; focused test `fef57ca3e561ab23ba8e3a3c4de3b61bc25d7f71`.

**Command:** Not run in this environment. Required local validation:
```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/services/webview_bridge_service.dart test/services/webview_bridge_service_test.dart
flutter test test/services/webview_bridge_service_test.dart test/widgets/rich_response_renderer_test.dart test/widgets/conversation_timeline_test.dart
flutter analyze lib/services/webview_bridge_service.dart lib/widgets/rich_response_renderer.dart
```

**Result:** PENDING — no local test/analyzer evidence and no live ChatGPT response smoke test yet.

---

**Main-branch synchronization:** the contract and test files were re-added/verified on current `main` after an intervening main update removed the earlier file paths. Current source commit: `a6e31b7deadcce3bb1a613856cf68ccb2eed9177`; current test commit: `3bb0b92366c4dadca892e034754344bd01fadc55`. Both exact paths were fetched successfully from `main`. This synchronization does not change the validation status above.

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

**Source commits:** `25f1d6d77e992e009f7ab0c4ff11bd17a2341d8e` (contract), `7526dc679afa687f932780b2b79181313f5c1093` (tests), `9f7d7978489ab6a322a9c5956526228af64f6481` (origin validation hardening).

**Scope:** additive immutable intent/provenance wrapper and focused unit-test source. Existing ProviderToolCall v1, Session event/replay schema v1 and native ingress are unchanged.

**Validation:** NOT RUN in this environment. The developer must run `cd backend && python -m pytest tests/test_provider_tool_intent.py tests/test_provider_tool_contract.py tests/test_provider_tool_admission.py tests/test_provider_tool_interaction_lifecycle.py` plus targeted Ruff/compile checks. No PASS is claimed. Native ingress integration, structured-output/mediator routes and live acceptance are out of scope for CU-I.1 source primitive.

---

## 2026-12-04 — ADR-080 CU-I.0 contract freeze (DOCUMENTATION ONLY)

**Source commit:** `52cc5ca4e2c04b5d43acd6740d15d8c3d61571c8`  
**Scope:** CU-I.0 role/authority contract, route precedence, both-digest intent binding, mediator data minimization, bounded invocation/input/output/deadline/retry/cancellation policy, threat model, compatibility/migration and CU-A through CU-H preservation.

**Validation:** source documents were updated on `main` and the exact changed sections were reviewed through GitHub file retrieval. No runtime source or executable tests were changed; pytest/Flutter/runtime tests were therefore not run and no runtime PASS is claimed. CU-I.0 design checklist is complete; CU-I.1 implementation remains pending.

---

## 2026-12-04 — Render URL-backed Web Provider response images in Chat (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Desktop presentation only. The existing RichResponseRenderer now converts URL-backed AsyncImage primitives in provider-owned CHAT/QUESTION responses to sanitized HTML image nodes. Existing Markdown image and safe HTML image nodes remain supported. Images are rendered in transcript order without a fixed count cap; safe numeric width/height attributes are preserved and passed to the image widget, with aspect ratio maintained by BoxFit.contain. The existing Flutter network image provider fetches bytes at display time. No WebView extraction, Provider response payload, Backend ingress, Request Lifecycle, Request ID, or Chat persistence contract was changed. No Chat Asset is created for these remote response images.

**Source commits:** c635c94c86ea799fcc051227eec8fd0846f45c01, 84599541114859a26a6dac6c6dab5680a8e7cab1, e39ac242dea006b18d0051171cb6a39ff849af09, 812adeab4695e55f9ed7e9b7e73ecbcf267d0e12, 2387ae04a52d023be7fbb6733c50a24282c61ad5.
**Regression test commits:** 319dae45768ac741f48d13aa9e7e877615cec070, 738c5f2b69764e88049e66710e683d9a1755e37b, 56f2b184e8858d2ad86ee231dd08ee6e98e6d0b1, e311db80dc200d5e88218ff54944e53b7e58cdce.
**Documentation commit:** aae49f2f869f5bbb8e2bb06f7d551aa2e23dc198.

**Validation NOT RUN in this repository-only session.** Required developer-local commands from desktop/:
```bash
dart format --output=none --set-exit-if-changed lib/widgets/rich_response_renderer.dart test/widgets/rich_response_renderer_test.dart
flutter analyze lib/widgets/rich_response_renderer.dart
flutter test test/widgets/rich_response_renderer_test.dart test/widgets/conversation_timeline_test.dart
```
Then perform a live Web Provider CHAT/QUESTION smoke test with multiple Markdown/HTML/AsyncImage URL images, verifying order, position, dimensions/aspect ratio, loading/error fallback, and unchanged Request Lifecycle completion. No PASS is claimed until these commands and live display checks are run locally.

## 2026-12-05 — Answer images missing in chat: direct-download fallback + diagnostics (SOURCE COMMITTED; DESKTOP NOT RUN)

**Trigger:** Live ChatGPT test: the Provider page showed images (8 `images.openai.com/static-rsc-4/...?purpose=inline` entities; SSE text carried `<AsyncImage .../>` placeholders) but the chat answer showed none.

**Source finding (hypothesis, not confirmed):** the in-page `fetch` of a cross-origin CDN image is blocked by CORS, so every WebView download failed and all images were dropped (by design, Provider URLs are no longer embedded). No runtime log was available.

**Change:** per-image failure reason codes from the page (`fetch_failed`, `http_<n>`, `size`, `type`, …); direct HTTPS download from the app as fallback for images the WebView could not fetch (no cookies, manual redirects re-validated, https only, private/loopback/link-local/local-name hosts refused, 4 MiB cap, JPEG/PNG/WebP only); stage logs `PROVIDER RESPONSE IMAGES SCAN / FOUND / WEBVIEW_DOWNLOAD / DOWNLOAD_COMPLETE / STORED / FAILED`. Login-protected images that are also CORS-blocked still cannot be fetched.

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: format + `flutter test test/services/provider_response_images_test.dart`, then one live recipe-with-images request. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-05 — Provider answer images: WebView download + durable local store (STAGE 2; BACKEND PASS, DESKTOP PENDING)

See ADR-134. Backend: new `agent/inference/answer_image_store.py`, `api/answer_images.py` (wired in `main.py`), conversation delete cleanup in `api/conversations.py`. Desktop: `answer_image_service.dart`, WebView download in `provider_response_images.dart` (provider URLs no longer embedded), bridge `_storeAnswerImages`, `AnswerImageView` + marker rendering in `conversation_timeline.dart`, marker stripping for copy and next-turn context in `main.dart`.

**Backend validation (executed in the repository environment, Python 3.13 venv):**
```bash
cd backend
python -m pytest tests/test_answer_image_store.py tests/test_chat_asset_api.py tests/test_chat_asset_manager.py -q
ruff check agent/inference/answer_image_store.py api/answer_images.py tests/test_answer_image_store.py api/conversations.py
python -m pytest tests -q -x -k conversation
```
**Result:** 39 passed (store, API and existing asset tests); Ruff "All checks passed" for the new/changed files; 52 passed for conversation-related tests. `main.py` has one pre-existing Ruff import-order finding not introduced by this change. Test-generated files under `backend/data/` were reverted and are not part of the commit.

**Desktop validation: NOT RUN** (no Flutter toolchain here). Developer-local: `cd desktop && dart format --output=none --set-exit-if-changed lib/services/answer_image_service.dart lib/services/provider_response_images.dart lib/services/webview_bridge_service.dart lib/widgets/conversation_timeline.dart lib/main.dart test/services/provider_response_images_test.dart test/widgets/conversation_timeline_test.dart && flutter test test/services/provider_response_images_test.dart test/widgets/conversation_timeline_test.dart test/services/webview_bridge_service_test.dart`, then a live chat request whose answer contains images (including login-protected ones). **Status:** BACKEND PASS / DESKTOP NOT RUN; no live Provider acceptance claimed.

---

## 2026-12-05 — Provider answer images re-inserted into chat (STAGE 1; SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Request:** Show images from a web Provider's answer in chat at the same place and size, from the same addresses, for all five Providers; authenticated images to be downloaded inside the WebView and stored locally.

**Implemented (Stage 1):** `desktop/lib/services/provider_response_images.dart` reads `<img>` elements (HTTPS only, at least 48px rendered, max 12) from the completed assistant node bound to the Request/generation, with rendered width/height and the preceding visible text. For chat/question responses the bridge embeds `<img src width height>` into the response: ChatGPT `<AsyncImage .../>` placeholders are replaced one-to-one in order; otherwise images follow the located preceding text, else are appended. The chat renderer (sanitizer allows HTTPS `img` with width/height) loads the original URLs. Tests: `desktop/test/services/provider_response_images_test.dart`.

**NOT implemented (Stage 2):** WebView-side download and local storage of login-protected images. The existing Backend `/chat-assets/provider-output` ingest is limited to explicit image-generation requests, 4 images, no size/position metadata; extending it is a Backend contract/security change that could not be validated here (no Backend dependencies installed). Images that need the Provider login will not render in chat until Stage 2.

**Known limits:** Position is heuristic outside ChatGPT placeholders; side-by-side layouts (`<row>`) are stacked; images depend on the remote URL staying valid.

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: `cd desktop && dart format --output=none --set-exit-if-changed lib/services/provider_response_images.dart lib/services/webview_bridge_service.dart test/services/provider_response_images_test.dart && flutter test test/services/provider_response_images_test.dart test/services/webview_bridge_service_test.dart`, then a live chat request whose answer contains images. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — ChatGPT conversation deletion hardened for chat path (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** Deletion worked from Provider Request lifecycle but the thread remained after a request sent from main chat.

**Source finding:** No code difference exists between the two paths in the deletion call itself. Chat-kind requests complete as soon as the SSE stream reports terminal, so the hide request can run while ChatGPT is still finishing the turn. This is an inference; no runtime log was available.

**Change:** The in-page deletion now waits (bounded) for the Stop control to disappear, retries `PATCH` up to three times, and verifies via `GET` that the thread is hidden/absent (404 or `is_visible:false`) before reporting `deleted`. Failure logs include status, attempts and HTTP status (no prompt/response text).

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: format + `flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart`, then one live request from chat; send the `PROVIDER CONVERSATION DELETE` log line if the thread remains. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — ChatGPT conversation deleted after captured response (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

See ADR-133. `ProviderFreshThreadAdapter.deleteProviderConversation` runs from the bridge `finally` block only when the response was delivered; it targets the request-bound `/c/{id}` only. **Commands:** NOT RUN (no Flutter toolchain here). Developer-local: `cd desktop && dart format --output=none --set-exit-if-changed lib/services/provider_fresh_thread_adapter.dart lib/services/webview_bridge_service.dart && flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart`, then one live ChatGPT request and confirm the chat disappears from the ChatGPT sidebar and the log shows `PROVIDER CONVERSATION DELETE ... deleted=true`. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — Chat assistant messages render Markdown/sanitized HTML (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** Chat answers containing HTML/Markdown (headings, lists, tables, inline HTML, ChatGPT layout tags) were shown as raw source.

**Source finding:** `ConversationTimeline` displayed every message with `SelectableText`; the sanitizing `RichResponseRenderer` (ADR of 2026-10-19) was used only on the task-result viewer.

**Change:** Assistant messages that contain rich markup now use `RichResponseRenderer(preserveProviderContent: true)` inside a `SelectionArea`; user messages and plain-text answers keep `SelectableText` (existing keys unchanged). Scripts, styles, iframes, event handlers and unsafe CSS remain dropped by the renderer; no live execution/preview of HTML/CSS/Bootstrap is added. Fenced code blocks render as formatted code, not as a live page. Added widget regression test in `desktop/test/widgets/conversation_timeline_test.dart`.

**Developer-reported FAIL (commit df49221):** compile error `Member not found: 'RichResponseRenderer.containsRichMarkup'` (the helper lived only on the private State class); 13 other tests passed, 2 suites failed to load. **Correction:** added a public static `RichResponseRenderer.containsRichMarkup` delegating to the State helper. Re-run required.

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: `cd desktop && dart format --output=none --set-exit-if-changed lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart && flutter test test/widgets/conversation_timeline_test.dart test/widgets/rich_response_renderer_test.dart test/screens/agent_home_provider_selector_test.dart`. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — Chat model selection preserved after a Request completes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** After a web Provider (e.g. ChatGPT) answered in chat, it disappeared from the selected models and had to be re-added.

**Source finding:** After completion, `openConversation(activeConversationId)` reloads the transcript and unconditionally cleared `selectedChatProviderByTask` and the image-model selection (intended only when switching conversations).

**Change:** `openConversation` gains `preserveModelSelection`; the two post-completion refresh calls in `desktop/lib/main.dart` use it, and it applies only when the conversation id is unchanged. Opening another conversation or starting a new chat still resets the selection.

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: `cd desktop && flutter analyze lib/main.dart`, then send two chat messages with ChatGPT selected. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — Second request on the same ChatGPT WebView: network probe re-install after fresh-thread navigation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** Developer found that a request succeeds only once, both in Provider Request lifecycle and in chat.

**Source finding:** `_installChatGPTNetworkRequestProbes` is guarded by a per-controller "attempted" set. Each request starts with a full-document navigation to the canonical new-thread route, which discards the page-side `__myagentNetworkRequestProbe`; the guard prevented reinstalling it, so request 2+ had no outbound/SSE capture and failed or timed out.

**Change:** After a successful fresh-thread establishment the controller is removed from the installed/attempted sets so the probe is installed once per new document. Failed installs remain bounded to one attempt per request.

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: `cd desktop && flutter test test/services/webview_bridge_service_test.dart`, then two consecutive live ChatGPT requests (Request lifecycle, then chat). **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — ChatGPT chat/question `response_timeout`: DOM completion proof accepted as terminal (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** Selecting ChatGPT from main-chat "add model" returned `response_timeout`, while the Provider-page Request lifecycle worked.

**Source finding:** For ChatGPT `chat`/`question` interactions the observer `continue`d until the correlated SSE capture reported terminal completion; the request/generation-bound DOM completion probe (stable text, Stop hidden, Send enabled) was computed only after that gate and could never be used. If SSE completion is not detected, the request waits until the 60s deadline. This is an inference from source; no runtime log was available.

**Change:** The gate now runs after the DOM completion probe and is skipped when that proof is present. Raw DOM text without the proof is still not accepted. Existing response-only validation still applies.

**Commands:** NOT RUN (no Flutter toolchain here). Developer-local: `cd desktop && flutter test test/services/webview_bridge_service_test.dart`, then one live chat request. If it still times out, send the `E2E RESPONSE_WAIT` and `CHATGPT RESPONSE TIMEOUT DIAGNOSTICS` log lines. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — T4 outbound verification: network-probe proof + transient-null tolerance (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** Developer ChatGPT request failed with `provider_outbound_prompt_unverified` (`result` empty) before ChatGPT answered.

**Source finding:** (1) `waitForOutboundPromptVerification` returned failure on the first `null` poll result (transient route/probe state, e.g. SPA moving `/` → `/c/{id}`), instead of polling to its bounded deadline. (2) The late-installed request-scoped Fetch/XHR hook can miss ChatGPT's transport, while the document-start ChatGPT network probe already performs exact outbound body verification (`outbound_prompt_status`) but was not consulted.

**Change:** the poll script now also accepts `window.__myagentNetworkRequestProbe` exact body verification only when `capture_request_id`, `fresh_thread_generation` and `expected_prompt` all equal the active Request/generation/prompt (source `network_body_exact`). Null poll results no longer abort early; the bounded 48-poll deadline still fails closed. A metadata-only diagnostic (status/source/POST count, never prompt text) is logged on timeout.

**Commands:** NOT RUN (no Flutter toolchain in this repository-only environment). Required developer-local:
```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/services/provider_fresh_thread_adapter.dart
flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart test/webviews/ai_webview_manager_test.dart
```
Then one authenticated live ChatGPT request. If it still fails, send the `PROVIDER OUTBOUND PROMPT UNVERIFIED` / `CHATGPT OUTBOUND PROMPT REJECTED` log lines. **Result:** NOT RUN; no PASS claimed.

---

## 2026-12-04 — Batch 3 Runtime output receiver validation PASS (DEVELOPER-REPORTED)

**Validated revision:** includes the manifest-v2 producer correction in commit `0b7c39883e7910c0478ef9d046e3e674ad47acfe` (file: `desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift`). The earlier focused XCTest failure was caused by the producer omitting the mandatory `mode` field; after the correction, the focused test passed.

**Python validation (run from `backend/` in the project virtual environment):**

```bash
python -m compileall -q \
  agent/inference/diffusers_offline_xpc_stage.py \
  agent/inference/diffusers_offline_xpc_stage_tests.py

ruff check \
  agent/inference/diffusers_offline_xpc_stage.py \
  agent/inference/diffusers_offline_xpc_stage_tests.py

python -m pytest \
  tests/test_diffusers_offline_runtime_installer.py \
  tests/test_diffusers_offline_bundle_verifier.py \
  tests/test_diffusers_offline_sandbox.py \
  -q

python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
```

**Developer-reported results:** compileall completed without errors; Ruff reported `All checks passed!`; pytest reported **33 passed, 2 warnings** (AnyIO `CallSpec2` deprecation and the intentional duplicate-ZIP-member fixture warning); unittest reported **13 tests, OK**. The unittest cases include successful executable-mode transfer validation, traversal and symlink rejection, and cleanup of a partial helper failure.

**Focused macOS regression:**

```bash
xcodebuild test \
  -workspace desktop/macos/Runner.xcworkspace \
  -scheme Runner \
  -destination 'platform=macOS' \
  -only-testing:RunnerTests/RunnerTests/testOfflineRuntimeWorkerOutputManifestAndBoundedChunkRead \
  -resultBundlePath /tmp/MyAgent-Batch3-ManifestFix-20261204-015855.xcresult
```

**Observed result:** `TEST SUCCEEDED`; `testOfflineRuntimeWorkerOutputManifestAndBoundedChunkRead()` passed.

**Full macOS Runner suite:**

```bash
xcodebuild test \
  -workspace desktop/macos/Runner.xcworkspace \
  -scheme Runner \
  -destination 'platform=macOS' \
  -resultBundlePath /tmp/MyAgent-Batch3-FullRunner-20261204-020123.xcresult
```

**Observed result:** Xcode reported **`TEST SUCCEEDED`**. Every `RunnerTests` case in the supplied test-session output passed, including output manifest/chunk reads, mode validation, manifest traversal/unexpected-field rejection, symlink/hardlink inventory rejection, StageStore ownership/cleanup, Worker request/command-plan/signing checks and XPC capability checks. Result bundle: `/tmp/MyAgent-Batch3-FullRunner-20261204-020123.xcresult`.

**Validation boundary:** this is developer-reported local evidence for the Python receiver tests and macOS Runner build/XCTest scope only. It does not establish live signed-XPC Worker package execution, effective App Sandbox/Seatbelt filesystem or network denial, a full Helper-to-Backend-to-Installer-owned staging handoff, integration with `RuntimeManifestV2Installer.install_diffusers_offline_bundle()`, a real offline Diffusers installation, atomic Registry publication, activation, crash recovery or MPS inference. Keep `workerExecutionEnabled=false` and `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED. No `backend/data/` files are part of this change.

---

## 2026-12-04 — Batch 3 Python and macOS Runner validation PASS (DEVELOPER-REPORTED)

**Python validation (run from `backend/` with the project virtual environment):**

```bash
python -m pytest \
  tests/test_diffusers_offline_runtime_installer.py \
  tests/test_diffusers_offline_bundle_verifier.py \
  tests/test_diffusers_offline_sandbox.py \
  -q

python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
```

**Observed result:** pytest **33 passed**; unittest **9 passed**. Pytest emitted two warnings: the installed AnyIO plugin imports the deprecated `CallSpec2` alias, and the duplicate-ZIP-member regression fixture intentionally creates a duplicate `requirements.lock.txt` entry. Neither warning caused a test failure.

**macOS validation (run from repository root):**

```bash
xcodebuild test \
  -workspace desktop/macos/Runner.xcworkspace \
  -scheme Runner \
  -destination 'platform=macOS' \
  -resultBundlePath /tmp/MyAgent-Batch3-RunnerTests-20261204-011437.xcresult
```

**Observed result:** Xcode reported **`TEST SUCCEEDED`** for `RunnerTests`. The output explicitly includes PASS for Runtime output manifest/bounded chunk reads, manifest traversal/unexpected-field rejection, and symlink/hardlink inventory rejection. Result bundle: `/tmp/MyAgent-Batch3-RunnerTests-20261204-011437.xcresult`. The three Run Script dependency-analysis notes are informational.

**Additional repository check:** `git diff --check` completed without output/errors. The displayed working-tree changes were confined to `backend/data/`; they are developer data and must remain untouched and uncommitted.

**Validation boundary:** these developer-reported tests validate the focused Python Installer/verifier/sandbox/XPC adapter tests and the local macOS Runner build/XCTest scope represented by the run. They do not prove live signed-XPC Worker command execution, effective App Sandbox/Seatbelt network denial, Helper-to-Backend Runtime-output streaming, Installer integration of Worker-produced output, real offline Diffusers installation, atomic Registry publication, activation, or MPS inference. Keep `workerExecutionEnabled=false` and `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED.

---

**CI observation:** GitHub Actions for the latest focused Backend test commit (64f0cf1d3292ff077937f6dc32a8d31c78f1f689) reported Backend CI = failure and Desktop CI = cancelled. Earlier touched-code commits showed the same result. The GitHub job payload exposed no steps/log URL, and the log download endpoint returned not found; the failure cause is therefore undiagnosed. This is not a PASS and requires focused local test execution after pulling main.

## 2026-12-04 — Protocol-scoped Computer Use model eligibility (SOURCE/TESTS COMMITTED; VALIDATION PENDING)

Source changes remove model-name allowlists and make Computer Use adapter resolution protocol-scoped. Reviewed Tool transports now include API OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent, and Local Ollama Chat. API Vision now checks the exact Provider's vision/image-input capability and a supported protocol; Local Ollama retains its live Vision probe. Model-specific Tool capability declarations are optional and can only narrow the Backend-owned Task Tool Registry ceiling.

Focused regression source was added/updated for:
- Provider capability matrix and protocol-to-adapter resolution
- OpenAI, Anthropic, Gemini and Ollama request/response Tool codecs and adapter bindings
- Backend discovery default ceiling and exact-model declaration narrowing
- Provider profile resolution and DynamicHTTPProvider request envelopes
- API Vision with a non-allowlisted model identifier
- Desktop Computer Use model selection for text-only and Vision-capable API/Ollama Providers

**Validation NOT RUN on this revision.** The developer's earlier 31 passing Flutter tests were run before these changes and do not validate this revision. No current Backend pytest, Flutter test/analyzer, live API/Ollama request, live image inference, or macOS acceptance is claimed.

Recommended focused commands after pulling main:
- Backend: python -m pytest backend/tests/test_provider_capability_matrix.py backend/tests/test_provider_tool_request_adapter.py backend/tests/test_provider_tool_response_adapter.py backend/tests/test_provider_tool_adapter_bindings.py backend/tests/test_provider_tool_capability_negotiation.py backend/tests/test_provider_tool_capability_profile_resolver.py backend/tests/test_provider_runtime_factory.py backend/tests/test_api_vision_inference.py backend/tests/test_computer_use_operation_api.py
- Desktop: cd desktop && flutter test test/computer_use_model_selection_policy_test.dart

After focused tests pass, validate one model on each supported API protocol, one Local Ollama text model, and one Local Ollama Vision model. Local GGUF remains outside this adapter batch and needs a separate Backend transport design. ADR-080/CU-H remain validation pending.

## 2026-12-04 — Gemma GGUF projector pairing correction (DEVELOPER VALIDATION PENDING)

Current source/test correction commits: `907b9bad7b4e7afb8782a28d55d39cbe4daf9b21`, `8d0200402036ba9e339c8b0e5fb3f3832e8da84c`, `e9b398c507a79d6f839fc99eb0b63c29e5a96b0a`, and `542f6cc182df9b21a22bc9326194f7a9a2a566bb`.

Fixed Local Provider discovery so package membership remains a required constraint and generic projector filenames can be matched safely by an exact parameter-size marker. For `mmproj-model-f16-4B.gguf`, only a 4B main model is compatible through this fallback; a different size or unknown size fails closed. Existing model-family matching remains preferred for named projectors. The sidecar remains non-runnable and is not exposed as a standalone chat Provider. Added focused regressions using `gemma-3-4b-it-q4_0.gguf` and `mmproj-model-f16-4B.gguf`, including a mismatched-size rejection.

**Validation:** source/test changes committed; no Flutter test, Dart formatter/analyzer or live Gemma Vision inference has been run for this revision. Developer-local focused validation is required. No runtime capability or Computer Use permission was widened.

---

---

## 2026-12-04 — Offline Runtime output inventory/transfer source slice — Runner XCTest PASS (target-host report)

Developer supplied the macOS Xcode test output for `RunnerTests`; the run ended with **`TEST SUCCEEDED`**. The output explicitly reports PASS for the Runtime output manifest and bounded chunk-read test, manifest decoder traversal/unexpected-field rejection, and symlink/hardlink inventory rejection, alongside the existing RunnerTests cases. The three Xcode script-phase dependency-analysis notes are informational and say those scripts run on every build; they are not test failures.

This is developer-reported local macOS XCTest evidence, not an independently executed run in this repository-only environment. It validates the native source/tests represented by that run. It does **not** prove Worker command dispatch, effective sandbox/network denial, full helper/Backend output streaming, real Diffusers installation, Installer/Registry publication, activation, or MPS inference. Keep Worker execution and Registry publication fail-closed; Batch 3 remains PARTIAL/BLOCKED until remaining implementation and target-Mac acceptance gates pass.

---

## 2026-12-04 — Desktop local Ollama provider-ID compile correction (LOCAL VALIDATION PENDING)

Current `main` source commit: `5344022c798bd1c3723ff6de6e265e0a2a4d7ac2`.

Fixed the macOS Flutter compile blocker reported by the developer: `AgentShell` passed `_localOllamaProviderIds` to `AgentHome` without defining that getter. The getter is now derived from the already-loaded enabled provider definitions and includes only providers whose type is `local`, configuration `model_kind` is exactly `ollama`, and ID is a non-empty string. GGUF and API providers are excluded. This is a presentation/capability-classification fix only; no Provider authorization, Tool catalogue, Action catalogue, or Computer Use execution boundary was widened.

**Validation:** no local Flutter command has been run against this commit in the repository environment. The developer must rerun `cd desktop && flutter run -d macos` locally. Treat the compile fix as source-committed / validation pending; do not infer a successful build or app launch. ADR-080/CU-H and macOS runtime acceptance remain open.

---

## 2026-12-03 — T4 active-request outbound probe correlation correction (NOT YET VALIDATED)

**Trigger:** Developer reported that a ChatGPT request returned provider_outbound_prompt_unverified before the answer appeared.

**Source finding:** The long-lived Fetch/XHR wrapper's inspection closure captured the first request's prompt, Request ID and fresh-thread generation. If the WebView document is reused across turns, subsequent requests can be inspected using stale values.

**Correction:** The observer now reads prompt and correlation identity from the active request probe state and rechecks that state after asynchronous body inspection. Fetch requests with an explicitly null/undefined init body fall back to a cloned Request input. Exact prompt equality, same-origin POST evidence, Request/generation correlation and fail-closed behavior remain required.

**Regression source:** Added a multi-turn proof-correlation test covering both directions of stale proof rejection.

**Commands:** NOT RUN in this repository-only environment. Required developer-local commands:
```bash
cd desktop
dart format --output=none --set-exit-if-changed lib/services/provider_fresh_thread_adapter.dart test/services/provider_fresh_thread_adapter_test.dart
flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart test/webviews/ai_webview_manager_test.dart
```

**Result:** NOT RUN. No formatting, Flutter test, analyzer or authenticated live ChatGPT acceptance PASS is claimed. T4 remains OPEN pending developer-local validation and a controlled live retest.

---
## 2026-12-03 — T4 malformed adapter source restored; focused local validation pending

**Trigger:** Developer-reported focused Flutter run failed during Dart compilation at the truncated ChatGPT route regex. No test body ran.

**Finding:** The current adapter contained a truncated method body plus duplicate adapter/profile implementations. The previously recorded 63-test PASS predates this malformed revision and is not evidence for the current source.

**Correction:** Rebuilt the adapter from the last known compiling source revision, preserving exact network-body and exact visible Provider user-turn outbound proof. Reapplied the ChatGPT-only bounded /c/{id} path rule (1–128 safe ID characters), binding the route only after exact prompt verification and a same-origin POST. Only one root-to-conversation transition is allowed for the same Request ID/generation; other Providers remain canonical-route-only. Added boundary regression coverage.

**Static source inspection:** one adapter class, one profile class, and one definition each of the route helper, fresh-thread establishment, outbound verification and current-proof methods. This is not a Dart compile/test result.

**Developer-local validation:** PENDING. Run the focused Flutter command below from desktop; do not perform live Provider acceptance before it passes.

\`\`\`bash
flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart test/webviews/ai_webview_manager_test.dart
\`\`\`

No Flutter test, formatter, analyzer or live macOS WebView acceptance PASS is claimed.

---

## 2026-12-03 — COC-001 T4 ChatGPT post-send route binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Trigger:** Developer live run returned `provider_fresh_thread_generation_mismatch` after the outbound verification path.

**Source finding:** ChatGPT fresh-thread establishment is on `/`, but the Provider can create the new conversation route `/c/{conversation-id}` after the first message. The terminal proof previously required the URL to remain exactly `/`, causing a false generation mismatch after a legitimate route transition.

**Change:** Allow only the bounded ChatGPT `/c/{id}` path after exact outbound prompt verification, bind the one-way root-to-conversation route transition to the current Request ID/generation, and reject any subsequent route/ID change. Other Providers retain exact canonical-path enforcement. Added route allowlist regression tests.

**Validation command (developer-local, pending):**
```bash
flutter test test/services/provider_fresh_thread_adapter_test.dart test/services/webview_bridge_service_test.dart test/webviews/ai_webview_manager_test.dart
```

**Result:** NOT RUN in this environment. No Flutter PASS or live acceptance PASS is claimed. Re-run the focused local suite, then one authenticated ChatGPT request; keep the second-request isolation test blocked until the first request succeeds.

---

## 2026-12-03 — T4 outbound verification fallback source update (LOCAL VALIDATION PENDING)

**Baseline:** `main` HEAD `85b28b1de939ff51f583d89e7e0f0cfdefec98cc`.

**Change:** Preserved exact request-body matching as the primary outbound proof and added an exact visible Provider user-turn fallback that additionally requires an observed same-origin POST, current canonical fresh-thread route, and the same Request ID/generation. The DOM fallback compares prompt text only inside the WebView and emits only a verification-source enum; no prompt, composer text, response body or credentials are logged or returned. Added regression coverage for both allowed proof sources and rejection of missing/unknown sources.

**Validation:** Repository source and test changes were inspected statically. Developer-local Flutter tests, Dart formatting/analyzer and authenticated ChatGPT retest have not been run on this revision. No validation PASS is claimed; T4 live acceptance remains OPEN.

---

## 2026-12-03 — ADR-080 CU-H H0 refresh against current main (BLOCKED; SOURCE REVIEW ONLY)

**Current baseline:** `main` at `4a479a78084a41afc5f033199bc19f58a70842d3`. This supersedes the earlier H0 baseline SHA; all local/runtime gates remain unproven.

**Current source findings:** CU-C's `ObservationToolResultAssembler` exists, but `observe_application` remains intentionally unregistered until trusted Backend application-target authorization is composed. CU-D proposal scope remains bounded to application launch/focus. CU-E feedback/recovery source is present, but latest-main local validation is not established. CU-F production Workspace mutation remains disabled and must stay closed. CU-G focused 31-test/static evidence does not close live API Vision, Ollama or authenticated WebView runtime acceptance.

**T4 source-integrity follow-up:** the malformed diagnostic insertion in `provider_fresh_thread_adapter.dart` has been repaired on main by `96e914cc98921c8812ca126633d26b7262770ff3`. Current source inspection confirms one adapter class, one profile class, one diagnostic helper and one `establishFreshThread` implementation. The diagnostic tests and Flutter analyzer/tests have not been rerun after this correction; the earlier 63-test PASS predates the diagnostic change and cannot be reused.

**Intervening current-main scope:** the latest range also contains Offline Runtime/XPC Worker service/client changes and shared RunnerTests changes. Current-revision Runner XCTest remains mandatory; no source-only or prior test result substitutes for it.

**Execution evidence:** no local shell command, Backend test, Ruff, compileall, Flutter analyze/test, Xcode build/XCTest, Provider request, TCC/AX/ScreenCaptureKit probe or Computer Use Task was run in this repository-only environment. Local working-tree cleanliness, developer toolchain, configured Provider and responsible-process permission state remain unknown.

**Gate disposition:** H0 **IN PROGRESS / BLOCKED**; H1/H2 **NOT STARTED**; H3/H4 **LOCKED**; ADR-080/CU-H **NOT ACCEPTED**. This refresh is a source/readiness review only, not a PASS.

---

## 2026-12-03 — T4 sanitized fresh-thread rejection diagnostics (LOCAL RETEST PENDING)

**Trigger:** The first authenticated ChatGPT live acceptance attempt failed closed at the fresh-thread proof gate with `provider_fresh_thread_contaminated`. The available failure result did not identify which proof condition caused rejection.

**Change:** Added a bounded `FRESH_THREAD_REJECT` diagnostic containing only sanitized Provider/request identifiers, allow-listed host/path, assistant/user visible-element counts and composer availability/emptiness. The proof script now emits composer metadata on both populated-turn and non-empty-composer contamination paths. Missing values are represented as `unknown`; unsafe path values (including query/fragment material) are omitted. No prompt, composer text, response content, cookie, token or credential is logged. The caller-visible failure reason and fail-closed behavior are preserved.

**Tests added:** Diagnostic redaction, missing-field handling and fixed failure-reason regression coverage.

**Validation:** Source and test changes were reviewed statically through the repository API. Flutter tests, formatter and analyzer were not run in this environment; developer-local retest is pending.

**Final source integrity correction:** `96e914cc98921c8812ca126633d26b7262770ff3` restores the adapter file to one canonical class definition and completes the diagnostic helper insertion. This is a source correction only; no local validation is implied. The previous 63-test T4 PASS predates this diagnostic change and is not evidence for this revision. First live ChatGPT retest is pending; no live acceptance PASS is claimed.


## 2026-12-03 — ADR-080 CU-H H0 repository/source inspection (BLOCKED; NOT A VALIDATION PASS)

**Scope:** Read-only H0 review for the CU-H acceptance batch on `main`.

**Baseline:** `88f2eb775fbb7de4e90a53a92845469615e00ae9`. The CU-H contract was added in scope commit `b388b6741b3eb7d4666b8ccd9e017e8c32aa0ec4`.

**Inspected sources:** `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-080), `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`, `docs/computer-use/COMPUTER_USE_ARCHITECTURE.md`, `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md`, `docs/desktop/COMPUTER_USE_MACOS_TCC_ACCEPTANCE.md`, current Backend/Flutter/Runner test inventories, and the relevant Session, Provider Tool, Operation, Workspace handler, ProcessManager, filesystem and Provider capability source files.

**Findings:** CU-C's `observe_application` Tool is not registered in the current immutable Tool schema definitions; CU-E fixed-scope source is present but its latest local validation is not established; CU-F Workspace execution handler remains disabled (`workspace_action_execution_enabled=False` by default and not overridden by the current AgentContainer composition); CU-G focused 31-test/static evidence is distinct from the still-open live API Vision/Ollama/WebView runtime gate. See the CU-H runbook for the complete H0 readiness matrix and exact source/test inventory.

**Commands:** No local shell command was executed. No `pytest`/`unittest`, Ruff, compileall, Flutter analyze/test, Xcode build/XCTest, Provider request, TCC probe, capture or Computer Use Task was run in this environment.

**Result:** Repository baseline and source/test inventory reviewed. Developer-local clean working tree, Python/Flutter/Xcode/macOS versions, Provider configuration, responsible-process TCC attribution and live runtime evidence remain unavailable.

**Tests:** NOT RUN.

**Status:** **BLOCKED / IN PROGRESS**. This entry records source inspection only; it is not a test PASS, H0 PASS, or ADR-080/CU-H acceptance. H1/H2 are not started; H3/H4 remain locked.

---

## 2026-12-03 — Batch 3 verified Worker workspace staging (SOURCE + REGRESSION COMMITTED; LOCAL MACOS VALIDATION PENDING)

**Scope:** XPC StageStore handoff from the verified App Group wheel stage into a fresh private XPC Service TMPDIR workspace. No package command is dispatched.

**Changed source:**
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeStageStore.swift`: creates the stage-ID-bound private workspace; copies the exact declared wheel inventory through descriptor-relative `openat`/no-follow descriptors; checks source/destination file type, owner, link count, mode and size; verifies SHA-256 for both source and copied destination; uses 64 KiB bounded I/O and fsync; stores the exact install request in a 0600 workspace owner marker; and performs bounded request-owned cleanup.
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift`: `verifyStage` now prepares the private workspace after stage verification/readiness checks; `discardStage` removes the matching Worker workspace before discarding the App Group stage.
- `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`: caps aggregate wheelhouse size at 2 GiB.
- `desktop/macos/RunnerTests/RunnerTests.swift`: adds regressions for exact copied bytes/modes/owner marker/cleanup, symlinked workspace-root rejection, owner-marker mismatch retention and aggregate-size overflow.

**Commits:** workspace implementation `13b8b505`; Service lifecycle integration `9ba62083`; aggregate request bound `2e4240a5`; tests `4a924455`; subsequent root identity, marker-retention, destination-digest and workspace-capacity/source-metadata corrections `6667f635`, `b772f372`, `e681e0c8`, `e7ac7bba`; owner-marker mismatch regression `30430df4`.

**Validation command required on the developer's macOS host after pulling main:**
```bash
cd desktop
xcodebuild \
  -workspace macos/Runner.xcworkspace \
  -scheme Runner \
  -configuration Debug \
  -destination 'platform=macOS' \
  -derivedDataPath build/macos \
  test
```

**Result:** NOT RUN after this source change. The previously supplied 63/63 Runner XCTest PASS predates these new workspace methods/tests and is not evidence for this revision. No PASS is claimed for this slice. Review-only isolated Swift syntax checking of the aggregate-size reduction is not a substitute for Xcode build/XCTest.

**Security/status boundary:** Worker command dispatch, create → install → validate sequence enforcement, Runtime output transfer, effective sandbox/network-confinement validation, and managed Installer/Registry integration remain incomplete. `execution_enabled=false`; package execution and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — T4 first developer-local compile attempt FAILED; source correction committed

The developer ran the focused Flutter test command on macOS. Test loading failed before any test body ran because two Dart compile errors were found: (1) `waitForOutboundPromptVerification` interpolated a Provider profile without receiving/defining it; (2) a JavaScript end-of-string `$` inside the Dart interpolated triple-quoted bridge script was parsed as Dart interpolation. Corrected the method to accept the Provider and resolve its explicit profile, passed the Provider at the bridge call site, and escaped the JavaScript regex anchor for Dart. No Flutter test PASS is claimed; rerun the focused test command and `flutter analyze` after pulling the fix.

---
## 2026-12-03 — COC-001 T4 WebView Provider isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Source:** `desktop/lib/services/provider_fresh_thread_adapter.dart`, `desktop/lib/services/webview_bridge_service.dart`, `desktop/lib/webviews/ai_webview.dart`.

**Regression:** `desktop/test/services/provider_fresh_thread_adapter_test.dart` and the fresh-thread-bound generated-media metadata cases in `desktop/test/services/webview_bridge_service_test.dart`.

T4 navigates each supported cloud Provider to its canonical new-thread route for every Backend Request, requires a request/generation-bound proof of an empty conversation and composer, verifies the exact projected prompt in a same-origin Fetch/XHR POST body, and fences response/SSE/DOM/media capture to the same fresh-thread generation. Unsupported or unprovable states fail closed. WebKit login persistence is retained. The WebView controller-ready callback is not repeated on subsequent route navigations.

**Validation:** NOT RUN in this environment. Developer-local Flutter tests, `flutter analyze`, and authenticated macOS live WebView acceptance are pending. No T4 PASS or overall COC-001 acceptance is claimed.

---

## 2026-12-03 — COC-001 T3 focused local validation PASS (DEVELOPER-RUN)

After pulling the T3 regression corrections on macOS, the developer ran the exact 12-module Backend unittest selection: **150 tests, OK**. Targeted Ruff reported **All checks passed!**; `python -m compileall -q agent api tests` and `git diff --check` completed without errors. This closes T3's scoped local-validation gate only; full Backend, Flutter/Desktop, live WebView and overall COC-001 acceptance remain separate.

---

## 2026-12-03 — Batch 3 Worker command execution core (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Worker-side fixed command planner and bounded subprocess lifecycle only.

**Source behavior:**
- Exact command allowlist: `create_environment`, `install_wheels`, `validate_environment`; no arbitrary executable, shell, caller path or caller environment.
- Pinned app-bundled CPython 3.14.10 creates the venv; the venv interpreter installs only the declared wheel paths with pip index and dependency resolution disabled.
- Validation runs `pip check` and fixed runtime imports.
- Worker verifies App Sandbox/inheritance/no-network state and exact Team-bound XPC Service parent; wheel files are reopened without following symlinks and checked for type, owner, link count, mode, size and SHA-256.
- Subprocesses use `posix_spawn`, no shell, a dedicated process group, request-wide deadline, cancellation handling and independent 256 KiB stdout/stderr caps. Responses remain bounded and path-free.

**Regression source:** RunnerTests now covers fixed venv command construction, declared-wheel-only offline pip arguments, symlink rejection, fixed validation commands, stage mismatch and writable workspace rejection.

**Commits:** Worker `33c6e9a8`, `451f2597`, `6f3eac4d`, `56a63f91`, `92763f48`, `8566310e`, `f6ad8293`, `93b49a03`; protocol/planner `42e496e1`, `893f1bc0`, `acbd2f91`, `5061c967`; tests `6b0ff2c5`, `0412a80e`, `6e7c1012`.

**Not implemented in this slice:** XPC Service execution dispatch, App Group → private Worker workspace preparation, stage command-sequence state, Runtime output transfer and managed Installer integration. The Service still launches only the read-only `--protocol-version` probe. No Worker package execution, Registry publication or activation is enabled.

**Validation:** No macOS Xcode build, Runner XCTest, signed Worker execution, cancellation/timeout integration test or effective sandbox/network-confinement test has been run after these source changes. This entry records implementation state, not a validation PASS. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused Python validation refreshed (UNITTEST + COMPILE PASS; RUFF PASS)

Developer-reported local macOS validation:

- Focused unittest command: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests tests.test_diffusers_offline_runtime_installer tests.test_diffusers_offline_sandbox` — **36 tests, OK** (2.877s). This run includes the staging-path canonicalization regression fix and was performed before the subsequent import-spacing/import-order-only commits.
- Targeted `python -m compileall -q` over the six affected source/test files — completed with no output or errors, in the same pre-style-fix run.
- Targeted Ruff command over those six files — after pulling the two style-only fixes, reported **All checks passed!**
- Style-only commits: `1efd8822722348b2057ed28d9555cb1cfd654dcb` (remove extra import separator) and `44f8c4f55d085f340624a4fa4aca4a3aa04bafab` (sort sandbox helper imports).

This closes the focused Python unittest, lint and compile gates for the listed files. The unittest/compileall evidence predates only the two import-formatting changes; Ruff was rerun on the revision containing both. It does **not** establish effective macOS sandbox/network confinement, successful offline wheel installation, native XPC/Worker execution, Registry publication/activation, publisher trust review or MPS inference. Batch 3 remains **PARTIAL/BLOCKED**; `execution_enabled=false`, Worker package execution and Registry publication remain disabled. Continue to require target-Mac isolation and real-install acceptance evidence.

---

## 2026-12-03 — Batch 3 staging-path canonicalization regression (LOCAL FAIL; SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-reported macOS validation after fast-forwarding to `4a806a7dd366dba27dcd9d8cbd593915a75cb134`:

- Focused unittest selection: **34 tests, 1 failure**. The failing integration test rejects the staged venv executable before sandbox launch because the lexical command path begins with `/var/folders/...`, while the validated stage root is canonicalized to `/private/var/folders/...`. `Path.relative_to()` therefore rejects two path spellings that resolve to the same staging location.
- The supplied Seatbelt log still contains optional runtime denials (`/dev/dtracehelper`, Mach lookups, `vfs.disk-space`, `/var` metadata and Homebrew optional dependency metadata). The current traceback occurs in command-path validation before those denials can be treated as the cause of this run's failure.
- Targeted Ruff reports I001 in `diffusers_offline_xpc_stage.py`. The two E902 findings in that command came from passing dotted unittest module names instead of file paths; use `tests/test_diffusers_offline_runtime_installer.py` and `tests/test_diffusers_offline_sandbox.py`.
- Targeted compileall completed successfully.

The validator now checks that the final executable itself is not a symlink, resolves the executable strictly, and enforces containment against the canonical stage root using the resolved path. Added regression coverage for a symlinked parent alias resolving inside staging and for rejection of a symlinked executable. This preserves the canonical staging boundary and does not widen Seatbelt permissions.

**Source/test commits:** `3a364f10ef6667a7706acb65aeecd6264738bae6` (validator) and `7fa3ec20e59fe496894b7c4e66981339f39e5f98` (regressions). Documentation/context commits: `91d68f56b7d3e28a7be4109bd5793209b9bb788b`, `682d2046a093ba6856358afc4127e9fee1f9cde0`, `1dff79337bb8da7a9b8a8665cf46d70463efd5c6`. Post-fix macOS unittest, Ruff, compileall and Seatbelt/network-confinement validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T3 Context Projection (LOCAL VALIDATION PENDING)

**Source:** main; implementation details and scope: docs/history/COC-001_T3_CONTEXT_PROJECTION.md.

**Commands required from backend/ after pulling current main:**

~~~bash
python -m unittest tests.test_memory_context_projection tests.test_request_worker_context_scope tests.test_request_worker tests.test_request_worker_reliability tests.test_request_lifecycle tests.test_execution_engine_context tests.test_execution_engine_multi_provider tests.test_execution_engine_response_only tests.test_conversation_store tests.test_api_task_memory_owner_admission tests.test_api_provider_queue_saturation tests.test_task_runner_computer_use_feedback_recovery
ruff check agent/context/memory_context_projection.py agent/task_runner.py agent/execution/request_worker.py agent/execution/execution_engine.py tests/test_memory_context_projection.py tests/test_request_worker_context_scope.py tests/test_request_worker.py tests/test_request_worker_reliability.py tests/test_request_lifecycle.py tests/test_execution_engine_context.py
python -m compileall -q agent api tests
git diff --check
~~~

**Result:** NOT RUN in this environment. No unittest, Ruff, compileall or diff-check PASS is claimed. Developer-local evidence is required before T3 validation acceptance; GitHub Actions is not a substitute.

---

## 2026-12-03 — Batch 3 Seatbelt Homebrew executable-path denial (LOCAL FAIL; EXACT-PATH FIX COMMITTED; REVALIDATION PENDING)

Developer-reported macOS validation after pulling the then-current `main` revision:

- Focused unittest selection: **34 tests, 33 passed, 1 failed**. The sole failure remains `test_macos_sandbox_executes_host_and_staging_python`; the child venv bootstrap reports `Operation not permitted` for `/opt/homebrew/opt/python@3.14/bin/python3.14`.
- Targeted Ruff: one `I001` import-order finding in `diffusers_offline_xpc_stage.py`. The import grouping was corrected on `main` in commit `81aefad69b7d76a353d78f8c92813818e489e65f`; post-fix local Ruff has not yet been reported.
- Targeted compileall completed successfully.
- The supplied Seatbelt log identifies a denied intermediate Homebrew vnode: `/opt/homebrew/Cellar/python@3.14/3.14.6/bin/python3.14` (`file-read-metadata`). It also reports optional/runtime probes involving `/dev/dtracehelper`, Mach lookups, `vfs.disk-space`, `/var` metadata and global site-packages.

The profile now admits the exact formula-level `bin/python` symlink only after verifying that it resolves to the already verified base executable. Its read and metadata rules are exact-path grants with parent-directory metadata traversal only; no Homebrew subtree read/write, broader process-exec or network permission was added. The macOS smoke test now uses `-S --without-pip` so it tests host/staging interpreter execution without implicitly running ensurepip or scanning global site-packages.

Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`. These changes have **not** been validated locally yet. The next required evidence is the focused unittest, Ruff and compileall rerun on the latest `main`, followed by effective network/filesystem confinement checks. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T2 focused local validation PASS (DEVELOPER-RUN)

Developer-reported local macOS validation from the Backend virtual environment after pulling origin/main:

- Six focused unittest modules (memory owner scope, RequestWorker context scope, Task API owner admission, Provider queue saturation, Task queue saturation, and Computer Use feedback recovery): **89 tests, OK** (0 failures, 0 errors).
- Targeted Ruff over the eleven T2 source/test files listed in the T2 evidence report: **All checks passed!**
- `python -m compileall -q agent api tests`: completed successfully with no errors/output.

The developer repeated the unittest selection after the initial successful run; both runs completed with 89 tests and `OK`. The second run was followed by the reported Ruff and compileall checks. Expected error-level diagnostic logs from negative-path regressions did not cause test failures.

**Result:** COC-001 T2 focused Backend validation **PASS** for the exact unittest, Ruff and compileall scope above. This is developer-reported local evidence, not a full Backend suite, Flutter/Desktop validation, live WebView validation or overall COC-001 acceptance. T2's scoped validation gate is closed; T3 — Context Projection Enforcement — is next.

---

## 2026-12-03 — Batch 3 Homebrew executable resolution follow-up (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Follow-up to the developer-reported failures: the Homebrew resolver now derives the formula/Cellar relationship from the resolved base executable rather than assuming `sys.base_prefix` is already expressed through the Cellar path. It verifies that the resolved base prefix remains inside the exact formula version, that `opt/<formula>` resolves to that exact formula root, and that `opt/<formula>/bin/<python>` resolves to the already verified base executable. No broad Homebrew subtree read or write permission was added. The regression fixture now models Homebrew's formula-level `bin/python` symlink to the framework interpreter.

Commits on `main`: source `e1cd5d84a6945291336e5037b7bea0f43f54d2fc`; regression `e90d6af5f004bd5847f1f2868ae70cd2c3d74b2a`.

Local macOS unittest, Ruff and compileall have NOT been run in this environment. In particular, `test_macos_sandbox_executes_host_and_staging_python` remains a required target-Mac verification; no sandbox PASS or Batch 3 acceptance is claimed. Worker execution and Registry publication remain gated.

## 2026-12-03 — ADR-080 CU-G Ollama pre-authorization regression correction (LOCAL VALIDATION PASS)

**Developer-reported post-fix local validation (Backend virtual environment, macOS/Python 3.14):**
- Four-module focused pytest selection: **31 passed, 1 warning, 22 subtests passed** in 0.26s; no failures.
- Targeted Ruff over all eight CU-G source/test files: **All checks passed!**
- Targeted `python -m compileall -q` over the same eight files: completed successfully with no errors/output.
- The remaining warning is AnyIO's pytest-plugin `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it did not fail the run.

**Correction under validation:** commit `36d5429085d513b9422f68ad05092e1cbce21120` updates the missing-callback regression to assert that `httpx.AsyncClient` is never constructed, matching the production fail-fast authorization contract, and fixes the Ruff I001 import formatting.

**Result:** Focused CU-G validation **PASS** for the reported four-module pytest selection, eight-file Ruff check and eight-file compileall. This is developer-reported local evidence, not a full Backend suite or live runtime acceptance. Live API/Ollama/WebView runtime acceptance remains open.

---

## 2026-12-03 — ADR-080 CU-G API Vision SIM117 follow-up (LOCAL VALIDATION PASS)

**Source change:** Commit `4b75ad4c88d446e54ec8382286d2a689a1154bf1` on `main` combines the API Vision `AsyncClient` and streaming response context managers in `backend/agent/inference/api_vision.py`, resolving Ruff SIM117. No API payload, provider/model allowlist, endpoint policy, response-size bound or execution-authority behavior was intentionally changed.

**Developer-reported local validation (Backend virtual environment, macOS):**
- `ruff check agent/inference/api_vision.py tests/test_api_vision_inference.py` — **All checks passed!**
- `pytest -q tests/test_provider_capability_matrix.py tests/test_provider_tool_capability_profile_resolver.py tests/test_api_vision_inference.py tests/test_ollama_inference.py` — **30 passed, 1 warning, 22 subtests passed** in 0.20s.
- `python -m compileall -q agent/inference/api_vision.py tests/test_api_vision_inference.py` — completed successfully with no errors/output.

**Warning:** AnyIO's pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias; Pytest reports `PytestRemovedIn10Warning`. It did not fail this validation and is not part of the API Vision source change.

**Status:** Focused CU-G validation **PASS** for the reported four-module regression selection, targeted Ruff and targeted compileall. This evidence does not establish live API/Ollama/WebView runtime acceptance; those CU-G acceptance items remain open.

---

## 2026-12-03 — Batch 3 macOS sandbox regression report and corrective source commit (POST-FIX VALIDATION PENDING)

**Developer-reported pre-fix commands and evidence (Backend virtual environment, macOS):**

- python -m unittest agent.inference.diffusers_offline_xpc_stage_tests tests.test_diffusers_offline_runtime_installer tests.test_diffusers_offline_sandbox: 33 tests, 1 failure. The failing test was test_macos_sandbox_executes_host_and_staging_python; Seatbelt denied venv bootstrap with "Operation not permitted" at /opt/homebrew/opt/python@3.14/bin/python3.14. The other 32 tests passed.
- A ResourceWarning reported an unclosed buffered reader/pipe during the failing test.
- Targeted ruff check reported five findings in diffusers_offline_xpc_stage.py: I001, UP035, UP037, S110 and BLE001.
- Targeted python -m compileall -q completed successfully.

**Corrective source/regression commit:** fce11e9bee21640cf2738e417b7dce6ce3bb4bcd on main.

The fix resolves the Homebrew Cellar hierarchy to the exact opt/<formula>/bin/python alias only when it resolves to the already verified base executable and remains inside the corresponding Cellar. It adds a regression for that layout and for an alias resolving outside Cellar. It also closes the captured stderr pipe after the reader thread drains and fixes the five Ruff findings using typed cleanup diagnostics.

**Post-fix validation:** NOT RUN / PENDING developer-local execution. No test, Ruff or macOS sandbox PASS is claimed from the source commit. The sandbox test must pass on the target Mac before this Seatbelt path can be considered validated. Worker execution and Registry publication remain disabled; Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — ADR-080 CU-G API Vision bounded response streaming (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Change:** `ApiVisionInferenceService` now consumes Provider responses through HTTP streaming and stops reading as soon as the decoded response body would exceed 8 MiB. Oversized responses fail with `api_vision_response_too_large`. This closes the unbounded buffered-response path without changing Provider/model allowlists, request payload formats, credentials policy, or execution authority.

**Regression:** `test_oversized_provider_response_is_rejected_while_streaming` exercises the over-limit response through the configured MockTransport.

**Validation:** Not run in this environment. No PASS is claimed. Developer-local focused API Vision tests, the four-module CU-G regression selection, targeted Ruff and compileall remain required. Formatting remains waived per developer instruction. Existing CU-G live API/Ollama/WebView runtime evidence remains open.

## 2026-12-03 — COC-001 T2 source implementation (LOCAL VALIDATION PENDING)

**Scope:** Canonical owner-scope admission across RequestStateManager, TaskRunner, Task API, Provider Panel direct-send, RequestWorker and ExecutionEngine handoff.

**Source changes:** Added `MemoryOwnerScope` / `MemoryOwnerKind`; persisted validated owner identity in Request state; rejected simultaneous Conversation/Project IDs; validated explicit Project ID format and existence; made unscoped Task API and Provider Panel requests Ephemeral; removed implicit default Project ID from Provider Panel, generic TaskRunner and Computer Use feedback continuation submissions; tagged Project Resume Build with exact Project ownership; and enforced Project-only durable context in RequestWorker.

**Regression source:** `test_memory_owner_scope.py`, `test_request_worker_context_scope.py`, `test_api_task_memory_owner_admission.py`, updated `test_api_provider_queue_saturation.py` and `test_task_runner_computer_use_feedback_recovery.py`.

**Not run:** Local Backend unittest/pytest, Ruff, compileall, Flutter tests/analyzer and live WebView/macOS validation. This environment did not execute the developer's local test environment. GitHub Actions is not accepted as project validation.

**Status:** Source implementation committed on `main`; local validation PENDING; no PASS claimed. Exact commands and acceptance boundary: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`.

## 2026-12-03 — ADR-080 CU-G focused validation PASS; live Provider acceptance remains OPEN (USER-RUN)

**Environment:** Developer-reported local macOS run from the Backend virtual environment after pulling the current `main` tree.

**Focused tests:** The four CU-G unittest modules (`test_provider_capability_matrix`, `test_provider_tool_capability_profile_resolver`, `test_api_vision_inference`, and `test_ollama_inference)) passed. The reported `pytest -q` result was **29 passed, 1 warning, 22 subtests passed**. The warning was the AnyIO pytest plugin deprecation warning for `CallSpec2`; no test failure was reported.

**Static checks:**
- Targeted `ruff check` over the eight CU-G source/test files: **All checks passed!**
- `python -m compileall -q agent tests`: completed with no errors/output.
- `ruff format --check` reported that eight files would be reformatted. The developer explicitly decided formatting is not required for this work; no formatter rewrite is authorized or included in the CU-G acceptance gate.

**Result:** PASS for the reported focused tests, targeted Ruff lint and Backend `agent`/`tests` compileall scope. This does not claim a full Backend suite or live Provider/runtime acceptance.

**Still open for CU-G runtime evidence:** API Vision allowlist behavior against a real configured API destination; Local Ollama live `/api/show` Vision probe and immediate pre-image-POST authorization recheck; and a runtime/integration confirmation that WebView remains without image injection or hidden Tool transport. Do not infer these from unit tests. No credentials, running Ollama instance or live Provider endpoint evidence was supplied in this validation report.

**Explicit boundary:** CU-G ends at the canonical fail-closed Provider capability policy, its Tool-profile/API-Vision integrations, focused regression coverage, static validation and the three Provider-class runtime checks above. CU-H owns end-to-end Task/session acceptance and is not a CU-G dependency. CU-G does not add WebView/GGUF Vision or Tool support, new adapters, fallback, Operation approval, Action authorization or Workspace execution authority.

## 2026-12-03 — COC-001 T1 source audit (documentation-only; no test execution)

**Scope:** Read-only inspection of main source and contracts for Main Chat, MyAgentWorkspace, Provider Panel, Task API, RequestStateManager, TaskRunner, RequestWorker, ExecutionEngine, ConversationStore, ProjectContext/ContextStore, Provider SessionManager/SessionStore and Desktop WebView dispatch.

**Evidence:** Full source call graph, line references, default/fallback inventory, existing regression coverage and T2/T3/T4 findings are recorded in `docs/history/COC-001_SCOPE_AUDIT.md`.

**Result:** T1 source audit completed. Confirmed Provider Panel cloud send uses `project_id="default"` without Conversation ID; generic Task API has no Project ID owner; RequestState lacks typed Project/Ephemeral scope; and generic WebView dispatch reuses the active Provider page/thread. Existing Main Chat Conversation isolation and dedicated Project-ID Resume Build paths were also identified.

**Validation boundary:** No Backend tests/pytest, Ruff, compileall, Flutter tests/analyzer or live WebView/macOS execution were run. This was a source-audit/documentation task; no test PASS or runtime acceptance is claimed. No application source or runtime Conversation/Project records changed.

## 2026-12-03 — ADR-080 CU-G focused unittest PASS (29/29; Ruff/compileall pending)

**Environment:** Developer-reported local macOS run from the Backend virtual environment.

**Command:**
```bash
python -m unittest \
  tests.test_provider_capability_matrix \
  tests.test_provider_tool_capability_profile_resolver \
  tests.test_api_vision_inference \
  tests.test_ollama_inference
```

**Result:** `Ran 29 tests in 0.020s — OK` (0 failures, 0 errors).

This verifies the focused capability-matrix, trusted Tool profile resolver, API Vision and Ollama inference unittest selection on the developer's local environment. Targeted Ruff and compileall results have not yet been supplied and remain pending. Live API-provider verification, live Ollama `/api/show`/image-send authorization, WebView transport acceptance and CU-H/E2E acceptance are not implied. CU-G remains partially validated until the remaining static checks are reported.

---

## 2026-12-03 — Managed CPython process-start smoke

**Command:** `swiftc /tmp/managed_python_launch_smoke.swift -o /tmp/managed_python_launch_smoke && /tmp/managed_python_launch_smoke`

**Result:** `managed CPython launch/version/timeout smoke: PASS` (Swift 6.2.1, Linux x86_64).

The source-equivalent harness exercised the fixed `--version` process shape and bounded response validator using local test executables: exact 3.14.10 output was accepted; a different version and a process exceeding the deadline were rejected; output larger than 64 bytes was rejected. This does not execute or validate the packaged macOS ARM64 CPython artifact and is not a type-check of the actual Worker target, Runner XCTest, Xcode/macOS build, or effective sandbox test. Those remain pending.

---

## 2026-12-03 — Managed CPython ARM64 Mach-O header smoke

**Command:** `swiftc /tmp/managed_python_macho_smoke.swift -o /tmp/managed_python_macho_smoke && /tmp/managed_python_macho_smoke`

**Result:** `managed CPython Mach-O header smoke: PASS` (Swift 6.2.1, Linux x86_64).

The source-equivalent helper harness accepted a valid 64-bit little-endian ARM64 Mach-O header and rejected a different CPU type and a symlinked candidate. This is a focused helper smoke only; it is not a type-check of the actual Worker target, Runner XCTest, Xcode/macOS build, or validation of the shipped CPython artifact. Those remain pending.

---

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03 — Worker pinned managed CPython readiness preflight

**Scope:** Worker probe readiness now requires the exact app-bundled managed CPython layout and provenance. The Worker derives the app Resources root from its fixed embedded XPC path, rejects symlinked/non-directory path components, requires the interpreter/shared library/license regular files, and reads provenance using a bounded no-follow descriptor. Probe readiness remains false unless the existing sandbox/inheritance/no-network checks and the managed CPython preflight pass.

**Source commits:** protocol `0eb47585511d12ae369bca809700f49bba19133d`; Worker integration `edbb010ed84e077388a1d18137fde2fc5ee57475`; bounded file-size correction `516c7f63859ac473c2ad844111527d5241f21249`; app bundle symlink-root check `c7d0539d6f12718e6c3a94407276247a80d07bb9`.

**Regression commits:** `a920ca4fb9645804b169a277de620a6f2740daf4`; fixture correction `0753b13c5882fd34e24d887394bd07a26daff8b2`.

**Validation performed:** Standalone Swift 6.2.1 Linux smoke harness compiled and exercised the source-equivalent provenance/path helper. Valid pinned metadata passed; asset digest drift and a symlinked interpreter were rejected. Result: PASS for this isolated helper behavior.

**Not run:** Full Worker/Runner target type-check, Runner XCTest, Xcode/macOS build, signed nested bundle inspection, live XPC capability probe, effective sandbox/network-denial validation, CPython launch/import, package installation, output transfer or filesystem-confinement tests. The Linux smoke harness does not validate Darwin Security.framework, App Sandbox or actual app-bundle signing.

**Result:** Source and regression committed; full validation pending. Worker remains probe-only, `execution_enabled=false`; Installer and Registry gates remain closed. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — CU-F per-syscall mutation guard regression correction (POST-FIX VALIDATION PENDING)

**Pre-fix developer-run evidence:** the four focused unittest modules completed 73 tests with 3 failures and 2 errors. Two errors showed `_assert_request_mutation_allowed_locked()` was called without its required `manager` argument; the two cancellation-race tests consequently never entered their callbacks. The partial Action-batch regression also observed no `partial/` directory because Action admission failed before the first Action's mutation. Ruff reported 7 findings: three B023 late-bound closure variables, two TRY004 exception-type findings and two BLE001 broad test catches. `compileall` passed.

**Correction committed to `main`:** pass `self` to the static guard helper; bind `component`/`descriptor` and `chunk` in filesystem callbacks; raise `TypeError` for an invalid mutation-context manager; catch the expected `RuntimeError` in the cancellation-race tests. Existing regression coverage remains responsible for proving cancellation-between-syscalls, one-syscall serialization, deadline expiry and durable UNKNOWN/no-replay behavior.

**Commits:** `8b000fc71ded0705d4b1afbd0f8098e387813442`, `939172fcaec56b3ce589ad122c1ceab8e3f8349b`, `c962d69cce750a22a1104b70948b1259b12a7cfc`, `3e1b09d68af38a49e6f38d80733a838f9316da98`, `3593630145df2a94df8af78733fce4d72964a7a2`.

**Post-fix validation:** NOT RUN by the repository agent; developer must rerun the same focused unittest selection, Ruff targets and compileall locally. No PASS is claimed. The production Workspace mutation gate remains closed; this correction does not hard-interrupt an in-flight syscall.

---
## 2026-12-03 — CU-F per-syscall cancellation/deadline fence (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

**Implementation:** `ProcessManager.run_with_request_mutation_guard` now performs admission and installs a trusted context without holding the global cancellation lock across the full Action callback. `run_current_mutation_step` checks the Request cancellation tombstone/deadline and invokes one syscall while holding the cancellation lock. `FileSystemManager` routes all approved mutation and durability syscall sites through this primitive. Private staging-file cleanup remains best-effort after cancellation/deadline failure.

**Regression source:** ProcessManager tests cover cancellation being latched between syscalls, cancellation serialization with one admitted syscall, and deadline expiry after callback admission. The deadline regression was tightened to prove expiry occurs after callback admission (follow-up test commit `8a44b2f430442d0fb9ab67d93dbb0e3042587c47`). Workspace publication tests cover expiry between write chunks and deletion rejection. Source/test commits are recorded in ADR-080 and the current phase document.

**Validation:** local unittest, Ruff and compileall have NOT been run for this increment. No PASS is claimed. This does not hard-interrupt an admitted syscall or authorize production Workspace mutation.

---

## 2026-12-03 — Worker nested wheel descriptor exact-key validation

**Scope:** Reject additional or missing fields in each v1 Worker wheel descriptor before Codable decoding; reject non-object wheel entries.

**Source:** `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift`, commit `ca92226fd5d89cd0250df4390faf8370715f55ec`.

**Regression source:** `desktop/macos/RunnerTests/RunnerTests.swift`, commit `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`.

**Validation performed:** Standalone Swift 6.2.1 Linux smoke harness exercised a valid descriptor, an extra nested field, a missing required field, and a non-object entry; result PASS.

**Not run:** Full Worker protocol module type-check, Runner XCTest, Xcode/macOS build, signed XPC stage transaction, confinement/network-denial, cancellation/timeout, output transfer, or package execution. The smoke harness validates the new JSON-shape guard only; it is not a substitute for XCTest or target-host validation.

**Result:** Source and regression committed; full validation pending. Worker remains probe-only, `execution_enabled=false`, and Registry publication remains gated. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — XPC wheel-transfer deadline and basename hardening (PARTIAL SMOKE CHECK ONLY)

**Source:** `backend/agent/inference/diffusers_offline_xpc_stage.py`  
**Regression source:** `backend/agent/inference/diffusers_offline_xpc_stage_tests.py`  
**Commits:** source `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`; tests `73d473e0dda277e6e8fb0069269948d61d1a2e32`.

**Executed:** standalone Python `re.fullmatch` smoke check for a valid macOS wheel basename and rejection of a path-containing name and a non-wheel suffix — PASS.

**NOT RUN:** `compileall`, focused `unittest`, Ruff, full Backend suite, macOS Xcode/XCTest, signed XPC integration, App Group transfer and confinement tests.

**Result:** NOT VALIDATED. The smoke check is not acceptance evidence for the module or regression suite. The adapter remains unconnected to the managed Installer transaction; Worker execution, output transfer and Registry publication remain disabled.

---

## 2026-12-03 — CU-F Workspace publication/filesystem focused validation PASS (USER-RUN)

**Developer-reported commands from `backend/`:**

```bash
python -m unittest tests.test_workspace_publication tests.test_filesystem_management
ruff check agent/filesystem.py tests/test_workspace_publication.py tests/test_filesystem_management.py
python -m compileall -q agent/filesystem.py tests/test_workspace_publication.py
```

**Observed results:** 32 unittest tests passed; Ruff reported `All checks passed!`; compileall completed without errors. This validates the Workspace directory deletion deadline checkpoint and the corrected macOS fail-closed atomic-rename regression expectations, including the manually consolidated Ruff contexts. This is developer-reported local evidence, not a repository-agent execution.

**Scope:** only the two named unittest modules, three Ruff targets and two compileall targets. Full Backend suite, Desktop suite, E2E and packaged-runtime acceptance remain outstanding. No formatter or dependency upgrade was run. CU-F remains in progress; production Workspace mutation remains gated because pre-syscall checks do not hard-interrupt in-flight syscalls.

---

## 2026-12-03 — CU-F macOS atomic rename regression and Ruff cleanup (FIX COMMITTED; REVALIDATION PENDING)

**Developer-reported validation outcome:** `tests.test_workspace_publication` + `tests.test_filesystem_management` ran 32 tests with one error. On macOS, the legacy test `test_move_fallback_rejects_existing_destination_without_overwriting` mocked away `renameatx_np` but still expected a portable fallback to detect the existing destination as `FileExistsError`. The implementation intentionally has no non-atomic fallback: if the native no-replace primitive is unavailable it fails closed with `ENOTSUP`. The test now asserts that explicit fail-closed result and verifies both source and destination contents remain unchanged.

The reported Ruff run found ten `SIM117` findings in the two focused test files. Those nested context managers were manually consolidated (no formatter or autofix was run). Commits: `032fafb3e138cb16a0c8efe70de026f6abe66ae0` and `0a563f888c691e9a7e766fe1a60af7b895bd5e64`. Re-run of focused unittest, Ruff and compile validation is pending; no passing status is claimed yet.

---

## 2026-12-03 — Diffusers offline XPC transfer cancellation (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

**Scope:** cancellation checks during source-wheel hashing/copying and helper execution; helper process-group termination; remote owned-stage discard attempt; and local transfer-stage cleanup.

**Regression source:** `backend/agent/inference/diffusers_offline_xpc_stage_tests.py::test_cancellation_during_wheel_copy_cleans_partial_source_stage` and `test_cancellation_terminates_helper_and_cleans_both_stages`.

**Commits:** source `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; tests `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`.

**Commands:** local `compileall`, focused unittest and Ruff were NOT RUN. This environment has no local repository checkout and outbound DNS is unavailable; GitHub source inspection/commit confirmation is not local validation evidence.

**Result:** NOT VALIDATED. Do not infer PASS. The adapter is not yet wired into the managed installer transaction. macOS XPC execution, output transfer, confinement and package execution remain unvalidated; `execution_enabled=false` and Registry publication gates remain closed.

---

## 2026-12-03 — CU-F Workspace directory deletion deadline checkpoint (SOURCE + REGRESSION COMMITTED; VALIDATION PENDING)

**Gap closed in source:** `FileSystemManager.delete_directory` is used by the Workspace API and previously called `os.rmdir` without consulting the active Request mutation guard. It now calls `ProcessManager.assert_current_mutation_allowed()` immediately before the directory-removal syscall, matching the deadline/cancellation checkpoint used by other filesystem mutation paths. Outside an active guarded Request, the checkpoint remains a no-op.

**Regression:** added `test_delete_directory_rejects_expired_mutation_before_rmdir`, which injects an expired-deadline exception and verifies the directory remains present and the checkpoint is called exactly once.

**Commits:** source `350ac00b0ce8d9a05e4856e8fc8fe103a4b69ac9`; regression `84777be3a2ab754a789beb5fe63c9224ce45fa16`.

**Validation:** NOT RUN by the repository agent. Developer-local focused unittest, Ruff and compile validation are pending. This closes only the missing pre-`rmdir` checkpoint; it does not interrupt an OS syscall already entered. Production Workspace mutation remains gated.

---

## 2026-12-03 — CU-F Desktop approval UI post-fix focused validation PASS (USER-RUN)

**Developer-reported commands from `desktop/`:**

```bash
flutter analyze lib/widgets/conversation_timeline.dart test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
flutter test test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
```

**Observed results:** targeted Flutter analyzer reported `No issues found!`; the two focused test files passed **12/12**. This revalidates the analyzer cleanup committed in `974016cb5f9c678a4128364acede36c601bb958d`. The output also notes 22 packages have newer versions outside current dependency constraints; no dependency upgrades were performed or requested.

**Scope:** focused analyzer and Workspace Operation service/approval widget tests only. Full Desktop suite, macOS runtime integration and end-to-end ADR-080 acceptance remain open. No formatter was run. CU-F remains in progress; production Workspace mutation execution remains gated.

---

## 2026-12-03 — CU-F Desktop Workspace approval focused tests PASS; analyzer cleanup committed

**Developer-reported commands from `desktop/`:**

```bash
flutter test test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
flutter analyze lib/widgets/conversation_timeline.dart test/workspace_operation_service_test.dart test/widgets/workspace_operation_approval_test.dart
```

**Observed results:** the two focused Flutter test files passed (**12/12**). The targeted analyzer completed and reported four `info` findings in `conversation_timeline.dart`: one redundant `dart:typed_data` import and three string-concatenation style suggestions. No analyzer errors or warnings were reported in the supplied output.

**Source follow-up:** removed the redundant import and converted the three flagged string constructions to interpolation in commit `974016cb5f9c678a4128364acede36c601bb958d`. Post-fix analyzer and focused tests have not yet been rerun. No Dart formatter was run, per developer instruction. This is scoped Desktop unit/widget validation only; full Desktop, macOS runtime and end-to-end ADR-080 acceptance remain open. CU-F remains in progress; Workspace production mutation execution remains gated.

---

## 2026-12-03 — Embedded Worker strict signature and live XPC capability verification PASS (USER-RUN)

**Environment:** Developer's macOS machine; evidence supplied from the local terminal. This is user-run evidence, not validation executed by the repository agent.

**Commands / scope:**
- `git pull origin main`
- `flutter clean`
- `flutter build macos --debug` — succeeded and produced `build/macos/Build/Products/Debug/desktop.app`.
- `codesign -dv --verbose=4` on the embedded Worker — reported Identifier `dev.miladshz.myagent.OfflineRuntimeWorker`, Team ID `J2NACNR7GZ`.
- `codesign --verify --strict --verbose=4` on the embedded Worker — PASS, exit 0.
- `codesign -dv --verbose=4` on `OfflineRuntimeService.xpc` — reported Identifier `dev.miladshz.myagent.OfflineRuntimeService`, Team ID `J2NACNR7GZ`.
- `codesign --verify --strict --verbose=4` on the XPC Service — PASS, exit 0.
- Runner-hosted `--offline-runtime-capabilities` — PASS, exit 0; JSON: `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_verified_execution_disabled","worker_ready":true}`.

**Result:** PASS for clean Debug app build, embedded Worker signing identifier, Worker strict signature integrity, XPC Service strict signature integrity, and live Runner-to-Service capability response with Worker verified.

**Limitations:** This does not validate XPC staging transactions, chunk transfer, digest/inventory verification of an actual stage, output transfer, confinement under attempted escapes, cancellation/timeout, or package execution. No XCTest result was supplied for this run. The reported `staging_available=true` is not a substitute for staging integration evidence.

**Status:** This closes the Worker signature/capability-discovery blocker only. Batch 3 remains PARTIAL/BLOCKED. `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — CU-F Workspace approval/runtime safeguards focused validation PASS (USER-RUN)

**Developer-reported commands, executed from `backend/`:**

```bash
ruff check agent/computer_use/provider_tool_definitions.py core/agent_container.py agent/computer_use/workspace_tool_handlers.py tests/test_computer_use_provider_tool_definitions.py tests/test_computer_use_workspace_tool_handlers.py
python -m unittest tests.test_computer_use_provider_tool_definitions tests.test_computer_use_workspace_tool_handlers tests.test_agent_container_computer_use_composition
```

**Observed result:** Ruff reported `All checks passed!`; the focused unittest selection completed **51 tests, OK** (0.341s).

**Scope:** this confirms the targeted provider tool definitions, Workspace tool handlers and Agent Container composition checks, including the conditional pytest-tool advertisement and frozen-runtime fail-closed behavior. It does not validate the full Backend suite, Desktop Flutter tests, packaged pytest runtime, end-to-end Workspace mutation, or production acceptance. The packaged Workspace pytest Tool remains intentionally unavailable unless a trusted Python runtime is supplied; the PyInstaller bootloader is not used as a Python interpreter. Production Workspace mutation execution remains gated pending the remaining ADR-080 acceptance criteria.

**Source baseline:** final targeted Ruff correction was committed as `16fabe0ccb28ac20589f9ad7637b8f2ad20bd416`; documentation baseline before this validation record: `794aa931e0ceea3f7e0555a07db2954c0939a14c`.

---

## 2026-12-03 — Worker code-sign identifier override direct-target validation (USER-RUN PASS; EMBEDDED VALIDATION PENDING)

**Command:** direct Debug build of `OfflineRuntimeWorker` with `OTHER_CODE_SIGN_FLAGS="--identifier dev.miladshz.myagent.OfflineRuntimeWorker"` and `-verbose`.

**Observed evidence:**
- `xcodebuild` exit status: 0; `** BUILD SUCCEEDED **`.
- Actual Xcode signer invocation included `--identifier dev.miladshz.myagent.OfflineRuntimeWorker`.
- `codesign -dv --verbose=4`: `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, `TeamIdentifier=J2NACNR7GZ`.
- `codesign --verify --strict --verbose=4`: `valid on disk`; `satisfies its Designated Requirement`.

**Conclusion:** the command-line override proves that `OTHER_CODE_SIGN_FLAGS` reaches `codesign` and produces the identifier expected by the existing verifier. The previous `CODE_SIGNING_IDENTIFIER` setting alone did not appear in the actual signing command. The equivalent setting was committed for Worker Debug and Release in source commit `79b7b195d25f7b1e0f002d59d4579c225c3ac865`.

**Scope / remaining validation:** this PASS applies only to the direct Worker target build with the explicit CLI override. The persistent project setting has not yet been tested without an override through a clean Runner build; the embedded Worker signature and read-only capability probe remain pending. XCTest and stage/transfer/confinement/timeout validation were not run. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication gates remain closed.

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

## 2026-12-03 — XPC capability diagnostic still fails after Worker path correction; add safe error category (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Developer evidence:** after pulling the Worker path correction, launching the Runner with `--offline-runtime-capabilities` still printed `xpc_capability_probe_failed` and exited 68. This proves the earlier path mismatch correction did not yet establish a successful end-to-end capability handshake. The log does show Flutter/Impeller bootstrap output; it is not sufficient by itself to identify the XPC failure. No successful capability JSON was returned.

**Diagnostic limitation:** AppDelegate previously mapped every thrown error to the same fixed string, concealing whether the failure was a timeout, invalidation, response validation, signing identity, or remote proxy error.

**Source correction:** added a stable allowlisted error-code mapper, distinguished NSXPC remote-object proxy failures, and changed only the diagnostic stderr suffix to `xpc_capability_probe_failed:<code>`. No raw NSError description, path or arbitrary text is emitted. Added XCTest coverage for all typed cases and the unknown-error fallback.

**Commits:** `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed`, `fb54a267fc350400cbef98b8cd559f327b23ce17`, `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678`.

**Validation:** source/test only; no local build or XCTest against these commits is claimed. Next: pull main, run the existing macOS XCTest/build, then rerun the Runner capability diagnostic and report its specific suffix. Batch 3 remains PARTIAL/BLOCKED; no stage/transfer/package execution or Registry publication is enabled.

---

## 2026-12-03 — XPC Worker bundle path mismatch identified and corrected (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Developer evidence:** the signed Debug app contains `OfflineRuntimeService.xpc`; its `CFBundleExecutable` is `OfflineRuntimeService`. The Worker exists at `Contents/MacOS/OfflineRuntimeWorker`, while `Contents/Executables/OfflineRuntimeWorker` is absent. Unified logs show the `OfflineRuntimeService` process entering App Sandbox. Runner and Service Info.plist expected Team IDs and actual code-signing Team IDs all match `J2NACNR7GZ`.

**Source correction:** defined the fixed Worker bundle path components once in `OfflineRuntimeWorkerProtocol`; static signature verification and the runtime probe now resolve the Worker from `Contents/MacOS`, matching the Xcode embed destination. Existing path type/executable checks, strict Team-bound signature validation and entitlement allowlist remain intact. Added `testOfflineRuntimeWorkerBundlePathMatchesXcodeEmbedLocation`.

**Commits:** `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40` (shared path), `e94c08442a4d769ddb74cc49a3960ff439e4104a` (Service verifier), `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e` (XCTest source).

**Validation status:** source and test are committed, but no build or XCTest has been run against these commits. The earlier `xpc_capability_probe_failed`/exit 68 has not yet been shown to be resolved; the Worker path mismatch is a confirmed verifier defect, not proof that it was the only handshake failure. Next: pull main, run the focused/full existing Xcode test once, then rerun the read-only Runner capability probe and capture its bounded JSON or fixed error. Execution remains disabled; no stage transfer, package execution or Registry publication is authorized.

---

## 2026-12-03 — Runner diagnostic no longer initializes Flutter (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Observed developer output:** launching the Runner with `--offline-runtime-capabilities` entered Flutter startup and reported `local_client_auth_unavailable` because Debug `MYAGENT_LOCAL_CLIENT_TOKEN` was not configured. The prior AppDelegate called `super.applicationDidFinishLaunching` before checking the diagnostic argument, so the normal Flutter/backend path ran before the probe.

**Source correction:** exact diagnostic invocations now branch before the Flutter superclass call. Normal launches still call the superclass; diagnostic launches remain in the sandboxed Runner and perform only the bounded XPC capability request. Commit: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`.

**Validation:** no build or XCTest has been run against this correction. The next local validation is one pull followed by the existing Debug `xcodebuild test` command, then the Runner capability diagnostic. No PASS or live XPC handshake is claimed. Debug token configuration remains required for ordinary Debug Desktop/backend startup. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`.

---

## 2026-12-03 — CU-F recovery continues after an individual persistence failure (REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Test:** `test_recovery_continues_after_one_candidate_persistence_failure` simulates an ordinary persistence failure for one expired execution candidate while another candidate is recoverable. It asserts the failed candidate remains `executing` for a later recovery attempt, the independent candidate becomes `outcome_unknown`, and a subsequent sweep fences the remaining candidate without replay.

**Test commit:** `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`.

**Validation:** NOT RUN for this new regression. The earlier developer-reported `ruff format --check` success applies to the two locally formatted Store files, but this newly committed test has not been formatted or checked locally. Required from `backend/`: `python -m unittest tests.test_computer_use_workspace_operation_store`; `ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py`; `ruff format --check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py`; `python -m compileall -q agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py`. No PASS is claimed. Production Workspace mutation/test gates remain closed.

---

## 2026-12-03 — CU-F per-record Workspace Operation recovery isolation (SOURCE COMMITTED; VALIDATION PENDING)

**Source:** `596ef9c45c449e28248ae8b8032fc885a7dc622b`  
**Regression:** `a30cf5216fd6ca606db5b50d5dd154a1d572731d`  
**Scope:** `WorkspaceOperationStore.recover_interrupted_executions` and `test_recovery_isolates_corrupt_record_and_recovers_other_expired_claims`.

**Change:** Recovery now isolates ordinary failures to each candidate record. Corrupt/unreadable records remain untouched; independent expired leases can still be fenced as `outcome_unknown`. Metadata-only warning logs include a canonical Operation ID only when the filename validates and the exception type. Process-control `BaseException` values are not caught.

**Local validation:** NOT RUN by the agent. Required from `backend/`:
```bash
python -m unittest tests.test_computer_use_workspace_operation_store
ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py
python -m compileall -q agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py
```
Formatter validation is also pending. No PASS is claimed. Production Workspace mutation/test gates are unchanged.

---

## 2026-12-03 — CU-F Workspace Operation Store schema hardening — LOCAL VALIDATION PASS

Developer-reported local validation on the updated `main` source: `python -m unittest tests.test_computer_use_workspace_operation_store` completed **27 tests, OK**; targeted `ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py` returned **All checks passed**. This validates the five new schema/identity regressions together with the existing Store suite. Source commits: `1ed72bd942f233ad3aa1092472c1840df944acfa`, `f4b70fe64f06420dad62162fb8525ef1f373d81b`; test commits: `0a1246627d44d938e07558625cf469f4272c07fc`, `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c`. Ruff formatting/format checks were not included in the reported commands and remain unverified. Production mutation gate remains closed.

---

## 2026-12-02 — CU-F persisted Operation identifier type regression (NOT RUN)

Follow-up source commit `f4b70fe64f06420dad62162fb8525ef1f373d81b` adds exact string-type checks for persisted `operation_id`, `approval_id` and the expected record key before regular-expression matching. Regression commit `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c` adds a malformed numeric approval-ID case. This extends the schema-hardening batch to five focused regressions. Local unittest/Ruff/format remain NOT RUN.

---

## 2026-12-02 — CU-F Workspace Operation schema integrity regression (NOT RUN)

Source commit `1ed72bd942f233ad3aa1092472c1840df944acfa` now requires exact integer schema versions for both the persisted record and immutable envelope. `verify_digest` rejects non-dictionary envelopes and non-string digests without allowing malformed envelope shapes to escape as attribute errors. Regression commit `0a1246627d44d938e07558625cf469f4272c07fc` adds four cases: non-object digest input, boolean outer schema version, boolean envelope schema version with a recomputed matching digest, and non-object persisted envelope. Local unittest, Ruff and formatting have NOT been run by the agent. Production `execute_workspace_action` remains disabled; no production gate is changed.

---

## 2026-12-02 — Read-only XPC capability diagnostic source (LOCAL VALIDATION PENDING)
- Added fixed signed-helper command `--capabilities`, which calls only the bounded existing XPC `getCapabilities()` API and emits exact bounded JSON fields. It performs no stage or wheel operation and no package/Registry mutation.
- Added XCTest for the output field set, 4 KiB ceiling and `execution_enabled=false` diagnostic invariant.
- Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`.
- **Not run:** macOS Debug build, Runner XCTest and live XPC handshake for this source increment. No PASS is claimed.
- Next local validation: build/test once, then run `$APP/Contents/MacOS/OfflineRuntimeClient --capabilities` on the signed bundle. Capture JSON or fixed error code. Do not invoke transfer/discard or package execution as part of this handshake check.

---

## 2026-12-02 — Worker signing injection correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)
- **Developer evidence:** App, XPC service and Worker passed `codesign --verify` and strict nested verification. The Worker effective entitlements included `app-sandbox=true`, `inherit=true`, and `get-task-allow=true`.
- **Source diagnosis:** `OfflineRuntimeWorker.entitlements` contains only App Sandbox and inheritance. `xcodebuild -showBuildSettings` reported `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=YES` for Worker Debug. The existing `validatesSigningMetadata` policy permits `get-task-allow` only when absent or false, so the signed Worker metadata is rejected.
- **Correction:** Set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS=NO` for Worker Debug and Release only. Source commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.
- **Not yet validated:** Pull latest main, rebuild, inspect Worker build setting and effective signed entitlements, rerun strict signature checks on the pristine bundle, then perform the read-only capability handshake if metadata passes. No post-change PASS is claimed. `execution_enabled=false`; package execution and Registry publication remain gated.

---

## 2026-12-02 — XPC embed destination path correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- **Source commit:** `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.
- **Repository inspection:** Runner's `Embed XPC Services` PBXCopyFilesBuildPhase had `dstSubfolderSpec = 16` but `dstPath = ""`. The phase now explicitly sets `$(CONTENTS_FOLDER_PATH)/XPCServices`. The existing XPC target dependency, `CodeSignOnCopy` / `RemoveHeadersOnCopy`, and `wrapper.xpc-service` product reference are retained.
- **Developer-reported evidence:** Debug build succeeded after the prior file-type change, but `desktop.app/Contents/XPCServices/OfflineRuntimeService.xpc` and its Worker were still absent. The supplied grep of `/tmp/myagent-runner-build.log` for XPC copy-phase actions returned no matches.
- **Validation:** No local Xcode build or final-bundle verification has been run against this new correction. No PASS is claimed.
- **Next:** Pull `main`; run one Debug workspace build; verify the XPC service and Worker paths; inspect nested signatures/effective entitlements on the pristine bundle; perform the read-only XPC capability handshake.
- **Gate:** Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

---

## 2026-12-02 — CU-F bounded Workspace writes and atomic rename (SOURCE COMMITTED; VALIDATION PENDING)

- Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed.
- Regression commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.
- Changed: Workspace text publication rejects UTF-8 payloads above 1 MiB before filesystem mutation, writes through individual os.write calls capped at 65,536 bytes, and checks the active mutation deadline before each write and before file/directory fsync. Move uses Linux renameat2(RENAME_NOREPLACE) or macOS renameatx_np(RENAME_EXCL); the racy check-then-rename fallback is removed.
- Regression coverage added: payload rejection before parent-directory creation; bounded write syscall sizes and deadline-expiry cleanup between chunks; Linux/macOS native exclusive flags; unsupported platform/native symbol/filesystem-capability fail-closed behavior; native destination-conflict handling.
- Local validation: NOT RUN by the agent. No unittest, Ruff, compileall or native macOS/Linux runtime PASS is claimed. Developer-local execution is required.
- Known limitation: deadline checkpoints cannot interrupt a syscall already entered, including fsync; unsupported native/filesystem rename semantics fail closed. Production Workspace mutation remains disabled.
- Suggested local commands:
  python -m unittest tests.test_workspace_publication tests.test_computer_use_workspace_tool_handlers tests.test_process_manager tests.test_computer_use_workspace_operation_store tests.test_computer_use_provider_tool_definitions
  ruff check agent/filesystem.py tests/test_workspace_publication.py agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py tests/test_computer_use_workspace_tool_handlers.py

---

## 2026-12-02 — XPC service product reference correction (NOT YET VALIDATED)

- **Source commit:** `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.
- **Change:** Runner's `OfflineRuntimeService.xpc` product PBXFileReference now uses `explicitFileType = wrapper.xpc-service`, matching the native `com.apple.product-type.xpc-service` target and the developer-observed Xcode-normalized project. The existing target dependency and `Embed XPC Services` phase were not otherwise changed.
- **Evidence motivating change:** the developer's local Xcode project showed `wrapper.xpc-service`; `main` previously declared `wrapper.xpc`. The service target and Runner copy phase were present, but the service bundle was absent from the built app.
- **Local validation:** NOT RUN by the agent. A macOS Debug rebuild and final-bundle path check are required. Follow with strict nested signature verification on the pristine bundle, effective entitlement inspection and read-only XPC handshake.
- **Status:** SOURCE COMMITTED; LOCAL VALIDATION PENDING. This does not claim that embedding or XPC integration now passes. Batch 3 remains PARTIAL/BLOCKED; execution and Registry activation remain disabled.

## 2026-12-02 — CU-F Partial Effect / durable UNKNOWN regression VALIDATED (USER-RUN)

**Revision:** `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` (pulled from `origin/main`).

**Unittest:** the six focused modules covering Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions and both lifespan modules completed **72 tests, OK**. This includes `WorkspaceActionExecutionCancellationTests.test_partial_action_batch_is_durably_unknown_and_never_replayed`.

**Ruff:** targeted check over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, `tests/test_computer_use_provider_tool_definitions.py`, and `tests/test_computer_use_workspace_tool_handlers.py` returned **All checks passed!**

The Runtime Extension state-store and Managed Runtime release-composition messages were emitted as logs; unittest ended with zero failures/errors. This is developer-supplied local evidence for the named modules/files only; it is not full-backend lint, Desktop/Flutter, E2E, syscall interruption, or production acceptance. Production `execute_workspace_action` remains disabled.

## 2026-12-02 — CU-F partial Action-batch UNKNOWN regression added (NOT RUN)

**Source commit:** `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.

**Regression:** `tests/test_computer_use_workspace_tool_handlers.py::WorkspaceActionExecutionCancellationTests.test_partial_action_batch_is_durably_unknown_and_never_replayed`.

**Coverage intent:** an approved two-Action batch completes its first directory-creation effect, then encounters a failure on the second Action. The test checks that the partial directory remains, the second file is not published, reopening the durable Workspace Operation store yields `outcome_unknown`, and retrying the same Tool call is rejected without redispatch.

**Validation status:** NOT RUN locally. The previous user-reported six-module unittest PASS (71 tests) and three-file targeted Ruff PASS predate this test addition and do not validate it. Required local recheck from `backend/`: rerun the established six-module unittest command and run targeted Ruff over `agent/computer_use/workspace_operation_store.py`, `tests/test_computer_use_workspace_operation_store.py`, `tests/test_computer_use_provider_tool_definitions.py`, and `tests/test_computer_use_workspace_tool_handlers.py`. No PASS is claimed for this regression. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS on latest main (USER-RUN)

**Revision:** developer pulled `origin/main` through formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f` and the documentation follow-up commits, then ran validation locally from `backend/`.

**Unittest command:**

```bash
python -m unittest \
  tests.test_computer_use_workspace_tool_handlers \
  tests.test_process_manager \
  tests.test_computer_use_workspace_operation_store \
  tests.test_computer_use_provider_tool_definitions \
  tests.test_main_lifespan_recovery \
  tests.test_main_lifespan
```

**Observed result:** `Ran 71 tests in 1.770s` / `OK`. Runtime Extension state-store and Managed Runtime release-composition messages appeared in output, but unittest reported no failures or errors.

**Targeted Ruff command:**

```bash
ruff check \
  agent/computer_use/workspace_operation_store.py \
  tests/test_computer_use_workspace_operation_store.py \
  tests/test_computer_use_provider_tool_definitions.py
```

**Observed result:** `All checks passed!` — zero findings across the three named files.

**Status/evidence boundary:** this closes the post-formatting six-module regression and targeted Ruff recheck. It is developer-reported local evidence. It does not establish full-backend Ruff, compileall, Desktop/Flutter, E2E, filesystem syscall interruption, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated. Next: partial-effect and persisted UNKNOWN/no-replay regression audit, syscall boundedness/platform semantics review, and Desktop approval-surface local validation.

## 2026-12-02 — CU-F six-module unittest PASS; final Ruff import-spacing correction (REVALIDATION PENDING)

**Developer-local unittest command:** the six-module selection covering Workspace handlers, ProcessManager, Workspace Operation Store, Provider Tool definitions and both startup-lifespan modules.

**Observed result:** 71 tests, `OK`. Runtime Extension state-store and Managed Runtime release-composition messages appeared in output, but unittest reported no failures or errors.

**Targeted Ruff command:** `ruff check agent/computer_use/workspace_operation_store.py tests/test_computer_use_workspace_operation_store.py tests/test_computer_use_provider_tool_definitions.py`.

**Observed result:** one remaining `I001` import-formatting finding in `tests/test_computer_use_workspace_operation_store.py`. Inspection found an extra blank line between the import block and the first module-level function. Removed that whitespace in commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`; no behavior or test logic changed.

**Evidence boundary:** the 71-test PASS was run before this formatting-only commit. Ruff has not yet been rerun after the correction, and the unittest suite has not been rerun on the latest commit. Therefore post-fix validation remains pending; no post-fix Ruff PASS is claimed. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded local regression run FAIL; two focused corrections committed (REVALIDATION PENDING)

**User-run command:** six unittest modules covering Workspace handlers, ProcessManager, Workspace Operation store, Provider Tool definitions and both startup-lifespan modules.

**Observed result:** 71 tests ran; 2 failures (69 passed). Runtime Extension / managed runtime composition messages were emitted as warnings/log output, not reported as additional unittest failures.

1. `test_test_operation_rejects_non_test_paths_and_unbounded_deadlines`: `tests/not_a_test.py` was accepted by `WorkspaceOperationStore.build_test_envelope` because the store accepted both `test_*.py` and `*_test.py`, while the trusted handler accepts only canonical `test_*.py`. Corrected the Store to require the same canonical `test_*.py` filename contract. Source commit: `7253767754927c4dd145f23c165d4a8eb6ff4664`.
2. `test_workspace_execution_tool_requires_only_approved_operation_identity`: its expected Registry names omitted the already-registered fixed-profile `run_workspace_tests` Tool. Updated the expected closed Registry name tuple to include it. Test-only commit: `9459e363c9c796a08bffb03e3d05b8f05a33a22e`.

The supplied 69/71 result is FAIL on the pre-fix tree. The two corrections are committed to `main`; no post-fix tests or lint have been run yet. Re-run the same six-module unittest command after pulling `main`; retain the production Workspace Action execution gate closed until required acceptance evidence is complete.

## 2026-12-02 — CU-F targeted Ruff validation PASS (USER-RUN)

**Command:** `ruff check agent/actions/executor.py agent/actions/models.py agent/computer_use/workspace_tool_handlers.py agent/filesystem.py agent/process_manager.py tests/test_computer_use_workspace_tool_handlers.py tests/test_process_manager.py` (run from `backend/` after `git pull origin main`).

**Result:** `All checks passed!` — all seven targeted CU-F files passed Ruff on the pulled `main` revision `ffea0a2779494604b3db2a1bece28281c5733bdf`. This closes the targeted Ruff recheck only; it is not a full-backend lint claim.

**Related behavioral evidence:** the developer previously reported 16/16 Workspace handler tests and 21/21 ProcessManager tests (37/37 total) on the UTC-corrected revision before the final import-order-only edits. Those unittest suites were not rerun in the latest command, so the 37/37 evidence remains scoped to that earlier revision.

**Status:** targeted Ruff PASS (user-run); focused unittest PASS remains previously user-reported; no broader backend, Desktop Flutter, E2E or production Workspace mutation acceptance is claimed. Production mutation dispatch remains gated pending the remaining CU-F acceptance work.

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

## 2026-12-02 — ADR-080 CU-F Request-scoped Workspace mutation checkpoints (NOT RUN)

**Source:** ActionMutationContext carries the validated Request ID and minimum of Session deadline/execution-lease expiry. ActionExecutor wraps the five allowed filesystem Actions in ProcessManager.run_with_request_mutation_guard. ProcessManager exposes an in-scope deadline checkpoint. FileSystemManager calls it before mutation syscalls for directory-chain mkdir, temporary publication file creation/write, target link publication, delete unlink, rename and directory mkdir.

**Regression source:** backend/tests/test_computer_use_workspace_tool_handlers.py covers cancelled Request admission, deadline expiry between parent-directory opening and temporary-file creation, and explicit gate requiring ProcessManager.

**Implementation commits:** 701efb414f9def887f86bd391162ab4e58333dba, df05c93e09a70c38c7c188491cf7db127f0d799a, d394f424ee23ca506fda43b7f7e5e891988aa07e, 901b7a2010b23b28e7f591fe1fd915ffc934778b, a2be6d6b257bcf4b98e2973ecd4357fedbfa115f, 21d6a85f230e08476e40e80498dedac19667a586, 00c1d4a9212d71b94b25e5d432883e4502536806, 79d644c31c0b3abddb379721c8c8b68ee74f355b. Additional follow-ups: ProcessManager import/docstring `488263756a8248ada5a47f5eb5fe043cf4b52ecd`, `d2aa37f50ef53fe30ba4ee0f6173e2a45636bb3f`; Action model/executor formatting `54d5e90294c54a789252a3b59b7a85110fc04bb4`, `cc1b91ec8bf8a6e6df9606b5cea62f5bd90e94c7`; handler context allowlist decoupling `7c2552595c72665f9e525bfb9033847543dbfd25`; regression timing/import follow-ups `5e26e0e8e2cd674205624734e9c3fa183874c15e`, `98a44f93f7b2ed30b1394f12ad9cb4fc8c46c323`, `ba79f5643ea7e17b79de36a7c191d2f4dc560a08`.

**Commands:** No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed. GitHub Actions is not local validation evidence.

**Limitations:** an in-flight OS syscall cannot be forcibly interrupted. The handler's post-dispatch UNKNOWN fence remains conservative. Production execute_workspace_action remains closed. Validation NOT RUN; no PASS claimed.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group source validation (LOCAL MACOS VALIDATION PENDING)

**Scope:** Personal Team compatibility for the native XPC staging container.

**Source changes:** Runner Debug/Profile/Release and OfflineRuntimeService entitlements now use `$(DEVELOPMENT_TEAM).dev.miladshz.myagent.offline-runtime`. Runner and service Info.plists expose the expanded identifier. A shared Swift helper derives the macOS team-prefixed identifier only from a valid ten-character Team ID; Runner, service and helper use that helper before resolving the container. RunnerTests adds positive and negative identifier regressions.

**External basis:** Apple documents that macOS App Group identifiers in the form `<Developer team identifier>.<group name>` do not require a provisioning profile or Developer Portal registration: https://developer.apple.com/documentation/xcode/accessing-app-group-containers. This form is macOS-specific.

**Commands:** No local Xcode build, XCTest, code-signing, effective-entitlement inspection, App Group container lookup or live XPC test was run in this session. GitHub Actions is not local validation evidence.

**Result:** Source and regression committed; local macOS validation PENDING. Team-bound XPC verification and App Sandbox remain unchanged; `execution_enabled=false` remains invariant. No build/signing/runtime PASS is claimed.

---

## 2026-12-02 — ADR-080 CU-F mutation guard foundation (NOT RUN)

**Source:** backend/agent/process_manager.py adds run_with_request_mutation_guard, validating Request identity/deadline and serializing one bounded callback under the cancellation-latch lock.

**Regression source:** backend/tests/test_process_manager.py adds tests that cancelled and expired admission must not invoke the callback, and cancellation cannot latch between an admitted callback's guard check and completion; later callbacks are rejected.

**Implementation commits:** f6e7a2288620c27a26ab1d130b3b88161f3dcf81, e9ea45836480a59c7b77c2c912d880c7ac3c8b40, 8c4651223713e888fb138133271c7901f46e7a31, deterministic race-test follow-up f4e9e5770dbd4cb66099a53f3dc34939855cb494.

**Commands:** No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed. GitHub Actions is not local validation evidence.

**Result:** Source + regression source committed; validation NOT RUN. The primitive is not yet wired to ActionExecutor/FileSystemManager; production execute_workspace_action remains closed. No PASS is claimed.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate (NOT RUN)

**Source changes:** `workspace_tool_handlers.py`, `agent_container.py`; regression: `test_computer_use_workspace_tool_handlers.py`.

**Implementation commits:** handler gate `88c812bd06fd1fe1d27fc9f3e62eba9ce974c77a`; regression `c754865daf6644fbbf960a0baf124af16198a372`; production composition `16e9731bd448ac44f2fa269aae1b16de4f2fa124`; direct-call regression `d375f44aed54bb3d859095d8a7bd0ed19f1345b8`.

**Commands:** No local unittest, Ruff, compileall, static checks or runtime Workspace mutation was executed in this session. GitHub Actions, if triggered automatically, is not local validation evidence.

**Result:** Source and regression committed. Validation NOT RUN; no PASS is claimed. Production `execute_workspace_action` remains unregistered until synchronous filesystem mutation deadline/cancellation enforcement is implemented and validated.

---

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding (NOT RUN)

**Scope:** Bind synchronous ActionExecutor dispatch to the owning Request's ProcessManager context so request cancellation can terminate registered child process groups and prevent a post-cancellation spawn.

**Regression source:** `backend/tests/test_computer_use_workspace_tool_handlers.py::WorkspaceActionExecutionCancellationTests.test_action_executor_processes_inherit_request_cancellation_identity`.

**Commands:** NOT RUN in this session. No local unittest, Ruff, compileall, type/static checks or runtime Workspace operation was executed.

**Result:** SOURCE + REGRESSION SOURCE COMMITTED; VALIDATION NOT RUN. No PASS is claimed. This does not forcibly interrupt an already-running synchronous filesystem syscall; ambiguous post-dispatch outcomes remain UNKNOWN. The broader CU-F ActionExecutor hard-interruption/deadline acceptance gap remains open.

---

## 2026-12-02 — Managed CPython resolver regression fixture syntax correction (SOURCE INSPECTION; LOCAL VALIDATION PENDING)

**Finding:** Direct inspection of the current committed test source found literal `\\n` escape sequences embedded in the Python expression that builds the `asset` string, making the test module syntactically invalid.

**Correction:** Replaced those literal escapes with normal Python line breaks in `backend/tests/test_diffusers_offline_runtime_installer.py` (commit `c9865b97723436e91213297ca84171035712e2de`).

**Validation:** No local Python compile, unittest, Ruff, macOS build or XPC test was run in this environment. This is a source-inspection correction only; validation remains pending.

**Status:** SOURCE FIX COMMITTED; LOCAL VALIDATION PENDING.

---

## 2026-12-02 — macOS conditional signing-key correction (SOURCE; LOCAL VALIDATION REQUIRED)

Re-inspection of the current `main` project blob found three unquoted `CODE_SIGN_IDENTITY[sdk=macosx*]` keys, despite the earlier parser-fix note. All three are now quoted as OpenStep property-list keys. The latest developer-local `xcodebuild` attempt failed while loading `Runner.xcodeproj`; no Debug build or app bundle was produced. The reported `plutil -lint` error at the leading OpenStep comment is not, by itself, conclusive evidence about Xcode's project parser. Re-run `xcodebuild -list` for the project and workspace before attempting the Debug build. No local PASS is claimed.

**Source inspection:** exactly three conditional signing keys are quoted in `desktop/macos/Runner.xcodeproj/project.pbxproj`.

**Pending developer-local validation:** project/workspace scheme discovery, then Debug build and signed-bundle inspection.

## 2026-12-02 — macOS Xcode project parser and scheme discovery (DEVELOPER-LOCAL PASS)

**Developer commands (run from `desktop/` after pulling the project-file correction):**

- `plutil -lint macos/Runner.xcodeproj/project.pbxproj` — PASS (`OK`).
- `xcodebuild -list -project macos/Runner.xcodeproj` — PASS; Xcode resolved the package graph, listed the Runner project, and discovered the `Runner` scheme plus `OfflineRuntimeService`, `OfflineRuntimeWorker`, and `OfflineRuntimeClient` targets.
- `xcodebuild -list -workspace macos/Runner.xcworkspace` — PASS; Xcode resolved the workspace package graph and discovered the `Runner` scheme and offline-runtime schemes.

**Result:** The previously malformed OpenStep project file now parses, and both project and workspace scheme discovery succeed on the developer's Mac. This is not a build/signing result. The Debug build, provisioning profile creation, effective entitlement inspection, signed bundle verification and live XPC tests remain pending.

**Next validation:** Run the documented Debug `xcodebuild` command with `-allowProvisioningUpdates` from `desktop/`; capture the complete result before claiming build or signing success.

## 2026-12-02 — macOS Xcode project conditional-key parser failure and source correction (LOCAL VALIDATION PENDING)

**Developer evidence on the pre-fix main revision:** From `desktop/`, `pl < "$PROJECT"` reported `Expected ';' or '=' after key at line 680`, with the failing key `CODE_SIGN_IDENTITY[sdk=macosx*]`. `plutil -lint` and `xcodebuild -list -project macos/Runner.xcodeproj` consequently could not parse/list the project. The developer confirmed `git rev-parse HEAD:desktop/macos/Runner.xcodeproj/project.pbxproj` and `git hash-object` matched at `88f43dfd4ce2d2305694ab6a6d81a5d9ec82255c`; this was not a local uncommitted project-file divergence.

**Source correction:** Quoted all three occurrences of the macOS-SDK-qualified conditional signing build-setting key as an OpenStep property-list string. Added explicit project syntax and validation guidance to `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

**Not run after correction:** `plutil -lint`, `xcodebuild -list`, Xcode build, signing/provisioning, XCTest or live XPC. The correction is committed source only until developer-local macOS validation is reported.

**Status:** LOCAL VALIDATION PENDING. No PASS is claimed.

## 2026-12-02 — ADR-080 CU-F Desktop Workspace approval UI (NOT RUN)

**Scope:** Separate Flutter approval surface and authenticated transport for the existing Workspace Operation list/decision API.

**Source changes:** Added WorkspaceOperationService for the POST list and exact-digest decision endpoints. Added a dedicated Workspace approval card and separate ConversationTimeline collection, without reusing the Computer Use application Operation card. The UI displays immutable intent, bounded Action descriptions or fixed pytest target, deadline and status. Decision responses are identity/digest/status checked. Approval does not trigger execution.

**Regression source:** desktop/test/workspace_operation_service_test.dart; desktop/test/widgets/workspace_operation_approval_test.dart.

**Commands:** NOT RUN by explicit user instruction. No flutter test, dart format, flutter analyze, build, runtime, Backend integration or E2E command was executed.

**Result:** SOURCE + REGRESSION SOURCE COMMITTED; VALIDATION NOT RUN. No PASS is claimed. CU-F remains in progress; ActionExecutor hard-interruption remains open.

---

## 2026-12-02 — Bundled CPython resolver source validation status (NOT RUN)

**Change:** Frozen Diffusers installation now resolves the pinned app-bundled CPython 3.14.10 executable and verifies its exact provenance and path/file properties before creating the managed venv. Source checkout retains the current interpreter.

**Regression source:** `backend/tests/test_diffusers_offline_runtime_installer.py` includes four resolver tests outside the CPython-3.14-only integration-test class.

**Not run:** `python -m unittest backend.tests.test_diffusers_offline_runtime_installer`, Ruff, packaged macOS/Xcode validation, runtime provenance verification against an actual built .app, and offline install/XPC execution. The current tool environment does not contain the checked-out repository or the macOS build. No PASS is claimed.

**Status:** Source committed; validation pending. Existing `sandbox-exec` SIGABRT, XPC Worker execution/output transfer and activation/security gates remain unchanged.

---

## 2026-12-02 — macOS signing identity and provisioning follow-up (LOCAL REVALIDATION PENDING)

**Developer command:** `flutter clean`, `flutter pub get`, `flutter build macos --debug`.

**Observed:** Flutter clean and dependency resolution completed. Xcode failed because OfflineRuntimeWorker and OfflineRuntimeClient requested a `Mac Development` certificate although the developer's keychain contains an `Apple Development` certificate for Team `UL76FDY7R2`. Runner and OfflineRuntimeService provisioning profiles were also unavailable; the Flutter-driven xcodebuild invocation did not pass `-allowProvisioningUpdates`.

**Source correction:** Added a macOS-SDK-qualified `CODE_SIGN_IDENTITY` at project scope, retaining the configured Apple Development identity. Documented direct xcodebuild invocation with automatic provisioning permission. No entitlements, App Group identifiers, peer-signature checks or execution gates were weakened.

**Not run after change:** macOS Xcode build, codesign verification, provisioning/profile inspection, nested entitlement inspection, XCTest or live XPC. No PASS is claimed; developer-local revalidation is required.

## 2026-12-02 — RequestStateManager lint remediation (LOCAL REVALIDATION PENDING)

**Developer evidence before this source-only lint cleanup:**
- `python -m unittest tests.test_request_state_recovery -v`: 8 tests, all passed.
- `ruff check agent/core/request_state.py tests/test_request_state_recovery.py`: failed with 28 findings (import order, Callable import location, ClassVar annotation, broad exception lint, SIM114, FURB162, and UP017).

**Changes:** Import ordering/type annotations/status-branch cleanup; UTC alias suggestions are locally suppressed to retain Python 3.10 compatibility; BLE001 is locally justified at persistence and injected-callback boundaries. The FURB162 rewrite was intentionally not applied because the explicit trailing-Z normalization preserves Python 3.10 compatibility.

**Not run after this commit:** Ruff, RequestStateRecovery unittest, broader backend tests, macOS Xcode build, code-signing/provisioning verification or live XPC.

**Status:** Source remediation committed; local revalidation required. The earlier 8/8 result predates these edits and is not post-change validation evidence.

## 2026-12-02 — macOS signing inheritance and terminal reconciliation regression (SOURCE; LOCAL VALIDATION PENDING)

**Changes:** Project-level Xcode signing resolves one developer-configured Team ID and Apple Development identity for Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient. The local Team override is ignored by Git. Request terminal reconciliation skips well-formed ordinary Requests and nonterminal Computer Use Requests instead of logging expected states as identity mismatches.

**Regression source:** `backend/tests/test_request_state_recovery.py::test_terminal_reconciliation_skips_ordinary_and_nonterminal_requests`.

**Not run:** macOS Xcode/Flutter build, code-signing/provisioning verification, live App Group container access, XPC connection, embedded Worker signature probe, backend unittest, Ruff or compileall. The developer confirmed that the App Groups capability is visible and enabled in Xcode; this is not a signed-build validation result.

**Status:** Source committed; local validation required. Offline Runtime execution remains disabled.

## 2026-12-02 — Batch 3 chunked wheel transfer and digest verification (LINUX HARNESS PASS; MACOS XPC NOT RUN)

**Scope:** Seven-field Worker request with bounded wheel descriptors, streaming SHA-256, sequential chunk writes, exact stage inventory verification, no-follow file creation and XPC Runner client validation.

**Commands executed in the Linux container:**
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeSHA256.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift — exit 0.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeSHA256.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift /tmp/main.swift -o /tmp/stage-wheel-tests && /tmp/stage-wheel-tests — exit 0; 14 StageStore XCTest cases, 0 failures; a separate protocol XCTest harness ran 3 wheel-descriptor validation cases, 0 failures (17 cases total). Coverage includes SHA-256 known vectors/streaming updates, exact wheel chunk offsets, final digest verification, invalid offsets, digest mismatch, symlink rejection, unexpected stage entries, oversized chunks, ownership markers, cleanup, stage limits, invalid descriptor sizes/digests and unsorted inventories.
- swiftc -typecheck with local NSXPC stubs for Runner XPC client source-equivalent — exit 0.
- swiftc -frontend -parse for service, Worker, StageStore, SHA and Runner client source-equivalent files — exit 0.
- Repository source inspection: RunnerTests contains 55 uniquely named test methods; Xcode project membership includes StageStore and SHA in Service/RunnerTests and shared WorkerProtocol in Runner.

**NOT RUN:** macOS Xcode build, XCTest on macOS, CryptoKit/NSXPC/Security.framework target type-check/link, App Group provisioning, signed service/worker bundle verification, live XPC wheel transfer, CPython execution, network denial, filesystem confinement or Backend integration.

**Result:** Stage creation, wheel chunking, SHA-256 and inventory checks PASS in the Linux Swift harness. This does not establish macOS XPC behavior or production sandbox enforcement. Package execution remains BLOCKED.

---

## 2026-12-02 — Batch 3 App Group stage ownership/cleanup validation (LINUX HARNESS PASS; MACOS XPC NOT RUN)

**Scope:** Bundle-fingerprint-bound request schema, App Group stage creation, exact owner marker, no-follow directory/file operations, bounded recursive cleanup, and XPC Runner request/response source.

**Commands executed in the Linux container:**
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift — exit 0.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/OfflineRuntimeStageStore.swift /tmp/StageStoreTests.swift /tmp/main.swift -o /tmp/stage-store-tests && /tmp/stage-store-tests — exit 0; XCTest harness executed 9 cases with 0 failures. Cases cover private stage creation/owner verification, duplicate rejection, symlinked container/staging-root rejection, tampered marker rejection, invalid request rejection before writes, mismatch-safe discard, recursive cleanup without following symlinks, active-stage limit, retention of the owner marker when bounded cleanup aborts, and rejection of symlinked or group/world-writable App Group roots.
- swiftc -frontend -parse /tmp/RunnerClient.swift /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeStageStore.swift /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0 for source-equivalent Swift files.
- Repository source inspection: RunnerTests contains 50 uniquely named test methods; Xcode project source membership includes StageStore in the service and test targets and the shared protocol in Runner.

**NOT RUN:** macOS Xcode build, XCTest on macOS, Security.framework type-check/link, App Group provisioning, signed service/worker bundle verification, live XPC prepare/discard, wheel transfer, CPython execution, network denial, filesystem confinement or Backend integration.

**Result:** StageStore POSIX behavior and protocol validation PASS in the Linux harness. This does not establish App Group container ACLs, macOS XPC semantics or production sandbox enforcement. Package execution remains BLOCKED.

---

## 2026-12-02 — Batch 3 Worker probe hardening follow-up (LINUX SOURCE CHECKS PASS; MACOS VALIDATION NOT RUN)

**Scope:** Reject symlinked service bundle subdirectories, bound probe stdout to 513 bytes, and verify capability decoding allows worker readiness without execution authorization.

**Commands executed:**
- swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeWorker.swift /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0 for source-equivalent files.
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift — exit 0.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/worker-batch3-check && /tmp/worker-batch3-check — exit 0; output: worker protocol, probe and signing policy checks passed.
- Repository source inspection counted 41 RunnerTests test methods with no duplicate method names.

**NOT RUN:** macOS Security.framework type-check/link, Xcode build, XCTest, live signed XPC, actual inherited sandbox enforcement, network denial, filesystem confinement, App Group provisioning, Backend integration or wheel installation.

**Result:** Linux parser/type-check and direct harness PASS for source-equivalent copies. macOS integration and package execution remain BLOCKED.

---

## 2026-12-02 — Batch 3 bounded Worker runtime entitlement probe (LINUX SOURCE CHECKS PASS; MACOS RUNTIME NOT RUN)

**Scope:** Worker runtime entitlement self-probe, strict XPC-side probe-response decoder, fixed-path child launch and RunnerTests regression source.

**Commands executed in the Linux container:**
- swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeWorker.swift /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0 for source-equivalent files.
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift — exit 0 for representative request and signing/probe XCTest source.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/worker-probe-check && /tmp/worker-probe-check — exit 0; output: worker runtime probe checks passed. The harness accepted the expected sandbox/inheritance/no-network response and rejected missing sandbox, network-enabled and oversized probe payloads.

**Repository source inspection:** The service invokes only the embedded executable at the fixed Executables path, with one fixed probe argument and a minimal environment. Static signature verification precedes launch. Probe response is bounded and exact-key validated. The service still reports execution_enabled=false and exposes no installation command.

**NOT RUN:** macOS Security.framework type-check/link, Xcode build, XCTest, signed nested bundle verification, live XPC, actual child launch, inherited sandbox policy enforcement, network denial, filesystem confinement, App Group provisioning, Backend integration or wheel installation.

**Result:** Linux source-equivalent parser/type-check and direct probe harness PASS. No macOS runtime or isolation PASS is claimed. Installation/Registry activation remain BLOCKED.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease source change (VALIDATION NOT RUN)

**Scope:** Workspace Operation claim ownership, lease-bounded terminal transitions, lease-aware recovery, public projection privacy and Backend lifespan recovery wiring.

**Source changes:** Claims mint an opaque fixed-duration Lease bounded by the envelope deadline and 300 seconds. Only the matching unexpired Lease can finish or explicitly mark UNKNOWN. Public get/list projections omit the token. Startup recovery converts expired leases and legacy lease-less executing records to UNKNOWN without replay. Regression source was added for active lease retention, expiry, stale owner rejection, token privacy and startup ordering.

**Commands/tests:** NOT RUN by explicit user instruction. No unittest, lint, formatting, compile/static check, build, runtime or integration command was executed.

**Result:** SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN. No PASS is claimed. ActionExecutor/ProcessManager dispatch and Desktop approval integration remain incomplete; Workspace execution remains disabled.

---

## 2026-12-02 — Batch 3 Worker static signature policy validation (LINUX SOURCE CHECKS PASS; SECURITY FRAMEWORK NOT TYPE-CHECKED)

**Scope:** Shared Worker signing-metadata allowlist, XPC service fixed-path static signature verifier, Xcode source membership, and RunnerTests regression source.

**Commands executed in the Linux container:**
- swiftc -frontend -parse /tmp/OfflineRuntimeWorkerProtocol.swift — exit 0.
- swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift — exit 0; request and signing-policy XCTest source-equivalent cases type-checked.
- swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/signing-policy-check && /tmp/signing-policy-check — exit 0; output: worker signing policy checks passed. The harness accepted the exact worker identity/team and sandbox/inherit entitlements, and rejected network entitlement, extra filesystem exception entitlement, wrong identifier and missing inheritance.
- swiftc -frontend -parse /tmp/OfflineRuntimeService.swift — exit 0 for a source-equivalent service file. This checks Swift syntax only.

**Repository source inspection:** The Xcode project now compiles the shared protocol/policy helper into the XPC service target as well as the Worker and RunnerTests targets. The service uses a fixed embedded executable path and strict code-signing requirement; capability flags remain disabled.

**NOT RUN:** macOS Security.framework type-check/link, xcodebuild, XCTest, signed app build, nested signature verification on an actual bundle, App Group provisioning, effective sandbox inspection, live XPC, worker launch, network denial, filesystem confinement, Backend integration or wheel installation.

**Result:** Linux source-equivalent syntax/type-check and direct policy harness PASS. Static policy tests do not validate Security.framework behavior or effective inherited sandbox. Worker execution and Diffusers installation remain BLOCKED.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation focused regression validation (PASS; developer-local)

**Scope:** Provider Tool schema and Workspace Operation Store contract/locking regressions.

**Developer-reported command (run from `backend/`):**
```bash
../.venv/bin/python -m unittest \
  tests.test_computer_use_provider_tool_definitions \
  tests.test_computer_use_workspace_operation_store -v
```

**Observed result:** **20 tests passed** (`Ran 20 tests in 0.166s — OK`). This includes closed Provider Tool schema checks, canonical per-Action parameter validation, digest-bound proposal/approval/claim behavior, interrupted-claim handling, cross-process claim exclusion, and creation of a regular non-symlink lock file.

**Evidence boundary:** Exact terminal output was supplied by the developer; the assistant did not execute local tests. This confirms only the two named unittest modules on the developer's checked-out source. Ruff, compileall, broader Backend tests, Desktop/Xcode tests, live Provider calls, Workspace mutation and ProcessManager execution were not run or implied.

**Status:** Focused CU-F Provider schema and Workspace Operation Store unittest validation PASS. Wider CU-F completion and end-to-end acceptance are not claimed; Workspace execution Tools remain unavailable.

---

## 2026-12-02 — Batch 3 bounded Worker protocol v1 source validation (LINUX STATIC/HARNESS PASS; XCODE/XCTEST NOT RUN)

**Scope:** `desktop/macos/OfflineRuntimeWorker/OfflineRuntimeWorkerProtocol.swift` and the corresponding RunnerTests regression source.

**Commands executed in the Linux container:**
- `swiftc -frontend -parse /tmp/OfflineRuntimeWorkerProtocol.swift` — exit 0; protocol source syntax parsed.
- `swiftc -typecheck /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/WorkerProtocolTests.swift` — exit 0; representative XCTest regression source type-checked against the protocol API.
- `swiftc /tmp/OfflineRuntimeWorkerProtocol.swift /tmp/main.swift -o /tmp/protocol-check && /tmp/protocol-check` — exit 0; output: `worker protocol checks passed`. The executable harness exercised a valid install request, invalid stage ID, path-bearing wheel name, duplicate wheel, zero timeout, unknown field, unknown command, accepted bounded identity probe and rejected arbitrary invocation.

**NOT RUN:** XCTest, macOS Swift framework type-check/link, `xcodebuild`, code signing, nested worker signature/effective-entitlement verification, App Group provisioning, live XPC dispatch, cancellation/timeout lifecycle, network denial, filesystem confinement, Backend integration or wheel installation.

**Result:** protocol parser/type-check and direct Linux harness PASS for the tested source copies. This does not establish worker dispatch, inherited sandbox behavior or macOS integration. Worker execution and Diffusers installation remain BLOCKED.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction (SOURCE INSPECTION; VALIDATION NOT RUN)

**Scope:** `WorkspaceOperationStore._exclusive_lock` and its lock-file regression source.

**Source change:** The context manager now enters the existing per-instance `threading.RLock` before acquiring the persistent OS lock. The previous implementation recursively invoked `_exclusive_lock` and could not reach the OS-lock acquisition block. Regression source checks creation of a regular, non-symlink lock file after a ledger transaction.

**Commands/tests:** NOT RUN by explicit user instruction. No unit tests, lint, formatting, compile/static checks, build, runtime operation or integration test was executed.

**Result:** SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN. No PASS or runtime correctness claim is made. Workspace mutation and ProcessManager execution remain unavailable.


## 2026-12-02 — Batch 3 worker target wiring and protocol validation (LOCAL STATIC CHECKS PASS; XCODE/XCTEST NOT RUN)

**Scope:** `OfflineRuntimeWorker` command-line target, worker entrypoint, shared protocol helper, inherited-sandbox entitlements, Xcode dependency/embed wiring and RunnerTests regression source.

**Repository source inspection:**
- Worker target is a command-line tool and a build dependency of `OfflineRuntimeService`.
- The service embeds the worker exactly once in its Executables copy-files phase with `CodeSignOnCopy`.
- `OfflineRuntimeWorkerProtocol.swift` is compiled by both the worker and RunnerTests targets.
- RunnerTests contains one `RunnerTests` class and 27 uniquely named test methods, including two worker-protocol regressions.
- Worker entitlements declare App Sandbox and `com.apple.security.inherit` only.
- Service remains fail-closed and advertises `worker_ready=false`, `execution_enabled=false`.

**Local commands executed against source-equivalent copies of the fetched repository files:**
- `swiftc -frontend -parse /tmp/batch3-worker-validation/OfflineRuntimeWorker.swift /tmp/batch3-worker-validation/OfflineRuntimeWorkerProtocol.swift` — exit 0. Swift syntax parsing passed. An initial attempt exposed a top-level expression in a non-`main.swift` file; the entrypoint was corrected to explicit `@main` and the parse was rerun successfully.
- `swiftc /tmp/batch3-worker-validation/OfflineRuntimeWorkerProtocol.swift /tmp/batch3-worker-validation/ProtocolCheck.swift -o /tmp/batch3-worker-validation/protocol-check && /tmp/batch3-worker-validation/protocol-check` — exit 0; output: `worker protocol checks passed; response bytes=109`. This exercised the accepted identity probe, response fields/size and four rejected invocation forms on Linux.
- `plutil -lint /tmp/batch3-worker-validation/OfflineRuntimeWorker.entitlements` — `OK`.

**NOT RUN:** Xcode `xcodebuild`, macOS Swift framework type-check/link, XCTest, actual target build, nested code-sign verification, effective entitlement inspection, App Group provisioning, live XPC launch, worker execution inside inherited sandbox, network denial, filesystem confinement, Backend integration or wheel installation.

**Result:** local Swift parser/protocol-helper/plist checks PASS for the tested copies only. This is not an Xcode/macOS integration PASS and does not establish that the worker is correctly signed or launched. Worker execution and Diffusers installation remain BLOCKED.


## 2026-12-02 — Batch 3 inherited worker target source inspection (NO LOCAL VALIDATION)

**Scope:** New `OfflineRuntimeWorker` command-line target, worker source/entitlements, shared protocol helper, RunnerTests regression source, Xcode dependency and embedding references.

**Repository source inspection:**
- Worker target is declared as `com.apple.product-type.tool` and is a build dependency of `OfflineRuntimeService`.
- The service has one worker copy-files phase targeting the Executables directory; the embedded product is configured with `CodeSignOnCopy`.
- Worker entitlement source contains App Sandbox and `com.apple.security.inherit` only; no network-client/server or user-selected-file entitlement is declared.
- `OfflineRuntimeWorkerProtocol` accepts exactly `--protocol-version`, emits a fixed protocol-v1 JSON identity response bounded to 512 bytes with `execution_enabled:false`, and rejects other argument shapes.
- RunnerTests now contains regression source for the accepted probe/response and rejected install/path/extra-argument forms.
- Service source remains unchanged: it does not launch or verify the worker and continues to advertise `worker_ready=false`, `execution_enabled=false`.

**Commands/tests:** No local command was executed for this slice. `xcodebuild`, Swift compilation/type checking, XCTest, code-sign verification, effective-entitlement inspection, nested-code verification, App Group provisioning, live XPC, network denial, filesystem confinement, worker launch and Backend tests were NOT RUN.

**Result:** SOURCE INSPECTION ONLY; regression source exists but is NOT RUN. No validation PASS is claimed. Worker execution and Diffusers installation remain BLOCKED.


## 2026-12-02 — XPC regression source integrity review (SOURCE INSPECTION ONLY)

`desktop/macos/RunnerTests/RunnerTests.swift` was restored to one `RunnerTests` declaration after a malformed duplicate insertion, and the two distinct worker/staging negative cases now have unique method names. Source inspection confirms one test class and unique test method identifiers. XCTest was NOT run; this is not a test PASS.

---

## 2026-12-02 — XPC client final source recheck after capability schema reconciliation

The Runner decoder now requires the service's typed `staging_available` field and rejects worker/execution readiness when the App Group staging root is unavailable. The final source recheck also confirmed the XPC client type is syntactically complete.

- `swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeXPCClient.swift`: exit 0.
- `plutil -lint` for Runner Release, Runner Debug/Profile, OfflineRuntimeService entitlements, Runner Info.plist and service Info.plist: all returned `OK`.

These checks are parser/serialization checks only. XCTest, macOS type checking/build, signing, App Group provisioning, effective entitlements, live XPC, worker execution and Backend integration remain NOT RUN.

---

## 2026-12-02 — Batch 3 XPC/App Group capability decoder consistency (LINUX STATIC CHECKS ONLY)

**Scope:** Current XPC service App Group capability response, Runner typed decoder, and App Sandbox/App Group entitlement and Info.plist structure.

**Commands executed against source-equivalent files copied to the Linux validation container:**
- `swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeXPCClient.swift`
  - Result: exit 0. Swift syntax parsing passed for the service and Runner client. This is parser-only; macOS frameworks were not type-checked or linked.
- `plutil -lint /tmp/Runner-Release.entitlements /tmp/Runner-DebugProfile.entitlements /tmp/OfflineRuntimeService.entitlements /tmp/OfflineRuntimeService-Info.plist /tmp/Runner-Info.plist`
  - Result: all five plist/entitlement files returned `OK`.

**NOT RUN:** XCTest, macOS `xcodebuild`, code-sign verification, App Group provisioning, effective entitlement inspection, live XPC handshake, network-denial/filesystem-confinement tests, worker launch, Backend integration or wheel installation.

**Result:** static syntax/plist checks PASS only. Native integration remains NOT VALIDATED; the service advertises no worker and no execution. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — Batch 3 App Group capability source update (NOT LOCALLY VALIDATED)

**Scope:** Dedicated App Group entitlements for Runner Debug/Profile/Release and OfflineRuntimeService; XPC capability schema extension; project target-list correction; native decoder regression source.

**Changed files:**
- `desktop/macos/Runner/DebugProfile.entitlements`
- `desktop/macos/Runner/Release.entitlements`
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.entitlements`
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift`
- `desktop/macos/Runner/OfflineRuntimeXPCClient.swift`
- `desktop/macos/RunnerTests/RunnerTests.swift` (including missing-stage and worker-without-stage regression cases)
- `desktop/macos/Runner.xcodeproj/project.pbxproj`

**Repository source inspection:**
- Confirmed Runner Debug/Profile and Release entitlement files both declare the same App Group as the XPC service.
- Confirmed the XPC service entitlement file contains App Sandbox and the App Group only; it does not declare network-client/server or user-selected-file entitlements.
- Confirmed the capability payload includes a typed `staging_available` field and the Runner decoder requires it; the decoder also rejects a ready worker when staging is unavailable.
- Confirmed the Xcode project target array contains one OfflineRuntimeService entry after correction.

**Commands/tests:** No local shell command, Swift compiler, XCTest, Ruff, compileall, Xcode build, signing, entitlement inspection or live XPC test was executed for this slice. These are source-inspection findings only, not a validation PASS.

**External prerequisite:** The App Group `group.dev.miladshz.myagent.offline-runtime` must be registered and enabled for the signing Team/provisioning profile. This cannot be established from repository source.

**Status:** SOURCE COMMITTED; VALIDATION NOT RUN. Worker execution remains disabled; Batch 3 and Diffusers installation remain PARTIAL/BLOCKED.

---

## 2026-12-02 — Batch 3 native XPC service foundation (PARTIAL SOURCE CHECKS)

**Scope:** Xcode XPC service target/embedding, App-Sandbox-only service entitlements, reciprocal code-signing requirement construction, Runner capability client and v1 response decoder.

**Changed files:**
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.swift`
- `desktop/macos/OfflineRuntimeService/Info.plist`
- `desktop/macos/OfflineRuntimeService/OfflineRuntimeService.entitlements`
- `desktop/macos/Runner/OfflineRuntimeXPCClient.swift`
- `desktop/macos/Runner/Info.plist`
- `desktop/macos/Runner.xcodeproj/project.pbxproj`
- `desktop/macos/RunnerTests/RunnerTests.swift`

**Source checks executed in Linux container:**
- Command: `swiftc -frontend -parse /tmp/OfflineRuntimeService.swift /tmp/OfflineRuntimeXPCClient.swift`
- Result: exit 0; Swift syntax parse succeeded. This is parse-only and does not type-check macOS frameworks or validate XPC APIs at link/runtime.
- Command: `plutil -lint /tmp/OfflineRuntimeService-Info.plist`
- Result: `OK`.

**NOT RUN:** Xcode/macOS type-check and build, XCTest, effective entitlement inspection, code-sign verification, live XPC handshake, network denial, App Group confinement, inherited worker launch, Backend integration, real wheelhouse install. No installation/Registry activation/MPS inference is claimed.

**Result:** source foundation committed; validation PARTIAL. Batch 3 remains PARTIAL/BLOCKED because the service has no worker and explicitly disables execution.

---

## 2026-12-02 — CPython install-only runtime candidate: developer-local validation evidence (USER-SUPPLIED; PACKAGING PENDING)

**Artifact:** Python Build Standalone immutable release `20261124`, GIL-enabled CPython 3.14.10 ARM64 `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27,090,882` bytes. Local SHA-256 reported by the developer: `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`, matching the publisher digest.

**Developer-reported commands/evidence:** archive listing/link audit; `file`, `lipo -archs`, `otool -L`, `otool -l`, `codesign`; CPython smoke test with `-I -S`; standard/native module imports; venv/pip bootstrap; copy runtime to a different directory and repeat interpreter/venv/pip tests.

**Results reported:** 1,736 archive entries, 69,952,055 expanded bytes, 9 symlinks, no hardlinks; symlink scan reported no escape or missing target. Mach-O files reported arm64 and minimum macOS 11.0. Core imports, `venv`, pip 26.3 and relocation passed. The executable's upstream signature was ad-hoc, so final app signing remains required. Shell prompt emitted an unrelated `RPROMPT` unset-parameter message after the successful test output.

**Interpretation:** basic relocatable CPython runtime candidate validation PASS based on developer-provided local output. This is not assistant-executed validation and does not prove complete archive safety, full dependency closure, license/SBOM completeness, XPC/App Sandbox behavior, final signing, or package installation. No repository tests, Xcode build, packaging, XPC launch, Registry activation or MPS inference were performed/claimed.

**Decision:** supersede the full archive as acquisition candidate with the exact install-only asset above. Keep compliance audit, packaging and XPC implementation gates open. Diffusers installation remains BLOCKED.

---

## 2026-12-02 — Conversation-owned execution metadata routing initial validation (PARTIAL; developer-local)

**Scope:** RequestWorker propagation of Conversation ownership to ExecutionEngine, transient execution context isolation, and preservation of ProjectContext behavior for requests without a Conversation ID.

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_request_worker_context_scope \
  tests.test_execution_engine_context -v

.venv/bin/ruff check \
  agent/execution/execution_engine.py \
  agent/execution/request_worker.py \
  tests/test_execution_engine_context.py \
  tests/test_request_worker_context_scope.py
```

**Observed results:**
- unittest: **8 tests passed** (including the two new RequestWorker ownership-routing tests, the Engine no-ProjectContext-access regression, and existing ProjectContext isolation/deletion/response-only tests).
- Ruff: **FAILED with 13 findings**. Findings included import sorting (I001), datetime.UTC modernization (UP017), built-in TimeoutError (UP041), broad exception catches (BLE001), and mutable test class attribute (RUF012).

**Follow-up source commits:** RequestWorker Ruff cleanup `a866af9f5193a12bdf3d6c3f9fc6db317b6bcd72`; test fixture ClassVar annotation `f7b1005034dbb5c90005ab37e3492a6d9a2d3876`. The broad exception boundaries are intentionally retained for fail-closed admission, terminalization, and best-effort cancellation cleanup, with explicit BLE001 rationale annotations.

**Evidence boundary:** Developer-supplied terminal output; the assistant did not run local tests or Ruff. The 8 behavioral tests passed on the pre-lint-cleanup source. Re-run both commands against the latest `main` source before acceptance.

**Status:** Behavioral tests PASS on prior source snapshot; overall validation PARTIAL. Ruff revalidation and behavioral rerun after lint-only follow-ups are pending. No end-to-end/live Provider validation is claimed.

---

## 2026-12-02 — ADR-080 CU-E implementation completion review (NOT RUN)

**Scope:** Fixed CU-E requirements in ADR-080 and the amendments frozen by docs/roadmap/CURRENT_PHASE.md.

**Review:** Source inspection covered the eight normative CU-E items: durable digest-bound Operation feedback; Request/Session lifecycle and deadline/cancellation fences; same-Provider/Model RequestWorker continuation; bounded canonical data-only feedback; atomic Request-fenced idempotency claim; normal final-response/Tool-call continuation with separate approval for new UI mutations; fail-closed terminal/stale/unresolved states; and Request-fenced, Session-CAS ApprovalDecided(rejected) feedback. The applicable fixed-scope admission, startup recovery, terminal reconciliation and cleanup-retry implementations were also reviewed. No remaining code implementation item within the locked scope was identified.

**Commands/tests:** NOT RUN. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker dispatch, Computer Use operations, macOS/TCC or E2E validation were executed in this review.

**Result:** CU-E code implementation is complete for the fixed single-batch scope. Tests and validation were NOT RUN. No PASS or correctness claim is made. This does not establish full ADR-080 end-to-end acceptance.

---

## 2026-12-02 — ADR-080 CU-E feedback event domain validation (NOT RUN)

**Scope:** `TaskRunner._find_latest_durable_feedback_event` and its shared live-resume/startup-recovery callers.

**Change:** Candidate event fields are now checked against their canonical semantic domains before selection. `OperationVerified`/`Reconciled` require `operation_status` to be exactly `succeeded` or `failed`; `ApprovalDecided` requires `decision` to be exactly `approved` or `rejected`. This prevents invalid older candidates from being masked by a valid later event.

**Regression source added:** `backend/tests/test_task_runner_computer_use_feedback_recovery.py` covers both malformed event domains in live feedback resume and an invalid startup candidate preceding a valid tail event.

**Commands/tests:** No local pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime operations were executed in this session. No PASS is claimed.

**Status:** Source and regression committed on `main`; validation NOT RUN. CU-E remains PARTIAL.

Source commit: `c2152060251a341126240c9d14488dfc09e5edb3`.
Regression commit: `fa6fff7b3d1ca73700784995f1bfb830980de670`.

---

## 2026-12-02 — Project/Conversation context deletion lifecycle validation (PARTIAL PASS; developer-local)

**Scope:** project-context cache invalidation on deletion, stale-write fencing, Conversation deletion isolation, and focused Project API regression coverage.

**Developer-supplied command results:**
- `.venv/bin/python -m unittest tests.test_execution_engine_context tests.test_conversation_store -v`: **PASS**, 15 tests.
- `.venv/bin/python -m pytest tests/test_project_api_mutations.py -q`: **PASS**, 2 tests.
- Ruff on the five changed Python files: **FAIL**, 4 findings — UP017 in `agent/context/project_context.py`, I001 and two TRY004 findings in `api/project.py`.

**Source follow-up on main:** fixed the Ruff findings by using `datetime.UTC`, sorting the imports, and raising `TypeError` for invalid object types. Source commits: `c0a1d7380bc7fe0823a538977b69db1a2c3ace4a` and `9bd8deb75627f5fe03b5345ffe914e41f6dbfb5e`.

**Validation boundary:** the successful 15 unittest and 2 pytest results are user-supplied local output from before the Ruff-only source follow-up. Ruff has **not yet been rerun** after those fixes, and the tests have not been rerun against the latest main commits. No assistant-side test execution is claimed.

**Status:** focused behavioral tests PASS on the developer's preceding local tree; lint follow-up committed, final lint/test revalidation pending. This does not establish that the generic-chat task classification issue or the separate ChatGPT `outbound_prompt_mismatch` issue is fixed. Legacy `default` project history was not purged.

---

## 2026-12-02 — CPython full-archive selection and metadata audit (SOURCE REVIEW; LOCAL VALIDATION BLOCKED)

**Scope:** review the pinned standalone CPython artifact format, license metadata and packaging implications.

**Upstream evidence:** official GitHub Release API confirms immutable release `20261124`, verified commit `48d61fcd7d85d7013b95576f62f779008c316a63`, and full GIL-enabled asset `cpython-3.14.10+20261124-aarch64-apple-darwin-pgo+lto-full.tar.zst` (asset ID `788331076`, 63,956,835 bytes, publisher-declared SHA-256 `78d8599bafd4d505618dfe170f86d2acf4e0f3619de6280e9112ca0d7f705733`). The upstream distribution documentation states that full archives contain `python/PYTHON.json` and `python/install/`; the `PYTHON.json` schema includes distribution license identifiers and a license path. It also states that `install_only` archives are created by rewriting `python/install/*` to `python/*` and omit all other files, including `PYTHON.json` and build metadata.

**Decision update:** use the full archive as the acquisition/audit input. Verify the archive digest before extraction, validate the manifest and license metadata, stage only the runtime install subtree, and retain required compliance metadata/notices. Do not ship build artifacts. The earlier install-only artifact remains recorded only as a rejected smaller alternative.

**Freshness follow-up:** the initially reviewed `20261026` candidate was superseded by newer immutable release `20261124`; the selected asset now reflects the latter. Its release commit is GitHub-verified and its official asset metadata supplies the pinned digest. **Limitations:** the archive could not be downloaded in this execution environment (outbound DNS/network unavailable). No local SHA-256, archive listing, manifest content, license text, SBOM, native dependency closure, code signature or runtime compatibility was verified. The upstream repository's MPL-2.0 LICENSE describes that repository; it is not treated as proof of the complete binary distribution's license inventory.

**Commands/tests:** GitHub release/asset API and pinned upstream documentation inspected. Local download attempt failed before transfer due unavailable DNS; no tests, Ruff, compileall, Xcode build or runtime execution occurred.

**Status:** PARTIAL/BLOCKED. No packaging script, XPC service/worker or Backend bridge is implemented. Diffusers installation remains BLOCKED; no install, Registry activation or MPS inference is claimed.

---


## 2026-12-02 — PyInstaller interpreter boundary review (BLOCKED; NO CODE CHANGE)

**Scope:** packaged macOS Backend and Diffusers offline installer execution model.

**Repository evidence:** `backend/scripts/package_macos_backend.sh` invokes PyInstaller with `--onedir` and copies `dist/myagent-backend/myagent-backend` into `Contents/Resources/backend`. The current managed installer invokes `sys.executable -I -m venv` and then the venv interpreter for pip and package probes.

**External evidence:** PyInstaller's runtime documentation explicitly states that `sys.executable` in a frozen app is the PyInstaller bootloader, not Python. Python Build Standalone publishes self-contained portable CPython distributions for macOS Apple Silicon, including install-only archives.

**Finding:** the source-checkout CPython assumption cannot be carried into the packaged Backend. An XPC service must not use a developer Homebrew Python path. A dedicated CPython 3.14 arm64 runtime must be bundled and digest-pinned before the XPC Worker can be implemented as an operational installer boundary.

**Commands/tests:** No tests, Ruff, compileall, Xcode build, signing, XPC launch or package execution were run. This is a repository/source and external-documentation review only.

**Result:** BLOCKED — CPython runtime artifact and SHA-256 pin not selected. No native helper or Backend code changed. Diffusers installation remains BLOCKED; no install, Registry activation or MPS inference is claimed.
## 2026-12-02 — Diffusers macOS 27 Seatbelt policy diagnostics and ADR-129 (BLOCKED)

**Scope:** `backend/agent/inference/diffusers_offline_sandbox.py`, macOS offline installer isolation boundary.

**Developer-provided diagnostic evidence (macOS 27.2.1 / Apple Silicon / CPython 3.14.6):**
- Deny-default profile with narrow `file-read* (subpath "/usr") (subpath "/System")`: aborts (shell reports exit 134; earlier subprocess evidence reported SIGABRT / -6).
- Diagnostic-only `file-read* (subpath "/")`: exit 0.
- Diagnostic-only unrestricted `file-read*`: exit 0.
- The narrow profile remains unusable on this host. The two broad-read probes are not acceptable production policies and were not added to source.

**Decision:** Keep the existing Seatbelt runner fail-closed. Do not relax filesystem reads or bypass network isolation. ADR-129 selects a dedicated no-network App Sandbox XPC service and inherited worker as the next implementation direction.

**Commands/tests for this architecture decision:** No repository tests, Ruff, compileall, signing, Xcode build, XPC launch or package execution were run by the assistant. The user-provided shell probes above are the only new validation evidence.

**Result:** Diagnostics reproduced the policy incompatibility; native replacement NOT IMPLEMENTED / NOT VALIDATED. Diffusers offline installation remains BLOCKED. No package install, Registry publication/activation or MPS inference is claimed.
## 2026-12-02 — ADR-080 CU-E isolated interrupted Session recovery (NOT RUN)

**Scope:** `backend/agent/computer_use/session_store.py`; `backend/tests/test_computer_use_session_store.py`.

**Implementation:** `recover_interrupted()` now wraps each enumerated Session's load, classification and recovery transition in an ordinary-Exception boundary. Failed candidates increment `rejected`, emit metadata-only Session ID/exception-type diagnostics, and do not prevent independent Sessions from recovering. BaseException remains uncaught. Directory enumeration remains a sweep-level boundary. No Tool Call or Operation replay is introduced.

**Regression source added:** one Session candidate is made unreadable while an independent interrupted Session remains recoverable; assertions cover the rejection count and both resulting states.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Provider calls, Worker submissions or Computer Use operations were run, per explicit user instruction.

**Result:** NOT RUN. Test source was added but not executed. No PASS is claimed.

**Commits:** Source `2596c6d0f18427cf462d42f1bf0135d664791ffb`; regression `bc93a025d06fd19d4837a2a03ac6e66cd6663e7b`; import-order follow-up `fc500514e3b4d8cf4ed264eae28dfe88a35badb9`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-080 CU-E Request/Session admission cancellation race fence (NOT RUN)

**Scope:** `backend/agent/core/request_state.py` — atomic initial Session admission boundary; `backend/agent/task_runner.py` — Task-level Session creation; `backend/tests/test_task_runner_computer_use_session_admission.py`.

**Implementation:** Session-store creation now executes through a RequestStateManager callback while the Request admission/cancellation lock is held. The callback requires an exact built-in Request dictionary, exact matching embedded Request ID, exact `created` lifecycle status and Computer Use enablement. If terminalization wins, Session creation is rejected; if Session persistence wins, the later terminal callback observes and reconciles it. TaskRunner reports terminal admission rejection without reopening or downgrading the terminal Request.

**Regression source added:** A deterministic threaded regression blocks Session persistence while terminalization attempts to enter, then asserts that terminalization waits and the terminal callback reconciles the persisted Session to `cancelled`. A second regression verifies that a Request terminalized before admission cannot create a Session.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Provider calls, Worker submissions or Computer Use operations were run, per explicit user instruction.

**Result:** NOT RUN. Test source was added but not executed. No PASS is claimed.

**Commits:** RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`; regression `483d4cf54df371f806ed8fe0e333e91458a308b7`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — ADR-080 CU-E exact Task-level Session admission Request proof (NOT RUN)

**Scope:** `backend/agent/task_runner.py` — `TaskRunner._create_task_computer_use_session`; `backend/tests/test_task_runner_computer_use_session_admission.py`.

**Implementation:** Task-level Session admission now rejects non-exact Request dictionaries and Request IDs before identity comparison. It type-fences the embedded Request ID, Computer Use enablement, Conversation/Provider/Model bindings, Provider fingerprint, timezone-aware timestamp strings and the complete built-in Task postcondition manifest structure before constructing or persisting a Session. Request/Session deadlines remain bounded by the existing maximum Session lifetime.

**Regression source added:** Coverage for a custom Request mapping accessor, an equality-raising embedded Request identity, and a malformed Provider binding. Each case asserts that Session-store creation is not invoked.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Provider calls, Worker submissions or Computer Use operations were run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — Diffusers Seatbelt symlink follow-up validation (FAIL)

**Scope:** Developer-local macOS validation after commit `8bc785873`.

**Commands reported:** `python -m pytest tests/test_diffusers_offline_sandbox.py -q`; Ruff; compileall; `git diff --check`.

**Result:** Pytest **FAIL** — 2 failed, 11 passed, 1 warning. The macOS venv bootstrap still fails with `[Errno 1] Operation not permitted: '/opt/homebrew/opt/python@3.14/bin/python3.14'`. The new symlink-component unit test also failed because it did not account for macOS `/var` being a symlink to `/private/var`. Ruff reported `All checks passed!`; compileall and diff-check emitted no diagnostics in the supplied output.

**Remediation:** Updated the unit test to include the platform's `/var` symlink when present. This fixes the test expectation only; it does not resolve the Seatbelt venv bootstrap denial. No broader filesystem permissions or fallback were added.

**Status:** FAIL / remediation commit `df24e649a717a08f0e84ecaeb1b1722b9d039502`; macOS integration remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences (NOT RUN)

**Scope:** `backend/agent/core/request_state.py` terminal cleanup retry and startup terminal reconciliation; `backend/tests/test_request_state_response_contract.py`.

**Implementation:** Terminal cleanup retry now rejects Request mapping subclasses and non-built-in lifecycle status values before field-driven comparisons or terminal membership checks. Startup reconciliation similarly requires exact built-in live Request dictionaries and exact built-in snapshot/live status strings before comparison. Invalid candidates do not reach the terminal callback; independent candidates continue and pending cleanup candidates remain pending.

**Regression source added:** Coverage for custom Request mapping accessors, equality-raising status values in cleanup retry, and equality-raising live status values during startup reconciliation.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operations, Worker/Provider calls, Session cleanup or E2E validation were run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`; regression `ba95b107662247b52916aa81c36e52ca0c64f88d`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-02 — Diffusers Seatbelt Homebrew symlink metadata failure (FAIL)

**Scope:** Developer-local macOS run after fast-forwarding `main` to the revision containing the exact Homebrew BINDIR executable metadata grant.

**Commands reported:**
- `python -m pytest tests/test_diffusers_offline_sandbox.py -q`
- `ruff check agent/inference/diffusers_offline_sandbox.py tests/test_diffusers_offline_sandbox.py`
- `python -m compileall -q agent/inference/diffusers_offline_sandbox.py tests/test_diffusers_offline_sandbox.py`
- `git diff --check`

**Result:** Pytest **FAIL** — 1 failed, 11 passed, 1 warning. The macOS integration test's venv bootstrap returned 1 with `[Errno 1] Operation not permitted: '/opt/homebrew/opt/python@3.14/bin/python3.14'`. Ruff reported `All checks passed!`; compileall and diff-check emitted no diagnostics in the supplied terminal output.

**Diagnosis:** The exact BINDIR executable path crosses Homebrew symlink vnodes (the `opt/python@3.14` formula alias and `bin/python3.14` executable alias). The previous metadata grant constrained ancestor entries to vnode type DIRECTORY, so it did not authorize metadata lookup on those symlink vnodes. This is a diagnosis from the supplied path topology; the corrective change is pending local validation.

**Status:** FAIL / remediation committed; Diffusers Batch 3 remains PARTIAL/BLOCKED. No install, Registry activation or inference is claimed.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (NOT RUN)

**Scope:** `backend/agent/computer_use/operation_terminal_verification.py` and `backend/tests/test_computer_use_operation_terminal_verification.py`.

**Implementation:** All terminal Operation release call sites that have an authoritative terminal Operation snapshot now pass it into the Request-scope handoff guard. For a live `awaiting_computer_use` Request, the guard requires exact Operation identity/status, complete Session OperationVerified/Reconciled ledger proof for the same ID and outcome, and a persisted feedback projection that validates against the bound Session and exactly matches the canonical digest-bound projection rebuilt from the authoritative Operation. Missing Operation proof, empty/forged feedback, outcome drift and malformed ledger data fail closed without releasing Request Operation scope.

**Regression source added:** A positive canonical-feedback handoff case and negative empty-feedback / mismatched-outcome cases. Existing custom event-ledger rejection coverage remains.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker/Provider calls, read-only verifier calls, Computer Use operations or E2E validation were run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`; regression `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence (NOT RUN)

**Scope:** `backend/agent/computer_use/session_lifecycle.py` terminal Operation reconciliation and `backend/tests/test_computer_use_task_session_lifecycle.py`.

**Implementation:** Reconciliation now builds the canonical Operation feedback projection against the bound Session before returning an already-terminal Session, appending/replaying lifecycle events or releasing the Operation fence. This validates terminal attestation fields/digest, declared success conditions and all verified Action outcomes/evidence references. Empty success/failure attestation dictionaries are rejected with SessionConflict before Session mutation.

**Regression source added:** A success/failure parameterized regression supplies a present-but-empty terminal attestation and asserts reconciliation rejects it while Session revision/status remain unchanged.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker/Provider calls, Computer Use operation or E2E validation was run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0; regression bb09bd260e9491d6fe39907da44fa08cf53137fc.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding (NOT RUN)

**Scope:** backend/agent/computer_use/session_lifecycle.py::_has_durable_terminal_operation_event, its terminal Operation reconciliation caller, and backend/tests/test_computer_use_task_session_lifecycle.py.

**Implementation:** Durable Session replay proof now validates exact built-in Operation ID and terminal status fields for every OperationVerified/Reconciled entry. The matching Operation ID must carry the same succeeded/failed outcome as the authoritative terminal Operation snapshot. A mismatched outcome raises SessionConflict before Session replay can continue.

**Regression source added:** A positive matching-outcome case and a same-Operation/different-outcome rejection case; existing malformed-ledger calls now provide the expected outcome argument.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker/Provider calls, Computer Use operation or E2E validation was run, per explicit user instruction.

**Result:** NOT RUN. No PASS is claimed.

**Commits:** Source b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6; regression 23d87dd429ab55129930ed8a7334b77b5e02a27c.

**Status:** CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers Seatbelt host-Python integration retry

- Developer-local command: `python -m pytest tests/test_diffusers_offline_sandbox.py -q`.
- Result: **FAIL** — 1 failed, 10 passed. The macOS integration test reported `returncode=71` and `sandbox-exec: execvp() ... host Python ... Operation not permitted`; this occurred before venv creation.
- Follow-up change adds explicit scoped `process-exec` authorization alongside the prior executable-mapping rules. This new change is not yet locally validated; Diffusers Batch 3 remains PARTIAL/BLOCKED.

Commits: 278438498cdb652e82889635d71516172bbb6519, 6dfd93d8f7b91bc5e8d812dfe13b74ac01c771c1, 7d56a1e11c6cae2ebd2686274d0c0714eda91eb2.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof and feedback handoff release fences (NOT RUN)

**Scope:** backend/agent/computer_use/operation_terminal_verification.py and backend/tests/test_computer_use_operation_terminal_verification.py.

**Implementation:** Added exact built-in identity/container checks for the terminal verification request, durable Operation, live Request and recovery Session snapshots, Action Ledger, Action parameters/postconditions, evidence metadata and the post-claim verifier envelope. The live Task feedback handoff now refuses to release the Request Operation scope unless an exact Session event ledger proves the matching OperationVerified/Reconciled feedback event. Missing/malformed handoff evidence no longer falls through to generic scope release.

**Regression source added:** Coverage for string-subclass request identity, custom Operation mapping accessors, custom Action Ledger containers, and custom Session event-ledger containers blocking scope release.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, read-only verifier call, Worker task, Provider call, Computer Use operation or E2E was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0; regression 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — CPC-001 Batch 5 focused WebView bridge Flutter regression (PASS)

**Developer-reported command (run from `desktop/`):**
```bash
flutter test test/services/webview_bridge_service_test.dart
```

**Observed result:** Dependency resolution succeeded; Flutter reported 22 packages with newer versions incompatible with the current dependency constraints, with no upgrades performed. The focused test completed with `00:01 +46: All tests passed!` (46 tests passed, zero failures).

**Output diagnostics:** The run printed expected negative-path messages for retired interaction modes, missing test controllers, and a semantic marker mismatch case. The test process nevertheless completed successfully. These lines are recorded as test output, not independently classified as runtime defects.

**Evidence boundary:** This is developer-supplied local test output and was not re-executed by the assistant. It validates the focused `webview_bridge_service_test.dart` suite, including the newly added same-length prompt mutation rejection regression. It does NOT establish that the live ChatGPT outbound prompt mismatch is fixed. A repeated live macOS ChatGPT smoke with the new bounded comparison metadata is still required, along with the remaining Batch5 acceptance gates.

**Status:** Focused WebView bridge regression PASS (46 tests). CPC-001 Batch 5 remains ACTIVE; no closure is claimed.

---

## 2026-12-01 — CPC-001 Batch 5 ChatGPT outbound prompt mismatch reproduction (LIVE SMOKE FAIL; DIAGNOSTIC REFINEMENT NOT RUN)

**Scope:** Developer-reported macOS `flutter run -d macos` with the local Backend and ChatGPT WebView, Request `9bdcfadd-c6f6-4749-b8d7-edd428b5aa96`.

**Observed local runtime evidence:** Backend health returned HTTP 200; macOS app built and launched; ChatGPT WebView initialized and finished loading; controller/register endpoints returned HTTP 200; `CHATGPT JS BRIDGE SMOKE PASS`, `CHATGPT WEBKIT PREFLIGHT PASS`, and `CHATGPT NETWORK PROBE INSTALL PASS` were reported; the request entered sending and streaming. The outbound request verifier then logged:

```text
CHATGPT OUTBOUND PROMPT REJECTED request=9bdcfadd-c6f6-4749-b8d7-edd428b5aa96 status=mismatch body_length=2523 source=init_string parse=parsed expected_chars=1497 strings=21 longest_string_chars=1497
```

**Interpretation:** The actual POST body was read from `init.body` and parsed as JSON. At least one string had the same character length as the expected prompt, but no parsed string was exactly equal. This localizes the failure to strict content equality, not body-read failure or JSON parse failure. The evidence does not identify which character differs. Response admission correctly remained fail-closed; no successful Provider response was accepted.

**Diagnostic refinement committed:** Desktop now records same-length candidate count, best common-prefix/common-suffix lengths and first differing UTF-16 code-unit index. These are bounded metadata only; prompt/candidate text, JSON values, cookies and tokens are never logged. Exact equality remains mandatory. Added a regression assertion that a same-length prompt mutation is rejected.

**Other runtime signals in the supplied startup transcript:** repeated `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH`, three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` records with `error_type=RuntimeError`, `COMPUTER_USE_FEEDBACK_RECOVERY_SESSION_BINDING_INVALID` with `SessionConflict`, and `Managed runtime release composition unavailable`. Their emitting tests/requests and lifecycle causes are not established by this transcript; they remain unresolved and are not classified as harmless or as proven causes of this ChatGPT mismatch.

**Validation status:** The developer supplied a live runtime transcript, not a Flutter test/analyze result. The updated focused Flutter test, full Desktop suite, `flutter analyze`, and a repeated live ChatGPT smoke using the new metadata have NOT RUN / are NOT PROVIDED. No PASS is claimed. CPC-001 Batch 5 remains ACTIVE.

**Commits on main:** diagnostic implementation `e06471f5da1ac18eac602039a3238e60f8afc42f`; same-length rejection regression `2a7278581b99f8a18f37cd9610641f19b64143df`; Desktop diagnostic contract `d3cd547c23d04cb6d6f9c393504926cd0e96c891`.

---

## 2026-12-01 — ADR-080 CU-E Request snapshot and claim reread proof fences (NOT RUN)

**Scope:** backend/agent/core/request_state.py::RequestStateManager.snapshot_requests, backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback, and their focused regression modules.

**Implementation:** Snapshot enumeration now requires exact built-in Request dictionaries and exact built-in lifecycle status strings before filtering. The post-rejection claim reread validates the exact Request snapshot and Request/claim identity field types before duplicate-dispatch classification. Malformed values fail closed without Worker submission or claim cleanup.

**Regression source added:** Coverage for a Request status value with hostile equality behavior and a feedback claim Operation identity with hostile equality behavior. Existing unreadable mapping-subclass coverage now asserts that the custom mapping is rejected at the container boundary.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Worker task execution, Provider calls, Computer Use operation or E2E was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4; regression 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 offline installer regression validation (FOCUSED SOURCE/TEST PASS; INSTALLATION BLOCKED)

**Scope:** Batch 3 regression suite covering offline bundle candidate/verifier/sandbox/installer/store, Runtime Registry and manifest-v2 installer, Consent workflow/provider/API; sandbox executable allowlist hardening.

**Local command (developer-reported):**
```bash
python -m pytest \
  tests/test_diffusers_offline_bundle_candidate.py \
  tests/test_diffusers_offline_bundle_verifier.py \
  tests/test_diffusers_offline_sandbox.py \
  tests/test_diffusers_offline_runtime_installer.py \
  tests/test_runtime_registry.py \
  tests/test_runtime_manifest_v2_installer.py \
  tests/test_diffusers_offline_bundle_store.py \
  tests/test_runtime_consent_workflow.py \
  tests/test_runtime_consent_provider.py \
  tests/test_runtime_consent_api.py -q
```
**Result:** 181 passed, 2 warnings, 19 subtests passed in 1.43s. Warnings: AnyIO's pytest CallSpec2 deprecation and the intentional duplicate ZIP member warning emitted by the duplicate-member rejection test.

**Static commands (developer-reported):**```bash
ruff check agent/inference/diffusers_offline_sandbox.py tests/test_diffusers_offline_sandbox.py agent/inference/runtime_manifest_v2_installer.py
python -m compileall -q agent/inference/diffusers_offline_sandbox.py agent/inference/runtime_manifest_v2_installer.py tests/test_diffusers_offline_sandbox.py
git diff --check
```
**Result:** All checks passed; compileall and diff-check completed without reported diagnostics.

**Source/test commits:** sandbox executable hardening `a6a3344fa05c65b73d1f4d643220b0f511482e1e`; regression tests `bb67c5b88a6bef6a672e354abcb137d1b6714530`.

**Status:** FOCUSED LOCAL SOURCE/TEST VALIDATION PASS. Batch 3 remains PARTIAL/BLOCKED: target-host macOS Seatbelt preflight previously failed with SIGABRT (-6); no unsandboxed fallback is permitted. Human wheel-by-wheel security review and publisher identity/signature approval remain absent. Real offline installation, Registry publication/activation and MPS inference are not demonstrated. Desktop bundle-selection remains Batch 4.

---


## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof fence (NOT RUN)

**Scope:** `backend/agent/task_runner.py` central `resume_computer_use_feedback` ledger selection and `recover_pending_computer_use_feedback` startup scanning; `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Exact built-in list/event/payload container checks precede selection. Candidate Operation IDs and event-specific status/decision/digest values are exact built-in strings before comparison. Matching feedback projections are exact built-in dictionaries; feedback outcome is checked before approval-rejection branch comparison. Startup recovery rejects malformed candidate proof and preserves scanning of independent candidates.

**Regression source:** Custom list/event/payload/feedback container cases; malformed complete-ledger cases; equality-raising feedback outcome case; startup custom-ledger rejection case.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker task dispatch, Tool/Action execution, Computer Use operation, macOS/TCC or E2E validation was run, per explicit user instruction.

**Evidence:** Source commits `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`; regression commits `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

**Status:** NOT RUN. No PASS is claimed. ADR-080 CU-E remains PARTIAL.

---
## 2026-12-01 — Diffusers Batch 3 offline Consent/store/API integration (NOT RUN LOCALLY)

**Scope:** private digest-addressed bundle persistence; source-specific offline Runtime Consent identity/review serialization; exact archive re-resolution at decision time and before one-time approval consumption; managed offline installer dispatch; authenticated local review API; inactive Registry provenance response validation.

**Regression source added:** bundle-store import, symlink/replacement and bounded-capacity checks; offline identity and durable one-time approval round-trip; changed-archive review invalidation; provider revalidation and security-gate checks before approval consumption; API review and fail-closed approval-rejection checks.

**Validation:** NOT RUN locally after these changes. The developer-reported focused suite of 78 passed tests, 2 warnings and 15 subtests from the previous turn predates this Consent/store/API implementation and must not be applied to it. No pytest, Ruff, compileall or diff-check PASS is claimed for this change set. The known target-host Seatbelt preflight remains blocked with SIGABRT; no unsandboxed fallback, package execution or real installation is permitted.

**Security gate:** The offline review reports approval_ready=false and installable=false. Approve is rejected with DIFFUSERS_OFFLINE_SECURITY_REVIEW_REQUIRED; no approval record is persisted and the provider independently blocks before consuming any legacy/manually persisted offline approval. Human wheel review/security approval and a working deny-network isolation preflight are still absent.

**Status:** SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING; MANAGED INSTALLATION BLOCKED. Desktop bundle-selection flow remains Batch 4.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence (NOT RUN)

**Scope:** `TaskRunner.resume_computer_use_feedback` public Request/Operation inputs and initial stored Request identity/status/Operation-scope fields.

**Regression source added:** Covers string-subclass Request and Operation inputs rejected before Request lookup, and a comparison-raising stored Request identity rejected without invoking custom equality or reading Session/event ledger.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Provider calls or Worker task execution was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source `e682f228a37ff629c7e212368669f6be5974c487`; regression `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity and Worker admission hardening (NOT RUN)

**Scope:** Exact built-in Request/Operation/digest identity at `release_operation_scope_and_prepare_computer_use_feedback`, `run_computer_use_feedback_dispatch_admission` and pre-queued `RequestWorker.submit`.

**Regression source added:** RequestStateManager cases inject equality-raising objects into stored Request identity, active Operation scope, feedback Operation ID and feedback digest fields, and assert rejection without invoking comparison or the Worker admission callback. RequestWorker coverage rejects string-subclass Request IDs, Operation IDs and digests before task creation.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime execution, Provider calls or Worker task execution was performed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** RequestStateManager source `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`; RequestWorker source `99a662132bbeea31341d0b96ddf72132887f1706`; RequestStateManager regressions `4558a86a290c839b7099dd45dc316a11cd81a8eb`; Worker regressions `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity comparison hardening (NOT RUN)

**Scope:** `RequestStateManager.reconcile_terminal_requests` and `retry_terminal_cleanup` exact identity fences.

**Regression source added:** Two cases inject an embedded identity object whose equality operators raise, then assert the identity is rejected without invoking those operators and that an independent terminal Request still reaches cleanup.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, runtime operation, Session callback integration or Provider continuation was executed. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** Source `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — ADR-080 CU-E built-in Request snapshot identity types (SOURCE + REGRESSION; VALIDATION NOT RUN)

Hardened startup Request snapshot identity checks to require exact built-in string types for the Request-store key and embedded `request_id`. The embedded identity is type-checked before equality, preventing arbitrary objects or string subclasses from executing custom comparison behavior during recovery enumeration. Added regression source with a comparison-raising identity object. Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `658badb07edca52a51bc6ce4e20036f9477ea2da`.
Regression commit: `a93bb159cfbf682235b62f386afd3ce9f909ac4b`.

---

## 2026-12-01 — ADR-080 CU-E unreadable durable feedback event isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Reverse event selection now has a per-ledger ordinary-Exception boundary around event/payload field reads. A dictionary-shaped entry that raises during field access returns `feedback_event_ledger_unavailable`, logs only Request ID and exception type, and cannot reach feedback validation or any claim/terminalization/Worker/Provider path.

**Regression authored:** `test_unreadable_feedback_event_fields_fail_closed` supplies an event mapping whose payload accessor raises and asserts the stable unavailable result, metadata-only diagnostic redaction and absence of downstream mutation/admission.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## 2026-12-01 — ADR-080 CU-E Request/Session binding and lifecycle snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Request/Session binding, deadline and idle-lifecycle field reads now share an ordinary-Exception boundary. Accessor failures return `feedback_binding_or_lifecycle_unavailable`, log only Request ID and exception type, and stop before event-ledger inspection or any downstream mutation/admission. Existing TypeError/ValueError validation and readable mismatch statuses are preserved.

**Regression authored:** `test_unreadable_session_lifecycle_fields_fail_closed_before_ledger_reads` supplies a Session mapping whose active-operation accessor raises and asserts the stable unavailable result, metadata-only diagnostic redaction, and absence of ledger/claim/terminalization/Worker work.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## 2026-12-01 — ADR-080 CU-E unreadable Request feedback-proof field isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Request ID, lifecycle status and Computer Use enablement reads from the returned Request mapping are now guarded independently of the storage lookup. An ordinary accessor exception returns `request_state_unavailable`, logs only Request ID and exception type, and stops before Session/event-ledger reads or any claim, terminalization, Worker or Provider work.

**Regression authored:** `test_unreadable_request_snapshot_fields_fail_closed_before_session_reads` supplies a Request mapping whose status accessor raises and asserts the stable failure status, metadata-only diagnostic redaction, and absence of all downstream reads and mutations.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback candidate extraction isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.recover_pending_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Request ID and Computer Use eligibility reads are now inside the per-candidate ordinary-Exception boundary. A malformed mapping that raises during candidate extraction increments the rejected counter once, emits only the bounded Request ID (or `unavailable`) and exception type, and does not stop independent candidates from being processed. No downstream side effect occurs for the rejected candidate.

**Regression authored:** `test_startup_candidate_extraction_failure_does_not_abort_independent_requests` supplies a mapping whose eligibility read raises, followed by a valid Request; it records the expected aggregate counters, metadata-only diagnostic, continuation of the valid candidate and absence of Worker submission for the isolated failure.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.recover_pending_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** The initial Request snapshot enumeration is now guarded independently of the per-candidate loop. An ordinary enumeration exception produces the established aggregate result shape with `scanned=0` and `rejected=1`, logs only the stable event identifier, `request_id=unavailable`, and exception type, and returns before Session/Worker/Provider work.

**Regression authored:** `test_startup_snapshot_enumeration_failure_fails_closed` verifies aggregate counters, metadata-only diagnostic redaction, and absence of Session reads, central resume calls and Worker submission.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `RequestStateManager.recover_interrupted_requests`, its durable Computer Use completion-recovery helper, and `backend/tests/test_request_state_persistence.py`.

**Implementation evidence:** The live Request deep copy preceding the interrupted-failure transition is now isolated per candidate. An ordinary copy exception leaves that Request unchanged and the sweep continues. The durable completion-recovery helper also catches its live snapshot-copy exception and returns without changing Request state, preventing an unreadable candidate from being downgraded to an interrupted failure.

**Regression authored:**
- `test_live_recovery_snapshot_failure_does_not_abort_independent_requests`
- `test_live_completion_recovery_snapshot_failure_preserves_request_and_continues`

Both cases arrange for initial enumeration copying to succeed and the subsequent live-state copy to fail, then verify preservation of the affected Request, continuation of an independent Request, and metadata-only diagnostics.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation (SOURCE + REGRESSION; VALIDATION NOT RUN)

**Scope:** `RequestStateManager.reconcile_terminal_requests` and its direct response-contract regression module.

**Implementation evidence:** Live Request identity is now checked against the exact store key under the admission lock. Per-candidate live-state deep-copy exceptions are caught independently, recorded with bounded metadata-only diagnostics, and retained in the in-process cleanup retry set. Other terminal Requests continue through the existing callback path, which remains outside the Request lock.

**Regression authored:** `backend/tests/test_request_state_response_contract.py::test_terminal_reconciliation_isolates_live_snapshot_failures` covers a Request becoming uncopyable after enumeration, live embedded-ID drift, continued reconciliation of a valid independent Request, pending retry retention, and diagnostic redaction.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, or E2E were executed. No PASS is claimed. CU-E remains PARTIAL.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.

---

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Image-generation-capable subset of the five cloud WebView Providers only: ChatGPT, Gemini, Copilot and Perplexity. Claude is excluded by its fixed code-owned profile. Local-model inference, routing, runtime, adapters and output paths are unchanged.

**Implementation:** Added a local image-only intent/capability predicate. Explicit image generation requests without an explicit text companion receive the `IMAGE_ONLY_ARTIFACT` prompt instruction. ProviderBridge now returns only opaque image asset markers for verified image-only output, includes typed `artifact: {type: "image", asset_ids: [...]}` metadata, and fails closed with `provider_image_artifact_unavailable` and an empty result when media is missing/unverifiable. Explicit text-companion requests retain text-plus-image behavior. Both execution and response-only paths share the same media transformation helper; response-only completion may be media-only with no Provider text. Raw media bytes, Provider URLs and unverified IDs remain excluded from transcript content.

**Regression source:** `backend/tests/test_provider_output_ingress.py` covers capability scoping across the four supported image providers, Claude/local exclusion, English/Persian text-companion intent, prompt instruction insertion, prose suppression, typed response metadata, media-only response envelopes, and fail-closed missing-media behavior. Existing request binding, capture-generation, size, MIME and cancellation checks remain in the ingress path.

**Local validation:** NOT YET REPORTED. Run focused pytest, targeted Ruff, compileall and diff-check locally. No PASS is claimed. Live WebView smoke/E2E remains deferred until all CPC batches are implemented.

**Implementation commits:** `540fdee77068597119225d4e36073b58fa7bf598`, `acb94c2356fe3ad618a37b484f9d8f2dae85802e`, `3ff371e164001b3731e6ba4c21df3f3017f82b8a`, `897b21e3df65c2299c228865cb527c6f7176c89c`, `b090fc45028941541c468bdab96ebd6aba47253f`, `fc00acb072e8b625f523c424a47f01a6e56b8408`, `bfb4d82066e256fb0a47008bd5d893033328ba44`, `c3e5211e8274d64a8f7898e654477512911c77fe`, `93503726cf5a5bddaa0edcf89d66d76c5b9e3029`. **Regression commits:** `4aad3f5c01c76b3e87ecb53520b13839ad3d2d82`, `23b0588976c8a76301d5e4e48f4179cdf949df28`, `523daeb511ec352b1b235ebec2beb8b29c46e1c2`, `58b68e52a230207723990f202a4aa2e479371bcb`, `a53de33d3809c3b5303fdce3bd578fc1b3374209`, `770d6c14447ebce87e3a5998f455a9c7d8827394`.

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

## 2026-12-01 — CPC-001 Batch 2 Strict Artifact Output Contract (FOCUSED LOCAL VALIDATION PASS)

**Scope:** Five bundled cloud WebView Providers only: ChatGPT, Claude, Gemini, Copilot and Perplexity. Local-model inference, routing, runtime, adapters and output paths are explicitly out of scope.

**Implementation:** Extended the local artifact contract with cloud-scoped CSV and XML recognition/validation while preserving the pre-existing JSON/Python behavior. CSV requires strict parsing and a rectangular row shape; XML requires one well-formed document and rejects DOCTYPE/ENTITY declarations. A matching outer format fence is normalized; mismatched fences, malformed content and surrounding prose fail closed. ProviderBridge passes the selected Provider ID to the resolver for both execution and response-only prompts/validation. Cloud strict artifact responses suppress parser-derived Action proposals; no Action is authorized or executed by this change.

**Regression source:** `backend/tests/test_provider_output_contract.py` now covers cloud-only format resolution, local-provider text fallback, CSV/XML validity and rejection, BOM/fence normalization, and ProviderBridge success/failure behavior. The existing JSON/Python cases remain.

**Developer-reported local validation (macOS, Python 3.14.6):** `pytest tests/test_provider_output_contract.py` — **23 passed**, with one `PytestRemovedIn10Warning` emitted by the installed AnyIO pytest plugin (`CallSpec2` deprecation). Targeted `ruff check` — **All checks passed!** Targeted `python -m compileall -q` — completed without diagnostics. These results validate the focused Batch 2 contract suite and the three listed modules. `git diff --check` was not reported. Live WebView smoke/E2E remains deferred until all CPC batches are implemented, as requested. Batch 2 focused automated validation is PASS; this is not integrated WebView acceptance.

**Implementation commits:** `047cf7675753ebcd93bb14a12691ff4e26a9f795`, `addb02673566b808164661b83df9c991d464538a`, `23cda601b746efbfd2f34c94085d4a919fe329a0`, `66851e38a3bcdcca6e47153366e0ebbe17190c64`. **Regression commits:** `fceeac26f64c47db55e973c9c8b05a8a078105f6`, `e9fab57b570bb2be996314daaff6122ff2ae5ea1`, `fb8a65d22b01d2ef617fa539f0e25dff8727a40f`, `1deea628baf0a6777befc739123ec80bfdb46b78`, `9a1b2a4728a0932687f8cb1ff01c1ee9aa2d4c0d`.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused local validation PASS

**Scope:** `backend/agent/inference/diffusers_offline_bundle_builder.py`, `backend/scripts/prepare_diffusers_macos_wheelhouse.py`, and the focused builder/wheelhouse tests together with the Batch 1 manifest contract tests.

**Developer-reported local results (macOS Apple Silicon, CPython 3.14.6):**
- Focused pytest: **31 passed, 1 AnyIO/PytestRemovedIn10Warning, 4 subtests passed**.
- Ruff initially found four import/unused-import issues; `ruff check --fix` fixed all four. Follow-up `ruff check`: **All checks passed!**
- Targeted `compileall` completed without diagnostics.- Repository-root `git diff --check` completed without diagnostics in the preceding correctly located run.

The four Ruff cleanups (two import orderings and two unused-import/pragma removals) are synchronized in source. The AnyIO warning is a dependency deprecation warning and did not fail the tests.

**Status:** Batch 2 focused source validation PASS. Actual target-host bundle build remains NOT RUN. This evidence does not establish a real 49-wheel archive, installation, sandbox isolation, provenance approval, publisher identity, signature, security approval, Runtime activation or MPS/inference success.

---

## 2026-12-01 — CPC-001 Batch 1: user-reported Flutter compile failure and source fix

**Observed result:** The four focused Flutter test files did not load because `webview_bridge_service.dart` declared `Object? result` for the JavaScript submission return and later declared `final result = <String, dynamic>` in the same function scope. This also caused inferred `Object` map-indexing and return-type errors at the later declaration.

**Source fix committed:** Renamed the JavaScript submission variable and its three subsequent reads to `submissionResult`; retained the final response map name and behavior. Commit: `f93fe0859635eaad4898c553797b2d5d0653bdde`.

**Status:** FIX COMMITTED; focused Flutter tests, formatter, and analyzer have NOT YET BEEN rerun. No PASS is claimed. Local-model source and runtime paths were not changed.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 (LOCAL VALIDATION NOT RUN)

**Scope:** `backend/agent/inference/diffusers_offline_bundle_builder.py`, `backend/scripts/prepare_diffusers_macos_wheelhouse.py`, and focused builder tests.

**Implementation:** Added v1 release ZIP generation using the existing resolver output, lock file and wheel acquisition. The archive layout is exactly `manifest.json`, `requirements.lock.txt`, and `wheels/<wheel filename>`. The builder writes a detached archive SHA-256 sidecar and reopens the ZIP to validate exact unique members, file types, manifest schema/fingerprint, lock identity and every wheel's size/SHA-256. Existing wheelhouse archive and audit artifacts remain intact. Removed the builder's optional unsandboxed package install/import smoke path; the builder now never executes downloaded wheel code. Installability, provenance approval, publisher identity, signature, security approval and Runtime activation remain false/not established.

**Tests authored:** `backend/tests/test_diffusers_offline_bundle_builder.py` covers round trip, exact member set, deterministic archive bytes, missing/extra/corrupt wheel, lock drift, dependency closure failure and archive-member rejection. Existing builder tests were adjusted to remove the deleted install-smoke helper.

**Local commands:** NOT RUN in this environment. Developer-local pytest, Ruff, compileall and `git diff --check` are pending. A real target-host build against the user's 49-wheel archive is also pending; no output bundle was produced in this implementation session.

**Result:** SOURCE + TESTS COMMITTED / LOCAL VALIDATION NOT RUN / BUNDLE BUILD NOT RUN. No PASS is claimed.

Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`.

## 2026-12-01 — CPC-001 Batch 1 Desktop Cloud Provider Legacy Isolation (VALIDATION PENDING)

**Scope:** Desktop cloud WebView bridge interaction boundary and regression tests only. Target IDs: `chatgpt(_web)`, `claude(_web)`, `gemini(_web)`, `copilot(_web)`, `perplexity(_web)`.

**Implementation:** Removed the obsolete ChatGPT fresh-conversation reset state and classifier/answer reset sequence. Added Provider-scoped mode enforcement: target cloud Providers accept `execution` and explicit `planning`; `semantic_admission`, `chat`, and `question` are rejected before controller lookup. Non-target WebView consumers retain the existing mode vocabulary. Regression source covers the target cloud allowlist, retired-mode rejection, planning preservation and non-target compatibility.

**Developer-reported local validation:**
- Focused Flutter suite (`bridge_server_test.dart`, `webview_bridge_service_test.dart`, `webview_bridge_service_lifecycle_test.dart`, `webview_bridge_service_semantic_extraction_test.dart`) — **143 tests passed**.
- `flutter analyze` — completed; **140 issues, all reported as `info`** in the supplied second run. No `error` or `warning` diagnostics appeared in that run. The earlier analyzer run had compile errors in `conversation_timeline.dart`; the second supplied run no longer reports them. The analyzer output is user-reported evidence, not independently executed here.
- `dart format --set-exit-if-changed` — NOT YET REPORTED.
- Live macOS WebView smoke for the five Providers — NOT YET REPORTED.

**Local-model isolation:** No local inference, local routing, model runtime, Ollama, llama.cpp, Diffusers, local multimodal, inventory or adapter source files were changed. No local-model runtime validation was executed; no runtime PASS is claimed.

**Status:** SOURCE + REGRESSION AUTHORING; LOCAL VALIDATION PENDING. No PASS is claimed. See [CPC-001](../protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 local validation PASS

**Scope:** `backend/agent/inference/diffusers_offline_bundle_contract.py` and `backend/tests/test_diffusers_offline_bundle_contract.py`.

**Developer-reported local commands (run from `backend` unless noted):**
- `python -m pytest tests/test_diffusers_offline_bundle_contract.py -q` — **13 passed, 1 warning, 4 subtests passed** (0.12s). The sole warning is AnyIO's `PytestRemovedIn10Warning` for the `CallSpec2` alias.
- `ruff check agent/inference/diffusers_offline_bundle_contract.py tests/test_diffusers_offline_bundle_contract.py` — **All checks passed**.
- `python -m compileall -q agent/inference/diffusers_offline_bundle_contract.py` — completed with no diagnostics.
- `git diff --check` (from repository root) — completed with no diagnostics.

**Result:** Focused Batch 1 contract tests and the reported static checks PASS on the developer's local checkout.

**Evidence boundary:** This validates the manifest/contract implementation and its focused tests only. It does not validate bundle creation, archive byte verification, wheel installation, package imports, sandbox operation, managed Runtime publication, MPS inference, CogVideoX, publisher identity, signature, security approval or runtime activation. Existing installability, publisher identity, signed, security-approved and runtime-activation flags remain false; the macOS sandbox blocker is unchanged.

**Status:** BATCH 1 CONTRACT + FOCUSED LOCAL VALIDATION PASS / OFFLINE INSTALLATION NOT VERIFIED. Results are developer-reported; no independent execution was performed by this assistant.

---

## 2026-12-01 — ADR-080 CU-E Request snapshot recovery isolation (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py` and `backend/tests/test_request_state_response_contract.py`.

**Implementation:** Request snapshot enumeration now isolates ordinary per-candidate copy failures under the admission lock, logs metadata only, skips the unreadable record without mutation, and continues returning valid independent snapshots. One regression test was added.

**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Evidence:** Source commits `d7af1f734465c1515b1d250ad6492b2d09dbacf9` and `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity); regression commit `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening (VALIDATION NOT RUN)

**Scope:** `backend/agent/task_runner.py` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Added fail-closed handling for the post-Worker Session-guard rejection Request proof read, exact Request identity verification for terminalization reporting, and explicit handling of false/exceptional exact feedback-claim cleanup results. Added three regression test cases covering those boundaries.

**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Evidence:** Source commit `f9d803463e76f467323a8f354d9c83c47547dae1`; regression commit `5ff4335b9e69afe28545627492e9d1e8b7437f77`.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use focused regression suite green; final Ruff cleanup committed (SOURCE + USER-REPORTED TEST PASS; RUFF RETEST PENDING)

Developer-reported validation against the current `main` before the latest lint-only cleanup:
- Focused pytest command covering 19 Backend test modules: **185 passed, 25 subtests passed, 1 warning** (2.88s). The previous ambiguous queue-submission recovery failure is resolved.
- The sole warning is AnyIO's pytest deprecation warning for the `CallSpec2` alias.
- Ruff on the same seven source/test files reported five findings: two now-redundant BLE001 suppressions in TaskRunner and three unused local `timezone` imports in the Computer Use operation API tests.

Final lint cleanup on `main`:
- Removed the two unused `noqa: BLE001` annotations while retaining the broad exception boundaries.
- Removed the three unused local `timezone` imports; the tests already use the module's `UTC` alias.
- TaskRunner cleanup commit: `d4fb3823e0b6e8cacda6baea630bcbb04f7e5e46`.
- Computer Use API test cleanup commit: `d18dc39675b01621d09808b5138ec1b1e903bcb2`.

Validation status: **FOCUSED PYTEST PASS (user-reported); RUFF RETEST PENDING**. The latest lint-only edits have not yet been rechecked locally. The broader Backend suite remains unvalidated after this correction batch; no broader-suite PASS is claimed.

---

## 2026-12-01 — Computer Use feedback ambiguous queue-submission regression follow-up (SOURCE + TEST CORRECTIONS; RETEST PENDING)

Developer-local focused validation after the preceding correction batch:
- Focused pytest command covering 19 Backend test modules: **1 failed, 184 passed, 25 subtests passed, 1 warning** (3.01s).
- Sole failure: `test_keeps_claim_when_queue_submission_raises_ambiguously`. The test's mocked SessionStore returned a generic Mock for the in-lock `get(session_id)` re-read, so the production admission guard correctly refused to claim and never reached the configured Worker exception. The fixture now returns the same durable Session snapshot from both `find_by_request` and `get`.
- Ruff command over seven touched source/test files: **21 findings**. Findings were eight BLE001 exception-boundary annotations in TaskRunner, import ordering/UTC alias issues in Computer Use API tests, and import ordering in Provider execution integration tests. Added narrow BLE001 suppressions with rationale at the TaskRunner durable storage/feedback boundaries and corrected the reported test style issues.

Correction commits:
- TaskRunner exception-boundary rationale: `21edec3d076b0fce417ffcc4b38b9f2d5cea9535`
- Feedback retry test SessionStore fixture: `96e7b84597977e1b3b9bddb3c3022e2c10d73be5`
- Computer Use API test imports/UTC: `19badc79ecae73205e33362901f5fd5efa19abdf`
- Provider integration test imports: `a4afc2229c4e3e94f42f615650b741f9fb77f0e9`

Validation status: **RETEST PENDING**. The only reported pytest failure has a fixture-level cause and is corrected in source, but neither the focused pytest suite nor Ruff has been rerun against these commits. No PASS is claimed. The broader Backend suite remains unvalidated after these changes.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use feedback / RequestWorker / ExecutionEngine regression batch (FAIL; CORRECTIONS COMMITTED; RETEST PENDING)

Developer-reported command: a focused multi-file `pytest -q` run covering:
- `tests/test_task_runner_computer_use_feedback_recovery.py`
- `tests/test_request_worker.py`
- `tests/test_request_worker_task_completion_preparation.py`
- `tests/test_semantic_nlu_diagnostics.py`
- `tests/test_software_factory_e2e_composition.py`
- `tests/test_software_factory_mission_completion.py`
- `tests/test_software_factory_mission_e2e_composition.py`
- `tests/test_software_factory_provider_execution.py`
- `tests/test_execution_engine_response_only.py`
- `tests/test_execution_engine_provider_failure_lifecycle.py`
- `tests/test_execution_engine_provider_request_identity_contract.py`
- `tests/test_execution_engine_multi_provider.py`
- `tests/test_execution_flow.py`
- `tests/test_provider_action_validation_e2e.py`
- `tests/test_provider_execution_integration.py`
- `tests/test_operation_feedback.py`
- `tests/test_computer_use_operation_api.py`
- `tests/test_request_state_response_contract.py`
- `tests/test_provider_tool_adapter_bindings.py`

Reported result: **15 failed, 169 passed, 25 subtests passed, 1 warning** (3.04s). The failures were 11 in TaskRunner feedback recovery, one RequestWorker feedback-claim admission test, one ExecutionEngine request-identity test, one Provider action integration test and one Computer Use approval API test. Reported failure details are retained in the conversation transcript; no unreported test result is inferred.

Developer-reported Ruff result from the same validation cycle: **34 errors**, including I001, SIM117 and RUF059 findings across several test modules. The affected TaskRunner and RequestWorker regression files were corrected for their reported Ruff findings. Unrelated software-factory and request-state test lint findings remain outside this bounded code batch and must be handled separately if full-repository Ruff cleanliness is required.

Remediation on `main`:
- Corrected TaskRunner's comparison against the actual `feedback_dispatch_claim_transition_rejected` status so it re-reads the durable Request claim and classifies an exact duplicate as already-dispatched or a mismatched claim as rejected.
- Wrapped the TaskRunner recovery method with an AsyncMock spy in tests instead of asserting mock APIs on a bound method; isolated recovery-loop dispatch tests from resume-path validation; corrected the compact JSON assertion and configured the ambiguous queue-submission transition fixture.
- Updated the RequestWorker test to use a fresh Request for the accepted-dispatch case after verifying that a missing session guard terminalizes the rejected Request.
- Forced the two affected ExecutionEngine tests through the Provider execution route using an explicit execution intent, avoiding the local response-only admission path.
- Added the missing immutable conversation binding to the approval API test fixture.
- Corrected reported SIM117/import-order/unused-binding findings in the touched TaskRunner and RequestWorker test modules.

Commits: `a82fb05b20c7535fda999b864503f3e1a84810df`, `28543577d8709765091da937143b5b6aa7e8ded8`, `62f7d55e961bea8652fd067c309c0fe7695e89ef`, `4bf17a711831f0a6da990f2cc70c843c828bc7f4`, `502bab5e9faed8459be2e65aced06198703ef432`, `0269957a74c7a202652eb61eb9b097324288e0cb`, `d5a3d1c117ce3f51e325d730ec52c8999a254288`, `136f185b2431062c82bdaf221581a4c67c06d91c`. RequestState test lint follow-up: `a1c67c51b4d539fe7cd673893120d64199281a63`.

Validation status: **RETEST PENDING**. The reported initial run remains FAIL; corrected pytest and focused Ruff results have not yet been supplied. No PASS is claimed.

---

## 2026-12-01 — Diffusers offline-validator test import ordering

Developer-local validation on the preceding revision: 11 passed with one AnyIO/Pytest deprecation warning; Ruff reported one I001 import-order issue in `backend/tests/test_diffusers_offline_install_validation.py`; compileall and `git diff --check` emitted no diagnostics. Corrected the import order only in commit `389df75c8186246b9bce3546d62a6fce10df8842`. Retest of Ruff, focused pytest, compileall, diff-check and the actual wheelhouse command is pending. No offline-install PASS is claimed.

---

## 2026-12-01 — Diffusers sandbox SIGABRT isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer evidence on the previous `main` revision:

- Actual command: `python scripts/validate_diffusers_offline_install.py --archive artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip --wheelhouse-audit artifacts/diffusers-macos-arm64-cp314-build1/wheelhouse-audit.json --output artifacts/diffusers-macos-arm64-cp314-build1/offline-install-validation.json --acknowledge-unreviewed-wheel-execution`.
- Result: `offline_install_command_failed: sandboxed subprocess exited with status -6 and produced no diagnostic output`.
- Interpretation: status -6 is consistent with SIGABRT, but the prior single pip invocation did not identify whether the abort occurred at sandbox/Python startup or while processing a particular wheel.

Correction on `main`: added a sandboxed Python/pip preflight; split pip installation into one subprocess per wheel; enabled Python faulthandler/unbuffered output; and added bounded diagnostics containing stage, wheel filename, executable, exit status and signal. Added focused unit tests for SIGABRT mapping and output bounds.

Source commit: `f6eb9407808e1dd3b4137baa8da02e1a861e2f82`. Test commit: `c4d2116dbd139f2d52d0f5cecb196f5ed7ffc6a2`.

Validation status: developer-local focused tests, Ruff, compileall, diff-check and real wheelhouse retry are pending. No offline installation, MPS, CogVideoX import, video export, security approval, installability or Runtime activation PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator Ruff boundary correction

Developer evidence on main before this correction: focused pytest 9 passed with one AnyIO/Pytest deprecation warning; Ruff reported one BLE001 issue at the CLI exception boundary. The boundary intentionally catches unexpected exceptions so the CLI can emit sanitized, bounded diagnostics instead of an unhandled traceback. Added a narrow BLE001 suppression with an explanatory comment. Retest with Ruff, compileall, git diff --check and the actual wheelhouse command is pending. No offline installation PASS is claimed.

---

## 2026-12-01 — Diffusers offline validator diagnostic follow-up (VALIDATION PENDING)

Developer-local evidence on the current main revision before this correction:

- Focused tests: 8 passed, 1 unrelated AnyIO/Pytest deprecation warning.
- Targeted Ruff: All checks passed.
- Targeted compileall and git diff --check emitted no diagnostics.
- Actual 49-wheel validation still printed only `offline_install_command_failed`; no subprocess cause was visible.

Correction on main: an empty subprocess log now reports the sandbox process exit status. The CLI now retains bounded, sanitized diagnostics for both typed validator errors and unexpected ordinary exceptions, redacting user paths and URLs. Added a regression for unexpected exception sanitization.

Status: source/test correction committed; developer-local pytest, Ruff, compileall, diff-check and real wheelhouse retry are pending. No install PASS, MPS PASS, CogVideoX import PASS, video-export PASS, security approval, installability or Runtime activation is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)
TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Backend full-suite collection blocker and source correction

Developer-local evidence on the pre-correction checkout:

- Command: `pytest -q` (from `backend`).
- Result: collection stopped with one `IndentationError` in `tests/test_task_runner_computer_use_feedback_recovery.py:94`; no full-suite tests ran.
- The source inspection found two over-indented fixture assignments in that test module (lines 94 and 704). Both were corrected on `main` in source commit `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.

Validation status: **RETEST PENDING**. The reported failure is evidence for the old checkout only. No syntax, focused test, or full Backend PASS is claimed for the corrected revision. The previously reported Provider-focused suite remains 91 passed, 1 dependency deprecation warning, and 22 subtests passed; it did not cover collection of the entire Backend suite.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Provider output contract local retest evidence

Developer-local results received after the ProviderBridge fixture correction:

- `pytest -q tests/test_provider_bridge.py`: 30 passed.
- `pytest -q tests/test_provider_output_contract.py`: 14 passed.
- Targeted Ruff check: one remaining `I001` import-spacing finding in `backend/agent/execution/provider_output_contract.py`; ProviderBridge and the test file produced no findings.
- Follow-up source-only formatting correction committed to `main` as `89394f452e8e9280d00d3b7dc43c0b9f284059b9`.

Validation status: the two reported pytest suites are PASS on the developer's local checkout before the formatting-only follow-up. Ruff after the follow-up is PENDING. No full Backend suite, Flutter/Desktop suite, or live Provider E2E is claimed.

---

## 2026-12-01 — Provider strict-format execution regression follow-up

Developer-local evidence received before the fixture correction:

- `pytest -q tests/test_provider_output_contract.py`: 14 passed.
- `pytest -q tests/test_provider_bridge.py`: 28 passed, 1 failed. The failing test requested Python source, but the shared MockProvider fixture returned its unrelated `create file test.txt` response; ProviderBridge correctly rejected that non-Python output with `provider_output_contract_violation`.
- `pytest -q tests/test_provider_output_ingress.py`: 13 passed.
- `pytest -q tests/test_provider_capabilities.py tests/test_capability_profile_registry.py tests/test_provider_tool_capability_profile_resolver.py tests/test_provider_tool_capabilities.py`: 34 passed, 22 subtests passed.
- Targeted Ruff initially reported two import-format findings; developer ran `ruff check --fix`, then the same targeted Ruff check reported `All checks passed!`.

Follow-up committed to `main`: the execution mock now returns valid Python for the explicit Python-source prompt, and a negative execution regression asserts malformed Python fails closed. Ruff import formatting was synchronized in the repository.

Validation status: **FOLLOW-UP RETEST PENDING**. The pre-fix failure remains recorded as FAIL; none of the above results is represented as post-fix evidence. The authoring environment did not execute local tests. Re-run the focused ProviderBridge test, the output-contract tests and targeted Ruff on the updated local checkout before acceptance.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight

Source changes committed:
- `desktop/lib/services/webview_bridge_service.dart`: `45f1affa45900d1e3d719e392138d6f1f132a35d`.
- `desktop/test/services/webview_bridge_service_test.dart`: `86d8aad29d879f1bae5202e2933173ca45a0ed8a`.
- `desktop/test/chat_image_asset_service_test.dart`: `01487cb8104a9a740eb7403972ab017c46394aa2`.
- `backend/tests/test_chat_asset_api.py`: `7d49376a6e35cf8f3273adfa0eb66a3509f9bfaf`.

Regression source covers exact Provider host mapping and suffix rejection, Request ID/capture-generation/image-count metadata validation, all four image-capable Providers' short and canonical IDs, and Backend response correlation mismatches. Developer reported the first focused Flutter run failed at compile time: nullable `metadata` was dereferenced after a custom boolean validator, so Dart could not promote the nullable local (three diagnostics at former lines 400, 402 and 461). Fixed by introducing a checked non-null local `captureMetadata` and using it for subsequent reads; source fix commit `9e283f2da7dd3a87be2eff5f07308acc4438de66`. Focused Flutter rerun, Backend tests, Dart analysis, and live WebView E2E remain pending. Live testing remains deferred until all CPC batches are implemented; Batch 4 remains PARTIAL and no PASS is claimed.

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

## 2026-12-01 — Provider strict output-format contract (SOURCE + REGRESSION; NOT RUN)

Scope:
- Added a local, conservative output-contract resolver for explicit JSON-only and Python-source requests.
- Added matching format instructions to the shared ProviderBridge prompt used by ordinary execution and response-only generation.
- Added strict final-response validation: JSON parsing rejects duplicate object keys and non-standard NaN/Infinity constants; Python AST parsing validates source syntax. One complete matching outer Markdown fence may be removed.
- Invalid strict-format responses fail closed with `provider_output_contract_violation`.
- Added regression source in `backend/tests/test_provider_output_contract.py`.
- Text/document/translation formats other than JSON and Python remain prompt-enforced only; image output remains governed by ADR-127.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Desktop Flutter / WebView / provider-host validation: NOT RUN.
- Live provider E2E: NOT RUN.
- Source inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN.

---

## 2026-12-01 — ADR-080 CU-E startup recovery owner-binding fence (SOURCE + REGRESSION; NOT RUN)

Scope:
- Startup recovery now validates the immutable Request/Session binding before using the Session ID for event-ledger access.
- A mismatch or ordinary validator exception logs only Request ID and exception type, increments the per-Request rejected count, and skips both list_events and resume_computer_use_feedback.
- Recovery continues processing other Requests; the central resume path retains its independent proof checks.
- Regression source covers a Session whose Request ID differs from the recovered Request and asserts zero ledger reads and zero resume attempts.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard adapter exception (SOURCE + REGRESSION; NOT RUN)

Scope:
- Expanded the Request-locked terminal feedback Session guard from a fixed exception tuple to every ordinary `Exception` raised during exact Session re-read, identity/lifecycle validation or deadline parsing.
- Added metadata-only diagnostics containing Request ID and exception type; exception messages and tracebacks are not emitted.
- A failed guard returns false, so atomic Request terminalization and Operation-scope release do not proceed.
- Added regression source using a backend-specific RuntimeError and asserting stable rejection, no detail leakage and no Worker submission.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E initial Session snapshot lookup failure (SOURCE + REGRESSION; NOT RUN)

Scope:
- Wrapped the initial SessionStore.find_by_request read in the central TaskRunner feedback-resume path.
- All ordinary adapter/storage exceptions now return feedback_session_unavailable with Request ID and exception type only.
- No event-ledger read, Operation-scope release, Request terminalization, feedback claim, Worker registration or Provider submission occurs after lookup failure.
- Added regression source asserting metadata-only diagnostics and zero downstream side effects.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E approval-rejection retry ledger hardening (SOURCE + REGRESSION; NOT RUN)

Scope:
- Added one bounded approval-rejection retry helper that checks the exact Request/Session immutable binding and validates the complete durable event ledger before recognizing the exact ApprovalDecided(rejected) event with a feedback projection.
- Removed the second redundant Session/event-ledger read from the retry path; TaskRunner remains the independent digest/feedback validator and atomic claim owner.
- Replaced traceback/exception-message logging on retry lookup failures with Request ID, Operation ID and exception type only.
- Added regression source for malformed event-ledger entries and single-read retry behavior.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / formatting / static validation: NOT RUN.
- Provider/network / Computer Use operation / Desktop / E2E: NOT RUN.
- Source and regression-code inspection only; no PASS is claimed.

Status: SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E feedback API diagnostic boundary (SOURCE COMMITTED; NOT RUN)

- The approval-rejection and terminal Operation feedback API wrappers now use metadata-only error logging and no longer emit caught exception tracebacks or messages.
- Tests: NOT RUN by explicit user instruction.
- Ruff / compileall / static validation: NOT RUN.
- Runtime / Provider / Desktop E2E: NOT RUN.
- Source inspection only; no PASS is claimed.
---

## 2026-12-01 — ADR-080 CU-E upstream scope-release deferral (SOURCE COMMITTED; NOT RUN)

Scope:
- Removed the approval-rejection route's standalone Request Operation-scope release before TaskRunner feedback admission.
- OperationTerminalVerificationUseCase now defers Request scope release when a live awaiting Request has the exact durable feedback-bearing OperationVerified/Reconciled event and the Session is in idle feedback state.
- TaskRunner's existing atomic transition is now the sole owner of releasing the matching Request Operation scope and persisting the digest-bound queued feedback claim for these paths.
- No regression/test files were modified, per explicit user scope.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / static validation: NOT RUN.
- Runtime / Provider / Desktop E2E: NOT RUN.
- Source inspection only; no PASS is claimed.

Status: SOURCE IMPLEMENTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic Operation-scope release + feedback-claim transition (SOURCE + REGRESSION COMMITTED; NOT RUN)

Scope:
- Added one RequestStateManager persistence transition that clears the exact Operation scope and records the matching feedback Operation ID, digest, queued claim state and Request queued status in a single store save.
- Replaced TaskRunner's two-save sequence with the atomic transition inside the existing Session revision / Request admission lock.
- Added RequestStateManager regression source asserting one save on success and no in-memory state mutation when the save raises. RequestStore uses atomic file replacement, so a failure may leave either the old or new complete durable snapshot depending on the failure point, but never a partial scope/claim combination.
- Updated TaskRunner regression source to assert the combined API is the only feedback claim transition used by the resume path.

Validation:
- Tests: NOT RUN (explicit user instruction).
- Ruff / compileall / static validation: NOT RUN.
- Runtime / Provider / Desktop E2E: NOT RUN.
- Source inspection only; no PASS is claimed.

Status: IMPLEMENTATION COMMITTED; VALIDATION NOT RUN; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 Provider WebView image-output transfer (SOURCE + REGRESSION COMMITTED; DEVELOPER VALIDATION PENDING)

Source path now connects:
- Desktop fresh assistant-node image capture with exact bridge `request_id` and DOM capture generation;
- bounded JPEG/PNG/WebP extraction (four images maximum, 4 MiB each, 16 MiB aggregate, dimensions/pixel bounds) using incremental response-body reads;
- authenticated `POST /api/v1/chat-assets/provider-output` upload and generation-scoped cleanup using `LocalBackendAuth`;
- Backend active Request, Provider, conversation and explicit image-intent checks, fixed-profile `image_generation` gating (ChatGPT/Gemini/Copilot/Perplexity; Claude excluded), full raster validation, transient generated asset creation, and capture-generation metadata;
- ProviderBridge opaque asset reference verification and assistant transcript marker insertion;
- recursive terminal transcript extraction and existing Chat image asset rendering path.

Regression source added/extended:
- `backend/tests/test_provider_output_ingress.py`
- `backend/tests/test_chat_asset_api.py` (including failed-capture cleanup)
- `backend/tests/test_conversation_terminal_persistence.py`
- `desktop/test/chat_image_asset_service_test.dart` (upload and cleanup)
- `desktop/test/services/webview_bridge_service_test.dart`
- `desktop/test/widgets/conversation_timeline_test.dart`

Implementation commits include Backend ingress/asset/ProviderBridge changes and Desktop capture/upload changes on `main`; docs/contracts updated under ADR-127, Chat Asset Management and Desktop WebView Bridge.
Developer-reported Backend validation on 2026-12-01: the seven-module `python -m unittest` command completed twice, each time with **87 tests passing** (latest run: 1.196s). The output also contained three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` RuntimeError diagnostics; they did not fail the test run and remain a follow-up diagnostic. Ruff then reported 10 findings (import ordering plus unused exception binding and nested conditional); the corresponding source corrections were committed to `main` in follow-up commits `45b9c192`, `6e8a69a5`, `3193b6ae`, `fa565579`, `7e6c9608`, `52f8b22a`, `78d3fff0`, and `341a6f25`. The developer's command sequence showed no output from `compileall` or `git diff --check`, consistent with successful completion, but those are recorded as developer-reported rather than independently executed.

**Latest developer rerun:** the focused seven-module unittest command again reports **87 tests passing**. Ruff still reports three `I001` import-order findings in `backend/api/providers.py`, `backend/api/task.py`, and `backend/tests/test_provider_output_ingress.py`; the prior attempted import cleanup did not resolve them. These remain open and require applying Ruff's exact formatter diff before claiming lint-clean. Dart formatter, Flutter analyzer, focused Flutter tests and live macOS Provider WebView-to-Chat image acceptance remain pending. No PASS is claimed for Ruff or live E2E. Provider-specific DOM selector compatibility also remains a review gate. Feature status: SOURCE IMPLEMENTED / BACKEND TESTS REPORTED PASS / RUFF RE-RUN PENDING / E2E NOT ACCEPTED.

---
## 2026-12-01 — ADR-080 CU-E unexpected feedback-ledger read exception (SOURCE + REGRESSION; NOT RUN)

- Source: backend/agent/task_runner.py.
- Regression source: backend/tests/test_task_runner_computer_use_feedback_recovery.py.
- Change: the central feedback resume path now normalizes every ordinary exception from durable Session event-ledger reads to feedback_event_ledger_unavailable; diagnostics expose only Request ID and exception type.
- Fail-closed effects: no Operation-scope release, Request terminalization, feedback claim preparation or Worker submission occurs after the read failure.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Computer Use operation or E2E were executed.
- Result: SOURCE + REGRESSION CODE / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers per-wheel Trust Decision evaluator (SOURCE + REGRESSION COMMITTED; DEVELOPER VALIDATION PENDING)

Scope: digest-bound aggregation of the 49-wheel builder inventory, PEP 740 report, manually reviewed PyPI publisher allowlist, and P0 GitHub/SLSA report. Added `backend/scripts/evaluate_diffusers_trust_decision.py` and focused tests. The evaluator independently hashes the wheelhouse archive and each wheel, checks exact ZIP inventory, binds PEP evidence to archive/audit hashes and each wheel tuple, and binds positive PEP results to the exact allowlist hash and expected repository. External evidence is bound to the exact PEP report and reviewed external policy. Discovery-only repository matches remain manual review. Per-wheel outcomes retain separate PyPI and GitHub evidence channels. No install/import/execute/sign/activation occurs; global trust flags remain false.

Both evidence producers now emit the required source bindings. Old PEP and external reports lack one or more required bindings and must be regenerated; they are not accepted as current evidence. The evaluator's JSON output is a local review artifact; its hashes bind inputs but do not provide tamper-proof report signing.

Validation commands: NOT RUN by developer on this revision. Pytest, Ruff, compileall and `git diff --check` remain pending. No PASS is claimed.

Follow-up source/test commits: PEP report allowlist binding `1f227cd443a9e51616c511ad1d3e13a703122a6a`; evaluator allowlist enforcement `93062358b5ece610e3f56f37b8c20bf384f1244e`; focused PEP/evaluator regressions `6c6a8bc56ecd6a2b4095e4dfc2d920f4ad03923c`, `a1c6fee310f4aaf38161c6a28556f49c8bd3735c`, `0fe0595937e51f23fb5117f22ae173a29446603d`, `92455895a67e51e87996415275aaad914c223428`. Documentation sync commits: `bf89d5fe482b2dcff2c267ade0ee64ca3359df0f`, `38d974d528d21407a80b39d5f4815d06bcae1865`, `5ea8abc0e48a3657eab2047812e4fe1e1659d74d`, `127d0094f9e628babbb94ef04f9dfa9731dd41a7`, `44c9ae464074f3cb661c348384d9905da8c22e4c`. Strict external policy URL/workflow and verifier-output checks: source `1b266484185a67c20d79734795266addb4a616a8`; regression `a40e50a81647bb1f34999a32df4d916c56ad4b05`.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

- Source: `backend/agent/core/request_state.py`, `backend/agent/execution/request_worker.py`, `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_request_worker.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: a missing/false/raising final Session guard now terminalizes the exact queued feedback Request inside the RequestStateManager admission lock, eliminating the interval in which a competing Worker could register before the parent Request is failed.
- Claim semantics: the durable feedback Operation ID, digest and queued state are retained; initial stale/mismatched claims are rejected without this terminalization. TaskRunner no longer calls `set_response()` after admission returns.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers P0 focused-test fixture correction (SOURCE COMMITTED; RERUN PENDING)

Developer-reported focused test run on main `32655d70ff1169ef3157300f0a35a6eb1c4fecd6`: 1 passed, 9 failed. The common root cause was the test helper's synthetic policy fixture omitting `policy_evidence`, which the production policy parser correctly requires. The checked-in production policy already supplied evidence URLs; therefore this was a regression-fixture defect, not evidence that the actual policy file was invalid. Updated Torch, Accelerate and Safetensors fixture rows with explicit policy evidence. Also corrected Ruff I001 import ordering and SIM117 nested context managers in the test module.

Commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`. Validation of this correction has NOT been reported: pytest, Ruff and compileall must be rerun on the new HEAD. The user's compileall command emitted no diagnostics, but it ran against the pre-correction checkout. No PASS is claimed. Real P0 wheelhouse rerun remains pending.
---

## 2026-12-01 — Diffusers P0 external-attestation diagnostic corrections (SOURCE + REGRESSION; LOCAL VALIDATION / P0 RE-RUN PENDING)

Developer-reported command on the real macOS wheelhouse, using GitHub CLI 2.106.0, completed report generation but returned `external_attestation_verifier_unavailable` for all three P0 wheels. The report showed:
- Torch 2.15.0: GitHub API HTTP 404 for the exact `pytorch/pytorch/attestations/sha256:<wheel digest>` endpoint.
- Accelerate 1.16.0: GitHub API HTTP 404 for the exact `huggingface/accelerate/attestations/sha256:<wheel digest>` endpoint.
- Safetensors 0.8.0: GitHub CLI rejected simultaneous `--signer-repo` and `--signer-workflow` selectors.

Corrections committed to `main`: classify only HTTP 404 responses from the GitHub attestation-by-digest endpoint as `external_attestation_not_found`; invoke the exact workflow selector without the mutually exclusive signer-repository selector. Added regression source for both behaviors and adjusted the Safetensors command assertion.

Commits: source `4885ff2b350590224a012d118a3356e4c99f1495`; tests `f3e056965191f850220c897953057cdf1f7c55f8`, `cb3786f0c5c0451582fc51bd3a0b2bbbee92c458`.

Validation: NOT RUN in this environment. No pytest/unittest, Ruff, compileall, diff-check or rerun against the developer's real wheelhouse has been performed after these commits. The user's previous output is diagnostic evidence only; it is not a PASS. Torch/Accelerate have no matching attestation in the queried repository/digest endpoint based on the reported 404; this does not establish wheel invalidity. Safetensors signature verification remains pending. Publisher identity, signed and installable flags remain false.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN) — Commit `5353683636a1d8246c7bd1d35edb49de36cf2115`

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

- Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`.
- Regression source: `backend/tests/test_request_state_response_contract.py`, `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.
- Change: deadline/session-expiry and iteration-budget terminal outcomes now revalidate the exact Session under the Request admission lock and persist the failed Request response plus Operation-scope release in one Request-store save.
- Regression cases: successful atomic terminalization clears both Operation binding fields; a stale/false Session guard leaves the Request and Operation binding unchanged; TaskRunner no longer calls release_operation_scope and set_response separately for these branches.
- Commands: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, static/type checks, Provider/network requests, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed.
- Result: SOURCE + REGRESSION CODE COMMITTED / NOT RUN / NOT VERIFIED. No PASS is claimed. CU-E remains PARTIAL.
---



## 2026-12-01 — per-wheel diffusers structural security review (SOURCE + REGRESSION; VALIDATION NOT RUN)

Scope:
- Added a non-executing per-wheel structural inspection stage bound to the exact wheelhouse archive, builder audit and per-wheel Trust Decision report.
- Checks nested wheel ZIP member paths/types/counts/sizes/compression ratios, distribution METADATA identity, WHEEL tags and per-member RECORD hashes/sizes.
- Records native binaries, .pth/sitecustomize startup hooks, bundled scripts and console entry points; classifies P0/P1/P2 review priority without making a safety assertion.
- Added regression tests for successful digest-bound inspection, startup-hook escalation, RECORD digest rejection, stale Trust Decision binding and archive digest drift.
- Added a review triage policy. Every wheel remains pending human review; no security/install/runtime approval is granted.

Validation:
- `pytest tests/test_evaluate_diffusers_security_review.py -q`: NOT RUN locally.
- `ruff check scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: NOT RUN locally.
- `python -m compileall -q scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: NOT RUN locally.
- `git diff --check`: NOT RUN locally.
- Real 49-wheel structural review: NOT RUN.
- Source-code review and malware analysis: NOT performed by this automated stage.

Result: SOURCE + REGRESSION COMMITTED / LOCAL VALIDATION PENDING. No PASS is claimed. Wheel installation and Runtime activation remain blocked.


## 2026-12-01 — Diffusers 49-wheel structural security review (LOCAL VALIDATION PASS; SECURITY APPROVAL PENDING)

Scope:
- Ran the non-executing structural inspector against the developer's actual macOS ARM64 CPython 3.14 wheelhouse ZIP, builder audit and regenerated Trust Decision report.
- All 49 wheel archives passed structural checks, including nested ZIP member/path/type constraints, distribution metadata identity, WHEEL tags and per-member RECORD size/digest verification.
- Review triage: P0=5, P1=11, P2=33. Categories: core_runtime=5, installer_tooling=1, native_or_startup_execution_surface=10, pure_python_distribution=33.
- Every package remains pending human review. This scan does not perform source-code review or malware analysis and does not install, import or execute wheel contents.

Validation evidence (developer-reported local execution, 2026-12-01):
- `python -m pytest tests/test_evaluate_diffusers_security_review.py -q`: 7 passed, 1 warning in 0.06s. Warning: AnyIO pytest plugin imports deprecated _pytest.python.CallSpec2; no test failure.
- `ruff check scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: All checks passed!
- `python -m compileall -q scripts/evaluate_diffusers_security_review.py tests/test_evaluate_diffusers_security_review.py`: completed without diagnostics.
- `git diff --check`: completed without diagnostics.
- Structural review command against artifacts/diffusers-macos-arm64-cp314-build1/diffusers-macos-arm64-cp314-wheelhouse.zip: status=security_review_completed; package_count=49; manual_review_pending_count=49; priority_counts P0=5/P1=11/P2=33; category_counts core_runtime=5/installer_tooling=1/native_or_startup_execution_surface=10/pure_python_distribution=33.

Result: STRUCTURAL REVIEW PASS for all 49 wheel archives. security_approved=false, installable=false, and runtime_activation_eligible=false. Source-code review, malware analysis, offline installation, import smoke, MPS validation and inference remain NOT RUN.

Implementation commits: source 827d75ce80fbe8b0b6fd1fddde2aa9fe2578efbd; regression 1ce3d84918fc05e5784a212bff0a57ec01632181.


## 2026-12-01 — Diffusers disposable offline-install validator (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Scope:
- Added a separate validation-only command for the exact macOS ARM64 CPython 3.14 builder archive. It is separate from the managed installer and does not write the Runtime root or Registry.
- Validates builder audit schema/target, archive filename/size/SHA-256, exact wheel inventory, pinned roots, each wheel's filename/project/version/size/SHA-256 and exact stored ZIP member set before extraction.
- Creates a disposable copied-interpreter venv, installs direct wheel paths with pip index access disabled, then checks pip consistency, exact versions, core imports, CogVideoXPipeline, MPS built/available, and a synthetic MP4 export.
- Runs installation/import subprocesses through macOS sandbox-exec with deny-default and deny-network rules; restricts writes to the temporary validation root and deletes that root after completion. Missing sandbox support fails closed.
- Requires explicit --acknowledge-unreviewed-wheel-execution. This is operator acknowledgement to execute unreviewed package code in the sandbox, not a security approval.
- Report explicitly keeps Registry modified=false, Runtime activated=false, publisher_identity_verified=false, signed=false, security_approved=false, installable=false and runtime_activation_eligible=false.

Validation:
- Focused pytest: NOT RUN by developer.
- Ruff: NOT RUN by developer.
- compileall: NOT RUN by developer.
- git diff --check: NOT RUN by developer.
- Real 49-wheel offline installation validation: NOT RUN.
- No PASS is claimed. Existing structural review success is not installation evidence; human source-code/malware review remains pending.

Source commits: module bf53c62d054f47e597ed0cc9fdbbe5b6dd0a0103, script 70fa3941f7c504c1dbd25a62c447809c747440fc; hardening commits 0c99ab8b0dfc7609f6b1ae76567e149eff2cc015, b8a7feaa30634b73205689cc9680f04a051f73d0, 35fd0e77ef0f63777d25defd231d5bbd721cba6d, a9effb99e3c4fde897f0d4db503b060abf922bf5; CLI/test commits 2061ccc54a98e3711118fa419c70a80f44b70949, 8c2ebfc0b6d6e9b8f65c84b6501baa8d250b3a2e, dd2b7224fac18f4f4df06fbb9cbff69864571fe7, de6c65c5601e8993f6c442765beb73e311c4c248, f7fc9722920fe9e3f5b4dc988fec470f1bd6be96, 890d4b5f1ca9ff0e6fcc5a00ca39910988dc2bb5.


Implementation follow-up commit references: sandbox filesystem allowlist `890d4b5f1ca9ff0e6fcc5a00ca39910988dc2bb5`; process-group timeout cleanup and final source revision `5170881fe2184ac6a40299068610fea2e5205195`. These commits do not change the validation status above: local execution remains NOT RUN.


## 2026-12-01 — Diffusers offline validator first-run failures and remediation (REVALIDATION PENDING)

Developer-reported first run on macOS CPython 3.14:
- Focused pytest: 5 passed, 2 failed.
- Failure 1: duplicate audit project mutation returned wheelhouse_package_identity_invalid rather than the expected wheelhouse_audit_package_invalid. Root cause: duplicate projects were not tracked separately from inventory filename keys.
- Failure 2: sandbox profile canonicalized the macOS temporary directory to /private/var/... while the test asserted the non-canonical /var/folders/... spelling.
- Ruff: I001 and RUF100 in the CLI import bootstrap, plus SIM117 in the nested test context.
- compileall and git diff --check commands were included in the developer transcript but no diagnostics/output were shown.
- Actual disposable install command returned offline_install_command_failed. The implementation discarded stdout/stderr, so the exact failure cause was unavailable.

Source remediation on main:
- Added an independent project-name set for duplicate distribution detection.
- Updated the sandbox regression to assert the resolved canonical path.
- Reworked the CLI bootstrap through importlib to remove import-order suppression.
- Flattened the nested test context.
- Captures a bounded subprocess output tail in a file inside the temporary sandbox, redacts local paths and URLs, and includes only a sanitized bounded diagnostic in the raised error. Existing process-group timeout termination remains.
- Source commits: 8b463c897b7a6a6a888b74abcb388bdef4ff9cd4; CLI 64d3d7b74db24a0130899ce21ceef13f54b6a67e; tests 8c48e8e4964ec7db250e031fd6be3bdbcaa30277 and 4435c861507f6fcfe989774d7459b07846ea71e2; URL redaction e9d7c1e724d2d11a6c4a9e749579ed09a0dc52de.

Validation status: corrected pytest/Ruff/compileall/diff-check NOT YET REPORTED. Actual 49-wheel offline install validation remains unverified; the previous attempt failed without diagnostics. No PASS is claimed.



## 2026-12-01 — Offline validator CLI diagnostic visibility

The developer reran the disposable offline install validator after the subprocess-output capture remediation. The CLI still printed only `offline_install_command_failed`, despite the validator constructing a bounded, path- and URL-redacted diagnostic. Root cause: the CLI's final exception filter accepted only a bare error token and discarded the optional diagnostic suffix. The CLI now preserves a bounded suffix only for `DiffusersOfflineInstallValidationError`; unexpected exception types remain generic. A regression test asserts the sanitized diagnostic reaches stderr. Focused test/Ruff/compileall/diff-check and the real wheelhouse validation must be rerun. No install PASS is claimed.


## 2026-12-01 — Offline validator Ruff import-order correction

The developer reran the focused offline validator checks after the diagnostic-visibility fix. Pytest passed (8 tests). Ruff reported one I001 import-order issue in the new CLI diagnostic regression test; this commit separates the aliased `main` import into the Ruff-required import group. The user-reported compileall and `git diff --check` commands emitted no diagnostics. Ruff and the complete focused checks must be rerun after this formatting-only correction. The actual wheelhouse install has not yet been rerun and remains unverified.


## 2026-12-01 — Diffusers macOS offline installation plan registration (DOCUMENTATION ONLY)

**Scope:** Added `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md` and linked it from project context.

**Command:** No tests or static validation were run; this change only records a plan.
**Result:** NOT RUN.
**Evidence:** Documentation plan committed; this is not implementation or installation evidence.
**Status:** PLAN RECORDED / IMPLEMENTATION NOT STARTED / OFFLINE INSTALLATION NOT VERIFIED. Existing sandbox blocker and prior security/installability flags remain unchanged.



## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 (VALIDATION NOT RUN)

**Scope:** Added `backend/agent/inference/diffusers_offline_bundle_contract.py`, `backend/tests/test_diffusers_offline_bundle_contract.py`, and `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md`; updated the Diffusers offline implementation plan and project context.

**Contract:** v1 manifest is fixed to macOS arm64 / Metal intent / macOS 15.0+ / CPython 3.14 / cp314 and pinned roots torch 2.15.0, diffusers 0.43.0, transformers 5.24.1, accelerate 1.16.0. It validates strict schema, wheel identity/tags, canonical inventory, dependency closure, lock metadata and deterministic fingerprint; it derives a local candidate identity without online resolution.

**Commands:** NOT RUN in this execution. No local repository checkout/runtime was available to execute pytest, Ruff, compileall or git diff checks.
**Result:** NOT RUN.
**Tests:** Focused tests authored; not executed.
**Operational validation:** Bundle build, archive member/byte verification, offline installation, Runtime publication, macOS Sandbox, MPS and inference NOT RUN.
**Evidence:** Source/test commits `a119b036bd67bafea3df7c567d27799dd12f2a26`, `3ccecb24a00ec1e5d8bdad1417a53190a937aed6`, `b11fab422dcb04c3983578efad48278785f24d70`, `70e1ee2ca1be20bdb645c1be5fed13e67d9bb50f`, `c0cdbc01ec787052ea21edfcaf43676493d8c690`; protocol commit `c4784c5a8d800c76066166c87b17ffe30439d399`.
**Status:** SOURCE + TESTS COMMITTED / LOCAL VALIDATION PENDING / BATCH 1 NOT PASS. Existing installability, publisher identity and runtime activation claims remain unchanged and false.


## 2026-12-01 — ADR-080 CU-E Session-admission terminalization failure handling (VALIDATION NOT RUN)

**Scope:** backend/agent/task_runner.py and backend/tests/test_task_runner_computer_use_session_admission.py.

**Implementation:** Session-admission failure diagnostics now expose only Request ID and exception type. TaskRunner checks the boolean result of Request terminalization and normalizes ordinary transition exceptions. It distinguishes computer_use_session_admission_terminalization_rejected from computer_use_session_admission_state_unavailable, sets request_terminalized=false for both, and returns before Worker admission. Two regression cases cover false and exceptional Request transition outcomes and sanitized diagnostics.

**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Evidence:** Source commits ae512d41170e4fda5f6d305692577a625814873f and 5fc9a661ac6bf41d97987b191011f9e2465e0718; regression commits 9b622d6aeba758b7a0aead41f4150805e64bdda4 and 47e4df9ff4a53d09cb44940474cbf97c03099e55.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E interrupted Task Session-admission recovery (VALIDATION NOT RUN)

**Scope:** backend/agent/core/request_state.py and backend/tests/test_request_state_persistence.py.

**Implementation:** Startup recovery recognizes fully bound Task-level Computer Use Requests left in created state, revalidates the exact Request identity and admission binding under the admission lock, persists failed with reason computer_use_session_admission_interrupted, and invokes the existing terminal callback. Ordinary Requests and local-chat created Requests without the Task-level binding remain unchanged. The terminal callback uses the existing Request/Session reconciliation protocol, including the active-Operation uncertainty fence.

**Regression source:** Two cases added for interrupted Task-level admission and non-Task created Request preservation.
**Evidence:** Source commits 5073eafbfedb34a787871ed287e2246606fc04ee and fb0e09f2488ff772cc3ae106817d3ff4ebf6d152; regression commit 8d2a10569fef8af9c2fd3bcd0fe2328755ee2a91.
**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup recovery candidate isolation (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py` and `backend/tests/test_request_state_persistence.py`.

**Implementation:** Startup recovery now snapshots Request candidates independently, skips invalid keys/non-dictionary states/key-state identity mismatches and ordinary deepcopy failures with metadata-only diagnostics, and revalidates exact live Request ID/status under the admission lock before terminalization.

**Regression source:** One case covers an uncopyable Request and a non-dictionary Request preceding a valid interrupted Task-level Request; it verifies that the valid candidate is still recovered and sensitive exception text is not logged.
**Evidence:** Source commits `dfa0110e81d40de14c4700c922d0703c846530bb` and `f8815c2102aa057a546f1c12cfc9cdceedd5e342`; regression commit `62e5fc23c3da3436c2c3551404217c4eb675c777`.
**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and all other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 1 focused Flutter regression tests

**User-reported command:**
```bash
flutter test \
  test/services/bridge_server_test.dart \
  test/services/webview_bridge_service_test.dart \
  test/webviews/webview_bridge_service_lifecycle_test.dart \
  test/webviews/webview_bridge_service_semantic_extraction_test.dart```

**Observed result:** `All tests passed!` (final progress: `+143`). The earlier Dart compile failure caused by the duplicate local name was resolved by commit `f93fe0859635eaad4898c553797b2d5d0653bdde`.

**Scope:** This is focused automated regression evidence for the four named test files only. Dart format, full `flutter analyze`, and live WebView smoke/E2E validation have not been reported and remain pending. Batch 1 is therefore not yet fully accepted. No local-model path was changed.

## 2026-12-01 — CPC-001 Batch 1 analyzer follow-up

The developer-reported focused Flutter test run completed successfully (`All tests passed!`). The subsequent full `flutter analyze` exposed an unrelated malformed duplicate tail in `desktop/lib/widgets/conversation_timeline.dart`: a truncated fragment followed by duplicate widget/class declarations, plus an undefined `imageAssetId` reference in the retained timeline renderer. The source was repaired on `main` by removing only the malformed duplicated suffix, retaining the first complete implementations, and deriving the active image asset ID from the already-parsed asset ID list. This change does not alter local inference/routing behavior or the CPC cloud-provider bridge scope. The analyzer must be rerun against this revision; no analyzer PASS is claimed. Formatter and live WebView smoke/E2E validation remain pending.


## 2026-12-01 — ADR-080 CU-E startup Recovery persistence isolation (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py` and `backend/tests/test_request_state_persistence.py`.

**Implementation:** Recovery persistence is isolated per Request. When RequestStore.save raises, Backend reads back the record and confirms Request ID, target status, update timestamp and recovery reason before accepting a possible post-replace commit. Unconfirmed transitions are not reflected in memory and do not invoke terminal cleanup. Independent candidates continue. Uncertain durable-completion writes do not fall through to an interrupted-failure transition.

**Regression source:** Added coverage for a save failure before replacement (later candidate still recovers), an exception after replacement (read-back confirms the persisted transition), and uncertain durable-completion persistence (the Request is not downgraded to failed).
**Evidence:** Source commit `ba172a672e94eaa42a502cd7c862413a1d31275d`; regression commits `f7ff7548648aff0b1137ad2260216ef21c637260` and `44d3df65c69baf15dd77eda369a6d326e3238c18`.
**Command:** NOT RUN (explicit user instruction).
**Result:** NOT RUN.
**Tests:** Regression source added; not executed.
**Static validation:** Ruff, formatter, compileall, type checks and all other static checks NOT RUN.
**Operational validation:** Provider, Tool Dispatch, Computer Use, macOS/TCC and E2E NOT RUN.
**Status:** NOT RUN — no PASS is claimed. ADR-080 CU-E remains PARTIAL.

## 2026-12-01 — Diffusers Batch 3 read-only offline bundle verification (FOCUSED LOCAL VALIDATION PASS)

**Scope:** first bounded Batch 3 slice: verify a transferred release ZIP before any extraction or package-controlled execution.

**Implementation:** Added `backend/agent/inference/diffusers_offline_bundle_verifier.py`. It requires the caller-supplied detached archive SHA-256, rejects unsafe archive paths/file types and excessive sizes, checks duplicate/unexpected/missing ZIP members and path traversal, parses the existing v1 manifest contract, verifies exact inventory, and streams lock/wheel bytes to verify declared sizes and SHA-256. ZIP CRC validation is included. The verifier returns an integrity-only result and always reports `installable=False`.

**Regression source:** `backend/tests/test_diffusers_offline_bundle_verifier.py` covers successful read-only verification, archive digest mismatch, duplicate/unexpected members, tampered wheel bytes and malformed expected digest. Tests use a stub manifest parser for archive-boundary isolation; the existing contract suite separately owns manifest-schema semantics.

**Developer-reported local validation:**
- `python -m pytest tests/test_diffusers_offline_bundle_verifier.py -q` — **6 passed**. Two warnings: the existing AnyIO/pytest deprecation (`CallSpec2`) and the intentional duplicate-ZIP-member fixture warning.
- `ruff check agent/inference/diffusers_offline_bundle_verifier.py tests/test_diffusers_offline_bundle_verifier.py` — **All checks passed** after fixing C401 and two SIM117 findings in the test file.
- `python -m compileall -q agent/inference/diffusers_offline_bundle_verifier.py` — completed successfully (reported before the lint-only test edits).
- `git diff --check` — completed successfully (reported before the lint-only test edits).

**Status:** focused verifier tests and targeted Ruff PASS. Compileall and diff-check were also reported successful on the pre-lint-fix state; they have not been rerun after the test-only cleanup. This is not a full Batch 3 or installer PASS. No archive extraction, pip, imports, venv creation, Runtime Registry publication, activation or inference was performed. The managed installation path remains security-blocked pending supported macOS process isolation.

**Source commit:** `303ffa08414c85e905811fae84961d58edc7c39b`. **Test commit:** `193109c31dfa36e19f8b4c1d3731c03c0d95f9e6`.


## 2026-12-01 — Diffusers offline Runtime candidate identity (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

**Scope:** `backend/agent/inference/diffusers_offline_bundle_candidate.py` and `backend/tests/test_diffusers_offline_bundle_candidate.py`.

**Implementation:** Added a candidate schema distinct from the PyPI-bound candidate. Construction accepts only the verifier result, re-verifies the archive against the detached SHA-256, and rejects archive size, manifest or bundle identity drift. Candidate fingerprint binds target, CPython version, bundle fingerprint, archive digest/size and sorted wheel project/version/size/digest tuples. Candidate remains non-installable and reports publisher identity/signature as unverified.

**Regression coverage authored:** offline source-kind and trust-state fields, exact archive re-verification, non-verifier input rejection and archive identity drift rejection.

**Source commits:** `c92f7df676b2bcb103136c871a8a9bfb614a342d` (candidate + tests + documentation); `824d59d081efef7d6a39bbe32ef8cf40e4e443f7` (SHA-256 pattern correction).

**Validation:** Developer-local pytest, Ruff, compileall and `git diff --check` NOT RUN/NOT REPORTED. No PASS is claimed. No installer integration, package execution, Registry publication or Runtime activation occurred.

## 2026-12-01 — Diffusers Batch 3 offline candidate focused validation

**Scope:** `backend/agent/inference/diffusers_offline_bundle_candidate.py`, `backend/tests/test_diffusers_offline_bundle_candidate.py`, and the read-only offline bundle verifier regression suite.

**Developer-local evidence reported:**  
- `python -m pytest tests/test_diffusers_offline_bundle_candidate.py tests/test_diffusers_offline_bundle_verifier.py -q`: **9 passed, 2 warnings** (AnyIO/pytest deprecation and intentional duplicate-ZIP fixture warning).  
- `ruff check agent/inference/diffusers_offline_bundle_candidate.py tests/test_diffusers_offline_bundle_candidate.py`: **All checks passed!** after import-order correction commit `3d10746d3eed8f80ea5b0cd5d203604fe5d58b07`.  
- `python -m compileall -q agent/inference/diffusers_offline_bundle_candidate.py`: completed without reported diagnostics.  
- `git diff --check`: completed without reported diagnostics.

**Status:** PASS for this focused offline verifier/candidate source-and-test slice only. This does not validate managed installation, package execution, Registry publication, Runtime activation, MPS inference or publisher identity. Package execution remains blocked pending a supported macOS isolation boundary.

## 2026-12-01 — Diffusers Batch 3 macOS isolation primitive (VALIDATION PENDING)

**Scope:** `backend/agent/inference/diffusers_offline_sandbox.py` and `backend/tests/test_diffusers_offline_sandbox.py`.

**Implementation:** Added a dedicated Seatbelt runner with deny-by-default policy, explicit network denial, stage-only writes, bounded system/Python/staging reads, a sandboxed `/usr/bin/true` preflight, no-shell process launch, timeout and process-group cancellation. The regression suite covers network/write policy, private-stage enforcement, nonzero preflight failure and the guarantee that payload process creation does not occur after preflight failure.

**Validation:** NOT RUN locally yet. No pytest, Ruff, compileall or diff-check PASS is claimed. The existing target-host `sandbox-exec` SIGABRT remains a known blocker. The runner is not yet integrated into managed offline installation.


## 2026-12-01 — CPC-001 Batch 4 focused Flutter regression validation

**Developer-reported command:**
```bash
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart
```

**Observed result:** `00:01 +54: All tests passed!` Both named test files completed successfully after the nullable capture-metadata promotion fix in `9e283f2da7dd3a87be2eff5f07308acc4438de66`. The output includes expected negative-case diagnostics for rejected retired interaction kinds, missing non-target test controllers, and a semantic-marker mismatch fixture; the test runner's final result is PASS.

**Scope:** Focused automated Flutter regression evidence for these two files only. This does not establish all-provider ordinary-response coverage, provider-specific live DOM selector compatibility, real image-byte capture from provider pages, integrated Desktop/Backend E2E, or live macOS WebView acceptance. Those checks remain deferred to the planned final integrated acceptance. No local-model path was changed.


## 2026-12-01 — CPC-001 Batch 4 all-provider correlation regression source

Added a focused test matrix covering all five cloud WebView Providers (short and canonical IDs): ordinary `execution` and explicit `planning` admission, rejection of retired/unknown interaction kinds, and exact request-ID capture correlation. Source commit: `2fa262442e78e4eeb7e9a604b8fa19b856bde137`.

**Validation:** The previously reported 54-test run predates this additional test. The updated `webview_bridge_service_test.dart` has not yet been rerun; no PASS is claimed for the new matrix until the developer reports its result. This remains source-level contract coverage, not live Provider WebView E2E.


## 2026-12-01 — CPC-001 Batch 4 updated focused Flutter validation

**Developer-reported command:**
```bash
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart
```

**Observed result:** `00:01 +55: All tests passed!` This run includes the all-five-provider short/canonical ID matrix added in `2fa262442e78e4eeb7e9a604b8fa19b856bde137`. The test matrix confirms execution/planning admission, rejection of retired/unknown interaction kinds, and exact request-ID correlation for all five cloud WebView Providers.

**Scope:** PASS for the two named focused Flutter test files (55 tests total). This is not a claim of provider-specific live DOM compatibility, real provider-page image-byte capture, integrated Desktop/Backend E2E, or live macOS WebView acceptance. Those remain deferred to final integrated acceptance.

## 2026-12-01 — Diffusers Batch 3 Managed Offline Runtime Installer integration (VALIDATION PENDING)

**Scope:** `backend/agent/inference/runtime_manifest_v2_installer.py`, `backend/agent/inference/runtime_registry.py`, `backend/agent/inference/diffusers_offline_sandbox.py`, and focused installer/sandbox/Registry tests.

**Implementation:** Added the transferred-archive installation entry point to the existing managed installer. It revalidates the candidate and archive, opens the archive with no-follow semantics and verifies its digest again, streams only manifest-declared wheel members into private owned staging and rechecks each wheel digest. Venv creation, explicit `pip install --no-index --no-deps`, `pip check` and exact-version/import/MPS probes run only through the network-denying sandbox runner. Publication remains inactive and uses the existing ownership marker, fsync, atomic rename and Registry transaction. Registry `offline_bundle` provenance binds bundle fingerprint, archive digest/size and CPython 3.14 separately from PyPI records.

**Regression coverage authored:** candidate drift fails before Runtime storage creation; sandbox preflight failure occurs before archive extraction or payload process creation and leaves the Registry empty; offline Registry provenance round-trips and rejects invalid/cross-source identity.

**Validation:** NOT RUN locally. Required commands are the focused pytest modules, targeted Ruff, targeted compileall and repository-root `git diff --check`. The previously observed target-host `sandbox-exec` SIGABRT remains a known live-install blocker. No installation PASS is claimed.

## 2026-12-01 — CPC-001 Batch 4 stable DOM completion provenance gate (LOCAL RETEST PENDING)

Desktop generated-media capture now fails closed unless the active request's DOM completion probe is stable, the Stop control is hidden, the Send control is enabled, the fresh assistant node remains connected, and a positive completion timestamp is present. The returned capture metadata carries the probe Request ID and generation plus these completion facts; Desktop validates them against the media capture envelope before reading image bytes.

Source commits: `126bc9cd90dff72598240031e67e5ae01c8a595e`, `cda291fef6abb073bc651c6c1239d94556512cd8`, `b36903e07e3dd13c2bf880b675fa26f5b67ac871`.
Regression commits: `61bda8a6e7bb5011857ce422255d066d2562dc9a`, `7feb7dbe264fccdf351abe86b0311afd5c049394`, `4341ca22455e89f40598949298d905aa231bb909`.
Protocol/ADR documentation commits: `399414730406dbd20ebc70945b39cbb9e8701e57`, `6db9f10cce41d9338da51a031c20b9ecb463a623`.

Validation: NOT RUN in the developer-local environment. The user-reported prior focused Flutter run (`webview_bridge_service_test.dart` and `chat_image_asset_service_test.dart`) passed 55 tests before this change and does not validate this new gate. Re-run those focused tests after syncing `main`; Backend API tests and live WebView E2E remain pending. No Batch 4 or live E2E PASS is claimed.

**Source/test commits:** isolation runner `35508307cd50e4b6974a4c8476bf2b2481efb719`; sandbox tests `15d19cd22f2745e8119ed810dbdaae639264c23a`; managed installer entry point `fd7d9f6b9ca249a4c761de122cf6fe73491644b2`; installer fail-closed/publication regressions `67f8966a2796e956d483a6cc40ea9788c873616b`, `01118c2b86ae6cd9125734a79c3ec49060ed4652`, `c0ac3ec7a5df709e7dd8026ff35f2963dfc1723b`; Registry provenance `e3cf0a08afd33aa75ea899b9589c0934f65ab850`; Registry regressions `05cfc03db85280ab34e99a67b02972bb972002a1`. Hardening follow-ups: `79dc3c4c1eff3ea851a64b80723c3a6ac90d744f`, `34f51e4c49c32a7dd65a3ca2ec60e21e84f178e0`, `b78eab6c88a2d739adedc4a64fab6a4e374a383e`, `74c6c5adcc0c4620a2436e7f3bb7dd4d88120d96`, `4dfe42d881b70712b2467b2bb86fab59768af5a9`, `170ada89c13c31ded6dbd5dd54d0ba7f466723e6`.

## 2026-12-01 — CPC-001 Batch 4 all-provider WebView origin isolation (LOCAL VALIDATION PENDING)

Desktop now resolves a fixed canonical hostname for each of the five cloud WebView Providers and validates the active page origin before mutating the composer or injecting a prompt. Exact hosts and true subdomains are accepted; cross-Provider origins, lookalike suffixes and non-target providers are rejected. A rejected page returns the stable reason `provider_host_mismatch`. This applies to ordinary execution and explicit planning for all five Providers, independently of the four-provider image-generation allowlist.

Source commit: `4085cecae5e85e3d3b9f45655c4ffc9330b820d4`.
Regression commit: `33bef7113b8de6234632f3c2ef3adc76d343a209`.
Protocol commit: `7ff172e252787088d6c115854db98554e1b61c81`.
ADR-127 note: `9a9f5492c51031f76891d6ce9ec336c2938cecca`.

Validation: User-reported developer-local command: `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` — **56 tests passed** (`00:01 +56: All tests passed!`). This run includes the all-provider origin matrix and the focused Desktop capture/asset regressions. Dependency resolution reported 22 packages with newer versions incompatible with current constraints; no dependency changes were made. Backend API tests and live Provider UI/WebView E2E remain pending/deferred. This is focused Desktop validation only; Batch 4 remains PARTIAL.



## 2026-12-01 — Diffusers Batch 3 managed offline installer focused local validation (SOURCE/TEST PASS; ISOLATION BLOCKED)

**Developer-reported environment:** macOS Apple Silicon, CPython 3.14.6, project virtual environment.

**Focused pytest command:**
```bash
python -m pytest tests/test_diffusers_offline_bundle_candidate.py tests/test_diffusers_offline_bundle_verifier.py tests/test_diffusers_offline_sandbox.py tests/test_diffusers_offline_runtime_installer.py tests/test_runtime_registry.py tests/test_runtime_manifest_v2_installer.py -q
```
**Result:** `76 passed, 2 warnings, 15 subtests passed in 0.61s`. Warnings: installed AnyIO pytest plugin uses deprecated `_pytest.python.CallSpec2`; duplicate ZIP member warning is intentionally triggered by the duplicate-member rejection fixture.

**Static checks:** targeted `ruff check` for the sandbox runner, managed installer, Registry and related tests — `All checks passed!`; targeted `python -m compileall -q` completed without diagnostics; repository-root `git diff --check` completed without diagnostics.

**Isolation preflight command:** invoked `DiffusersOfflineSandboxRunner.preflight(stage)` in a private temporary directory. **Result: FAIL**, raising `DiffusersOfflineIsolationError: diffusers_offline_isolation_preflight_failed`. No real venv creation, pip installation, package import, Runtime publication or inference was performed by this probe.

**Status:** Focused Batch 3 source/test validation **PASS**. Real installation and managed Runtime publication remain **BLOCKED** by target-host Seatbelt preflight failure. Do not bypass network denial or use an unsandboxed fallback. Publisher identity, signature, human security review, Runtime activation and MPS/CogVideoX inference remain unverified/not approved.

Implementation/test commit anchors are recorded in the preceding Batch 3 entry. This validation evidence was reported by the developer; no local execution was performed by the repository integration agent.
 
## 2026-12-01 — CPC-001 Batch 4 Provider-scoped assistant response extraction (LOCAL VALIDATION PENDING)

Desktop no longer uses the whole document body as the response fallback for the four non-ChatGPT cloud WebView Providers. Added code-owned assistant selector/content profiles for Claude, Gemini, Copilot and Perplexity (and shared profiles for canonical/short IDs), a bounded visible-root extractor that removes nested duplicate matches and hidden accessibility/control content, and Provider-scoped completion observation that recognizes both appended assistant turns and in-place updates to the latest assistant node. ChatGPT retains its request-correlated network/SSE extractor. Non-target WebView response paths are unchanged.

Source commit: `d4289a605eee98461366c603e85a64b4134acc59` (initial selector-scoped snapshot).
Selector deduplication commit: `af6c69b7696c485509a96fa830f8752bfadd237b` (assistant-root deduplication).
Non-target observer compatibility commit: `7f748421b10536a18bc564e5a272b0fb65515106`; Copilot whole-turn extraction: `0adec4349e06504004f335c1f2de6c17d6515ec3`; primary-selector priority: `4a6a1d7a6ae4f287dba7a45a1e76f83d53ec820f`.
Regression commit: `17ab225f6460c314ca7fd2547917d79070e0974f`; Copilot whole-turn regression: `2b1e9b328301c475b8a511dff823a38af1c76bfc`.
Protocol commits: `b70b5daf580c98ecf50df4842c074a4c0fc6915c`, `1cc1c418148acd71b0e65b75137252ccac347563`.

Validation: NOT RUN locally after these source/test changes. The 56-test Flutter PASS reported by the developer applies to the immediately preceding origin-isolation revision, not this new extraction implementation. Re-run focused Flutter tests after syncing `main`. Selector references are third-party public inventories and are not live MYAGENT WebView verification. Provider-specific live UI checks and full Backend integration remain deferred/pending. Batch 4 remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 provider-scoped response extraction focused Flutter validation (PASS)

**Developer-reported command (macOS, Desktop):**
```bash
flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart
```

**Observed result:** `00:01 +57: All tests passed!` The run occurred after the provider-scoped assistant response extraction implementation and its selector regression coverage were added. It therefore supersedes the earlier 56-test result, which predated these changes. The command covers the two named focused test files only. Expected negative-path diagnostics appeared for retired cloud interaction kinds, missing non-target test controllers, and a semantic-marker mismatch fixture; the test runner completed successfully.

Dependency resolution reported 22 packages with newer versions incompatible with the current constraints. No dependency upgrade was requested or performed.

**Scope and limits:** Focused Desktop bridge and authenticated image-asset service regression validation is PASS (57 tests). This does not establish that the provisional Provider DOM selectors match current live Provider pages, that real generated image bytes can be captured from those pages, that Backend API tests pass, or that integrated Desktop/Backend and live macOS WebView E2E pass. Those remain pending/deferred until CPC-001 final integrated acceptance, as requested. Batch 4 remains PARTIAL; CPC-001 is not complete.


## 2026-12-01 — Diffusers Batch 3 latest focused validation (77 PASS; ISOLATION FAIL)

**Environment:** developer-reported macOS Apple Silicon, CPython 3.14.6, project virtual environment.

**Pytest command:**
```bash
python -m pytest \
  tests/test_diffusers_offline_bundle_candidate.py \
  tests/test_diffusers_offline_bundle_verifier.py \
  tests/test_diffusers_offline_sandbox.py \
  tests/test_diffusers_offline_runtime_installer.py \
  tests/test_runtime_registry.py \
  tests/test_runtime_manifest_v2_installer.py -q
```
**Result:** `77 passed, 2 warnings, 15 subtests passed in 0.57s`. Warnings: AnyIO's pytest plugin imports deprecated `_pytest.python.CallSpec2`; duplicate ZIP member warning is intentionally emitted by the duplicate-member rejection fixture.

**Static checks:** targeted Ruff reported `All checks passed!`; targeted `python -m compileall -q` completed without diagnostics; repository-root `git diff --check` completed without diagnostics.

**Actual Seatbelt preflight:** `DiffusersOfflineSandboxRunner.preflight(stage)` failed with reason `diffusers_offline_isolation_preflight_failed`, return code `-6`, signal `SIGABRT`. The failure was propagated through the updated diagnostics. No actual venv creation, pip install, package import, Runtime publication or inference was performed.

**Status:** focused Batch 3 source/test validation **PASS**. macOS isolation preflight **FAIL / BLOCKER**. Real installation and Runtime publication/activation remain blocked. No network-denial bypass or unsandboxed fallback is permitted. Publisher identity, signature, human security approval and MPS/CogVideoX inference remain unverified/not approved. Evidence is developer-reported; no local execution was performed by the repository integration agent.


## 2026-12-01 — ADR-080 CU-E startup Request snapshot identity fence (VALIDATION NOT RUN)

**Scope:** `backend/agent/core/request_state.py::RequestStateManager.snapshot_requests` and `backend/tests/test_request_state_response_contract.py`.

**Implementation evidence:** Snapshot enumeration now validates each store key and the embedded Request ID before status filtering/deep-copy. Invalid keys, identity mismatches and ordinary exceptions from identity access are isolated per candidate; no malformed candidate is returned and independent valid candidates continue under the admission lock.

**Regression authored:** `test_snapshot_requests_rejects_invalid_keys_and_embedded_identity_drift` covers an invalid non-string key, a mismatched embedded Request ID, an unreadable identity accessor, independent valid-candidate retention and exception-detail redaction.

**Validation:** NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime operations were executed. No PASS is claimed; ADR-080 CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 4 exact assistant-node capture provenance (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Desktop image capture now retains the exact DOM completion-probe object and assistant response node selected at capture start. During asynchronous image retrieval and before capture completion, the WebView rechecks probe object identity, Request ID, integral capture generation, exact source-node identity and node connectivity. The final metadata carries boolean provenance assertions, all required by the Desktop validator before Base64 chunk reads. The DOM completion observer also restarts its stability window when the selected assistant node changes, including replacement nodes with identical text/HTML.

Backend regression coverage adds a cancellation tombstone case proving that a late ingress for the cancelled Request/capture-generation pair is rejected and creates no transient asset.

**Source commits:**
- Desktop capture provenance: `5e7ca5853f902472281c82cc26423e1d2b5bb77d`
- Stable assistant-node identity: `156745fcdb98df8cfc57d4a4647b3ea7c928243d`
- Desktop provenance regression: `01d30e723d140eec1817a390d8d0bfe2a95b8d33`, `b49a62e9bede79f0a65962d7f31b9dbb408ff5dd` (also rejects each missing provenance assertion).
- Backend late-ingress cancellation regression: `e426d17b03db5afc7939325c435c71fae6f64ecd`

**Validation:** NOT RUN after these latest changes. The previously reported 57-test Flutter result predates this source/test follow-up and is not evidence for the latest revision. The new focused Flutter suite, Backend ingress/API tests, targeted Ruff/compile checks and repository-root diff check remain pending. Live Provider UI/WebView E2E remains intentionally deferred until all CPC batches are implemented. Batch 4 remains PARTIAL; no new PASS is claimed.


### CPC-001 Batch 4 — per-chunk image provenance revalidation (SOURCE; LOCAL VALIDATION PENDING)

The Desktop byte reader now rechecks the exact Request ID/generation, complete capture status, probe object, assistant node identity/connectivity and stable idle controls for every Base64 chunk. A final proof is checked after the last chunk before the WebView capture buffer is consumed. Source commit: `2d39f70e9e39dbb8fd4b7a44223ab6f9df109cec`. This is source-level hardening only; no local validation has been run after it.


## 2026-12-01 — Diffusers Batch 3 cancellation cleanup regression (NOT RUN)

**Scope:** `backend/tests/test_diffusers_offline_runtime_installer.py::DiffusersOfflineRuntimeInstallerTests.test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime`.

**Regression authored:** Seeds an existing active `offline_bundle` Diffusers Runtime record, triggers cancellation at the first staging checkpoint, and asserts that Seatbelt preflight and payload subprocess launch are not reached, the existing Registry record is unchanged, and installer-owned staging is empty.

**Source/test commit:** `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

**Validation:** NOT RUN locally after this addition. The previously reported 77 passed tests predate this test and do not cover it. No PASS is claimed. The actual target-host Seatbelt preflight remains blocked with `SIGABRT` (return code `-6`); no real package installation, Runtime publication or inference is claimed.
---

## 2026-12-01 — CPC-001 Batch 5 evidence consolidation (IN PROGRESS; NOT CLOSED)

**Scope:** Consolidate the reported focused Cloud Provider regressions, correct CPC documentation drift, and define the remaining regression-acceptance gates. This entry does not claim full CPC-001 acceptance.

**Developer-reported local validation evidence:**

- Desktop/macOS: `flutter test test/services/webview_bridge_service_test.dart test/chat_image_asset_service_test.dart` — `00:01 +57: All tests passed!`. This covers the two focused Flutter files only. Dependency resolution reported 22 newer package versions incompatible with current constraints; no package upgrades were performed.
- Backend: `pytest tests/test_provider_output_ingress.py tests/test_chat_asset_api.py` — **28 passed, 1 warning**. The warning is AnyIO's `PytestRemovedIn10Warning` concerning deprecated `CallSpec2`; it did not fail the suite.
- Backend static checks: `ruff check agent/inference/provider_output_ingress.py tests/test_provider_output_ingress.py` — **All checks passed!**
- Backend bytecode validation: `python -m compileall -q agent/inference/provider_output_ingress.py tests/test_provider_output_ingress.py` — completed without diagnostics.

These are developer-supplied local results; they were not re-executed in this authoring environment. The Flutter result validates only the two named test files; the Backend result validates only the two named pytest files. Neither result is a full-project regression result.

**Still required for Batch 5 acceptance:**

1. Run the full relevant Backend cloud-provider regression selection on the current `main` checkout, including the strict output contract, ProviderBridge, capability-profile and asset-ingress paths.
2. Run the full Desktop Flutter suite and `flutter analyze` on the current `main` checkout.
3. Run the selected local-model inference/routing/runtime non-regression suites; CPC-001 must not alter those paths.
4. Complete live macOS WebView ordinary-response smoke coverage for all five Providers.
5. Complete live image-generation capture and same-conversation Chat rendering for the four code-owned image-capable Providers (ChatGPT, Gemini, Copilot and Perplexity); Claude remains excluded from image-generation capability.
6. Verify cancellation/stale-capture cleanup and exact Request/Provider/generation correlation in the integrated path.

**Status:** focused regression evidence recorded; Batch 5 remains ACTIVE. Live WebView/provider acceptance and the full local regression matrix are not evidenced here. CPC-001 MUST NOT be marked CLOSED until the remaining gates have actual local evidence.


## 2026-12-01 — ADR-080 CU-E refused feedback-claim cleanup identity fence (NOT RUN)

**Scope:** `RequestStateManager.clear_computer_use_feedback_preparation` in `backend/agent/core/request_state.py` and regression coverage in `backend/tests/test_request_state_persistence.py`.

**Implementation evidence:** Cleanup now requires exact built-in string inputs for Request ID, Operation ID and feedback digest; it requires a built-in Request dictionary and validates stored Request ID, status, feedback Operation ID, digest and claim state types before equality. Invalid representations fail closed without in-memory mutation or Request-store writes.

**Regression authored:** `test_feedback_claim_cleanup_requires_exact_builtin_identity_values` covers string-subclass inputs and comparison-raising string-subclass values in each stored identity/claim field, and asserts that no save occurs.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Source commit `5ec77784da0786d142c0315a00d29193f07c3845`; regression commit `3cc72a7bde561e1535a906f1f9e823a070f63e12`. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E standalone feedback-claim preparation identity fence (NOT RUN)

**Scope:** `RequestStateManager.prepare_computer_use_feedback` in `backend/agent/core/request_state.py` and regression coverage in `backend/tests/test_request_state_persistence.py`.

**Implementation evidence:** The compatibility helper now requires exact built-in string inputs, a built-in Request dictionary, and exact stored Request/status/optional Operation/feedback-claim identity representations before equality. Invalid values fail closed without mutation or Request-store writes. The canonical TaskRunner path remains the atomic scope-release/claim transition.

**Regression authored:** `test_feedback_claim_preparation_requires_exact_builtin_identity_values` covers string-subclass inputs and comparison-raising stored Request/status/Operation/claim values, asserting that no save occurs.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Source commit `b8f1d643bafb81b9c70a97e2add0ea058e9099d4`; regression commit `1b09016f6eed4abeb97445d98ed611fd9a235139`. CU-E remains PARTIAL.

## 2026-12-01 — Diffusers standalone review routing regression (LOCAL FOCUSED TESTS PASS)

**Scope:** `desktop/test/bundled_inference_engines_section_test.dart`, specifically the standalone Diffusers Install route.

**Fix:** Commit `c634346c97d61753854af6581983437bf2e2a91e` moved `standaloneReviewRuntimeIds: const {'diffusers'}` from the llama.cpp test setup to the Diffusers test setup. The test title now says “standalone PyPI package review” rather than “signed package review”, matching the implementation's actual trust boundary: PyPI release metadata and artifact SHA-256 checks do not independently verify publisher identity or a package signature.

**Developer-reported local validation:**
- `flutter test test/bundled_inference_engines_section_test.dart --plain-name "routes Diffusers Install to its standalone PyPI package review"` — **1 test passed**.
- `flutter test test/bundled_inference_engines_section_test.dart` — **18 tests passed**.

Both commands were run by the developer on the local macOS Desktop checkout and reported `All tests passed!`. Dependency resolution noted 22 newer package versions incompatible with current constraints; no dependency upgrades were made.

**Result:** PASS for this focused widget-test file and the Diffusers route regression only. This is not a full Desktop suite, full-project analysis, package signature/provenance verification, or live macOS installation acceptance.


## 2026-12-01 — ADR-080 CU-E atomic claim and Worker lifecycle-state fence (NOT RUN)

**Scope:** `RequestStateManager.release_operation_scope_and_prepare_computer_use_feedback` and `run_computer_use_feedback_dispatch_admission` in `backend/agent/core/request_state.py`; regression coverage in `backend/tests/test_request_state_response_contract.py`.

**Implementation evidence:** Both boundaries now require a built-in Request dictionary and exact built-in lifecycle/claim strings before equality. Claim preparation requires `awaiting_computer_use`, Computer Use enabled and execution admission absent/`None` or explicitly false. Worker admission independently requires `queued`, the exact feedback Operation/digest/queued claim, Computer Use enabled and execution admission absent/`None` or explicitly false. Invalid values fail closed before persistence or admission callback invocation.

**Regression authored:** `test_feedback_claim_and_dispatch_require_builtin_lifecycle_state` covers custom Request mappings, string-subclass lifecycle values and already-admitted Request state; it asserts no save/callback for invalid state.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Initial source commit `154c26b3ddd56420c9525673c7e7d835bfae9447`; compatibility follow-up `791fdbd2da8da992079fec2f839bfbda43855498`; regression commit `5d214adf05e8e6f05ae7a2bb5d69494bea94e703`. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E startup feedback recovery identity fence (NOT RUN)

**Scope:** `RequestStateManager.recover_interrupted_requests` in `backend/agent/core/request_state.py` and `backend/tests/test_request_state_recovery.py`.

**Implementation evidence:** Startup enumeration now requires exact built-in string Request-store keys, a built-in Request dictionary, and exact built-in embedded Request ID/status values before copying. Live Request identity/status are revalidated under the admission lock before persistence. Specialized feedback-dispatch interruption classification requires exact built-in feedback-state, Operation ID and digest strings; malformed claim metadata follows generic interrupted recovery and cannot trigger the specialized classification.

**Regression authored:** `test_feedback_restart_recovery_requires_exact_builtin_claim_metadata` covers valid specialized recovery, malformed feedback-state subclasses, untrusted status/embedded identity subclasses and custom Request mappings; independent valid candidates continue.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static checks or runtime/Provider/Tool/Action operations were executed, by explicit user instruction.

**Result:** NOT RUN. No PASS is claimed. Source commit `070a1e1c564a7b9aef3e1bb7285c8e56c0c71ca3`; regression commit `2cce58020086d7ad67fdb40ac7f46ff50f607b60`. CU-E remains PARTIAL.

## 2026-12-01 — CPC-001 Batch 5 Backend regression rerun (FAIL; FIX COMMITTED; RETEST PENDING)

**Developer-reported command:** the nine-module `python -m unittest` selection covering Provider output ingress, Chat asset API/manager, terminal conversation persistence, ProviderBridge execution/dynamic runtime/cancellation, strict Provider output contract and Provider capability profiles.

**Observed result:** **121 tests run; 2 failures.** Both failures are in `tests.test_provider_output_ingress`:
- `test_response_bridge_fails_closed_when_image_only_media_is_missing`
- `test_response_bridge_returns_typed_image_only_artifact_without_provider_prose`

Both failures were caused by process-global dynamic Provider runtime configuration taking precedence over the patched legacy/static Provider lookup. The first consequently returned `Provider not connected`; the second returned unsuccessful. Inspection of `ProviderBridge._resolve_provider` confirms that a configured runtime definition registry takes precedence over the legacy `get_provider` lookup. The tests now explicitly isolate `_runtime_provider_manager` and `_runtime_definition_registry` to `None` while exercising the legacy adapter path.

**Developer-reported static validation:** Ruff reported two remaining `I001` findings in `backend/api/providers.py` and `backend/api/task.py`. Import ordering was corrected in both files. `compileall` and `git diff --check` completed without diagnostics in the supplied terminal transcript.

**Follow-up commits on `main`:**
- Regression isolation: `36e7b99488856fdcbe4defe746895ac4321e4137`
- Provider API import ordering: `6b03a9ff89a794565d5f61b0f1fb595d3161639a`
- Task API import ordering: `e6dba9972b39034987e6ceaf01469b4f79d5fd6b`

**Retest required:** rerun the exact nine-module unittest command and the exact Ruff command against the updated `main` checkout. The current 121-test run remains FAIL; no PASS is claimed for the corrected revision yet. The transcript also contains three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` RuntimeError diagnostics and many reconciliation identity/state mismatch diagnostics; these are retained as follow-up observability signals, not reclassified as additional unittest failures.

**Status:** CPC-001 Batch 5 ACTIVE; Backend regression acceptance pending corrected-revision local evidence.


## 2026-12-01 — CPC-001 Batch 5 Backend regression rerun (121 PASS; RUFF FIX COMMITTED; RETEST PENDING)

**Developer-reported local command:** the nine-module `python -m unittest` selection covering Provider output ingress, Chat asset API/manager, terminal conversation persistence, ProviderBridge execution/dynamic runtime/cancellation, strict Provider output contract and Provider capability profiles.

**Observed result:** `Ran 121 tests in 1.159s — OK`. Both previously failing Provider output-ingress response-bridge tests now pass on the updated `main` checkout. This is a focused nine-module Backend regression selection, not the full Backend suite.

**Static validation:** the supplied Ruff command still reported two `I001` import-order findings in `backend/api/providers.py` and `backend/api/task.py`. The import blocks have now been reordered to Ruff's reported canonical order in commits:
- `554e1f980cddfad8c6b1e8acb1bc386e3c5b4261` — Provider API imports.
- `7bdb7ed3d653d11018689ca664fcdaf0469d8b30` — Task API imports.

The developer reported that targeted `python -m compileall -q` and `git diff --check` completed without diagnostics before these import-only corrections. Ruff has **not yet been rerun** against the corrected imports; no Ruff PASS is claimed.

**Observability follow-up:** the unittest transcript includes numerous `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH` diagnostics and three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` diagnostics with `error_type=RuntimeError`. They did not fail this test run, but remain unresolved follow-up signals and are not classified as harmless or accepted without investigation.

**Status:** Backend nine-module regression selection PASS (121 tests). Ruff retest pending. CPC-001 Batch 5 remains ACTIVE; full Backend/Desktop regression, local-model non-regression and live macOS WebView/image-rendering acceptance remain outstanding.


## 2026-12-01 — CPC-001 Batch 5 Ruff retest (FAIL; import grouping/order corrected; retest pending)

**Developer-reported command:** the focused Ruff check over the 14 Backend implementation/test files listed in the terminal transcript.

**Observed result:** Ruff still reported two `I001` findings:
- `backend/api/providers.py`: `httpx` and `fastapi.APIRouter` must remain in the same third-party import block (no blank line between them).
- `backend/api/task.py`: standard-library `import uuid` must precede `from collections.abc import Mapping`.

**Corrections committed directly to `main`:**
- `327cea29448b219092b90a6b7c4be50e04a313d3` — remove the unintended blank line between the third-party imports in `backend/api/providers.py`.
- `020df517ef92a9f0db599bcff6594f4259a49eae` — match Ruff's reported standard-library import ordering in `backend/api/task.py`.

No Ruff PASS is claimed for these latest commits because the developer has not rerun the command against them. The earlier 121-test Backend selection remains developer-reported PASS on the preceding revision; the import-only commits have not yet been locally revalidated.

**Status:** CPC-001 Batch 5 ACTIVE. Await corrected-revision Ruff result; reconciliation identity/state mismatch and resource cleanup RuntimeError diagnostics remain separate observability follow-ups.



## 2026-12-01 — ADR-080 CU-E feedback-resume built-in snapshot fence (NOT RUN)

**Scope:** `backend/agent/task_runner.py::TaskRunner.resume_computer_use_feedback` and `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation evidence:** Parent Request and initial Session snapshots now require exact built-in dictionaries before field access. The final Worker Session re-read is independently fenced; resource-budget metadata is checked before equality comparison. Regression source covers custom Request/Session mapping rejection and preservation of the durable feedback claim when the final Worker Session guard receives a custom mapping.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker task dispatch, Tool/Action execution, Computer Use operation, macOS/TCC or E2E validation was run, per explicit user instruction.

**Evidence:** Source commits `581907f7b26f6380aeb5eead0e77a95ba5e1deef` and `5ee2221c4b7e4354fe03a2cc593b9e4593e100ca`; regression commit `466296c85d382005837bc7ae7619732647bdf456`.

**Status:** NOT RUN. No PASS is claimed. ADR-080 CU-E remains PARTIAL.


## 2026-12-01 — ADR-127 exact Ruff import-section whitespace correction

The developer supplied `ruff check --diff api/providers.py api/task.py` output. Ruff's only requested changes for these two files were removal of one excess blank line between the final third-party/local import and the following module-level logger assignment. Applied those exact whitespace-only changes directly on `main`:
- `backend/api/providers.py`: remove one extra blank line before `_logger = logging.getLogger(__name__)`.
- `backend/api/task.py`: remove one extra blank line before `logger = logging.getLogger(__name__)`.

**Validation:** the developer-provided `ruff check --diff` output is the evidence used to make this correction; Ruff has not yet been rerun after the change. No lint PASS is claimed. The focused Backend unittest evidence (87 tests) remains separate and unchanged. Resource-cleanup RuntimeError diagnostics and terminal reconciliation identity/state mismatch signals remain follow-up items; full Flutter validation and live Provider WebView-to-Chat acceptance remain pending.


## 2026-12-01 — ADR-127 targeted Ruff diff verification (NO DIFF)

**Developer-reported command:** `ruff check --diff api/providers.py api/task.py`.

**Observed result:** command completed with empty output after the whitespace-only corrections. Ruff proposed no further changes for either file. This verifies only that these two files have no remaining Ruff diff under this command; it is not evidence that the broader 14-file Ruff check passes.

**Next validation:** run the previously supplied full 14-file `ruff check` command against the updated `main` checkout. CPC-001 Batch 5 remains ACTIVE; no full Ruff PASS or CPC-001 closure is claimed.


## 2026-12-01 — CPC-001 Batch 5 targeted Backend Ruff validation (PASS)

**Developer-reported commands:**
- `ruff check --diff api/providers.py api/task.py` — completed with empty output.
- The focused 14-file `ruff check` selection covering the listed Backend inference, execution, provider, API and regression-test modules — **All checks passed!**

**Result:** PASS for the exact 14 files in the supplied command on the updated local `main` checkout. This does not claim a full-repository Ruff pass, full Backend test-suite pass, or CPC-001 Batch 5 closure.

**Status:** The previously recorded 121-test focused Backend regression selection remains PASS. CPC-001 Batch 5 remains ACTIVE; full Backend/Desktop regression, local-model non-regression and live macOS WebView/image-rendering acceptance remain outstanding.


## 2026-12-01 — CPC-001 Batch 5 full Desktop test and analysis report (TEST PASS; ANALYZER INFO FINDINGS)

**Developer-reported local validation:** From the Desktop checkout:
- `flutter test` — terminal progress reached `00:25 +772: All tests passed!`. Recorded as the developer-reported full Desktop test command/result; the supplied transcript does not include the exact invocation or an explicit test-file scope beyond the `desktop` working directory.
- `flutter analyze` — completed with **140 info-level findings** and no error- or warning-level diagnostics shown in the supplied output. Findings include style lints in `computer_use_operation_runner.dart`, `computer_use_operation_service.dart`, `macos_visual_capture_service.dart`, `native_inference_service.dart`, `native_inference_tuning_settings.dart`, `webview_bridge_service.dart`, `conversation_timeline.dart`, and several test files. This is not a clean analyzer result; no source changes were made to silence these findings.
- Dependency resolution succeeded. It reported 22 packages with newer versions incompatible with the current dependency constraints; no dependency upgrades were performed.
- The supplied test transcript also contains `TASK QUEUED: success=false status=invalid_request` and `TASK REJECTED: success=false status=invalid_request`. Their expected/unexpected status cannot be determined from this output alone; retain them as diagnostics pending correlation with the relevant test.

**Evidence boundary:** These are developer-supplied local results and were not re-executed here. The test result is recorded as reported; the analyzer completed with info-level lint findings, not a clean analysis. No live macOS WebView/provider smoke, image capture/rendering, or integrated cancellation/correlation acceptance is claimed.

**Status:** Desktop test gate reported PASS (772 tests as shown); Desktop analysis completed with 140 info findings. CPC-001 Batch 5 remains ACTIVE and MUST NOT be marked CLOSED until remaining Backend/local-model and live macOS acceptance gates have evidence.


## 2026-12-01 — CPC-001 Batch 5 local-model non-regression gate defined (NOT RUN)

**Main update:** Commit `992f8458900f892801fa3d6f03370278b128de09` adds an explicit developer-local acceptance selection to `docs/protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md`, sourced from the existing Native Inference, GGUF, Desktop testing and UMRMP Batches 09–13 contracts.

**Defined Backend selections:** direct llama.cpp/GGUF adapter, planning, metadata parser, foundation and generation tests; followed by Native Inference API, runtime compatibility, consent, adapter dispatch, Batch 09–13 acceptance, install-operation and activation lifecycle tests.

**Defined Desktop selection:** Discovery Runtime, Native Inference tuning settings, Native Inference service and local Provider definition tests.

**Safety/evidence boundary:** This is a test-plan/documentation update only. No local test command was executed by the assistant, and no PASS is claimed. The opt-in real-model E2E remains disabled unless its immutable model coordinates and executable are explicitly configured; it must not trigger an unintended large model download. A skipped opt-in E2E is not real-inference evidence.

**Next action:** developer runs the exact commands now recorded in the CPC contract on the current `main` checkout and supplies the complete terminal output. Record that output separately before advancing to live macOS Provider acceptance. CPC-001 Batch 5 remains ACTIVE.


## 2026-12-01 — ADR-080 CU-E bounded canonical feedback JSON tree (VALIDATION NOT RUN)

**Scope:** backend/agent/computer_use/operation_feedback.py, backend/tests/test_operation_feedback.py and backend/tests/test_computer_use_operation_feedback.py.

**Implementation evidence:** Both persisted feedback validators now validate the complete digest-bound value before field inspection. Only exact built-in JSON containers/scalars and exact built-in string object keys are accepted; cyclic, custom, non-JSON, over-depth and over-size structures fail closed. Canonical serialization still rejects non-finite numbers. The top-level projection must be an exact built-in dictionary.

**Regression source added:** Nested custom Mapping, custom list, string subclass, invalid nested value, cyclic structure, excessive nesting and custom approval-feedback mapping cases.

**Commands:** No pytest/unittest, Ruff, formatter, compileall, type/static check, Provider call, Tool dispatch, Computer Use operation, macOS/TCC or E2E command was executed, by explicit user instruction.

**Result:** NOT RUN. No PASS/FAIL claim. CU-E remains PARTIAL; local validation evidence is still required before acceptance.

Source commit: 1feeae643c3ef8b8dd78a396a26b36c1d7fb4b9b.
Regression commits: 2c69c084fd3638c22b43c0bb84ad26ada310c213, 05ed42b2f0014b77626c048f2717a658697a8570, 4f244932888b89fc660e3f251900099682efbb00.


CU-E bounded traversal follow-up: the canonical JSON tree walker now checks remaining node budget before expanding each built-in container, preventing an oversized list/dictionary from causing an unbounded traversal-stack allocation. Added a wide-tree regression source. Source follow-up: a20a6e7221842b46f9654340b31859a4b6e7c89c. Regression follow-up: 128aa3d0eb83818f71cfa1f8572036da6ab629c6. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


CU-E traversal-budget correction: the bounded walker now accounts for both already-pending nodes and the next container's children before expansion, so aggregate breadth cannot exceed the 4096-node work bound. Regression source covers nested breadth in addition to a wide single container. Source follow-up: d2f75f8ca409c47b7eb33e85c5175088f875d495. Regression follow-up: 4ccf1596ca2faa6d5a88f77c4455ae46c0e63a12. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


Regression fixture refinement: the nested-breadth case now exceeds the aggregate 4096-node bound after accounting for the enclosing feedback object and sibling values. Regression source commit: 20464e09fe160a76030249d2c506127d2a97e30d. Validation remains NOT RUN by explicit user instruction; CU-E remains PARTIAL.


## 2026-12-01 — CPC-001 Batch 5 local-model regression report (BACKEND PARTIAL PASS; DESKTOP SELECTION BLOCKED)

**Developer-reported Backend output:** The second Backend unittest command in the Batch 5 selection completed with `Ran 226 tests in 4.725s — OK (skipped=1)`. The single skipped test is `test_pinned_download_to_local_gguf_generation`, explicitly disabled unless `MYAGENT_RUN_REAL_MODEL_E2E=1` is set. No real-model download or generation evidence is claimed. The supplied transcript does not include the output for the first Backend command (llama.cpp adapter/planning/parser/foundation/GGUF generation selection); that command remains unverified and must not be inferred PASS from the 226-test result.

**Backend diagnostic signals retained:** The same output contains repeated `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH` records across both UUID-like and named test request IDs, plus three `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` records with `error_type=RuntimeError`. These messages appeared alongside a successful unittest exit, but their semantics/expectedness are not established by the transcript. They remain unresolved diagnostics and are not classified as harmless or as test failures without correlation to their emitting tests and lifecycle state.

**Developer-reported Desktop output:** The prescribed command did not complete successfully. Flutter reported that `test/discovery_runtime_section_test.dart` does not exist and ended at `+156 -1`. Repository inspection on current `main` confirmed that path returns 404. The other three paths in the command exist, but this invocation is not accepted as a passing Desktop selection. The CPC contract was corrected in commit `df1fc8f6e2694280d9124dad9e5c1843e377c907` to use the existing `test/managed_runtime_inference_section_test.dart`; this replacement does not establish direct `DiscoveryRuntimeSection` widget coverage, which remains a documented gap.
**Next actions:** (1) provide the complete output of the first Backend command; (2) rerun the corrected Desktop command from `desktop/` using the current `main` contract; (3) correlate the reconciliation and cleanup diagnostics with their originating tests and Request lifecycle records before treating them as resolved. No assistant-side local tests were run.

**Status:** Backend Batch 5 local-model selection is PARTIAL (226-test second group PASS; first group output missing; opt-in real-model E2E skipped). Desktop selection is NOT PASS due to a stale test path. CPC-001 Batch 5 remains ACTIVE; no live macOS Provider/image/cancellation acceptance is claimed.


## 2026-12-01 — CPC-001 Batch 5 corrected Desktop local-model regression selection (PASS)

**Developer-reported command (run from `desktop/`):**
```bash
flutter test \
  test/managed_runtime_inference_section_test.dart \
  test/native_inference_tuning_settings_test.dart \
  test/native_inference_service_test.dart \
  test/services/provider_definition_service_test.dart
```

**Observed result:** Flutter completed with `00:17 +159: All tests passed!`. This is a PASS for the four-file Desktop local-model regression selection only. It supersedes the earlier blocked invocation that referenced the nonexistent `test/discovery_runtime_section_test.dart`; it does not close the documented direct `DiscoveryRuntimeSection` widget-coverage gap.

**Dependency note:** Dependency resolution succeeded. Flutter reported 22 packages with newer versions incompatible with the current dependency constraints; no dependency upgrades were performed.

**Evidence boundary:** This is developer-supplied local output and was not re-executed by the assistant. It does not establish a full Desktop suite or `flutter analyze` result, and it does not satisfy live macOS Provider/image-rendering/cancellation acceptance. The missing first Backend local-model command output and unresolved Request terminal reconciliation/resource-cleanup diagnostics remain outstanding.

**Status:** Corrected four-file Desktop local-model selection PASS (159 tests as reported). CPC-001 Batch 5 remains ACTIVE; no closure is claimed.


## 2026-12-01 — ADR-080 CU-E approval-rejection retry exact-ledger type fence (SOURCE + REGRESSION; NOT RUN)

**Scope:** `backend/api/computer_use_approvals.py::_has_durable_approval_rejection_event` and `backend/tests/test_computer_use_operation_api.py`.

**Implementation:** The released-scope retry proof now requires exact built-in Request/Session/event/payload dictionaries and a built-in list ledger; immutable binding values and ApprovalDecided candidate identifiers/decision fields are type-fenced before comparison. The complete ledger is validated before accepting a match, and malformed late entries cannot be hidden by an earlier valid event. Regression source covers list/dict/string subclasses and equality-raising candidate identity values.

**Evidence:**
- Source commit: `b07730887ccb1fba507fd673cf0f64b6b2dd380f`.
- Regression commit: `e6b8fd8447b8d3370a5ee868bb83a0a13a19829c`.
- Tests: NOT RUN.
- Ruff / formatting / compileall / static checks: NOT RUN.
- Provider, Tool, Computer Use, Desktop and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E complete feedback-candidate validation before selection (SOURCE + REGRESSION; NOT RUN)

**Scope:** `backend/agent/task_runner.py` live feedback resume and startup feedback recovery; `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Added one shared durable-ledger selector that validates the complete list, all event/payload containers and every feedback candidate's identity/status/decision/digest/projection/outcome types before selecting the latest resumable event. Malformed older candidates cannot be hidden by a valid newer event. Startup recovery uses the same selector and isolates a malformed candidate from independent Requests. The live path retains `resolved_feedback_invalid` for malformed outcome values on the requested Operation.

**Evidence:**
- Source commits: `e1c2ef62c824b9e78f682185c8e77ed9b3185261`, `bc69edc1dcf0f5834185fc3fc273279728921157`.
- Regression commit: `a7b14ac4e5d298f1b32360406a9884b025ce1140`. Follow-up caller Request identity fence source: `22281bc5798c4f6ed96644c2996bda9890aa15fc`; regression: `ed8f4ebfb36bf7636f12fa2ba96b632809cb535c`.
- Tests: NOT RUN.
- Ruff / formatting / compileall / static checks: NOT RUN.
- Provider, Tool, Computer Use, Desktop and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — CPC-001 Batch 5 live ChatGPT WebView smoke (FAIL-CLOSED; ROOT CAUSE DIAGNOSTICS PENDING)

**Developer-reported live macOS test:** A real ChatGPT WebView interaction submitted the request `say hello`. ChatGPT visibly returned:
```text
MYAGENT_RESPONSE_BEGIN_991738072abb901ab372
Hello! 👋
MYAGENT_RESPONSE_END_991738072abb901ab372
```
The associated Request ID was `88dc93fb-6622-4ba7-9c0c-893310d65f9c`. The response marker token is consistent with the Backend contract, which derives the 20-character token as the first 20 hex characters of SHA-256(Request ID). The Request lifecycle nevertheless ended `failed` with `reason=outbound_prompt_mismatch` and an empty result.

**Code-path interpretation:** In `desktop/lib/services/webview_bridge_service.dart`, the ChatGPT bridge sets this failure when the captured `/backend-api/f/conversation` POST JSON does not contain an exact string value equal to the prompt passed to `WebViewBridgeService.send`. This gate runs before the Backend can accept the returned response. The visible assistant answer and matching request-specific response markers therefore demonstrate that ChatGPT produced a correlated-looking response, but they do not prove that the Desktop exact outbound-body check passed. The failure is at the Desktop outbound-prompt verification boundary, not evidence of a ChatGPT connection failure or a Backend response-marker mismatch.

**Unresolved diagnosis:** The developer supplied the prompt text visible in ChatGPT, but not the corresponding Desktop diagnostic line:
`CHATGPT OUTBOUND PROMPT REJECTED request=... status=... body_length=... source=... parse=... expected_chars=... strings=... longest_string_chars=...`
Without those bounded metadata values, it is not yet possible to distinguish a prompt/body mismatch from serialization/normalization or capture-shape behavior. Do not relax the fail-closed exact-body check or accept the response based only on the visible markers.

**Next evidence required:** provide the exact `CHATGPT OUTBOUND PROMPT REJECTED` debug line for Request ID `88dc93fb-6622-4ba7-9c0c-893310d65f9c`, plus any immediately preceding `BRIDGE REQUEST SUBMIT` line for the same Request. Do not provide cookies, tokens, full network bodies or other private request contents.

**Status:** Live ChatGPT smoke FAIL at outbound-prompt verification; response generation visibly occurred, but MYAGENT correctly did not mark the Request completed. CPC-001 Batch 5 remains ACTIVE. No acceptance PASS or closure is claimed.


## 2026-12-01 — ADR-080 CU-E bounded feedback source snapshots and reconciliation ledger (NOT RUN)

**Scope:** backend/agent/computer_use/operation_feedback.py, backend/agent/computer_use/session_lifecycle.py, and the focused feedback/reconciliation regression modules.

**Implementation:** Both feedback builders now require exact built-in Session/Operation dictionaries and validate their complete bounded canonical JSON source trees before field access. Both feedback replay validators independently validate the Session snapshot and exact Operation identity/status/digest arguments. Cross-store terminal Operation reconciliation validates Request/Operation/fresh Session snapshots and the complete prior Session event ledger before accepting OperationVerified/Reconciled evidence.

**Evidence:**
- Source commits: 29a73a57f38113e50c79930e212ccd554903ffcb, a2b7373efd2e21e55362d1dc640d5e65d47562df.
- Regression commits: 777031c18511cb22d1ed5aee1f165ca89b4950cd, 1c6b610385d6b8fbad48e3ae8fc7bc339be101fd, 3477a8b7b028d15d6605b8dc175ef1f03e776945.
- pytest / unittest: NOT RUN.
- Ruff / formatting / compileall / type/static checks: NOT RUN.
- Provider calls, Tool dispatch, real Computer Use, macOS/TCC and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — ADR-080 CU-E terminal Request reconciliation identity fence (NOT RUN)

**Scope:** backend/agent/computer_use/session_lifecycle.py shared Request/Session binding and terminal Request-to-Session reconciliation; backend/tests/test_computer_use_task_session_lifecycle.py.

**Implementation:** Shared immutable binding now rejects mapping subclasses and requires exact built-in strings for all compared fields. Terminal Request reconciliation validates the complete bounded Request and fresh Session snapshots before lifecycle reads or event writes and requires an exact active Operation ID before ReconciliationRequired.

**Evidence:**
- Source commit: cca24399e93ded3a0425716a2a0d51cefce36b62.
- Regression commit: 20793cae1a0f61c94a6cab95d616b16f3d5933e2.
- pytest / unittest, Ruff, formatting, compileall and static checks: NOT RUN.
- Provider, Tool, real Computer Use, macOS/TCC and E2E: NOT RUN.
- No PASS is claimed. CU-E remains PARTIAL.


## 2026-12-01 — CPC-001 Batch 5 repeated ChatGPT macOS WebView smoke (FAIL-CLOSED; prompt mismatch localized)

**Developer-reported local command/session:** Backend was started with `backend/scripts/run_local_backend.sh` and Desktop with `flutter run -d macos`. Backend health returned HTTP 200; Flutter built and launched the macOS app; ChatGPT WebView loaded; controller/register and `POST /api/v1/providers/chatgpt/send` returned HTTP 200. This is runtime startup/transport evidence, not request acceptance.

**Request evidence:** Request ID `35fcae80-0aa3-4e47-a48f-d327ff0af511`, Provider `chatgpt`, ordinary execution, expected prompt length 1497. The WebView bridge logged JS bridge smoke, WebKit preflight and network probe installation PASS, then entered sending/streaming. The exact outbound diagnostic was:

```text
CHATGPT OUTBOUND PROMPT REJECTED request=35fcae80-0aa3-4e47-a48f-d327ff0af511 status=mismatch body_length=2523 source=init_string parse=parsed expected_chars=1497 strings=21 longest_string_chars=1497 same_length_strings=1 best_prefix_chars=37 best_suffix_chars=15 first_difference_index=37
```

**Interpretation:** The POST body was obtained from `init.body` and parsed successfully. Exactly one JSON string had the expected 1497-character length, but it was not byte-/character-for-character equal to the expected prompt: the closest same-length candidate shared 37 leading and 15 trailing UTF-16 code units, with its first difference at index 37. The request therefore correctly terminated as `outbound_prompt_mismatch`; no response was accepted. This localizes the mismatch to prompt content/serialization between the expected Bridge prompt and the string captured in the outgoing conversation body. The metadata does not identify the differing character or prove whether the transformation occurred in composer insertion, Provider editor state, or request serialization. Do not weaken exact matching.

**Separate runtime signals:** Startup also emitted many `REQUEST_TERMINAL_RECONCILIATION_IDENTITY_OR_STATE_MISMATCH` records, three distinct `REQUEST_TERMINAL_RESOURCE_CLEANUP_FAILED` Request IDs with `RuntimeError`, `RuntimeExtensionStateError`, `RuntimeConsentCandidateProviderError`, and `COMPUTER_USE_FEEDBACK_RECOVERY_SESSION_BINDING_INVALID`. Their emitting Requests/tests and causal relationship are not established; keep them unresolved and do not attribute them to the ChatGPT prompt mismatch. The image-generation providers endpoint returned HTTP 503 twice; this is separate from the ordinary ChatGPT text request and is not image-capture evidence. Development Runtime acquisition was disabled because no Debug trust config path was supplied.

**Validation boundary:** Developer-supplied macOS runtime transcript only; no assistant-side local execution. This is a repeat live ChatGPT smoke FAIL at outbound-prompt verification, despite successful app startup and WebView/HTTP preflight. It is not a PASS for ordinary-response acceptance. CPC-001 Batch 5 remains ACTIVE. No source fix or relaxation of the fail-closed check is claimed.

## 2026-12-02 — Diffusers Seatbelt base-executable access retry (FAIL)

**Command (developer-local, macOS):** `python -m pytest tests/test_diffusers_offline_sandbox.py -q`

**Observed result:** 1 failed, 11 passed, 1 warning. The macOS integration regression failed while creating a copied venv. Process exit code was 1; bounded stderr was:

```text
Error: [Errno 1] Operation not permitted: '/opt/homebrew/opt/python@3.14/bin/python3.14'
```

**Interpretation:** The prior exact lexical/resolved file-read and executable-mapping rules did not permit the metadata operation required on the Homebrew base interpreter path. The exact failing Seatbelt operation is not independently identified by this output.

**Follow-up source/test:** Added exact `file-read-metadata` grants for the lexical and resolved host/base interpreter files, preserving directory-only ancestor metadata grants and denying broad Homebrew subtree reads. Regression asserts the exact base-executable metadata literals.

**Follow-up validation:** NOT RUN yet. This entry records the supplied failing run only; it is not a PASS. No package installation, Registry activation or inference is claimed.

**Commits:** failed revision `0cd6d4cd47e96e0cda957fe8ede5d00c75249d54`; follow-up source `4a7609124a38c96768a3385f5d6e12fd7e81c11e`; regression `5900a9ffbd5a9c7a8a64e0701d3376ebda78a7a1`.

**Status:** Diffusers Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-01 — ADR-080 CU-E exact Session lifecycle scalar fence (NOT RUN)

**Scope:** `backend/agent/task_runner.py` initial Session proof, terminalization guard, atomic feedback-claim guard and final Worker Session guard; `backend/tests/test_task_runner_computer_use_feedback_recovery.py`.

**Implementation:** Added a shared exact-type predicate for Session ID, positive revision, lifecycle status, cancellation state and active-slot identifiers. Fresh Session snapshots are validated before comparing them with the initially validated snapshot, preventing custom scalar equality from executing at feedback authorization boundaries. A regression source case uses an equality-raising revision value and asserts that scope release and Worker submission are not reached.

**Commands:** None. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Worker dispatch, Tool/Action execution or E2E validation was run, per explicit user instruction.

**Result:** Source and regression code committed; validation NOT RUN. No PASS is claimed. CU-E remains PARTIAL.

**Commits:** source `d9d1ed08c89f248e8f29e1eb4b318d2435f71880` / `d235f6b2f9b371854fcec29dadc22fb68d1ddb1e, `2b4464a40d37b071a85bb27f29d5b92b19409c54``; regression `45b8fa93e6dfcce63acfa31a47d01a816b2092b8`.


## 2026-12-01 — Project/Conversation context ownership isolation (SOURCE + REGRESSION; VALIDATION PENDING)

**Scope:** ExecutionEngine resolves ProjectContext by Project ID, excludes response-only CHAT/QUESTION requests from Project task history and omits unrelated Project context from their response envelope. Removed the production global ContextEventListener subscription that previously persisted cross-request Provider/action events into the default Project. Provider/action metadata is now written through the context selected for the owning Project. Added regression source in `backend/tests/test_execution_engine_context.py` for two-project isolation and single-/multi-Provider response-only Chat exclusion.

**Validation:** NOT RUN by assistant. Required developer-local command from `backend/`: `python -m unittest tests.test_execution_engine_context tests.test_context_event_listener -v`. Then run the focused execution-engine/provider regression selection that covers single-provider, multi-provider and action execution paths. No test PASS is claimed. Check `git diff --check` and targeted Ruff for changed Python files.

**Boundary:** Conversation transcripts remain stored by Conversation ID in `data/conversations`; Project context remains stored by Project ID in `data/projects`. Existing default-project records are preserved; no migration/deletion was performed. Provider identity does not select or own memory. Conversation deletion still deletes the Conversation transcript through the existing ConversationStore API.

## 2026-12-02 — ADR-080 CU-E retain terminal cleanup after initial Request snapshot-copy failure (SOURCE + REGRESSION; NOT RUN)

**Scope:** `RequestStateManager.snapshot_requests`, terminal cleanup retry eligibility, and `backend/tests/test_request_state_response_contract.py`.

**Implementation:** When an individual Request deep-copy fails during initial snapshot enumeration, an exact built-in Computer Use Request with an exact built-in terminal status is now retained in `_terminal_cleanup_pending`. The candidate remains unchanged and omitted from that pass; independent snapshots continue. A regression source case covers a transient first-copy failure followed by a successful retry and callback.

**Validation:** NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks, `git diff --check`, runtime, Worker, Provider, or OS operations were executed. No PASS is claimed.

**Commits:** source `25eb26babdac6914b2835c7f2027faa3cd911c48`; regression `e5164c8470d681207573a4f331b2c4d5a6edf7ec`.

**Status:** CU-E remains PARTIAL.



## 2026-12-02 — Diffusers Seatbelt sysconfig alias follow-up (VALIDATION PENDING)

Developer-provided command: `python -m pytest tests/test_diffusers_offline_sandbox.py -q`. Result before the current follow-up: **1 failed, 11 passed, 1 warning**. The failing integration test reported `Operation not permitted` for `/opt/homebrew/opt/python@3.14/bin/python3.14`. Path diagnostics established that this configured BINDIR executable is a symlink resolving to the same verified CPython binary recorded by `sys._base_executable`.

The runner now grants access only to that exact configured alias after checking its resolved target equals the verified base executable. Regression coverage was added. Rerun the focused test, targeted Ruff, compileall and `git diff --check` after syncing the new commits. **No PASS is recorded.** Real offline installation, Registry activation and MPS inference remain unverified; Seatbelt remains BLOCKED pending target-host validation.


## 2026-12-02 — Project/Conversation context focused validation (PASS; local working tree)

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/ruff check --fix core/agent_container.py
.venv/bin/ruff check \
  core/agent_container.py \
  agent/execution/execution_engine.py \
  tests/test_execution_engine_context.py

git diff --check
.venv/bin/python -m unittest \
  tests.test_execution_engine_context \
  tests.test_context_event_listener -v
```

**Observed results:** Ruff auto-fix reported `All checks passed!`; the subsequent targeted Ruff check also reported `All checks passed!`; `git diff --check` emitted no diagnostics. The focused unittest selection reported **5 tests passed**: Project-context isolation by Project ID, exclusion of response-only Chat and multi-Provider responses from Project memory/task history, task update after execution, and execution-event context updates.

**Evidence boundary:** This is developer-supplied local output; the assistant did not execute these commands. The Ruff auto-fix modified the developer's local working tree; this log entry does not claim that resulting `core/agent_container.py` change has been committed to `main` or that the exact local tree is identical to the repository head. The five tests validate the listed Project-context and event-listener behaviors only.

**Remaining acceptance gaps:** Per-Conversation context isolation for the main chat UI and deletion of a Conversation's associated context on chat deletion are not established by these tests. Project/Conversation context ownership work remains PARTIAL until those lifecycle paths and regressions are implemented and validated.


## 2026-12-02 — Seatbelt Homebrew opt/bin alias diagnosis and follow-up (VALIDATION PENDING)

**Developer-provided diagnostic:** `sys._base_executable` resolves to `/opt/homebrew/Cellar/python@3.14/3.14.6/Frameworks/Python.framework/Versions/3.14/bin/python3.14`. The exact EPERM path `/opt/homebrew/opt/python@3.14/bin/python3.14` exists as a symlink and strict-resolves to that same executable. Its symlink components are `/opt/homebrew/opt/python@3.14` and `/opt/homebrew/opt/python@3.14/bin/python3.14`.

**Implementation follow-up:** The runner derives the Homebrew formula-prefix `bin` alias only for the expected CPython framework layout, requires an exact symlink, and verifies its strict target equals the already validated base executable. It adds exact-file read/metadata/executable-mapping grants, metadata-only ancestor traversal and metadata grants for exact symlink components. No broad Homebrew subtree permission or unsandboxed fallback is introduced.

**Regression source:** `backend/tests/test_diffusers_offline_sandbox.py` now asserts this exact alias policy when available.

**Commits:** source `be863e241a462134df68a88c8da4563826ac487d`; regression `aef1bb7784745a3ea4ffb81a24fe036978a2c53b`.

**Commands after this follow-up:** NOT RUN. The preceding developer-local run remains **1 failed, 12 passed, 1 warning**. Re-run focused pytest, Ruff, compileall and `git diff --check` after pulling these commits.

**Status:** Validation pending; macOS Seatbelt integration remains BLOCKED. No installation, Registry activation or MPS inference is claimed.

## 2026-12-02 — CPC-001 Batch 5 focused WebView bridge Flutter regression (PASS; developer-local)

**Developer-reported command (run from `desktop/`):**
```bash
flutter test test/services/webview_bridge_service_test.dart
```

**Observed result:** Dependency resolution succeeded. Flutter reported 22 packages with newer versions incompatible with the current dependency constraints; no package upgrades were performed. The focused test suite completed with `00:01 +47: All tests passed!` (47 tests passed, zero failures).

**Output diagnostics:** The run printed negative-path messages for retired interaction modes, missing test controllers, and a semantic marker-token mismatch case. Despite those expected test-path diagnostics, the test process completed successfully. These lines are recorded as test output and are not independently classified as runtime defects.

**Evidence boundary:** This is developer-supplied local test output; the assistant did not execute the command. It validates the focused Flutter WebView bridge test suite, including the bounded numeric UTF-16 code-unit mismatch-diagnostic formatter coverage. It does NOT establish that the live ChatGPT `outbound_prompt_mismatch` is fixed. A repeated live macOS ChatGPT smoke and inspection of the new `expected_code_units` / `actual_code_units` metadata are still required.

**Status:** Focused WebView bridge Flutter regression PASS (47 tests). CPC-001 Batch 5 remains ACTIVE; no root-cause resolution or closure is claimed.

## 2026-12-02 — Project/Conversation context deletion lifecycle Ruff revalidation (PASS; developer-local)

**Scope:** Targeted Ruff validation after the follow-up fixes to `agent/context/project_context.py` and `api/project.py`.

**Developer-reported command (run from `backend/`):**
```bash
.venv/bin/ruff check \
  agent/context/project_context.py \
  agent/execution/execution_engine.py \
  api/project.py \
  tests/test_execution_engine_context.py \
  tests/test_conversation_store.py
```

**Observed result:** `All checks passed!` — zero Ruff findings across all five files. This rerun supersedes the earlier I001 import-order finding reported for `api/project.py`.

**Evidence boundary:** Developer-supplied local terminal output; the assistant did not execute Ruff. This confirms lint only. The previously reported 15 unittest and 2 pytest passes were run before the Ruff follow-up source commits and have not yet been rerun against the latest `main` revision.

**Status:** Targeted Ruff PASS. Behavioral regression revalidation after the latest source changes remains pending. No legacy `default` project history was purged, and the separate ChatGPT `outbound_prompt_mismatch` issue is not addressed by this validation.

## 2026-12-02 — Project/Conversation context deletion lifecycle behavioral revalidation (PASS; developer-local)

**Scope:** Focused execution-engine ProjectContext isolation/deletion lifecycle, ConversationStore isolation/deletion lifecycle, and Project API mutation regressions against the updated source on `main`.

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_execution_engine_context \
  tests.test_conversation_store -v

.venv/bin/python -m pytest \
  tests.test_project_api_mutations.py -q
```

**Observed results:**
- unittest: **15 tests passed**, including ProjectContext isolation by Project ID, cached-context invalidation and stale-write fencing on Project deletion, response-only Chat exclusion from Project history, Conversation isolation, Conversation deletion/context cleanup, transcript persistence, and turn/context behavior.
- pytest: **2 passed** for `tests.test_project_api_mutations.py`.

**Combined validation evidence:** Together with the developer-reported targeted Ruff result recorded immediately above/in the preceding entry (five files; `All checks passed!`), focused lint and behavioral validation are PASS for this lifecycle batch.

**Evidence boundary:** All command output was supplied by the developer; the assistant did not execute local tests. No full backend suite, Desktop E2E, live Provider request, or production runtime validation is implied.

**Status:** Focused Project/Conversation context lifecycle validation PASS. Legacy `default` project history was not purged. The separate ChatGPT `outbound_prompt_mismatch` issue remains unresolved and is outside this batch.


## 2026-12-02 — Conversation-owned context routing focused revalidation (TEST PASS; Ruff pending)

**Scope:** `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`, and the focused RequestWorker/ExecutionEngine context-scope regressions.

**Developer-reported command (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_request_worker_context_scope \
  tests.test_execution_engine_context -v
```

**Observed result:** **8 tests passed** (`Ran 8 tests ... OK`). This includes Conversation requests disabling ProjectContext persistence, unscoped requests retaining the default ProjectContext behavior, Conversation-scoped execution avoiding ProjectContext reads/writes while preserving execution, Project isolation/deletion fencing, and response-only Chat exclusion.

**Developer-reported Ruff command:**
```bash
.venv/bin/ruff check \
  agent/execution/execution_engine.py \
  agent/execution/request_worker.py \
  tests/test_execution_engine_context.py \
  tests/test_request_worker_context_scope.py
```

**Observed result:** 2 findings remain: `I001` import formatting and `UP041` for one remaining `asyncio.TimeoutError` handler in `request_worker.py`. A follow-up source commit `a6f822995509fc2c6dfa183e45d20e753effe117` fixes these exact findings. Ruff has **not yet been rerun** against that commit.

**Evidence boundary:** All test and Ruff output above was supplied by the developer; the assistant did not execute local validation. The 8 behavioral tests are PASS for the reported local revision. The post-fix Ruff result and behavioral rerun remain pending. No full backend, Desktop E2E, live Provider, or production-runtime acceptance is implied.

**Status:** Focused behavioral tests PASS; lint revalidation PENDING. Conversation/Project context ownership batch remains PARTIAL until the developer reruns Ruff and confirms the current source.


## 2026-12-02 — Conversation-owned context routing focused validation (PASS; developer-local)

**Scope:** Conversation-scoped RequestWorker routing and ExecutionEngine ProjectContext isolation, including the unscoped default behavior, Project isolation/deletion fencing, and response-only Chat exclusion. Targeted files: `backend/agent/execution/request_worker.py`, `backend/agent/execution/execution_engine.py`, `backend/tests/test_request_worker_context_scope.py`, and `backend/tests/test_execution_engine_context.py`.

**Developer-reported commands (run from `backend/`):**
```bash
.venv/bin/python -m unittest \
  tests.test_request_worker_context_scope \
  tests.test_execution_engine_context -v

.venv/bin/ruff check \
  agent/execution/execution_engine.py \
  agent/execution/request_worker.py \
  tests/test_execution_engine_context.py \
  tests/test_request_worker_context_scope.py
```

**Observed results:** unittest reported **8 tests passed** (`Ran 8 tests ... OK`). Ruff reported **`All checks passed!`** with no findings. This rerun is against the source follow-up that fixed the previously reported I001 and UP041 findings.

**Evidence boundary:** Exact command output was supplied by the developer; the assistant did not execute local validation. This is focused regression and lint evidence only. Full backend suite, Desktop E2E, live Provider calls, and production runtime behavior were not tested or inferred.

**Commits:** source fix `a6f822995509fc2c6dfa183e45d20e753effe117`; this validation record is committed separately.

**Status:** Focused Conversation/Project context ownership routing validation PASS. Wider backend/E2E acceptance is not claimed.


## 2026-12-02 — Batch 3 CPython packaging source slice (NOT LOCALLY VALIDATED)

- Scope: `backend/scripts/package_macos_backend.sh` adds pinned CPython 3.14.10 ARM64 install-only asset acquisition, size/SHA-256 verification, tar member/symlink validation, private staging extraction, provenance and app Resources staging.
- Source commit: `b5874714e1b3dfc4618864ff1ca23d48954b6fa4; link-target hardening 2494d268aaefeda5de793be9455952ca6f19d493; bounded tar-reader 7eec7b8a8cb5a3459086dae4fb2b47aa35e68366; executable-mode correction a6ed4140c6f2aef01de37acba59d8c1fccbbaea3`.
- Local command/evidence: none supplied or executed for this revision. Shell syntax, archive extraction, Xcode packaging, code signing and runtime smoke are NOT RUN.
- Result: source change committed; validation status NOT RUN. Batch 3 remains PARTIAL/BLOCKED. No installation, Registry activation or MPS inference is claimed.


## 2026-12-02 — ADR-080 CU-F read-only Workspace Tool source slice (NOT RUN)

**Scope:** Backend registration and trusted dispatch for `inspect_workspace` and `read_workspace_file`; Session Workspace identity binding; bounded no-follow filesystem observation.

**Changed source:** `backend/agent/computer_use/workspace_tool_handlers.py`, `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/task_runner.py`, `backend/core/agent_container.py`.

**Regression source:** `backend/tests/test_computer_use_workspace_tool_handlers.py`; updated `backend/tests/test_computer_use_provider_tool_definitions.py`.

**Commands:** None. No unit/integration/E2E tests, Ruff, formatter, compile/static checks or runtime Workspace operations were executed, per explicit instruction.

**Result:** NOT RUN. No PASS is claimed. This is a partial CU-F implementation only; `propose_workspace_changes`, `execute_workspace_action` and `run_workspace_tests` remain unregistered.


## 2026-12-02 — ADR-080 CU-F Workspace proposal/approval source slice (NOT RUN)

**Scope:** Independent Workspace Operation proposal and approval only; no Action or process execution.

**Changed source:** `backend/agent/computer_use/workspace_operation_store.py`, `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_tool_handlers.py`, `backend/core/agent_container.py`, `backend/api/computer_use_approvals.py`, `backend/api/task.py`.

**Regression source:** `backend/tests/test_computer_use_workspace_operation_store.py`; updated `backend/tests/test_computer_use_provider_tool_definitions.py`.

**Commands:** None. Unit/integration/E2E tests, Ruff, formatting, compile/static checks and runtime Workspace operations were not run, per explicit instruction.

**Result:** NOT RUN. No PASS is claimed. `execute_workspace_action` and `run_workspace_tests` remain unregistered and unavailable.

## 2026-12-02 — ADR-080 CU-F Workspace Operation claim/recovery source (NOT RUN)

**Scope:** Durable single-consumption state transitions only. No ActionExecutor or ProcessManager dispatch.

**Changed source:** `backend/agent/computer_use/workspace_operation_store.py`.

**Regression source:** `backend/tests/test_computer_use_workspace_operation_store.py` (one-time claim, policy/identity drift, interrupted-claim recovery to UNKNOWN, exact-digest terminal result, legacy record compatibility and inconsistent terminal-state rejection).

**Commands:** None. No tests, Ruff, formatter, compile/static checks, runtime Workspace mutation, or process execution were run, per explicit instruction.

**Result:** NOT RUN. No PASS is claimed. The source-level claim uses an in-process lock; cross-process/multi-worker exclusion and startup recovery wiring remain pending. Both execution Tools remain unavailable.

## 2026-12-02 — ADR-080 CU-F cross-process ledger lock (NOT RUN)

**Scope:** Cross-process serialization of Workspace Operation store transactions. No Action/ProcessManager dispatch.

**Implementation:** `backend/agent/computer_use/workspace_operation_store.py` adds persistent lock-file exclusion (POSIX flock / Windows msvcrt byte lock) and fail-closed handling for unsupported platforms.

**Regression source:** `backend/tests/test_computer_use_workspace_operation_store.py` adds a two-spawned-process concurrent claim test; exactly one process is expected to claim the approved Operation.

**Commands:** None. Tests, lint, formatting, compile/static analysis and runtime Workspace/Process execution were not run, per explicit instruction.

**Result:** NOT RUN. This does not establish a worker lease or startup-recovery safety. No PASS is claimed.

## 2026-12-02 — ADR-080 CU-F closed Workspace Action parameter contract (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

Scope: Fix nested Provider Tool schema and enforce canonical per-Action parameters before digest creation.
Implementation: `backend/agent/computer_use/provider_tool_definitions.py`, `backend/agent/computer_use/workspace_operation_store.py`.
Regression: `backend/tests/test_computer_use_workspace_operation_store.py`.

Developer-run commands (NOT RUN here):
```bash
cd backend
.venv/bin/python -m unittest tests.test_computer_use_provider_tool_definitions tests.test_computer_use_workspace_operation_store -v
.venv/bin/ruff check agent/computer_use/provider_tool_definitions.py agent/computer_use/workspace_operation_store.py tests/test_computer_use_provider_tool_definitions.py tests/test_computer_use_workspace_operation_store.py
.venv/bin/python -m compileall -q agent/computer_use
cd ..
git diff --check
```
Result: Source/regression committed; validation NOT RUN, no PASS claimed. CU-F remains partial; execution Tools remain unavailable.

## 2026-12-02 — ADR-080 CU-F approved Workspace Action dispatch source inspection (VALIDATION NOT RUN)

**Scope:** Identity-only Provider Tool registration and trusted Local Agent dispatch through the canonical ActionExecutor boundary.

**Changed source:** backend/agent/computer_use/workspace_tool_handlers.py, backend/agent/computer_use/provider_tool_definitions.py, backend/core/agent_container.py, backend/tests/test_computer_use_provider_tool_definitions.py.

**Regression source:** Provider Tool schema accepts only Operation identity and rejects Action payload/unknown fields. No tests were executed.

**Commands:** None. No pytest, Ruff, formatter, compile/static checks, build, runtime, filesystem mutation or process execution was run, per explicit instruction.

**Result:** NOT RUN. No PASS or correctness claim is made. run_workspace_tests and Desktop approval UI integration remain incomplete; CU-F remains in progress.

**Source commits:** 77429e7ff9872b17fe0081ef64e1534c369d2ce4, ce6904e1340fe177081d5616f95dc6ce8bbeabc9, 84450e9106ead03c1057d36ae9b7f2fd9877d90c. **Regression source commit:** 86645c044e6a7a14750194d960aaf678838d1453. Follow-ups: b462328995d0b3bf8eb0496a21634f8df247a1ee, 9373a90911f772fe56dd836aebc96893742d503e, 08397e03a5f6963032a3c26d43f2e36a39959d6b, e88b4d82ce8acd10ffd279017c6825e49ea35327.

## 2026-12-02 — ADR-080 CU-F Workspace test execution source inspection (VALIDATION NOT RUN)

**Scope:** Two-phase run_workspace_tests Tool, immutable test Operation envelope, fixed ProcessManager invocation, Request cancellation fence, Worker Lease deadline and Tool Result UNKNOWN propagation.

**Changed source:** backend/agent/computer_use/workspace_operation_store.py, backend/agent/computer_use/workspace_tool_handlers.py, backend/agent/computer_use/provider_tool_definitions.py, backend/agent/computer_use/trusted_tool_consumer.py, backend/core/agent_container.py, backend/api/task.py.

**Regression source:** backend/tests/test_computer_use_workspace_operation_store.py, backend/tests/test_computer_use_workspace_tool_handlers.py, backend/tests/test_computer_use_provider_tool_definitions.py.

**Commands:** None. No pytest/unittest, Ruff, formatter, compile/static checks, build, runtime, test process or E2E execution was run, per explicit instruction.

**Result:** NOT RUN. No PASS or runtime correctness claim is made. Desktop Workspace Operation approval UI remains incomplete; CU-F remains in progress.


**Implementation commits:** Workspace test Operation/lease: 856a82220479d0d3c6dede0edc0c440d93c2dc73, ec8cf7441b2f73481341d9a55000ef4c8edd22b5, 90ccbc06730ff1b1e07a2b2659657914b3c7c50f, 362a4857ea9e9f36457176b1c2a615e1759c1413. Trusted test/action handlers: 650a8bc6b6b1d7d87ed5067dc92dc180fba5b6f5, 7ad469fb7c235ed64724db38331532288917e12e, 8105ad6950c324bd44238fee002f9cc4902e954f, 242298fe3ccb3cc0b274a8032f43a1bcbf143926. Registry: d61123ee7485412d0349c3884f837336a4ee4779. Tool Result status: 86be65c1b7ea3a58920419ba73df3115941dc13e. Composition/cancellation: c8a61c73d3d0521beb562fcbb75e33ab99f58646, 13063e275e3ed42c099f37bf5df948c51a7d5aae, d8bdf0e7d6cc134daea8271869402e2c0cccef4e. Regression source: 1a086935c8a0bf307aeb9d42d3caf6e4fb3f6f4c, 7b79c7ea1cf55b70293fa15c18d76f6ad15083af, dd5f91b5fb7c40673594247e5b16f8c9bc76e3db.

**Validation:** NOT RUN. These are source and regression-source commits only; no test or static-validation PASS is claimed.

**Final source follow-ups:** test target policy/result freshness: handler commit a4a953405bbb6f43bc4e2e06039533e6fd4b6239; regression commit 95c4d6fd0040448e23bb96b841b25b05d2f991b3. Desktop approval UI gap recorded in c3bcf5c33db93bdca69e46aa133adbd745dc2a67.


## 2026-12-02 — Request recovery follow-up fixes (LOCAL REVALIDATION PENDING)

**Developer-reported findings:** The focused unittest suite had 7 passes and one setup error because the terminal-reconciliation test used the default persistent RequestStore and collided with an existing local request ID. Ruff reported an unused BLE001 suppression, an unused `now` variable, and an UP017 finding in `_now()`.

**Source corrections:** The regression test now uses a temporary RequestStore. The Computer Use deadline comparison was also repaired: an inline Ruff comment had swallowed the intended `<= now` expression, which made the guard reject every deadline as elapsed. Python 3.10-compatible `timezone.utc` usage is retained with targeted UP017 suppressions; the unused suppression was removed.

**Not run after this change:** local unittest, Ruff, broader backend tests, macOS Xcode build, signing/provisioning or live XPC.

**Status:** Source and regression corrections committed; local revalidation pending. No PASS is claimed.

## 2026-12-02 — Computer Use Request deadline guard regression source (LOCAL VALIDATION PENDING)

Added two focused tests in `backend/tests/test_request_state_persistence.py`: a future deadline is accepted for an identity-matched Session transition, while an elapsed deadline raises the expected RuntimeError. These tests cover the comparison restored in the preceding source correction.

No local tests or Ruff were run after adding this regression source. Revalidation is required; no PASS is claimed.

## 2026-12-02 — RequestState persistence test isolation (LOCAL REVALIDATION PENDING)

**Developer evidence:** `tests.test_request_state_recovery` passed all 8 tests. `tests.test_request_state_persistence` ran 35 tests and reported 4 failures plus 4 errors. The errors included three `NameError: patch is not defined` failures and a fixed-ID collision in a test using the default `RequestStore("data/requests")`. Four recovery-count assertions were inflated by unrelated records already present in that shared default store. Ruff reported the missing `patch` import and an unused `Path` import.

**Changes:** Added a per-test temporary RequestStore fixture for every persistence test that previously used the default shared store. The fixture is reused within each test, preserving intended same-test recovery behavior, and cleaned up automatically. Added `patch` to unittest.mock imports and removed unused `Path`.

**Not run after this change:** local persistence/recovery tests, Ruff, broader backend tests, macOS Xcode build or signing.

**Status:** Source correction committed; local revalidation pending. No PASS is claimed.

## 2026-12-02 — Persistence regression assertion alignment (LOCAL REVALIDATION PENDING)

**Developer evidence:** recovery module passed 8/8 and Ruff passed all checked files. Persistence module ran 43 tests and reported four errors/failures. Two live-snapshot tests called the defensive-copy getter on intentionally uncopyable state, causing the injected deepcopy exception in the assertion itself. The unreadable mapping subclass is rejected by the current exact-dict guard with `REQUEST_RECOVERY_INVALID_STATE`; the test expected an obsolete candidate-failure event. Another test expected the obsolete `REQUEST_RECOVERY_SNAPSHOT_COPY_FAILED` event instead of current `REQUEST_RECOVERY_SNAPSHOT_READ_OR_COPY_FAILED`.

**Changes:** Assertions now inspect the live status directly for intentionally uncopyable state and match the actual strict snapshot validation and current diagnostic event names.

**Not run after this change:** persistence/recovery unittest modules, Ruff, broader backend tests, macOS Xcode build/signing or live XPC.

**Status:** Test expectations corrected; local revalidation pending. No PASS is claimed.

## 2026-12-02 — Diffusers managed CPython installer focused validation PASS (USER-RUN)

Developer-local validation after the frozen app bundle fixture correction:
- `python -m compileall agent/inference/runtime_manifest_v2_installer.py tests/test_diffusers_offline_runtime_installer.py` — passed.
- `python -m unittest tests.test_diffusers_offline_runtime_installer` — 8 tests passed (`OK`).
- `ruff check agent/inference/runtime_manifest_v2_installer.py tests/test_diffusers_offline_runtime_installer.py` — `All checks passed!`.

This closes focused Python source/test/lint validation for the managed CPython resolver and installer regression module. It does not validate the macOS XPC Worker execution lifecycle, effective Seatbelt/App Sandbox confinement, signing/provisioning, end-to-end wheel installation, Registry activation or MPS inference. Batch 3 remains PARTIAL/BLOCKED; execution and Registry gates remain closed.


## 2026-12-02 — ADR-131 local XPC development profile design

**Scope:** architecture/documentation decision only. No Swift/Xcode source, signing configuration, entitlements or runtime behavior changed.

**Validation:** NOT RUN. No build, signature, entitlement, XPC, App Sandbox inheritance or filesystem-confinement result is claimed. The proposed ad-hoc profile is not yet implemented or proven on macOS.

**Status:** design accepted; implementation pending. execution_enabled=false; package execution and Registry activation remain blocked.

## 2026-12-04 — ADR-080 CU-I.1 focused validation rerun (DEVELOPER-REPORTED; FINAL RUFF RETEST PENDING)

On the corrected native-ingress source revision, the developer reran the focused Backend pytest selection: **101 passed, 1 AnyIO `CallSpec2` deprecation warning in 0.83s** on macOS/Python 3.14.6. The targeted `compileall` command completed without diagnostics. Ruff reduced from 8 findings to **one I001 import-order finding** in `provider_tool_intent.py`. That final import-order correction is committed as `35d6243ca960a19773e12dced3cd27d3643bde8d`. The final Ruff command, and pytest/compileall on the exact post-correction HEAD, have not yet been rerun; final validation remains pending. No post-correction PASS is claimed.


## 2026-12-04 — ADR-080 CU-I.2 focused validation PASS (DEVELOPER-REPORTED; POST-CORRECTION)

Developer-reported local validation from the Backend virtual environment, after the test-only Ruff corrections committed to `main`:
- Targeted Ruff check across the seven CU-I.2 Provider Tool ingress/adapter/capability/runtime/bridge/lifecycle/trusted-consumer test modules: **All checks passed!**
- Targeted pytest selection across the same seven modules: **85 passed, 1 non-failing AnyIO `PytestRemovedIn10Warning`, 11 subtests passed in 0.71s**.
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local source/test/lint/compile gates for the CU-I.2 native route consolidation on the developer-tested working tree. The warning originates in the installed AnyIO pytest plugin importing the deprecated `_pytest.python.CallSpec2` alias; it did not fail the run. This evidence does not establish live remote Provider calls, all-four protocol end-to-end acceptance, structured-output or mediator routing, Desktop integration, or full CU-I acceptance. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

## 2026-12-04 — ADR-080 CU-I.3 strict structured-output decoder (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `OpenAIStructuredOutputToolResponseAdapter` and focused tests in `backend/tests/test_provider_tool_structured_output.py`. The adapter constructs a closed strict JSON Schema over the negotiated Tool subset and parses one bounded JSON intent, rejecting duplicate keys, trailing prose, unknown envelope fields/Tools, schema-version mismatch, invalid Tool arguments and multiple choices. The existing ingress now validates arguments against the trusted Registry and records `structured_output` provenance based on the trusted adapter, not Provider-supplied metadata.

**Not complete:** production route selection, explicit configuration/capability evidence, `response_format` request projection and AgentContainer composition are not yet wired. No local pytest, Ruff or compileall command has been run for this slice. Status is **PARTIAL — VALIDATION PENDING**; no live Provider or full CU-I.3 PASS is claimed.
## 2026-12-04 — ADR-080 CU-I.3 strict structured-output route source wiring (LOCAL VALIDATION PENDING)

Source changes now cover:
- Trusted explicit computer_use_tool_mode selection (native default; structured_output restricted to openai_chat_completions_v1) in the capability profile, handshake lease and profile resolver.
- AgentContainer decoder selection bound to the exact negotiated Tool set.
- Immutable ProviderToolTransportRequest carrying a strict JSON-Schema response_format and explicit mode.
- DynamicHTTPProvider mode/configuration matching and OpenAI response_format projection without native tools.
- Strict decoder and provenance ingress normalization through existing ProviderToolCall v1, ProviderToolIntent and Request-bound admission.

Regression source covers decoder rejection boundaries, exact negotiated Tool allowlisting, explicit mode configuration, immutable transport envelope and HTTP wire projection. No local pytest, Ruff or compileall command has been run for this CU-I.3 source revision. Status: SOURCE-WIRED — VALIDATION PENDING. No PASS or live Provider acceptance is claimed.
### Source revision checkpoint — 2026-12-04

Latest CU-I.3 source/test commit at this checkpoint: 26372b14aef9b2b062a7298035bdf9f330ef2b6d. This SHA identifies source/test state only, not a validation result. Local focused pytest, Ruff and compileall have not yet been reported for this revision.
### CU-I.3 source/test HEAD update — 2026-12-04

Latest source and regression commit on main: 63973cb8059be6ddecde9f73df52c5084258a20e. This includes the structured-output ingress provenance/admission regression. Local validation remains pending; this SHA is not a PASS claim.

## 2026-12-04 — CU-I.3 developer validation findings and source corrections (LOCAL REVALIDATION PENDING)

Developer-reported macOS/Python 3.14 run of the focused CU-I.3 selection:
- pytest: **119 passed, 2 failed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning`.
- Both failures were in `DynamicHTTPProviderTests`: the structured-output response-format test fixtures used an incomplete schema envelope without the required non-empty `intent.anyOf`; the mode-mismatch test was rejected by the same transport-constructor validation before reaching the intended Provider configuration check.
- Ruff reported **18 findings** across import ordering, `collections.abc.Mapping`, datetime UTC aliases, quoted annotations, exception type, and nested context managers.
- `python -m compileall -q .` completed without diagnostics.

**Source corrections committed:** both HTTP regression fixtures now use the closed versioned strict JSON-Schema envelope with a non-empty `intent.anyOf`, allowing the explicit Provider-mode mismatch test to reach the intended runtime guard. Corrected the reported Ruff findings in the adapter/capability/response-adapter/HTTP modules and focused tests. The Python 3.10-compatible `Z` deadline normalization is intentionally retained with a targeted `FURB162` suppression rather than adopting a runtime-version-dependent unsafe simplification.

**Not yet rerun:** the same focused pytest selection, targeted Ruff command, and compileall against the corrected `main` HEAD. The prior 119-pass/2-fail pytest output and compileall result predate these corrections. Status remains **SOURCE CORRECTED — LOCAL REVALIDATION PENDING**; no post-correction PASS or live Provider acceptance is claimed.

## 2026-12-04 — CU-I.3 local validation update and final import-order correction (RERUN PENDING)

Developer-reported macOS/Python 3.14 focused pytest on the corrected transport fixtures: **121 passed, 1 non-failing AnyIO deprecation warning, 42 subtests passed (0.91s)**. Developer-reported `python -m compileall -q .` completed without diagnostics. Ruff then reported exactly three remaining `I001` import-order findings in `provider_tool_adapter.py`, `provider_tool_capabilities.py`, and `provider_tool_response_adapter.py`. The three standard-library import blocks have now been reordered on `main`.

The pytest and compileall evidence applies to the source state before this final import-only change. The targeted Ruff command, focused pytest command and compileall should be rerun on the latest `main` HEAD before recording the final CU-I.3 focused validation gate as PASS. The AnyIO warning is non-failing and originates in the installed AnyIO pytest plugin. Live remote Provider/macOS acceptance and full ADR-080/CU-H acceptance remain open.


## 2026-12-04 — ADR-080 CU-I.3 focused local validation PASS

Developer-reported macOS/Python 3.14 validation against current `main` source HEAD `f20b6ff27399c913c969890351569ee5645e2494`:
- Focused CU-I.3/provider regression pytest selection: **121 passed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff: **All checks passed!**
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.3 source-wired structured-output route. The AnyIO warning originates in the installed AnyIO pytest plugin and did not fail the run. This is not live Provider compatibility or remote-call evidence, and does not close CU-I.4 mediator orchestration, CU-I.5 fallback/continuation, Desktop integration/disclosure, or full ADR-080/CU-H acceptance. No automatic fallback or new execution authority is implied.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile focused local validation PASS (DEVELOPER-REPORTED)

Developer-reported macOS/Python 3.14 validation from the Backend virtual environment, against the CU-I.4 mediator-profile source and focused Provider Tool regression selection:
- Focused pytest selection (12 modules, including `test_provider_tool_mediator_profile.py`): **132 passed, 48 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff for `agent/computer_use/provider_tool_mediator_profile.py` and `tests/test_provider_tool_mediator_profile.py`: **All checks passed!** on the corrected import-layout commit.
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.4 trusted mediator profile/configuration and identity-resolution slice. The AnyIO warning originates in the installed AnyIO pytest plugin's deprecated `CallSpec2` alias and did not fail the run. This does not validate live mediator Provider calls, prompt projection, mediator orchestration, intent construction, admission, primary continuation, fallback, Desktop disclosure, or full ADR-080/CU-H acceptance. No mediator dispatch or new execution/approval authority is enabled.


## 2026-12-05 — ADR-080 CU-I.5 mediator transport source correction (LOCAL VALIDATION NOT RUN)

**Scope:** `backend/agent/providers/http.py`, `backend/agent/execution/provider_bridge.py`, and the focused HTTP transport regression in `backend/tests/test_provider_runtime_factory.py`.

**Corrections:** imported the standard-library `json` module used by the bounded mediator response decoder; combined nested asynchronous client/stream context managers while retaining incremental 65,536-byte response accounting and the 65,536-byte total envelope ceiling; classified a decoded non-object JSON response as `TypeError`; and documented the intentional fail-closed `except Exception` boundary in ProviderBridge with a targeted Ruff suppression. Added a mocked streaming regression that exercises JSON decoding through `send_mediator`.

**Commands:** not run in this GitHub editing environment. Developer-local validation remains required from `backend/`:
```bash
python -m ruff check agent/providers/http.py agent/execution/provider_bridge.py tests/test_provider_runtime_factory.py
python -m pytest -q tests/test_provider_tool_mediator_orchestrator.py tests/test_provider_tool_mediator_profile.py tests/test_provider_tool_interaction_lifecycle.py tests/test_provider_bridge.py tests/test_provider_runtime_factory.py tests/test_computer_use_trusted_tool_consumer.py
python -m compileall -q agent/computer_use agent/providers/http.py agent/execution/provider_bridge.py core/agent_container.py
```

**Result:** SOURCE CORRECTED; LOCAL RUFF/PYTEST/COMPILEALL NOT RUN. No PASS, live Provider call, CU-I.6 continuation or full ADR-080 acceptance is claimed. No execution or approval authority changed.


## 2026-12-05 — ADR-080 CU-I.5 developer-local focused validation report (PARTIAL PASS; FINAL RUFF RERUN PENDING)

Developer-reported macOS/Python 3.14 run from `backend/` against the CU-I.5 source after the HTTP/ProviderBridge Ruff autofix:
- Focused pytest selection (`test_provider_tool_mediator_orchestrator.py`, `test_provider_tool_mediator_profile.py`, `test_provider_tool_interaction_lifecycle.py`, `test_provider_bridge.py`, `test_provider_runtime_factory.py`, `test_computer_use_trusted_tool_consumer.py`): **83 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.68s).
- `python -m compileall -q agent/computer_use agent/providers/http.py agent/execution/provider_bridge.py core/agent_container.py`: completed without diagnostics.
- Initial `ruff check --fix` on `agent/providers/http.py` and `agent/execution/provider_bridge.py`: **1 finding auto-fixed, 0 remaining**.
- The subsequent targeted Ruff check across the mediator orchestration/profile/lifecycle, HTTP transport, ProviderBridge, AgentContainer and focused tests reported exactly one remaining `I001` import-formatting finding in `agent/computer_use/provider_tool_mediator_orchestrator.py`. That import block has since been formatted on `main` in commit `5cb8f62631c6090c97f3ee6f9b9c8a8a5b9e678f`.

**Interpretation:** focused pytest and compileall are developer-reported PASS for the tested local source state. The Ruff autofix plus the subsequent reported single finding and its source correction are recorded, but a fresh targeted Ruff run against the latest `main` HEAD is still required before recording the Ruff gate as PASS. The pytest/compileall commands should also be rerun on latest `main` for exact-revision evidence. The AnyIO warning is non-failing and originates from the installed pytest plugin. No live Provider acceptance, Desktop integration, CU-I.6 continuation, or full ADR-080/CU-H acceptance is claimed.


## 2026-12-05 — ADR-080 CU-I.5 targeted Ruff PASS on pushed main (DEVELOPER-REPORTED)

Developer-reported local macOS/Python 3.14 validation from `backend/`, after pulling the then-current `main`, applying Ruff's import-only fixes, and committing/pushing them:

- Autofix command on `agent/computer_use/provider_tool_mediator_orchestrator.py` and `agent/execution/provider_bridge.py`: **2 findings fixed, 0 remaining**.
- Targeted Ruff command across the eight CU-I.5 mediator orchestration/profile/lifecycle, HTTP transport, ProviderBridge, AgentContainer and focused test files: **All checks passed!**
- The resulting import/whitespace-only changes were committed and pushed to `main` as `8c51481094cb2d16ab6d73007882858f93c99a8d` (`style: fix provider tool mediator import ordering`). The commit diff confirms only import ordering and one redundant blank-line removal; no runtime behavior changed.

The earlier developer-reported focused pytest selection remains **83 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.68s), and the earlier targeted `compileall` command completed without diagnostics. Those pytest/compileall runs predate the final import-only changes and were not rerun after them; they are recorded as prior focused evidence, not as exact-HEAD reruns. The Ruff PASS is the fresh post-fix result associated with the pushed source state. This does not establish live Provider calls, CU-I.6 primary continuation, Desktop disclosure/integration, full Backend acceptance or full ADR-080/CU-H acceptance. No mediator execution or approval authority changed.


## 2026-12-05 — ADR-080 CU-I.5 focused local validation PASS (DEVELOPER-REPORTED)

Developer-reported macOS/Python 3.14 validation from the Backend virtual environment, run after the import-only source corrections in commit `8c51481094cb2d16ab6d73007882858f93c99a8d`:

**Commands and results**

1. `python -m ruff check agent/providers/http.py agent/execution/provider_bridge.py --fix` — **All checks passed!** No findings were reported.
2. Focused pytest selection:
   ```bash
   python -m pytest -q \
     tests/test_provider_tool_mediator_orchestrator.py \
     tests/test_provider_tool_mediator_profile.py \
     tests/test_provider_tool_interaction_lifecycle.py \
     tests/test_provider_bridge.py \
     tests/test_provider_runtime_factory.py \
     tests/test_computer_use_trusted_tool_consumer.py
   ```
   Result: **83 passed, 1 warning, 11 subtests passed in 0.69s**. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` because its installed pytest plugin imports the deprecated `_pytest.python.CallSpec2` alias.
3. Eight-file targeted Ruff selection covering mediator orchestrator/profile/lifecycle, HTTP transport, ProviderBridge, AgentContainer and focused mediator tests — **All checks passed!**
4. `python -m compileall -q agent/computer_use agent/providers/http.py agent/execution/provider_bridge.py core/agent_container.py` — completed without diagnostics (successful command completion reported).

**Status:** focused local CU-I.5 pytest, targeted Ruff and compileall gates are **PASS** on the developer-reported source state containing the import-only corrections from `8c51481094cb2d16ab6d73007882858f93c99a8d`. This supersedes the preceding entry that left post-import-fix pytest/compileall reruns pending. Evidence is developer-reported, not independently executed in this GitHub editing environment. It does not establish live mediator Provider compatibility/calls, CU-I.6 primary continuation, CU-I.7 Desktop disclosure/integration, full Backend acceptance, or full ADR-080/CU-H acceptance. No mediator dispatch, Tool admission, approval or execution authority is newly enabled.


## 2026-12-04 — ADR-080 CU-I.6 source implementation (LOCAL VALIDATION PENDING)

**Scope:** primary-model continuation after a successful read-only `observe_application` Tool Result.

**Source changes on `main`:**
- Added the closed Session event `PrimaryToolResultContinuationStarted`, with Request/Session/iteration/interaction/Tool Call correlation, canonical Tool Result digest and immutable primary Provider/Model/fingerprint binding.
- Added a Request-fenced lifecycle claim that rejects stale/cancelled/mismatched interactions and duplicate claims.
- Updated RequestWorker to bound the serialized Tool Result, persist the at-most-once claim before continuation, and revalidate exact primary identity before the next Provider turn.
- Added regressions for durable claim, duplicate claim rejection, identity drift and the RequestWorker continuation event.

**Validation status:** source and regression tests are committed. Developer-local pytest, Ruff and compileall have **NOT RUN** on this revision. No focused validation PASS, live Provider acceptance, Desktop integration, or full ADR-080/CU-H acceptance is claimed. GitHub Actions is not used as local validation evidence.

**Recovery semantics:** the claim is durable and never cleared. If the Provider submission outcome is uncertain after claim, continuation is not replayed. This is at-most-once admission, not exactly-once remote execution.


## 2026-12-04 — CU-I.6 developer-local validation update (Ruff remediation pending rerun)

Developer-reported macOS/Python 3.14 results on the CU-I.6 implementation before the latest lint-only cleanup:
- Focused pytest across lifecycle, mediator, bridge, runtime factory and trusted consumer: **85 passed, 1 warning, 11 subtests passed in 0.75s**.
- Focused compileall for `session_domain.py`, `provider_tool_interaction_lifecycle.py` and `request_worker.py`: no diagnostics.
- Focused Ruff initially **FAILED** with 9 findings in `session_domain.py` and `request_worker.py`: import ordering, collections.abc Mapping, datetime.UTC, timestamp Z parsing style, invalid-payload exception type, equivalent Operation event branch duplication, and invalid Trusted Tool Result exception type.

Source remediation committed on main:
- normalized imports and Mapping import; use `datetime.UTC`;
- preserve compatibility for terminal ISO-8601 `Z` timestamps by converting only a trailing `Z` before `fromisoformat`, avoiding Ruff's unsafe broad replacement;
- use TypeError for invalid event payload and invalid Trusted Tool Result types;
- consolidate equivalent Operation event validation branches without changing the checked event set.

**Current acceptance status:** the 85-test and compileall evidence predates the latest Ruff-remediation commits; pytest, Ruff and compileall MUST be rerun against current `main` before CU-I.6 can be marked focused-validation PASS. The Ruff remediation has not been independently executed in this environment. The AnyIO `PytestRemovedIn10Warning` is non-blocking and originates in the installed pytest plugin.


## 2026-12-04 — ADR-080 CU-I.6 focused local validation PASS (DEVELOPER-REPORTED)

Developer-reported local Backend validation on macOS/Python 3.14 after pulling source commit `536639defee6a5e501d1d7ce4a45890004c5016a`. The subsequent formatting-only correction was committed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`; it removes one redundant blank line in `backend/agent/computer_use/session_domain.py` and does not change runtime behavior.

**Commands and results**

1. `python -m ruff check --fix agent/computer_use/session_domain.py` — **1 finding fixed, 0 remaining** (the extra blank line/import-spacing issue).
2. Targeted Ruff:
   ```bash
   python -m ruff check \
     agent/computer_use/session_domain.py \
     agent/computer_use/provider_tool_interaction_lifecycle.py \
     agent/execution/request_worker.py \
     tests/test_provider_tool_interaction_lifecycle.py
   ```
   Result: **All checks passed!**
3. Focused pytest:
   ```bash
   python -m pytest -q \
     tests/test_provider_tool_interaction_lifecycle.py \
     tests/test_provider_tool_mediator_orchestrator.py \
     tests/test_provider_tool_mediator_profile.py \
     tests/test_provider_bridge.py \
     tests/test_provider_runtime_factory.py \
     tests/test_computer_use_trusted_tool_consumer.py
   ```
   Result: **85 passed, 1 warning, 11 subtests passed in 0.70s**. The sole warning is AnyIO's non-failing `PytestRemovedIn10Warning` caused by its installed pytest plugin importing the deprecated `_pytest.python.CallSpec2` alias.
4. Targeted compileall:
   ```bash
   python -m compileall -q \
     agent/computer_use/session_domain.py \
     agent/computer_use/provider_tool_interaction_lifecycle.py \
     agent/execution/request_worker.py
   ```
   Result: completed without diagnostics.

**Status:** focused local CU-I.6 pytest, targeted Ruff and compileall gates are **PASS** on the developer-reported source state. Evidence was supplied by the developer and was not independently executed in this GitHub documentation environment. The formatting-only follow-up is committed and pushed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`. This is not live Provider/remote-call acceptance, Desktop CU-I.7 integration/disclosure, full Backend acceptance, or full ADR-080/CU-H acceptance. The durable continuation claim remains at-most-once admission, not exactly-once remote execution; no new Tool execution or approval authority is introduced.


## 2026-12-04 — ADR-080 CU-I.7 Desktop source checkpoint (LOCAL VALIDATION PENDING)

**Source:** CU-I.7 Desktop mediator controls and eligibility projection committed on `main` (source/test checkpoint `0dd114f8ffafe73840577ca0fcd2d34325400763`).

**Scope:** Settings navigation, exact primary Provider selection, explicit default-off mediator opt-in, distinct compatible mediator Provider/Model selection, persistence to the existing `computer_use_mediator` Provider configuration, and regression source for compatibility filtering and UI persistence.

**Developer-local validation:** NOT RUN in this environment. No Flutter PASS is claimed.

Run from `desktop/` on the checked-out source revision:

```bash
dart format --set-exit-if-changed \
  lib/models/computer_use_tool_route_policy.dart \
  lib/screens/computer_use_tool_route_screen.dart \
  lib/screens/settings_hub_screen.dart \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart

flutter test \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart

flutter analyze \
  lib/models/computer_use_tool_route_policy.dart \
  lib/screens/computer_use_tool_route_screen.dart \
  lib/screens/settings_hub_screen.dart \
  test/computer_use_tool_route_policy_test.dart \
  test/computer_use_tool_route_screen_test.dart
```

Then run `git diff --check` from the repository root. Record the actual terminal outputs and exact checkout SHA after execution; do not treat GitHub Actions as acceptance evidence.

**Status:** SOURCE COMMITTED — LOCAL VALIDATION PENDING. The active per-interaction route and stable unavailable-reason diagnostics are not implemented because the Backend does not yet expose a Request-bound route-diagnostics contract. No live Provider, Desktop runtime, macOS or full ADR-080/CU-H acceptance is claimed.


## 2026-12-05 — CU-I.7 first developer-local Flutter run: FAIL; corrective source committed

**Developer-reported checkout before correction:** `a1ade35807fe116e780927fc82c6936b1e8973b3`.

**Evidence supplied from macOS / Flutter:**

- `flutter test test/computer_use_tool_route_policy_test.dart test/computer_use_tool_route_screen_test.dart`: **FAIL**. Policy tests reached six passing cases; the Widget test failed. Flutter reported that the `SwitchListTile`/ListTile was painted below the containing panel's `DecoratedBox`, and the expected `computer-use-mediator-opt-in` key was absent after the build exception.
- `flutter analyze` on the five CU-I.7 source/test files: completed with **two info-level deprecated_member_use findings**, both for `DropdownButtonFormField.value` in `computer_use_tool_route_screen.dart` (primary and mediator selectors). No error-level diagnostic was shown.
- `git diff --check`: no diagnostics on the pre-fix checkout.
- `git pull --ff-only origin main`: Already up to date; pre-fix HEAD was `a1ade35807fe116e780927fc82c6936b1e8973b3`.
- Dart format was not included in the supplied run.

**Corrective source on main:** wrap the mediator `SwitchListTile` in its own transparent `Material` surface so its ListTile ink/background paints above the decorated panel; replace both deprecated dropdown `value` initializers with `initialValue`; strengthen the Widget fixture to assert the exact provider-list endpoint and `include_disabled=false` query. Relevant source/test commits: `46a1a5b5069e6440aa409d2eb95a349713a128dc` and `767d4133cf533326ed3fe3bd34aec84f3baa4a39`.

**Status:** the reported run is a pre-fix FAIL. The corrective source has not yet been validated locally. Do not mark CU-I.7 Flutter tests or analyzer PASS until the developer reruns Dart format, both focused tests, analyzer and `git diff --check` on the latest `main` SHA. Route diagnostics and integrated/live acceptance remain open.


## 2026-12-05 — Diffusers direct-upstream XPC diagnostics focused Backend validation PASS (DEVELOPER-REPORTED)

**Environment:** macOS, Python virtual environment; commands executed from `backend/`. Evidence and terminal output were supplied by the developer and were not independently executed in this GitHub editing environment.

**Focused pytest:** `python -m pytest -q tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py` — **67 passed, 1 non-failing warning, 4 subtests passed in 0.73s**. The warning is the installed AnyIO pytest plugin's `PytestRemovedIn10Warning` for its deprecated `CallSpec2` alias.

**XPC staging unit tests:** `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -q` — **18 tests, OK**.

The pytest and unittest runs preceded the final import-order-only cleanup in commits `4cec6968776e667b7f6e220a1d1161a53a42dc8c` and `4a3dfc455f11fbb2e774b10042be3b232632bd19`. The test behavior and assertions had already been corrected before those formatting-only commits.

**Latest-source Ruff:**  
```bash
python -m ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/runtime_consent_provider.py agent/inference/runtime_consent_workflow.py api/runtime_consent.py agent/inference/diffusers_offline_xpc_stage_tests.py tests/test_runtime_consent_api.py tests/test_runtime_consent_provider.py
```
**Result:** **PASS — All checks passed!**

**Latest-source compileall:**  
```bash
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/runtime_consent_provider.py agent/inference/runtime_consent_workflow.py api/runtime_consent.py
```
**Result:** **PASS** — completed with no diagnostics.

**Source state:** latest relevant source/test commits include `949808147362ed85cc84c2c43bab252a8b4a4b72`, `41362578bfb9fea34abc860c7e2ef3abf5a67e41`, `4cec6968776e667b7f6e220a1d1161a53a42dc8c` and `4a3dfc455f11fbb2e774b10042be3b232632bd19`.

**Status:** focused Diffusers direct-upstream consent API/provider pytest, XPC diagnostics unit tests, targeted Ruff and compileall are **developer-reported PASS**. This does not establish macOS signed XPC Worker capability acceptance, a successful live sandbox/network-denial probe, or end-to-end wheel download/verification/install. Backend installability remains fail-closed until the required XPC capability acceptance succeeds.

## 2026-12-05 — Diffusers Desktop focused Flutter validation PASS (DEVELOPER-REPORTED)

**Scope:** `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart`, `desktop/test/native_inference_service_test.dart`, and `desktop/test/bundled_inference_engines_section_test.dart`.

**Environment:** macOS; commands executed by the developer from `desktop/`. The terminal output was supplied by the developer and was not independently executed in this GitHub documentation environment. The supplied output does not include the exact local checkout SHA; the relevant duplicate-tail source correction is committed on `main` as `65576f6db070a9ba459b20cf1008e025ab2b4c02`.

**Focused Flutter tests:**
```bash
flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart
```
**Result:** **PASS — All tests passed!** (150 tests).

**Targeted analyzer:**
```bash
flutter analyze lib/services/native_inference_service.dart lib/screens/native_inference_screen.dart test/native_inference_service_test.dart
```
**Result:** analyzer completed; **86 info-level lint diagnostics**, with no error- or warning-level diagnostics shown in the supplied output. These informational findings are recorded, not represented as analyzer-clean.

**Not run in this evidence:** Dart format / `dart format --set-exit-if-changed`. Dependency resolution also reported 23 packages with newer versions incompatible with the current dependency constraints; no dependency upgrade was attempted.

**Status:** focused local Flutter test gate is **PASS**; targeted analyzer completed with info-only findings. Formatting validation remains pending. This does not establish macOS signed XPC Worker capability acceptance, live sandbox/network-denial acceptance, or end-to-end Diffusers wheel download, SHA-256 verification and installation. Backend installability remains fail-closed until the required XPC capability acceptance succeeds.

## 2026-12-05 — Runner-owned XPC helper relay macOS XCTest PASS (DEVELOPER-REPORTED)

**Environment:** macOS, Xcode; command executed by the developer from `desktop/macos/`. The complete test output was supplied by the developer and was not independently executed in this GitHub documentation environment.

**Command:**
```bash
xcodebuild test \
  -project Runner.xcodeproj \
  -scheme Runner \
  -destination 'platform=macOS' \
  CODE_SIGNING_ALLOWED=NO
```

**Result:** **PASS — `** TEST SUCCEEDED **`**. The RunnerTests suite completed successfully. The supplied output explicitly confirms that `testOfflineRuntimeHelperRelayInvocationAllowsOnlyFixedCommandsAndStageIDs` passed, along with the XPC capability/diagnostic, stage-store, worker-command-plan, output-manifest, signing-metadata, and fail-closed validation tests shown in the run.

**Scope limitation:** this establishes the macOS Runner XCTest gate only. It does not establish a successful live Runner-hosted helper relay invocation from the source-checkout Backend, the effective sandbox/network-denial capability probe, wheel transfer, SHA-256 verification of the complete real wheelhouse, Installer completion, output publication, or runtime activation. Diffusers installation remains fail-closed pending those acceptance steps.

**Evidence classification:** developer-reported local validation; exact command and terminal success marker recorded from supplied output.



## 2026-12-05 — CU-GGUF-1 Legacy Operation / new Task boundary (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

New Composer Computer Use Task submission now performs an independent fail-closed eligibility check at `_sendComputerUseTaskPrompt`, in addition to the model-selection projection. Local GGUF remains ineligible for new Task-level Tool transport, including when a GGUF Provider is mislabeled with the Ollama protocol. Persisted Operation continuation is separate: the new binding policy accepts an existing Local GGUF Operation only when its immutable Provider ID and model ID match the configured Provider ID and GGUF model-path basename. The shared Operation service/runner, approval, digest, Action admission and Backend execution boundaries remain unchanged. GGUF continuation remains text-only; no Tool adapter, fallback or new execution capability is added.

Focused regression source covers new-Task GGUF rejection (including protocol spoofing), exact persisted GGUF Provider/model binding, and rejection of changed or missing identities. Developer-local Flutter tests, formatter, analyzer and `git diff --check` have NOT been run in this environment. CU-GGUF-1 is SOURCE IMPLEMENTED — VALIDATION PENDING, not PASS. See `docs/desktop/CU_GGUF_1_LEGACY_TASK_BOUNDARY.md`.


## 2026-12-06 — CU-GGUF.2 Native API boundary + process cleanup focused local validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14, project-local `.venv`; commands executed from `backend/`.

**Commands and results:**

```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py -q
```
Result: **10 passed, 5 subtests passed, 0 failures** (0.34s). One non-failing third-party AnyIO `PytestRemovedIn10Warning` was emitted because the installed plugin imports the deprecated `CallSpec2` alias.

```bash
ruff check \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: **PASS — All checks passed!**

```bash
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: completed without diagnostics (**PASS**).

**Coverage scope:** API boundary validation/rejection and fail-closed runtime checks; exact verified-service delegation and HTTP error mapping; process termination escalation/reaping regression. The supplied pytest output confirms 10 tests and 5 subtests passed. The warning is informational and did not fail pytest.

**Status:** the previously pending focused CU-GGUF.2 API-boundary/process-cleanup regression batch is now **PASS** for developer-local pytest, targeted Ruff and targeted compileall on the reported local source state. This evidence does not establish full Backend suite acceptance, live llama-server/real-GGUF interoperability, or end-to-end Computer Use acceptance.

Evidence supplied by the developer on 2026-12-06; commands were executed locally by the developer and not by the documentation environment.


## 2026-12-06 — CU-GGUF.2 cancellation-resilient child-process cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Audit finding:** the prior cleanup path correctly escalated SIGTERM to SIGKILL and reaped the child when the initial wait timed out, but the cleanup await was not shielded. A second cancellation delivered while the request was already cleaning up could interrupt the wait/reap sequence and leave the llama-server child unreaped.

**Implementation:** process termination/escalation/reaping is now isolated in a cleanup task and awaited through `asyncio.shield`. Repeated cancellation of the request task is consumed only while cleanup is in progress; the original request cancellation still propagates after cleanup. The single-instance capacity lease is released in a final guard. Added a regression that injects a second cancellation during graceful shutdown, forces the SIGKILL escalation path, and asserts both waits complete.

**Local validation — NOT RUN in this environment:**
```bash
cd backend
python -m pytest tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py -q
ruff check agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
python -m compileall -q agent/inference/gguf_computer_use_inference.py tests/test_gguf_computer_use_api.py tests/test_gguf_computer_use_inference.py
```

**Status:** source and regression are committed; local pytest/Ruff/compileall are pending. This change does not establish live llama-server/real-GGUF interoperability or overall Computer Use acceptance.


## 2026-12-06 — CU-GGUF.2 bounded response streaming + repeated-cancellation cleanup focused validation PASS (developer-reported)

**Environment:** macOS, CPython 3.14, project-local .venv; commands executed from backend/.

**Commands and results:**

```bash
python -m pytest \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py -q
```
Result: **12 passed, 5 subtests passed, 0 failures** (0.35s). One non-failing AnyIO PytestRemovedIn10Warning was emitted for the deprecated _pytest.python.CallSpec2 alias.

```bash
ruff check \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: **PASS — All checks passed!**

```bash
python -m compileall -q \
  agent/inference/gguf_computer_use_inference.py \
  tests/test_gguf_computer_use_api.py \
  tests/test_gguf_computer_use_inference.py
```
Result: completed without diagnostics (**PASS**).

**Coverage scope:** API boundary, child-process cleanup including repeated cancellation, bounded HTTP response streaming, early rejection before buffering bytes beyond the 8 KiB ceiling, and targeted static checks. This latest 12-test run supersedes the earlier 10-test focused count for the same API/process scope and validates the streaming regression as well.

**Status:** focused local pytest/Ruff/compileall PASS for the reported source revision. Full Backend suite, live llama-server with a real GGUF model, and integrated Computer Use acceptance remain open. No live runtime PASS is claimed.

Evidence supplied by the developer on 2026-12-06; commands were executed locally by the developer, not by the documentation environment.


## 2026-12-06 — CU-GGUF.2 TCP port TOCTOU removal (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Audit finding:** the prior runtime selected an ephemeral TCP port by binding a temporary socket and closing it before spawning llama-server. Another local process could claim that port before llama-server bound it. The unauthenticated public /health endpoint was not sufficient proof that the listener belonged to the child process.

**Implementation:** removed the free-port probe and TCP listener. The adapter now creates a uniquely named socket path inside a private TemporaryDirectory under /tmp, starts llama-server with that path as --host, and connects through HTTPX AsyncHTTPTransport(uds=...). The directory remains present until the child is terminated/reaped and is then removed; the bounded capacity lease remains protected by the final cleanup guard. The regression asserts the .sock host, absence of --port, exact HTTPX UDS transport binding and temporary-directory cleanup.

**Source commits:** 671240b53f6be3156374cf8961c6230a3f18ee2d; test fixture correction d6e6cfed917492afbd0415855e6fa94b84a49f91.

**Local validation — NOT RUN in this environment.** Run the focused pytest/Ruff/compileall commands recorded below after syncing main. Real bundled llama-server compatibility with Unix sockets remains a required macOS runtime check. No live runtime PASS is claimed.


## 2026-12-06 — DRX-01.2 Helper stream adapter Runner scheme validation PASS (developer-reported)

**Environment:** developer-local macOS host, Xcode Runner scheme, destination `platform=macOS`.

**Command:**
```bash
cd desktop && xcodebuild -project macos/Runner.xcodeproj -scheme Runner -destination 'platform=macOS' test
```

**Result:** supplied Xcode test output ends with **`TEST SUCCEEDED`**. RunnerTests passed, including `testOfflineRuntimeHelperStreamFramingUsesBoundedBigEndianLengths`, `testOfflineRuntimeHelperStreamWheelPayloadUsesExactDeclaredInventory`, `testOfflineRuntimeRelayHeaderLengthUsesBoundedBigEndianPrefix`, command-specific/exact-EOF bounds and Runtime Output limit regressions. The complete RunnerTests suite in the supplied output passed.

**Scope and limits:** confirms the Runner scheme build and XCTest coverage for DRX-01.1/01.2 shared framing and Helper compilation at this revision. It does not validate Backend DRX-01.3, a signed live Runner→Helper→XPC transfer, Runtime Output over actual XPC, or real Diffusers installation.

**Status:** DRX-01.2 focused Runner scheme build/XCTest **PASS (developer-reported)**. DRX-01.3 Backend pytest/Ruff/compileall remain pending; signed end-to-end/runtime acceptance remains open. Evidence supplied by the developer on 2026-12-06; commands were not executed by the documentation environment.

---


## 2026-12-06 — DRX-01.4 regression additions (LOCAL VALIDATION PENDING)

Source-only regression additions on `main` cover truncated Runtime Output frame prefixes, streamed per-file SHA-256 mismatch, and trailing bytes, with assertions that the request-owned Backend temporary output tree is removed on failure. Existing focused tests cover successful wheel transfer/Runtime Output reconstruction, App Group access prohibition, Helper failure and stage discard, manifest/path rejection, truncated payload, timeout and cancellation. RunnerTests cover bounded framing, exact EOF and wheel inventory.

**Required local validation from `backend/`:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Result:** not run in this environment. No PASS is recorded. Run these against the current `main` HEAD and report the exact output before marking DRX-01.4 validation complete. Signed Runner→Helper→XPC smoke and real Diffusers installation are separate runtime acceptance gates.


## 2026-12-06 — DRX-01.4 first local run: one regression fixture correction (REVALIDATION PENDING)

Developer ran the focused Backend unittest selection on macOS: **21 tests run, 20 passed, 1 failed**. The failure was `test_collect_runtime_output_rejects_trailing_bytes_and_cleans_temp`: the fixture supplied an empty `entries` list, which is invalid under the existing manifest contract (manifest requires at least one entry), so collection correctly failed with `offline_runtime_xpc_output_manifest_invalid` before reaching the intended trailing-byte assertion. Targeted Ruff reported **All checks passed!** and compileall completed without diagnostics.

Corrected the test fixture to include a valid `bin` directory entry, so the stream should pass manifest validation and then reach the appended `EXTRA` bytes. Source fix commit: `ef54a487f8448acd34c792e5b51d6cd520130f4d`. This correction has not yet been rerun locally. Do not mark DRX-01.4 PASS until the focused unittest selection, Ruff and compileall are rerun on this updated `main` HEAD and all pass.

## 2026-12-06 — DRX-01.4 Backend focused validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Reported result:** unittest **21 tests, OK** (6.735s); Ruff **All checks passed!**; compileall completed with no diagnostics.

**Scope:** closes the focused DRX-01.4 Backend regression unittest/Ruff/compileall gate, including truncated Runtime Output frame prefix, streamed file digest mismatch, trailing bytes, and request-owned temporary-output cleanup. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish signed Runner→Helper→XPC end-to-end streaming or a real Diffusers installation; those remain separate runtime acceptance gates.

## 2026-12-06 — CU-GGUF.2 bounded opt-in llama-server stderr diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The opt-in live acceptance path now captures llama-server stderr through a continuously drained pipe, retaining only the latest 8 KiB in memory. It enables the pinned llama.cpp revision's error-only log verbosity (--log-verbosity 1) and includes the bounded diagnostic tail in the live test failure output. Normal production inference keeps stderr redirected to DEVNULL and does not enable diagnostic capture. The response error contract remains the stable gguf_tool_completion_failed; diagnostic text is held on the internal exception for the opt-in live test only.

Source/test commits: c081622332447c986b4fe21bfd53946741f76e9d, 90746f871ee6bb8ec25ed7025873acded1517ac0, aad5d3f435911115da1be3662fa3d7566e1df9d7, 290ae2c68a0c947336c05e35d79409982c0e1c4f, 5a2d137ab859b03d505cfcdde4e830b2cf5422b1, 152b5fc9cecb53386f285d700a8b19deb2e2211c. Developer-local pytest, Ruff and compileall validation on this diagnostic-capture implementation are pending. The prior reported 13-test API/inference pass predates these changes and is not evidence for the current source. The real GGUF strict-schema live acceptance remains blocked on the exact sampler initialization failure and must be rerun to collect the new bounded stderr evidence.


## 2026-12-06 — CU-GGUF.2 API-key binding regression validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; command executed from `backend/`.

**Exact command:**
```bash
python -m pytest tests/test_gguf_computer_use_inference.py -q
```

**Reported result:** **9 passed** in 0.20s. One non-failing third-party AnyIO `PytestRemovedIn10Warning` reports the deprecated `_pytest.python.CallSpec2` alias.

**Scope:** validates the focused inference-service regression selection after adding assertions that the per-process API key is sufficiently long and that the exact generated key is bound to the HTTP Bearer Authorization header. This is a mocked service/unit-test result; it does not prove live server authentication, real UDS behavior, schema acceptance, or successful Gemma 3 generation. ADR-138 remains OPEN / BLOCKED pending the full candidate runtime and strict-schema positive/negative live gates.


## 2026-12-06 — Diffusers macOS Seatbelt and offline Installer focused validation PASS (developer-reported)

**Source revision:** `0d0d76e198bb8bc0dba21982b61d053e0d323837` (bounded Seatbelt preflight stderr diagnostics and regression coverage).

**Environment:** developer-local Apple Silicon macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands and reported results:**

```bash
python -m pytest tests/test_diffusers_offline_sandbox.py -q
```

**17 passed**, 1 non-failing AnyIO `PytestRemovedIn10Warning` (deprecated `CallSpec2` alias), 1.46s. The macOS integration case in this selection created a no-pip venv under the private stage and executed a trivial assertion using its staged Python through the Seatbelt runner.

```bash
python -m pytest tests/test_diffusers_offline_runtime_installer.py -q
```

**18 passed**, 1 non-failing AnyIO `PytestRemovedIn10Warning`, 0.19s. This validates the focused Installer regressions, including fail-closed behavior and the mocked offline install transaction; the installer test's package/Worker commands are test doubles, not a real package installation.

**What this closes:** the bounded diagnostic change is locally regression-tested; the macOS Seatbelt runner can launch the host interpreter, create a private staging venv, and execute the staged interpreter for a trivial command. The focused offline Installer regression suite also passes.

**What remains unproven / blocked:** real wheel installation from the user's release bundle, actual Managed CPython 3.14.10/XPC Worker execution and Runtime Output handoff, network-denial under attempted package traffic, Registry activation, `torch`/`diffusers` imports, MPS inference and generated image output. These results do not authorize bypassing the wheel-by-wheel security review, publisher/signature checks or existing fail-closed consent gates. Ruff/compileall were not run as part of the two reported commands. The AnyIO warning is non-failing and unrelated to this change.

## 2026-12-06 — Diffusers offline XPC stage adapter focused validation PASS (developer-reported)

**Source baseline:** `f6cd66eaf66018d9d9d7d570db0d6c85b71e1e1d` (documentation-only commit following the Seatbelt and Installer focused validation).

**Environment:** developer-local Apple Silicon macOS host, active CPython 3.14 virtual environment; command executed from `backend/`.

**Exact command:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
```

**Reported result:** `Ran 21 tests in 7.594s` / `OK`; all 21 tests passed, with no warnings reported.

**Coverage represented by this focused suite:** wheel transfer without Backend access to the App Group, rejection of symlinked wheel/helper inputs, duplicate or invalid wheel identities and transferred-wheel drift, fixed `create_environment → install_wheels → validate_environment` sequencing, request deadlines, cancellation and cleanup, capability-probe validation, and Runtime Output streaming with digest, truncation, trailing-byte and path-traversal rejection plus temporary-tree cleanup.

**Scope boundary:** this is the Backend XPC-stage adapter unittest suite. It validates protocol handling and mocked/fake transport behavior; it does not demonstrate a live signed Runner→Helper→XPC Service session, actual Worker package execution, OS-enforced network denial during pip, installation from the user's release bundle, Runtime publication/Registry activation, `torch`/`diffusers` imports, MPS inference or image generation. Keep the existing execution, security-review and publisher/signature consent gates fail-closed. The prior 17-test Seatbelt smoke and 18-test Installer regression results remain separate focused gates; none of these test suites is end-to-end installation acceptance.

## 2026-12-06 — Diffusers XPC helper stderr diagnostic regression validation PASS (developer-reported)

**Source baseline:** XPC helper stderr diagnostic capture from `95e4bdd56f739baa64832436bccd18e9974d2bd6`; test-fixture newline correction from `4677a771de603f278e1e35dda8ad42f928cd2ee0`.

**Environment:** developer-local Apple Silicon macOS host, active CPython 3.14 virtual environment; command executed from `backend/`.

**Exact command:**
```bash
python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v
```

**Reported result:** **22 tests passed** in 7.124s; `OK`. The first run exposed a test-fixture issue: byte strings contained literal backslash-n characters instead of newline bytes. The fixture was corrected without changing the diagnostic allowlist implementation, and the complete 22-test selection then passed.

**Scope:** validates the Backend XPC-stage adapter unittest suite, including reduction of recognized Runner/Worker stderr tokens to fixed allowlisted diagnostic codes. Helper stderr capture remains bounded to 4 KiB and arbitrary paths/free-form text are not surfaced. This is unit/fake-transport coverage, not a live signed Runner→Helper→XPC Service session or actual Worker installation.

**Still unproven:** actual wheel installation from the user's release bundle, live XPC Worker execution and Runtime Output handoff, network denial under package traffic, Registry activation, `torch`/`diffusers` imports, MPS inference and generated image output. Ruff/compileall were not run for this validation. Keep security review, publisher/signature and execution consent gates fail-closed.


### DRX-01.6 — Additional local static validation (developer-reported)

**Source baseline:** `95e4bdd56f739baa64832436bccd18e9974d2bd6` plus the test-fixture correction `4677a771de603f278e1e35dda8ad42f928cd2ee0`. The focused 22-test unittest result is recorded above.

**Exact commands** (from `backend/`):

```bash
ruff check agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
python -m compileall -q agent/inference/diffusers_offline_xpc_stage.py agent/inference/diffusers_offline_xpc_stage_tests.py
```

**Developer-reported results:** Ruff printed `All checks passed!`; compileall completed with no diagnostics. Together with the 22-test unittest run, this closes the focused Backend adapter unit/lint/compile validation gate. This remains local evidence reported by the developer, not a live XPC or installation acceptance result.


## 2026-12-06 — Computer Use Provider ID bound correction (LOCAL VALIDATION PENDING)

The live Debug Desktop failure `ProviderToolCapabilityError: provider_id is invalid` was traced to a contract mismatch: the trusted capability profile accepted Provider IDs of at most 64 characters, while `ProviderDefinitionRequest.id` accepts up to 100. The four configured GGUF Provider IDs reported by the developer have lengths 31, 73, 69 and 71; the three longer IDs were rejected before inference. Source correction on `main` aligns the trusted Provider ID bound to 100 characters while retaining the adapter ID's independent 64-character bound and canonical lowercase identifier character set. No Provider IDs, Session bindings, fingerprints, model configuration or inference engines were changed. Regression coverage accepts 100-character and observed long-form IDs, rejects 101-character/invalid IDs, and keeps adapter IDs bounded. Source commit: `d433cebd51373febbd9401ac58d2ca6dbf854002`; test commit: `69a5738cb78ac41a5462ecf21b6c06c7697f8800`. Developer-local focused pytest, Ruff and compileall have not yet been reported for this correction. Live Debug Desktop retest and packaged runtime acceptance remain open; no Computer Use execution success is claimed.

## 2026-12-06 — Diffusers Desktop offline bundle selection (LOCAL VALIDATION PENDING)

**Source commit:** `3ca8b59cb230687f280453c154ce2c02a0031e2f`.

Desktop Diffusers selection now targets the existing authenticated offline-bundle review endpoint rather than initiating a PyPI wheelhouse acquisition. The selected ZIP is staged in a temporary app directory, hashed locally, and submitted with its path; Backend independently copies and verifies the archive. The client rejects mismatched digest/size, wrong source/target/version, missing identity fingerprints, or any response that claims `approval_ready=true` or `installable=true`. Widget presentation keeps Install disabled while security approval and isolation preflight are pending.

**Validation NOT RUN in this environment.** No Dart formatter, Flutter tests, analyzer, local Backend API run, macOS Seatbelt preflight, wheel installation, Runtime activation, imports, MPS inference or image generation is claimed.

Developer-local commands from `desktop/`:

```bash
dart format --output=none --set-exit-if-changed \
  lib/services/native_inference_service.dart \
  lib/screens/native_inference_screen.dart \
  lib/screens/bundled_inference_engines_section.dart \
  test/native_inference_service_test.dart \
  test/bundled_inference_engines_section_test.dart

flutter test \
  test/native_inference_service_test.dart \
  test/bundled_inference_engines_section_test.dart

flutter analyze \
  lib/services/native_inference_service.dart \
  lib/screens/native_inference_screen.dart \
  lib/screens/bundled_inference_engines_section.dart \
  test/native_inference_service_test.dart \
  test/bundled_inference_engines_section_test.dart
```

The feature remains source-implemented but locally unvalidated. Real installation remains blocked by the existing wheel-security approval and macOS deny-network isolation gates.

